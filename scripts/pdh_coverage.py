"""Capture named JUnit results or manual observations against committed ticket tests."""
import argparse
from collections import defaultdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
import pdh

TABLE = "tests/coverage.tsv"
RESULTS = "coverage-results.json"
HEADER = ["ac", "scenario", "kind", "test"]
ERRORS = (OSError, ValueError, pdh.GateError, ET.ParseError, subprocess.CalledProcessError)


def committed_file(git, revision, path):
    entry = git("ls-tree", revision, "--", path)
    if not entry.startswith((b"100644 blob ", b"100755 blob ")):
        raise ValueError(f"{path}: expected a committed regular file at {revision}")
    mode = entry.split(b" ", 1)[0]
    return mode, git("show", f"{revision}:{path}")


def committed(git, revision, path):
    _, contents = committed_file(git, revision, path)
    return contents


def read_source(git, revision, path):
    if not isinstance(path, str):
        raise ValueError("expected a source filename")
    pdh.repo_path(path)
    mode, contents = committed_file(git, revision, path)
    return mode, contents.decode("utf-8")


def check_source_revisions(test, result, head):
    sources = result.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError(f"{test}: missing test sources")
    for source in sources:
        measured = read_source(pdh.git, result["sha"], source)
        if measured != read_source(pdh.git, head, source):
            raise ValueError(f"{test}: {source} differs from the observed revision")


def mappings(work, head, missing=None, *, deferred=frozenset()):
    path = f"{work}/{TABLE}"
    contents = committed(pdh.git, head, path).decode().splitlines()
    if not contents or contents[0].split("\t") != HEADER:
        raise ValueError(f"{path}: expected tab-separated {' '.join(HEADER)}")
    count = len(pdh.read_scope(pdh.ROOT / work / "scope.md"))
    expected = {f"C{i}" for i in range(1, count + 1)}
    groups = defaultdict(list)
    seen = set()
    for number, line in enumerate(contents[1:], 2):
        row = line.split("\t")
        if (len(row) != 4 or any(not field.strip() or field != field.strip() for field in row)
                or row[0] not in expected or row[2] not in {"auto", "manual"}):
            raise ValueError(f"{path}:{number}: expected AC ID, scenario, auto/manual and test")
        ac, _, mode, test = row
        rows = groups[test]
        if row in rows or (rows and rows[0][2] != mode):
            raise ValueError(f"{path}:{number}: duplicate mapping or inconsistent mode for {test}")
        rows.append(row)
        seen.add(ac)
    if absent := expected - seen - deferred:
        message = f"{path}: missing scenarios for {', '.join(sorted(absent))}"
        if missing is None:
            raise ValueError(message)
        missing.append(message)
    return groups


def deferred_only(rows, deferred):
    return all(row[0] in deferred for row in rows)


def load(path):
    if path.is_symlink():
        raise ValueError(f"{path}: expected a regular file")
    if not path.exists():
        return {}
    obj = json.loads(path.read_text())
    if not isinstance(obj, dict) or set(obj) != {"rows"} or not isinstance(obj["rows"], list):
        raise ValueError(f"{path}: expected rows array")
    result = {}
    for row in obj["rows"]:
        if not isinstance(row, dict) or not isinstance(row.get("test"), str) or row["test"] in result:
            raise ValueError(f"{path}: duplicate or malformed result")
        result[row["test"]] = row
    return result


