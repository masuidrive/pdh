"""Report the first PDH step whose record is missing, and whose turn it is. Reads only.

The answer is derived from the ticket's records each time; no state is stored.
A record says that it exists and which commit it names. It does not say that a step is done.
"""
import argparse
import fcntl
import os
from pathlib import Path
import re
import subprocess
import sys

import pdh

# The Stop hook and other callers rely on the first output line and on these exit codes.
# The hook holds the agent on 0 and 11 only: with several tickets to choose from, the records
# do not say which one the conversation is about, so nobody is held.
EXIT = {"agent": 0, "human": 10, "worker": 11}
NO_TICKET = 12
SEVERAL_TICKETS = 13
WORKER = "python3 pdh/scripts/pdh.py worker"
FAILED = 2
APPROVAL = "- 完了承認 | 対象の版の完全SHA | 人の返事"
INITIAL = "- 初回合意 | 完全SHA | 人の明示回答"


class Unmet(Exception):
    """The first record that is missing, in the order of the flow."""

    def __init__(self, step, waiting, missing, action):
        super().__init__(missing)
        self.step, self.waiting, self.missing, self.action = step, waiting, missing, action


class Failed(Exception):
    def __init__(self, word, detail):
        super().__init__(detail)
        self.word, self.detail = word, detail


def one_line(text):
    return " ".join(str(text).split())


def not_started(ticket):
    """True when ticket.sh's frontmatter says the ticket is neither started, closed nor cancelled."""
    try:
        lines = ticket.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return False
    if not lines or lines[0].strip() != "---":
        return False
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        field = re.match(r"(started_at|closed_at|cancell?ed_at):\s*(.*?)\s*(?:#.*)?$", line)
        if field:
            fields[field[1]] = field[2].strip("\"'")
    # ticket.sh writes both fields into every ticket; one without them is not judged.
    return {"started_at", "closed_at"} <= set(fields) and all(value in ("", "null", "~") for value in fields.values())


def waiting_tickets():
    """PDH tickets that `./ticket.sh start` has not opened yet: the agreement on their AC happens here."""
    try:
        entries = sorted((pdh.ROOT / "tickets").iterdir())
    except OSError:
        return []
    return [f"tickets/{entry.name}" for entry in entries
            if entry.name != "done" and entry.is_dir() and not entry.is_symlink()
            and (entry / "scope.md").is_file() and not_started(entry / "ticket.md")]


def find_ticket(ticket_dir, candidates=None):
    if ticket_dir is None:
        link = pdh.ROOT / "current-ticket"
        target = link.resolve() if link.is_symlink() else None
        # ticket.sh leaves no link, or a dangling one, once the ticket is closed.
        if target is None or not target.is_dir():
            found = waiting_tickets()
            if candidates is not None:
                candidates.extend(found)
            return found[0] if len(found) == 1 else None
    else:
        target = (pdh.ROOT / ticket_dir).resolve()
        if not target.is_dir():
            raise Failed("bad-ticket-dir", f"{ticket_dir} はディレクトリではない")
    try:
        work = target.relative_to(pdh.ROOT).as_posix()
    except ValueError:
        raise Failed("bad-ticket-dir", f"{target} はこのリポジトリの中に無い") from None
    if work == ".":
        raise Failed("bad-ticket-dir", "チケットのディレクトリを指定する")
    return work


def progress_lines(work, head):
    path = f"{work}/progress.md"
    if not pdh.git("ls-tree", "--name-only", head, "--", path):
        return []
    return pdh.git("show", f"{head}:{path}").decode("utf-8").splitlines()


def labelled(lines, label):
    return [[field.strip() for field in re.split(r"\s\|(?:\s|$)", line)]
            for line in lines if re.match(rf"^-\s+{label}(?:\s*\||\s*$)", line)]


def initial_agreement(lines):
    """Decide whether the committed record carries a human's answer.

    This is the only place that reads the shape of the 初回合意 line, so that the
    treatment of agreements recorded before the answer field existed can be changed here.
    Returns (state, sha) where state is none, malformed, unanswered or answered.
    """
    records = labelled(lines, "初回合意")
    if not records:
        return "none", None
    if len(records) != 1 or len(records[0]) < 2 or not pdh.SHA.fullmatch(records[0][1]):
        return "malformed", None
    answered = len(records[0]) >= 3 and all(records[0][2:])
    return ("answered" if answered else "unanswered"), records[0][1]


