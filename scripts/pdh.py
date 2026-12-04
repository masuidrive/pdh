#!/usr/bin/env python3
"""Run the full suite and check recorded evidence against the current source."""

import argparse
import fcntl
import hashlib
import os
import platform
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory


class GateError(Exception):
    pass


ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
# Older approvals retain the record format in use when they were committed.
REAGREEMENT_FORMAT = ("変更を提案する根拠", "維持案の得失", "変更案の得失", "人の明示回答")
FIRST_AGREEMENT_FORMAT = ("完全SHA", "人の明示回答")
AC_CHECK_FORMAT = ("AC の原文", "開いて確かめたもの", "結果")
AC_READING_FORMAT = ("読み手が答えた、誰が何をできるようになるか", "読み手の指摘", "処置")
SECTIONS = {"counterexample": "判定 | SHA | 操作 | 観察結果 | 処置", "diff-review": "判定 | SHA | 読んだ範囲 | 指摘 | 処置"}
# The verdicts of those lines: the ones that pass, and the ones that send the work back.
PASSING = ("ok", "accepted")
RETURNING = ("needs-fix", "rescope", "unverified")
# What an `accepted` verdict names, in this order, as `impact: … / workaround: … / revisit: …`.
ALLOWED = ("impact", "workaround", "revisit")
SCRIPTS = "pdh/scripts"
CHECKS = "pdh/checks"
PROSE = f"{SCRIPTS}/pdh-prose.txt"
BRIEF = "product-brief.md"
TICKET_NAME_EXCEPTIONS = "tickets/ignore.md"
# decision.json is the record of a check that PDH no longer runs; the tickets that have one keep it.
RECORDS = ("scope.md", "evidence.md", "checklist.md", "suite-pass", "progress.md", "decision.json", "coverage-results.json",
           "workers.json", "requests.md")


def git(*args):
    result = subprocess.run(
        ["git", "--literal-pathspecs", *args], cwd=ROOT, capture_output=True, check=False
    )
    if result.returncode:
        raise GateError(result.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return result.stdout


def tracked_at(revision, *paths):
    # Tracked capabilities stay in force regardless of where PDH lived at agreement.
    # If both locations exist, use the current namespace for the source.
    for path in paths:
        if git("ls-tree", "--name-only", revision, "--", path):
            return path
    return None


def ancestor(older, newer):
    if not SHA.fullmatch(older):
        raise GateError(f"expected a full commit SHA, got {older!r}")
    if git("rev-parse", "--verify", f"{older}^{{commit}}").decode().strip() != older:
        raise GateError(f"{older} does not identify a full commit SHA")
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer], cwd=ROOT, check=False
    )
    if result.returncode:
        raise GateError(f"{older} is not an ancestor of {newer}")


def repo_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or value == "." or ".." in path.parts:
        raise GateError(f"expected a canonical repository-relative path, got {value!r}")
    return path


def lines(path, *, headings=False):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if re.match(r"^#{1,6} ", line):
            if headings:
                yield number, line
            continue
        if not line.startswith("- ") or not line[2:].strip():
            raise GateError(f"{path.relative_to(ROOT)}:{number}: expected a nonempty '- ' entry")
        yield number, line


def read_scope(path):
    criteria = [line[2:].strip() for _, line in lines(path)]
    if not criteria:
        raise GateError(f"{path.relative_to(ROOT)}: expected at least one criterion")
    if len(set(criteria)) != len(criteria) or any(" | " in item for item in criteria):
        raise GateError(f"{path.relative_to(ROOT)}: duplicate criterion or reserved ' | ' separator")
    return set(criteria)


INSTALL_LOCK = ".pdh-install.lock"
# Set by `status` when it asks ready for this ticket's step: the checks that look at every closed ticket are left to `close`.
SKIP_PRODUCT_WIDE = "PDH_STATUS_READY"
PRODUCT_WIDE = ("closed-with-acceptance.sh",)