def save(path, records):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as out:
        temp = Path(out.name)
        try:
            json.dump({"rows": [records[k] for k in sorted(records)]}, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def case_name(case):
    name = case.get("name", "")
    cls = case.get("classname", "")
    return f"{cls}::{name}" if cls else name


def passed_case(case, test):
    if (case.tag != "testcase" or case_name(case) != test or not case.get("name")
            or case.get("status", "").lower() in {"notrun", "disabled", "skipped", "failed", "error"}
            or any(child.tag in {"skipped", "failure", "error", "flakyFailure", "flakyError",
                                 "rerunFailure", "rerunError"} for child in case)):
        raise ValueError(f"{test}: expected one executed, passing JUnit testcase")
    return ET.tostring(ET.Element("testcase", {k: case.attrib[k] for k in ("classname", "name")
                                               if k in case.attrib}), encoding="unicode")


def ticket_directory(work):
    directory = pdh.ROOT / pdh.repo_path(work)
    if directory.resolve() != directory:
        raise ValueError("ticket directory must not contain symlinks")
    return directory


def verify(work, agreed, head, *, deferred=frozenset()):
    directory = ticket_directory(work)
    if not pdh.coverage_required(work, agreed, head):
        return
    groups = mappings(work, head, deferred=deferred)
    required = {test for test, rows in groups.items() if not deferred_only(rows, deferred)}
    result_name = f"{work}/{RESULTS}"
    path = directory / RESULTS
    if pdh.git("diff", "--cached", head, "--", result_name):
        raise ValueError(f"{path}: commit observations before review")
    # If every mapped test is deferred, there may be no results to commit yet.
    if deferred and not required and not os.path.lexists(path) and not pdh.tracked_at(head, result_name):
        return
    if committed(pdh.git, head, result_name) != path.read_bytes():
        raise ValueError(f"{path}: commit observations before review")
    records = load(path)
    latest = load(journal_path(work))
    if mismatched := (required - records.keys()) | (records.keys() - groups.keys()):
        raise ValueError(f"{path}: missing or unexpected tests {sorted(mismatched)}")
    allowed, deliverables_only = observation_exclusions(work, agreed, head)
    agreement = pdh.revised_agreement(work, agreed, head)
    for test, rows in groups.items():
        if test not in records:
            continue
        r = records[test]
        if latest.get(test, {}).get("invalid"):
            raise ValueError(f"{test}: latest execution did not confirm this result")
        mode = rows[0][2]
        fields = {"test", "mode", "sha", "observation", "mapping"}
        if mode == "auto":
            fields.update(("runner", "sources", "junit"))
        if (set(r) != fields or r.get("mapping") != rows or r.get("mode") != mode or
                not isinstance(r.get("observation"), str) or not r["observation"].strip()
                or not isinstance(r.get("sha"), str)):
            raise ValueError(f"{test}: stale mapping, mode or missing observation")
        pdh.check_revision(r["sha"], head, allowed, agreement, evidence_work=work, coverage_work=work,
                           deliverables_only=deliverables_only)
        if mode == "auto":
            if (not isinstance(r.get("sources"), list) or not r["sources"] or
                    not isinstance(r.get("runner"), list) or not r["runner"]
                    or not all(isinstance(arg, str) for arg in r["runner"])
                    or not any("{junit}" in arg for arg in r["runner"])
                    or not isinstance(r.get("junit"), str)):
                raise ValueError(f"{test}: missing runner, JUnit case or test sources")
            if (passed_case(ET.fromstring(r["junit"]), test) != r["junit"]
                    or r["observation"] != f"JUnit pass: {test}"):
                raise ValueError(f"{test}: expected normalized JUnit observation")
            check_source_revisions(test, r, head)


def clean_head(work):
    head = pdh.git("rev-parse", "HEAD").decode().strip()
    problem = pdh.copy_ignore_message(*pdh.uncommitted_copies(head, pdh.copy_paths()))
    if problem:
        raise pdh.GateError(problem)
    dirty = pdh.changed_paths() | pdh.changed_paths("--cached", head)
    dirty.update(os.fsdecode(p) for p in pdh.git("ls-files", "--others", "--exclude-standard",
                                                  "-z").split(b"\0") if p)
    allowed = {f"{work}/{name}" for name in pdh.RECORDS if name != "scope.md"}
    pdh.require_no_changes(dirty, allowed, "commit inputs before capture")
    return head


def journal_path(work):
    git_dir = pdh.git("rev-parse", "--absolute-git-dir").decode().strip()
    key = hashlib.sha256(work.encode()).hexdigest()
    return Path(git_dir) / f"pdh-coverage-{key}.json"


def collect(args, runner, head, observed, recorded, persist):
    if not runner or not any("{junit}" in arg for arg in runner):
        raise ValueError("the runner command must include its {junit} output path")
    # vitest writes a test that passed on retry as a plain pass; a config-level retry
    # is the only one the command line can turn off.
    if (any(Path(arg).name == "vitest" for arg in runner) and "--retry=0" not in runner
            and ("--retry", "0") not in zip(runner, runner[1:])):
        raise ValueError("vitest does not report retried tests in JUnit: add --retry=0 to the runner command")
    for source in args.source:
        read_source(pdh.git, head, source)
    # Identical invocations replace their previous batch. Filtered commands replace only
    # the cases actually reported, even if they share helpers.
    def invalidate(name):
        observed[name] = dict(test=name, mode="auto", runner=runner, sha=head, invalid=True)
        recorded.pop(name, None)

    for name, row in {**recorded, **observed}.items():
        if row.get("runner") == runner:
            invalidate(name)
    persist()
    # The ticket's ignored tmp/ rather than $TMPDIR: a sandbox that confines writes to the worktree refuses the latter.
    scratch = pdh.ROOT / args.work / "tmp"
    try:
        scratch.mkdir(exist_ok=True)
        ignored = subprocess.run(["git", "check-ignore", "-q", "--", str(scratch / "probe")], cwd=pdh.ROOT).returncode == 0
    except OSError:
        ignored = False
    with TemporaryDirectory(dir=scratch if ignored else None) as directory:
        report = Path(directory) / "results.xml"
        command = [arg.replace("{junit}", str(report)) for arg in runner]
        result = subprocess.run(command, cwd=pdh.ROOT)
        if not report.is_file() or report.is_symlink():
            raise ValueError(f"runner produced no fresh JUnit report (exit {result.returncode})")
        xml = ET.parse(report).getroot()
    if xml.tag not in {"testsuites", "testsuite"}:
        raise ValueError("expected a JUnit testsuite report")
    cases = defaultdict(list)
    for case in xml.iter("testcase"):
        cases[case_name(case)].append(case)
    for name in cases:
        invalidate(name)
    persist()
    if result.returncode and xml.find(".//failure") is None and xml.find(".//error") is None:
        # Without a reported failing case the nonzero exit can be a runner/infrastructure error.
        result.check_returncode()
    if clean_head(args.work) != head:
        raise ValueError("candidate changed during observation")
    for name, matching in cases.items():
        try:
            if len(matching) != 1:
                raise ValueError(f"{name}: duplicate JUnit case")
            junit = passed_case(matching[0], name)
        except ValueError as error:
            print(error, file=sys.stderr)
            continue
        observed[name] = dict(test=name, mode="auto", sha=head, observation=f"JUnit pass: {name}",
                              runner=runner, sources=args.source, junit=junit)
        print(f"PASS {name}")
    persist()
    result.check_returncode()


def observation_exclusions(work, agreed, head):
    allowed = pdh.exclusions(work, head)
    deliverables = set()
    if agreed:
        _, deliverables, prose = pdh.implementation_changes(work, agreed, pdh.BaseComparison(work, head), allowed)
        allowed -= prose | deliverables
    allowed.discard(f"{work}/scope.md")
    return allowed, bool(deliverables)


def bind_agreement(work, head):
    # Binding also works before agreement. Classify changes only against a committed agreement.
    progress = f"{work}/progress.md"
    if not pdh.tracked_at(head, progress):
        return None
    records = pdh.first_agreements(pdh.git("show", f"{head}:{progress}").decode("utf-8").splitlines())
    if len(records) != 1:
        return None
    agreed, _ = records[0]
    if pdh.SHA.fullmatch(agreed) and pdh.git_result("merge-base", "--is-ancestor", agreed, head).returncode == 0:
        return agreed
    return None


def capture(args, runner):
    work = args.work
    head = clean_head(work)
    path = pdh.ROOT / work / RESULTS
    cache = journal_path(work)
    recorded = load(path)
    observed = load(cache)

    def persist():
        save(cache, observed)
        if recorded or path.exists():
            save(path, recorded)

    if args.action == "collect":
        collect(args, runner, head, observed, recorded, persist)
        return
    if args.action == "observe":
        if not args.test.strip() or not args.observation.strip():
            raise ValueError("enter a test name and the observed behavior")
        recorded.pop(args.test, None)
        observed[args.test] = dict(test=args.test, mode="manual", sha=head, observation=args.observation)
        persist()
        return

    deferred = deferred_ids(work)
    missing = []
    groups = mappings(work, head, missing, deferred=deferred)
    for name in recorded.keys() - groups.keys():
        del recorded[name]
    allowed, deliverables_only = observation_exclusions(work, bind_agreement(work, head), head)
    for name, rows in groups.items():
        row = observed.get(name, recorded.get(name))
        optional = deferred_only(rows, deferred)
        try:
            if not row or row.get("invalid") or row["mode"] != rows[0][2]:
                raise ValueError("no passing execution or matching observation")
            # verify additionally checks the agreement at ready time.
            pdh.check_revision(row["sha"], head, allowed, row["sha"], evidence_work=work, coverage_work=work,
                               deliverables_only=deliverables_only)
            if row["mode"] == "auto":
                check_source_revisions(name, row, head)
        except (ValueError, pdh.GateError) as error:
            recorded.pop(name, None)
            if not optional:
                missing.append(f"{name}: {error}")
        else:
            recorded[name] = dict(row, mapping=rows)
    save(path, recorded)
    if missing:
        raise ValueError("\n".join(missing))
    for ac in sorted(deferred, key=lambda ac: int(ac[1:])):
        print(f"{ac}: PDH-check-readiness でこの AC を確かめ、結果を記録してから bind をやり直す")


def deferred_ids(work):
    directory = pdh.ROOT / work
    try:
        criteria, _ = pdh.evidence_entries(directory / "evidence.md")
    except (pdh.GateError, UnicodeError):
        # status reports malformed evidence. It cannot exempt a mapping from bind.
        return set()
    deferred = set()
    for i, criterion in enumerate(pdh.read_ordered_scope(directory / "scope.md"), 1):
        fields, _ = criteria.get(criterion, (None, None))
        try:
            cost = pdh.check_ac_observation(criterion, fields)
        except pdh.GateError:
            continue
        if cost is not None:
            deferred.add(f"C{i}")
    return deferred


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    verify_cmd = sub.add_parser("verify")
    verify_cmd.add_argument("work")
    verify_cmd.add_argument("agreed")
    manual = sub.add_parser("observe")
    manual.add_argument("work")
    manual.add_argument("test")
    manual.add_argument("observation")
    auto = sub.add_parser("collect")
    auto.add_argument("work")
    auto.add_argument("--source", action="append", required=True)
    sub.add_parser("bind").add_argument("work")
    split = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:split])
    if args.action == "verify":
        verify(args.work, args.agreed, pdh.git("rev-parse", "HEAD").decode().strip())
    else:
        directory = ticket_directory(args.work)
        lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            capture(args, argv[split + 1:])
        finally:
            os.close(lock)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ERRORS as error:
        sys.exit(f"coverage: {error}")