def evidence_entries(path):
    """Locate the records in evidence.md. Whether they pass is left to the gate's own checks."""
    criteria, sections, section = {}, {}, None
    if not path.is_file():
        return criteria, sections
    for number, line in pdh.lines(path, headings=True):
        context = f"{path.relative_to(pdh.ROOT)}:{number}"
        if line.startswith("#"):
            section = next((name for name in pdh.SECTIONS if line == f"## {name}"), None)
            if section:
                sections.setdefault(section, [])
        elif section:
            sections[section].append((line[2:].strip(), context))
        else:
            fields = [field.strip() for field in line[2:].split(" | ", 2)]
            criteria.setdefault(fields[0], (fields, context))
    return criteria, sections


def run_check(name, work, agreed):
    """Run one of the gate's check scripts as ready does, and return why it stopped."""
    if not (pdh.ROOT / pdh.CHECKS / name).is_file():
        return None
    result = subprocess.run(["bash", f"{pdh.CHECKS}/{name}", work, agreed], cwd=pdh.ROOT, check=False,
                            capture_output=True, text=True,
                            env={**os.environ, "PDH_PHASE": "ready", "PYTHONDONTWRITEBYTECODE": "1"})
    if result.returncode == 0:
        return None
    output = [line for line in (result.stderr + result.stdout).splitlines() if line.strip()]
    return one_line(output[-1]) if output else f"{name} が exit {result.returncode} で止まった"