def installed_by_pdh(path):
    """True for what the installer puts into a product: pdh/, its lock, and the entries the lock lists.

    An update of PDH is not a change of the product: it neither starts the review of a change nor goes to a reader.
    """
    # .pdh-config.json says which engine runs a worker; it does not change what the product does.
    if path.startswith("pdh/") or path in (INSTALL_LOCK, ".pdh-config.json"):
        return True
    try:
        import json
        listed = json.loads((ROOT / INSTALL_LOCK).read_text(encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return any(path == name or path.startswith(f"{name}/") for name in listed)


def changed_paths(*range_args):
    output = git("diff", "--no-renames", "--name-only", "-z", *range_args, "--")
    return {os.fsdecode(path) for path in output.split(b"\0") if path}


def product_paths(paths):
    """The paths that are the product's: not a ticket's records, and not what PDH itself puts into the product.

    The step and the diff a reader is given go by this. The gate does not: a change of its own checks makes the
    records taken under the former checks stale, as before.
    """
    return {path for path in paths if not path.startswith(("tickets/", "work/")) and not installed_by_pdh(path)}


def exclusions(work, head):
    result = {f"{work}/{name}" for name in RECORDS}
    ticket_tests = ticket_tests_prefix(work)
    if not git("ls-tree", "--name-only", head, "--", PROSE):
        return result
    for raw in git("show", f"{head}:{PROSE}").decode("utf-8").splitlines():
        if not raw.strip() or raw.startswith("#"):
            continue
        path = repo_path(raw)
        if path.suffix == ".md" and raw not in {BRIEF, TICKET_NAME_EXCEPTIONS}:
            if not ticket_tests or not raw.startswith(ticket_tests):
                result.add(raw)
        else:
            raise GateError(f"{PROSE}: cannot exclude {path}")
    return result


def require_no_changes(paths, allowed, context):
    unexpected = sorted(paths - allowed)
    if unexpected:
        raise GateError(f"{context}: {', '.join(repr(path) for path in unexpected)}")


class Revised(str):
    """The commit of a re-agreement, which also knows the first agreement and the files a re-agreement revises.

    A record made before the re-agreement still observed the present product when nothing but those files
    changed since (a re-agreement that needs no change of the product): `check_revision` lets it count.
    """

    def __new__(cls, revision, first, files):
        made = super().__new__(cls, revision)
        made.first, made.files = first, frozenset(files)
        return made


def revised_agreement(work, agreed, head):
    progress = f"{work}/progress.md"
    if not git("ls-tree", "--name-only", head, "--", progress):
        return agreed
    revision = agreed
    for number, line in enumerate(git("show", f"{head}:{progress}").decode("utf-8").splitlines(), 1):
        if not re.match(r"^-\s+re-agreement(?:\s*\||\s*$)", line):
            continue
        fields = [field.strip() for field in line.split(" | ")]
        legacy = False
        if len(fields) == 4:
            recorded = git("blame", "--porcelain", "-L", f"{number},{number}", head, "--", progress)
            approval_commit = recorded.split(maxsplit=1)[0].decode("ascii")
            gate_path = tracked_at(approval_commit, f"{SCRIPTS}/pdh.py", "scripts/pdh.py")
            if gate_path:
                previous_gate = git("show", f"{approval_commit}:{gate_path}")
                legacy = b"\nREAGREEMENT_FORMAT = " not in previous_gate
        if ((len(fields) != 3 + len(REAGREEMENT_FORMAT) and not legacy) or not all(fields) or fields[0] != "- re-agreement"
                or fields[1] != agreed or fields[2] == revision):
            raise GateError(f"{progress}:{number}: expected re-agreement | {agreed} | revised SHA | "
                            + " | ".join(REAGREEMENT_FORMAT))
        ancestor(fields[2], head)
        ancestor(revision, fields[2])
        revision = fields[2]
    return revision if revision == agreed else Revised(revision, agreed, (BRIEF, f"{work}/scope.md"))


def agreed_with(agreed, marker):
    # A rule binds only the agreements made while the gate already had it.
    gate_path = tracked_at(agreed, f"{SCRIPTS}/pdh.py", "scripts/pdh.py")
    return bool(gate_path and f"\n{marker} = ".encode() in git("show", f"{agreed}:{gate_path}"))


def progress_records(work, revision, label, names):
    progress = f"{work}/progress.md"
    if not git("ls-tree", "--name-only", revision, "--", progress):
        return
    text = git("show", f"{revision}:{progress}").decode("utf-8")
    if not tracked_at(revision, f"{SCRIPTS}/pdh_relabel.py", "scripts/pdh_relabel.py"):
        # Agreed under a release that wrote the former labels: that commit cannot be rewritten, so it is read through the table.
        sys.dont_write_bytecode = True
        import pdh_relabel
        text = pdh_relabel.progress(text)
    for number, line in enumerate(text.splitlines(), 1):
        if not re.match(rf"^-\s+{label}(?:\s*\||\s*$)", line):
            continue
        fields = [field.strip() for field in line.split(" | ")]
        if len(fields) != 1 + len(names) or not all(fields) or fields[0] != f"- {label}":
            raise GateError(f"{progress}:{number}: expected {label} | " + " | ".join(names))
        yield fields


def check_ac_confirmations(work, agreed, agreement):
    # An AC is checked against the real product and read by someone outside the conversation
    # before a human agrees to it, so both records have to be in the agreed revision itself.
    progress = f"{work}/progress.md"
    if agreed_with(agreed, "AC_CHECK_FORMAT"):
        confirmed = {fields[1] for fields in progress_records(work, agreement, "ac-check", AC_CHECK_FORMAT)}
        scope = scope_at_agreement(work, agreement).decode("utf-8").splitlines()
        missing = [line[2:].strip() for line in scope if line.startswith("- ") and line[2:].strip() not in confirmed]
        if missing:
            raise GateError(f"{progress} at the agreement {agreement} has no ac-check line for: "
                            + " / ".join(missing)
                            + "。合意の前に AC の前提を実物で確かめた記録が要る。後から足すには再合意が要る")
    if agreed_with(agreed, "AC_READING_FORMAT") and not list(
            progress_records(work, agreement, "ac-read", AC_READING_FORMAT)):
        raise GateError(f"{progress} at the agreement {agreement} has no ac-read line。"
                        "合意の前に、会話を引き継がない読み手が AC を読んだ記録が要る。後から足すには再合意が要る")


def first_agreements(lines):
    """Each `first-agreement` line of a progress.md as (the commit it names, the human's answer); a missing field is "".

    The one place that reads the line: the gate, `status`, and the shell callers through `pdh.py agreement`.
    """
    found = []
    for line in lines:
        if re.match(r"^-\s+first-agreement(?:\s*\||\s*$)", line):
            fields = [field.strip() for field in re.split(r"\s\|(?:\s|$)", line, maxsplit=2)]
            found.append(((fields + ["", ""])[1], (fields + ["", ""])[2]))
    return found


def committed_agreements(works):
    """For the shell callers: `<ticket>\t<commit>` for each first-agreement line that names one in the committed progress.md."""
    for work in works:
        try:
            lines = git("show", f"HEAD:{work}/progress.md").decode("utf-8", errors="replace").splitlines()
        except GateError:
            continue
        for revision, _ in first_agreements(lines):
            if revision:
                print(f"{work}\t{revision}")
    return 0


def check_first_agreement(work, agreed, head):
    # The agreement is with the human who asked, so its record carries what that person answered.
    if not agreed_with(agreed, "FIRST_AGREEMENT_FORMAT"):
        return
    progress = f"{work}/progress.md"
    answers = []
    if git("ls-tree", "--name-only", head, "--", progress):
        answers = [answer for revision, answer in
                   first_agreements(git("show", f"{head}:{progress}").decode("utf-8").splitlines()) if revision == agreed]
    if len(answers) != 1 or not answers[0]:
        found = "の行が複数ある" if len(answers) > 1 else "に人の明示回答が無い" if answers else "の行が無い"
        raise GateError(f"{progress}: first-agreement | {agreed} {found}。"
                        "次にすること: 誰が何をできるようになるか・AC の全文・今回やらないこと・確かめられなかった前提を"
                        "人間（依頼者）に見せて返事を受け、'- first-agreement | " + " | ".join(FIRST_AGREEMENT_FORMAT)
                        + "' の1行に質問番号と本人が選んだ内容を書いて commit する。"
                        "PM と subagent の一致や agent 自身の判断は合意にあたらない")


def scope_at_agreement(work, revision):
    path = f"{work}/scope.md"
    parts = PurePosixPath(work).parts
    if len(parts) == 2 and parts[0] == "tickets":
        # A ticket moved after agreement keeps the scope pinned to that revision.
        if not git("ls-tree", "--name-only", revision, "--", path):
            path = f"work/{parts[1]}/scope.md"
    return git("show", f"{revision}:{path}")


def ticket_tests_prefix(work):
    parts = PurePosixPath(work).parts
    if len(parts) == 2 and parts[0] == "tickets":
        return f"{work}/tests/"
    return None


def coverage_required(work, agreed, head):
    locations = [f"{work}/tests/coverage.tsv"]
    if work.startswith("tickets/"):
        locations.append(f"work/{Path(work).name}/tests/coverage.tsv")
    agreed_check = tracked_at(agreed, f"{CHECKS}/verify-coverage.sh",
                              "scripts/pdh-checks/verify-coverage.sh")
    return bool(agreed_check or git("log", "-1", "--format=%H", head, "--", *locations))


def run_ticket_checks(work, agreed, head, command):
    environment = {**os.environ, "PDH_PHASE": command}
    checks_dir = Path(CHECKS)
    files = git("ls-tree", "-r", "--name-only", "-z", head, "--", str(checks_dir))
    coverage = command != "test" and coverage_required(work, agreed, head)
    if coverage and os.fsencode(checks_dir / "verify-coverage.sh") not in files.split(b"\0"):
        raise GateError("the agreed coverage check is missing")
    for name in sorted(path for path in files.split(b"\0") if path):
        path = Path(os.fsdecode(name))
        if path.parent != checks_dir or path.suffix != ".sh":
            continue
        if command == "ready" and os.environ.get(SKIP_PRODUCT_WIDE) and path.name in PRODUCT_WIDE:
            continue
        if (ROOT / path).is_symlink() or not (ROOT / path).is_file():
            raise GateError(f"{path}: expected a regular check script")
        result = subprocess.run(["bash", str(path), work, agreed], cwd=ROOT, check=False, env=environment)
        if result.returncode != 0:
            raise GateError(f"{path}: check failed (exit {result.returncode})")
    return coverage


def check_tree(work, agreed):
    head = git("rev-parse", "HEAD").decode().strip()
    ancestor(agreed, head)
    agreement = revised_agreement(work, agreed, head)
    original = (git("show", f"{agreed}:{BRIEF}"), scope_at_agreement(work, agreed))
    expected_files = original if agreement == agreed else (
        git("show", f"{agreement}:{BRIEF}"), scope_at_agreement(work, agreement)
    )
    for path, expected in zip((BRIEF, f"{work}/scope.md"), expected_files):
        current = git("show", f"{head}:{path}")
        if agreement == agreed and current != expected:
            raise GateError(
                f"{path} differs from the agreement at {agreed}; "
                f"{work}/progress.md has no committed re-agreement"
            )
        if (current != expected or git("show", f":{path}") != expected
                or (ROOT / path).read_bytes() != expected):
            raise GateError(f"{path} differs from the agreement at {agreement}")
    allowed = exclusions(work, head)
    untracked = git("ls-files", "--others", "--exclude-standard", "-z")
    dirty = changed_paths() | changed_paths("--cached", head)
    if git("ls-files", "--others", "--", TICKET_NAME_EXCEPTIONS):
        dirty.add(TICKET_NAME_EXCEPTIONS)
    dirty.update(os.fsdecode(path) for path in untracked.split(b"\0") if path)
    require_no_changes(dirty, allowed, "uncommitted paths must be committed before validation")
    return head, allowed, agreement


def check_revision(revision, head, allowed, agreement, *, ticket_tests=None, coverage_work=None):
    ancestor(revision, head)
    try:
        ancestor(agreement, revision)
    except GateError:
        if not isinstance(agreement, Revised):
            raise
        # Made before the re-agreement: it counts only if the product is still the one it observed.
        ancestor(agreement.first, revision)
        allowed = allowed | agreement.files
    changed = changed_paths(revision, head)
    if coverage_work:
        allowed = coverage_exclusions(coverage_work, revision, head, allowed)
    if ticket_tests:
        changed = {path for path in changed if not path.startswith(ticket_tests)}
    require_no_changes(changed, allowed, f"validated files differ since {revision}")


def coverage_exclusions(work, revision, head, allowed):
    # Later mapping and additional ticket probes do not change an earlier measurement.
    additions = git("diff", "--no-renames", "--diff-filter=A", "--name-only", "-z",
                    revision, head, "--", f"{work}/tests/")
    return allowed | {f"{work}/tests/coverage.tsv"} | {
        os.fsdecode(path) for path in additions.split(b"\0") if path}


def check_counterexample(record, context, head, allowed, agreement, work=None, shape=SECTIONS["counterexample"]):
    fields = [field.strip() for field in record.split(" | ")]
    if len(fields) != 5 or not all(fields):
        raise GateError(f"{context}: expected {shape}")
    verdict, revision, _, observation, action = fields
    if verdict in RETURNING:
        raise GateError(f"{context}: {verdict}: {observation} / {action}")
    if verdict not in PASSING:
        raise GateError(f"{context}: unexpected verdict {verdict!r}; expected one of {' / '.join(PASSING + RETURNING)}")
    if verdict == "accepted":
        details = [field.strip() for field in action.split(" / ")]
        if len(details) != len(ALLOWED) or not all(
                detail.startswith(f"{name}:") and detail[len(name) + 1:].strip() for name, detail in zip(ALLOWED, details)):
            raise GateError(f"{context}: accepted requires " + " / ".join(f"{name}: …" for name in ALLOWED))
    check_revision(revision, head, allowed, agreement, coverage_work=work)


def unread_product(work, head, allowed, agreement, coverage=None):
    """Why the diff-review line has no reader of the present product behind it, or None.

    Only a ticket whose diff a reader that `pdh.py next` started has read is asked for this: a reader
    started another way (the bot may use a subagent) leaves no record to compare with, whoever read the AC.
    A record that cannot be read is said to be that; it is not passed over.
    """
    try:
        sys.dont_write_bytecode = True
        import pdh_worker
    except ImportError:
        return None
    try:
        readers = [worker for path in pdh_worker.records(work) for worker in pdh_worker.read_record(path)["workers"]
                   if isinstance(worker, dict) and worker.get("ticket") == work and worker.get("source") == "next"
                   and worker.get("state") == "DONE" and worker.get("kind") in ("diff-full", "diff-fix")]
    except (pdh_worker.WorkerError, OSError, KeyError, TypeError, ValueError) as error:
        return (f"worker の記録を読めない（{' '.join(str(error).split())}）。{work}/workers.json を JSON として読める形に"
                "直して commit する")
    if not readers:
        return None
    for worker in readers:
        # The reader read the product; a change of PDH's own files since then is nothing for it to read again.
        try:
            if not product_paths(changed_paths(str(worker.get("commit")), head) - allowed):
                return None
        except GateError:
            pass
    return ("diff-review の行はあるが、今の製品を読んだ読み手の記録が無い。python3 pdh/scripts/pdh.py next が、"
            "差分の全体か、前に読ませた版からの修正の差分を読み手に読ませる")


def check_evidence(path, scope, head, allowed, agreement, work=None, *, review=False):
    seen = set()
    checked = set()
    entries = {}
    section = None
    for number, line in lines(path, headings=True):
        context = f"{path.relative_to(ROOT)}:{number}"
        if line.startswith("#"):
            name = next((name for name in SECTIONS
                         if re.fullmatch(rf"#{{1,6}}\s+{name}(?:\s+#+)?\s*", line)), None)
            if name:
                if line != f"## {name}":
                    raise GateError(f"{context}: expected the heading ## {name}")
                if name in entries:
                    raise GateError(f"{context}: duplicate {name} section")
                entries[name] = None
                section = name
            elif section:
                if line.startswith("###"):
                    raise GateError(f"{context}: unexpected heading in {section} section")
                section = None
            continue
        record = line[2:].strip()
        if section:
            if entries[section] is not None:
                raise GateError(f"{context}: expected exactly one {section} entry")
            entries[section] = (record, context)
            continue
        fields = [field.strip() for field in record.split(" | ", 2)]
        if len(fields) != 3 or not all(fields):
            raise GateError(f"{context}: expected criterion | SHA | evidence")
        criterion, revision, _ = fields
        if criterion not in scope or criterion in seen:
            raise GateError(f"{context}: unexpected or duplicate criterion {criterion!r}")
        if revision not in checked:
            check_revision(revision, head, allowed, agreement, coverage_work=work)
            checked.add(revision)
        seen.add(criterion)
    if scope - seen:
        raise GateError(f"{path.relative_to(ROOT)}: missing evidence for {', '.join(sorted(scope - seen))}")
    for name in SECTIONS:
        if name == "diff-review" and not review and name not in entries:
            continue
        if entries.get(name) is None:
            raise GateError(f"{path.relative_to(ROOT)}: expected a ## {name} section with one entry")
        check_counterexample(*entries[name], head, allowed, agreement, work, SECTIONS[name])


SUITE = "scripts/test-all.sh"
# The product's own place to fix what the suite reads besides the tree (a pinned tool, a fixture path):
# `NAME=VALUE` lines, given to every run of the suite and counted in which stored result it may reuse.
SUITE_ENV = "scripts/test-env.sh"
SUITE_FORMAT = "pdh-suite-result 1"


def suite_environment():
    """The variables the suite runs with, and the lines that name them in a stored result.

    The current checkout's script decides them, also for `--at`: an earlier revision runs as the last one does.
    """
    described = [f"platform: {platform.system()} {platform.machine()}"]
    if not (ROOT / SUITE_ENV).is_file():
        return {}, described
    result = subprocess.run(["bash", SUITE_ENV], cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise GateError(f"{SUITE_ENV} failed (exit {result.returncode}): {result.stderr.strip()}")
    variables = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        name, separator, value = line.partition("=")
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise GateError(f"{SUITE_ENV}: expected NAME=VALUE, got {line!r}")
        variables[name] = value
    for name, value in sorted(variables.items()):
        # A variable that names a file (a pinned ticket.sh) counts by what the file holds.
        path = Path(value)
        held = f" (sha256 {hashlib.sha256(path.read_bytes()).hexdigest()})" if path.is_absolute() and path.is_file() else ""
        described.append(f"env: {name}={value}{held}")
    return variables, described


def suite_tree(work, revision):
    """What the suite result depends on in a revision: its tree without this ticket's records.

    The ticket's tests stay counted. Committing suite-pass or a note does not run the suite again.
    """
    tests = f"{work}/tests/"
    kept = [entry for entry in git("ls-tree", "-r", "-z", "--full-tree", revision).split(b"\0") if entry
            and (not os.fsdecode(entry.split(b"\t", 1)[1]).startswith(f"{work}/")
                 or os.fsdecode(entry.split(b"\t", 1)[1]).startswith(tests))]
    return hashlib.sha256(b"\0".join(kept)).hexdigest()


def suite_store(work):
    """Beside suite-pass: the ticket's tmp/ when Git ignores it, otherwise inside the Git directory."""
    directory = ROOT / work / "tmp" / "suite"
    ignored = subprocess.run(["git", "check-ignore", "-q", "--", str(directory / "probe")], cwd=ROOT,
                             check=False, capture_output=True).returncode == 0
    if not ignored:
        directory = Path(git("rev-parse", "--absolute-git-dir").decode().strip()) / "pdh-suite" / PurePosixPath(work).name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def suite_result(work, revision, described):
    tree = suite_tree(work, revision)
    environment = hashlib.sha256("\n".join(described).encode()).hexdigest()
    return suite_store(work) / f"{tree[:24]}-{environment[:24]}.txt", tree, environment


def passed_result(path):
    """The output of a stored passing run, or None. A failed run is kept for reading but always run again."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    header, separator, output = text.partition("\noutput:\n")
    fields = header.splitlines()
    if not separator or fields[:1] != [SUITE_FORMAT] or "exit: 0" not in fields:
        return None
    commit = next((line[len("commit: "):] for line in fields if line.startswith("commit: ")), "?")
    return commit, output


def run_suite(work, revision, checkout, environment=None):
    """Run the suite for a revision checked out at `checkout`, or reuse the stored result of the same tree and environment.

    Return the exit status. The output is shown as it comes, and again when reused.
    """
    variables, described = environment or suite_environment()
    path, tree, environment = suite_result(work, revision, described)
    stored = passed_result(path)
    if stored:
        commit, output = stored
        sys.stdout.write(output)
        print(f"Suite not run again: commit {commit} has the same tree (without {work}'s records) and environment "
              f"and passed. Result kept in {display(path)}.")
        return 0
    if checkout is None:
        with TemporaryDirectory(prefix="pdh-suite-") as temporary:
            checkout = Path(temporary) / "tree"
            git("worktree", "add", "--detach", "--quiet", str(checkout), revision)
            try:
                return run_suite(work, revision, checkout, (variables, described))
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(checkout)], cwd=ROOT, check=False,
                               capture_output=True)
                subprocess.run(["git", "worktree", "prune"], cwd=ROOT, check=False, capture_output=True)
    sys.stdout.flush()
    process = subprocess.Popen(["bash", SUITE], cwd=checkout, env={**os.environ, **variables},
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    chunks = []
    for chunk in iter(lambda: process.stdout.read1(65536), b""):
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
        chunks.append(chunk)
    status = process.wait()
    record = "\n".join([SUITE_FORMAT, f"commit: {revision}", f"tree: {tree}", f"environment: {environment}",
                        *described, f"exit: {status}", "output:", ""]).encode() + b"".join(chunks)
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(record)
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Result kept in {display(path)}.")
    return status


def display(path):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def run_at(work, revision):
    """Run the suite for an earlier revision in a temporary checkout, as `test` runs it for the last one."""
    directory = ROOT / repo_path(work)
    if directory.resolve() != directory or not directory.is_dir():
        raise GateError(f"{work}: expected a repository directory without symlinks")
    if revision.startswith("-"):
        raise GateError(f"--at expects a commit, got {revision!r}")
    commit = git("rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()
    status = run_suite(work, commit, None)  # None: a temporary checkout, made only when the suite runs
    print(f"Suite {'passed' if status == 0 else f'failed (exit {status})'} for {commit}.")
    return status


def run(command, work, agreed):
    directory = ROOT / repo_path(work)
    if directory.resolve() != directory or not directory.is_dir():
        raise GateError(f"{work}: expected a repository directory without symlinks")
    for name in RECORDS:
        path = directory / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise GateError(f"{work}/{name}: expected a regular file")
    marker = directory / "suite-pass"
    lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise GateError(f"{work}: test or ready is already running") from error
        passed = None
        if command == "test":
            passed = marker.read_text(encoding="utf-8").strip() if marker.is_file() else None
            marker.unlink(missing_ok=True)
        head, allowed, agreement = check_tree(work, agreed)
        check_ac_confirmations(work, agreed, agreement)
        check_first_agreement(work, agreed, head)
        coverage = run_ticket_checks(work, agreed, head, command)
        scope = read_scope(directory / "scope.md")
        if command == "test":
            status = run_suite(work, head, ROOT)
            if status:
                raise GateError(f"{SUITE} failed for {head}")
            if check_tree(work, agreed)[0] != head:
                raise GateError(f"HEAD changed during {SUITE}")
            # Running it again on the commit that records suite-pass leaves the committed record as it is.
            try:
                if not (passed and SHA.fullmatch(passed) and suite_tree(work, passed) == suite_tree(work, head)):
                    passed = None
                else:
                    ancestor(passed, head)
            except GateError:
                passed = None
            head_or_passed = passed or head
            with NamedTemporaryFile(dir=directory, delete=False) as output:
                temporary = Path(output.name)
                try:
                    output.write(f"{head_or_passed}\n".encode())
                    output.close()
                    temporary.replace(marker)
                finally:
                    temporary.unlink(missing_ok=True)
            print(f"Suite passed for {head_or_passed}. Recorded in {work}/suite-pass.")
        else:
            # Committed naming exceptions affect admission, not product observations.
            allowed = (allowed - {f"{work}/scope.md"}) | {TICKET_NAME_EXCEPTIONS}
            check_revision(marker.read_text(encoding="utf-8").strip(), head, allowed, agreement,
                           ticket_tests=ticket_tests_prefix(work))
            check_evidence(directory / "evidence.md", scope, head, allowed, agreement, work if coverage else None,
                           review=agreed_with(agreed, "AC_READING_FORMAT"))
            unread = unread_product(work, head, allowed, agreement, work if coverage else None)
            if unread:
                raise GateError(f"{work}/evidence.md: {unread}")
            if check_tree(work, agreed)[0] != head:
                raise GateError("HEAD changed during readiness validation")
            print(f"Evidence and full suite recorded for {head} under agreement {agreement}.")
    finally:
        os.close(lock)


def main():
    if sys.argv[1:2] == ["status"]:
        # status only reads; keep it from leaving bytecode in the product.
        sys.dont_write_bytecode = True
        import pdh_status
        return pdh_status.main(sys.argv[2:])
    if sys.argv[1:2] == ["next"]:
        sys.dont_write_bytecode = True
        import pdh_next
        return pdh_next.main(sys.argv[2:])
    if sys.argv[1:2] == ["worker"]:
        sys.dont_write_bytecode = True
        import pdh_worker
        return pdh_worker.main(sys.argv[2:])
    if sys.argv[1:2] == ["evidence-lines"]:
        sys.dont_write_bytecode = True
        import pdh_status
        return pdh_status.evidence_lines(sys.argv[2:])
    if sys.argv[1:2] == ["request"]:
        sys.dont_write_bytecode = True
        import pdh_request
        return pdh_request.main(sys.argv[2:])
    if sys.argv[1:2] == ["relabel"]:
        sys.dont_write_bytecode = True
        import pdh_relabel
        return pdh_relabel.main(sys.argv[2:])
    if sys.argv[1:2] == ["agreement"]:
        sys.dont_write_bytecode = True
        return committed_agreements(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("test", "ready"))
    parser.add_argument("work")
    parser.add_argument("agreed", nargs="?")
    parser.add_argument("--at", metavar="COMMIT",
                        help="test: run the suite for an earlier revision in a temporary checkout, with the environment "
                             "the last revision runs with, and keep the result the same way (agreed not needed)")
    args = parser.parse_args()
    if args.at and args.command != "test":
        parser.error("--at goes with test")
    if not args.at and not args.agreed:
        parser.error("the following arguments are required: agreed")
    if args.command == "test" and os.environ.get("PDH_WORKER"):  # set by `pdh.py worker` for the CLI it starts
        print("pdh: worker の中では全体試験を回さない。全体試験は最後の版で PDH が `pdh.py test` で1回回す。"
              "変更に関わる試験に絞って回す", file=sys.stderr)
        return 1
    try:
        if args.at:
            return 1 if run_at(args.work, args.at) else 0
        run(args.command, args.work, args.agreed)
    except (GateError, OSError, ValueError, RuntimeError) as error:
        stale = relabel_hint(args.work)
        if stale:  # before the reason: `status` reads the last line
            print(f"pdh: {stale}", file=sys.stderr)
        print(f"pdh: {error}", file=sys.stderr)
        return 1
    return 0


def relabel_hint(work):
    """One line when the ticket's records still carry labels of an earlier release; they are not counted."""
    try:
        sys.dont_write_bytecode = True
        import pdh_relabel
        names = pdh_relabel.stale(ROOT, work)
    except Exception:  # a hint must never stop the answer
        return None
    return f"前の版の印のまま書いた記録がある（{', '.join(names)}）。数えていない。{pdh_relabel.HINT}" if names else None


if __name__ == "__main__":
    sys.exit(main())