def run_ready(work, agreed):
    directory = os.open(pdh.ROOT / work, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise Failed("busy", f"{work} で test か ready が実行中") from None
    finally:
        os.close(directory)
    result = subprocess.run([sys.executable, "-B", pdh.__file__, "ready", work, agreed], cwd=pdh.ROOT,
                            check=False, capture_output=True, text=True,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if result.returncode == 0:
        return None
    output = [line for line in result.stderr.splitlines() if line.strip()]
    return one_line(output[-1]).removeprefix("pdh: ") if output else f"ready が exit {result.returncode} で止まった"


def held_twice(work, agreement, progress):
    """True when the recheck was also held and no human has asked to restart it."""
    path = pdh.ROOT / work / "decision.json"
    try:
        import pdh_decision
        rows = pdh_decision.load_rows(path)
    except (ImportError, OSError, ValueError):
        return False
    if not rows:
        return False
    last = rows[-1]
    if last["result"]["verdict"] != "hold" or not last["followup"] or last["agreement"] != agreement:
        return False
    return not any(len(fields) >= 3 and fields[1] == last["receipt_sha256"] and all(fields[2:])
                   for fields in labelled(progress, "独立検収再開"))


def inspect(work, notes):
    """Walk the flow in order and raise Unmet at the first missing record."""
    directory = pdh.ROOT / work
    try:
        head = pdh.git("rev-parse", "HEAD").decode().strip()
    except pdh.GateError as error:
        raise Failed("git", one_line(error)) from None
    try:
        dirty = pdh.changed_paths() | pdh.changed_paths("--cached", head)
        untracked = pdh.git("ls-files", "--others", "--exclude-standard", "-z", "--", work)
    except pdh.GateError as error:
        raise Failed("git", one_line(error)) from None
    dirty = {path for path in dirty if path.startswith(f"{work}/")}
    dirty.update(os.fsdecode(path) for path in untracked.split(b"\0") if path)
    if dirty:
        notes.append("commit されていない変更は数えない: " + ", ".join(sorted(dirty)))
    progress = progress_lines(work, head)

    # PDH-agree-scope
    step = "PDH-agree-scope"
    scope_path = directory / "scope.md"
    try:
        if not scope_path.is_file():
            raise pdh.GateError(f"{work}/scope.md が無い")
        scope = pdh.read_scope(scope_path)
        if not pdh.git("ls-tree", "--name-only", head, "--", f"{work}/scope.md"):
            raise pdh.GateError(f"{work}/scope.md が commit されていない")
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"scope.md の AC の行（{one_line(error)}）",
                    f"{work}/scope.md に AC を1条件1行の `- 条件` で書いて commit する") from None
    state, agreed = initial_agreement(progress)
    if state == "malformed":
        raise Unmet(step, "agent", f"`{INITIAL}` の形の行が1つだけあること",
                    f"{work}/progress.md の 初回合意 の行を1つにし、完全な commit SHA を書いて commit する")
    agreement = agreed or head
    try:
        if agreed:
            pdh.ancestor(agreed, head)
            try:
                agreement = pdh.check_tree(work, agreed)[2]
            except pdh.GateError as error:
                # Uncommitted files belong to no step; ready reports them at the end.
                if not str(error).startswith("uncommitted paths"):
                    raise
                agreement = pdh.revised_agreement(work, agreed, head)
        # Before the agreement is recorded, the revision to be agreed is the current one.
        pdh.check_ac_confirmations(work, agreed or head, agreement)
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"合意した版の Brief・scope・AC確認・AC通読（{one_line(error)}）",
                    "AC ごとの `AC確認` の行と `AC通読` の行を progress.md に書いて commit する。"
                    "合意のあとに Brief か scope を変えるなら、人に選んでもらって再合意を記録する") from None
    if state != "answered":
        missing = ("初回合意の記録が無い" if state == "none" else "初回合意に人の明示回答の欄が無いか空")
        raise Unmet(step, "human", f"{missing}（AC への人間の返事）",
                    "人間（依頼者）に AC の全文を見せて返事を求める。返事を受けたら "
                    f"`{INITIAL}` を {work}/progress.md に記録して commit する")
    notes.append("初回合意の人の明示回答を書くのは agent なので、この記録は人が承認した証明にはならない")
    commands = f"{work} {agreed}"

    # PDH-plan-tests
    checklist = directory / "checklist.md"
    items = checklist.read_text(encoding="utf-8").splitlines() if checklist.is_file() else []
    if not any(re.match(r"^- \[[ x-]\] \s*\S", line) for line in items):
        raise Unmet("PDH-plan-tests", "agent", "checklist.md の試す操作の行",
                    f"{work}/checklist.md に、試す操作と照合する事実を `- [ ]` で書く")

    # PDH-implement-change
    try:
        allowed = pdh.exclusions(work, head)
        product = {path for path in pdh.changed_paths(agreed, head) - allowed
                   if not path.startswith(("tickets/", "work/"))}
        coverage = work if pdh.coverage_required(work, agreed, head) else None
        review_required = pdh.agreed_with(agreed, "AC_READING_FORMAT")
        criteria, sections = evidence_entries(directory / "evidence.md")
    except pdh.GateError as error:
        raise Unmet("PDH-verify-behavior", "agent", f"読める形の記録（{one_line(error)}）",
                    "上の理由を直して commit する") from None
    if not product:
        raise Unmet("PDH-implement-change", "agent", f"初回合意 {agreed} からの製品の差分",
                    "製品と試験を変更して commit する")
    # ready compares the observed revisions with these files left out.
    observed = (allowed - {f"{work}/scope.md"}) | {pdh.TICKET_NAME_EXCEPTIONS}

    def section_record(name, step, action):
        entries = sections.get(name)
        if entries is None and name == "差分レビュー" and not review_required:
            return
        try:
            if not entries or len(entries) != 1:
                raise pdh.GateError(f"evidence.md の ## {name} に行が1つあること")
            pdh.check_counterexample(*entries[0], head, observed, agreement, coverage, pdh.SECTIONS[name])
        except pdh.GateError as error:
            raise Unmet(step, "agent", f"今の版を覆い、判定が通る `{name}` の行（{one_line(error)}）",
                        action) from None

    # PDH-review-change
    section_record("差分レビュー", "PDH-review-change",
                   "会話を引き継がない読み手に差分を読ませ、evidence.md の `## 差分レビュー` に "
                   f"`- {pdh.SECTIONS['差分レビュー']}` を1行書いて commit する。"
                   "`要修正` は PDH-implement-change、`約束変更` は PDH-agree-scope に戻る")

    # PDH-verify-behavior
    step = "PDH-verify-behavior"
    try:
        for criterion in sorted(scope):
            fields, _ = criteria.get(criterion, (None, None))
            if not fields or len(fields) != 3 or not all(fields):
                raise pdh.GateError(f"evidence.md に `{criterion}` の行が無い")
            pdh.check_revision(fields[1], head, observed, agreement, coverage_work=coverage)
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"今の版で観察した AC ごとの証拠（{one_line(error)}）",
                    "今の版で AC を確かめ、evidence.md に "
                    "`- 条件の原文 | 観察した完全な commit SHA | 観察` を書いて commit する") from None
    for name in ("verify-checklist.sh", "verify-coverage.sh"):
        if name == "verify-coverage.sh" and not coverage:
            continue
        stopped = run_check(name, work, agreed)
        if stopped:
            raise Unmet(step, "agent", f"{name} が通る記録（{stopped}）",
                        "checklist.md の各行を `[x]` か `[-]` にして根拠を書き、"
                        "tests/coverage.tsv と結果を対応付けて commit する")

    # PDH-review-counterexample
    section_record("反例確認", "PDH-review-counterexample",
                   "会話を引き継がない読み手が選んだ反例を試し、evidence.md の `## 反例確認` に "
                   f"`- {pdh.SECTIONS['反例確認']}` を1行書いて commit する。"
                   "`要修正` は PDH-implement-change、`約束変更` は PDH-agree-scope、"
                   "`未確認` は PDH-verify-behavior に戻る")

    # PDH-check-readiness
    step = "PDH-check-readiness"
    tests = pdh.ticket_tests_prefix(work)
    try:
        marker = directory / "suite-pass"
        if not marker.is_file():
            raise pdh.GateError("suite-pass が無い")
        pdh.check_revision(marker.read_text(encoding="utf-8").strip(), head, observed, agreement,
                           ticket_tests=tests)
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"今の版で全体試験が通った記録 suite-pass（{one_line(error)}）",
                    f"python3 {pdh.SCRIPTS}/pdh.py test {commands} を実行し、suite-pass を commit する") from None
    stopped = run_ready(work, agreed)
    if stopped:
        if held_twice(work, agreement, progress):
            raise Unmet(step, "human", f"再確認でも保留になった検収（{stopped}）",
                        "未解決の AC と証拠を人間（依頼者）に戻す。同じ AC のまま再開すると人が明示したら "
                        "`- 独立検収再開 | 直前のreceipt_sha256 | 人の回答と再開理由` を progress.md に記録する")
        raise Unmet(step, "agent", f"ready が通る記録（{stopped}）",
                    "上の理由を担当するステップに戻って直す。判定が無ければ "
                    f"bash {pdh.SCRIPTS}/pdh-ticket-ready.sh decision で資料を確かめて判定を取り、"
                    f"commit して python3 {pdh.SCRIPTS}/pdh.py ready {commands} を実行する")

    # PDH-close-ticket
    step = "PDH-close-ticket"
    asking = ("人間（依頼者）に達成したことと対象の版を示して完了の承認を求める。返事を受けたら "
              f"`{APPROVAL}` を {work}/progress.md に記録して commit する")
    approvals = [fields for fields in labelled(progress, "完了承認") if len(fields) >= 3 and all(fields[1:])]
    if not approvals:
        raise Unmet(step, "human", "完了の承認の記録（対象の版と人間の返事）", asking)
    approved = approvals[-1][1]
    if pdh.SHA.fullmatch(approved):
        try:
            pdh.check_revision(approved, head, observed, agreement, ticket_tests=tests)
        except pdh.GateError as error:
            raise Unmet(step, "human", f"今の版への完了の承認（記録は別の版への承認: {one_line(error)}）",
                        asking) from None
    notes.append("完了承認の人の返事を書くのは agent なので、この記録は人が承認した証明にはならない")
    return step, "agent", "なし（調べた記録はすべてある。チケットはまだ閉じられていない）", "./ticket.sh close"


def recorded_workers(work, notes):
    """Return whose turn the recorded workers make it, with what is missing and the next move, or None.

    The entry `pdh.py worker` writes the records; this only reads them and the files a worker leaves.
    """
    try:
        import pdh_worker
    except ImportError:
        return None
    found = {"RUNNING": [], "UNRECEIVED": [], "LOST": []}
    try:
        paths = list(dict.fromkeys([pdh.ROOT / work / pdh_worker.RECORD, *pdh_worker.records()]))
    except pdh_worker.WorkerError as error:
        notes.append(f"worker の記録を探せなかった: {one_line(error)}")
        return None
    for path in paths:
        try:
            entries = pdh_worker.read_record(path)["workers"]
        except (pdh_worker.WorkerError, OSError) as error:
            notes.append(f"worker の記録を読めなかった: {one_line(error)}")
            continue
        for worker in entries:
            state = pdh_worker.observed(worker) if isinstance(worker, dict) else "UNKNOWN"
            name = worker.get("name") if isinstance(worker, dict) else None
            if state in found and isinstance(name, str):
                found[state].append(name)
            elif state == "UNKNOWN":
                notes.append(f"worker {name} は出力のディレクトリが無く、状態を確かめられない（{pdh_worker.display(path)}）")
    if found["RUNNING"]:
        return ("worker", "worker の終了（実行中: " + ", ".join(found["RUNNING"]) + "）",
                f"{WORKER} wait {found['RUNNING'][0]}")
    pending = [(label, names) for label, names in (("終わったが wait で結果を受け取っていない", found["UNRECEIVED"]),
                                                   ("終了コードを残さずに消えた", found["LOST"])) if names]
    if pending:
        return ("agent", "worker の結果を受け取った記録（" + "。".join(f"{label}: {', '.join(names)}"
                                                           for label, names in pending) + "）",
                f"{WORKER} wait {pending[0][1][0]}")
    return None


def main(argv):
    parser = argparse.ArgumentParser(prog="pdh.py status", description=__doc__.splitlines()[0])
    parser.add_argument("--ticket-dir", metavar="DIR",
                        help="ticket directory, absolute or relative to the repository root; "
                             "defaults to the target of current-ticket")
    args = parser.parse_args(argv)
    name, notes, candidates = "none", [], []
    try:
        work = find_ticket(args.ticket_dir, candidates)
        if work is None and candidates:
            print(f"pdh-status: ticket=none step=none waiting=none candidates={len(candidates)}")
            print("missing: 調べるチケットを1つに決められない（current-ticket のリンクが無く、"
                  f"`./ticket.sh start` の前の PDH のチケットが {len(candidates)} 件ある）")
            print("next: python3 pdh/scripts/pdh.py status --ticket-dir <下の candidate のどれか> で、進めるチケットを指定する")
            for candidate in candidates:
                print(f"candidate: {candidate}")
            return SEVERAL_TICKETS
        if work is None:
            print("pdh-status: ticket=none step=none waiting=none")
            print("missing: 作業中のチケット（current-ticket のリンクが無く、"
                  "`./ticket.sh start` の前の PDH のチケットも tickets/ に無い）")
            print("next: ./ticket.sh start <名前> で作業中にするか、--ticket-dir tickets/<名前> を渡す")
            return NO_TICKET
        name = Path(work).name
        if candidates:
            notes.append(f"current-ticket のリンクが無いので、`./ticket.sh start` の前のチケット {work} を調べた")
        try:
            step, waiting, missing, action = inspect(work, notes)
        except Unmet as unmet:
            step, waiting, missing, action = unmet.step, unmet.waiting, unmet.missing, unmet.action
        first = recorded_workers(work, notes)
        if first:
            waiting, missing, action = first
    except Failed as failed:
        print(f"pdh-status: ticket={name} step=none waiting=none error={failed.word}")
        print(f"detail: {failed.detail}")
        return FAILED
    except (pdh.GateError, OSError, ValueError, RuntimeError) as error:
        print(f"pdh-status: ticket={name} step=none waiting=none error=internal")
        print(f"detail: {one_line(error)}")
        return FAILED
    print(f"pdh-status: ticket={name} step={step} waiting={waiting}")
    print(f"missing: {missing}")
    print(f"next: {action}")
    for note in notes:
        print(f"note: {note}")
    print("note: status は記録の有無と記録が指す commit だけを見る。ステップが済んだかどうか、"
          "会話の中で開いている依頼、作業の順序は分からない")
    return EXIT[waiting]
