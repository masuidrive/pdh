"""Report the first PDH step whose record is missing, and whose turn it is. Reads only.

The answer is derived from the ticket's records each time; no state is stored.
A record says that it exists and which commit it names. It does not say that a step is done.
"""
import argparse
import ast
from contextlib import nullcontext, redirect_stderr
from datetime import datetime, timezone
from functools import partial
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import traceback

import pdh
from pdh import labelled
from pdh_worker import TEST_GUIDANCE

# The Stop hook and other callers rely on the first output line and on these exit codes.
# The hook holds the agent on 0 and 11 only: with several tickets to choose from, the records
# do not say which one the conversation is about, so nobody is held.
EXIT = {"agent": 0, "human": 10, "worker": 11}
NO_TICKET = 12
SEVERAL_TICKETS = 13
WORKER = "python3 pdh/scripts/pdh.py worker"
NEXT = "python3 pdh/scripts/pdh.py next"
REQUEST = "python3 pdh/scripts/pdh.py request"
RESCOPE_GUIDANCE = (
    "`rescope` は、元の AC を保つ案と変える案を選んでもらう依頼を "
    f"{REQUEST} open --file <質問のファイル> で開き、返された `<request>` を会話に出す"
    f"（その依頼をすでに開いたか、返事を {REQUEST} close で残してあるなら、開かない）。"
    "変更を選ぶ返事なら PDH-agree-scope に戻る"
)
DIFF_REVIEW_GUIDANCE = "`needs-fix` は PDH-implement-change に戻る。" + RESCOPE_GUIDANCE
COUNTEREXAMPLE_GUIDANCE = (
    "`needs-fix` は PDH-implement-change、`unverified` は PDH-verify-behavior に戻る。" + RESCOPE_GUIDANCE
)
FAILED = 2
# The line that names the worktree where `elsewhere` ran the command: the Stop hook reads the ticket's records there.
MOVED = "moved-worktree"
APPROVAL = "- approval | 対象の版の完全SHA | 人の返事"
INITIAL = "- first-agreement | 完全SHA | 人の明示回答"
OPEN_AC_RANGE = "open-ac-range"
COPIED_FILES = "copied-files"
INSTALLATION_CHANGED = "installation-changed"
AGENT_BLOCKERS = (OPEN_AC_RANGE, INSTALLATION_CHANGED, COPIED_FILES)
BRIEF_GUIDE = "pdh/skills/pdh/references/brief.md"
# How a product with one engine only gets its implementer: the PM does not implement instead.
SAME_ENGINE = ('PM と別の engine の CLI が無い環境では、.pdh-config.json に `{"workers": {"implement": {"engine": "pm"}}}` を書くと、'
               "PM と同じ engine で実装の worker を起こせる")
# The lines a reader's result is written into, and the kinds of work `next` records for that reader.
READERS = {"alternatives": ("alternatives",), "ac-read": ("ac-read",), "diff-review": ("diff-full", "diff-fix"), "counterexample": ("counterexample",)}

RECORD_ALTERNATIVES = "progress.md に `alternatives` の行を書いて commit する"
ASK_ALTERNATIVES = (
    f"どのチケットでも、ac-read の前に1回 `{NEXT} --alternatives <依頼の原文のファイル>` で読み手を起こし、"
    f"`- alternatives | {' | '.join(pdh.ALTERNATIVES_FORMAT)}` を1行書いて commit する"
)
AGREEMENT_OPTIONS = (
    "`alternatives` の行の案を、合意を聞く1つの問いの選択肢として並べ、1番は書いた AC での合意にする。案ごとに別の問いを開かない。"
    "違う広さが選ばれたら AC を書き直して、変えた AC の `ac-check` の行を足し、AC の全文を示す新しい問いで合意を聞く。"
    "作らない案が選ばれたら `./ticket.sh cancel` で取り下げる"
)


class Unmet(Exception):
    """The first record that is missing, in the order of the flow."""

    def __init__(self, step, waiting, missing, action, key, command=None):
        super().__init__(missing)
        self.step, self.waiting, self.missing, self.action = step, waiting, missing, action
        # Names the record, so that `next` can tell what a machine can start for it.
        self.key = key
        # The one command that is the next move, when there is one (start and close).
        self.command = command


def coverage_forms(work):
    script = f"python3 {pdh.SCRIPTS}/pdh_coverage.py"
    return [f"今回だけの試験は `{work}/tests/test-ticket-local.sh`（実行可能）に置き、`{pdh.SCRIPTS}/test-ticket-local.sh` で呼べる。"
            + TEST_GUIDANCE,
            "coverage の順: 1. 試験のコードを commit する。"
            f"2. `{script} collect {work} --source <試験のファイル> -- <試験のコマンド。JUnit XML の出力先を {{junit}} と書く>` で実行する。"
            f"手で確かめた場面は `{script} observe {work} <名前> '<操作、比較相手、実測結果>'`。"
            f"3. `{work}/tests/coverage.tsv` に対応を書いて commit する。4. `{script} bind {work}` を実行する。"
            f"5. `{work}/coverage-results.json` を commit する",
            "`coverage.tsv` はタブ区切りで、見出しは `ac<TAB>scenario<TAB>kind<TAB>test`。ac は scope の箇条書きを"
            "上から C1、C2…、kind は `auto` か `manual`、test は JUnit XML の `classname::name`（classname が空なら name）か "
            "observe の名前"]


def known_limits_paths():
    try:
        listed = (pdh.ROOT / pdh.PROSE).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        listed = []
    return [name.strip() for name in listed if "known-limits" in name and not name.lstrip().startswith("#")]


def known_limits_place():
    """Where the product keeps its accepted limits: the documents the gate lists that are named for them."""
    names = known_limits_paths()
    return "・".join(f"`{name}`" for name in names) if names else f"{pdh.PROSE} に載せた文書"


UNOBSERVED = "TODO: 観察を書く: どの入口で何と比べ何を観測したか"  # the last field of a line that `evidence-lines` gave


# The fields of a verdict line as `evidence-lines` gives them.
VERDICTS = {"diff-review": "/".join(pdh.PASSING + pdh.RETURNING[:2]), "counterexample": "/".join(pdh.PASSING + pdh.RETURNING)}
MIDDLE = {"diff-review": ("TODO: 読んだ範囲を書く", "TODO: 指摘を書く。無ければ「指摘なし」"),
          "counterexample": ("TODO: 操作を書く", "TODO: 観察結果を書く")}
DISPOSAL = "TODO: 処置を書く。accepted なら " + " / ".join(f"{name}: …" for name in pdh.ALLOWED)


def evidence_lines(argv):
    """Print the lines of evidence.md that the step at hand asks for, ready to fill in.

    For the two readers' sections that is the one verdict line, with the present commit and the right number
    of fields; otherwise one line for each AC that has none yet, with the AC as written."""
    parser = argparse.ArgumentParser(prog="pdh.py evidence-lines", description=evidence_lines.__doc__)
    parser.add_argument("--ticket-dir", metavar="DIR", help="ticket directory; defaults to the target of current-ticket")
    args = parser.parse_args(argv)
    try:
        located = locate(args.ticket_dir)
        code = unlocated(located, "pdh-evidence-lines")
        if code is not None:
            return code
        if located.elsewhere:
            return elsewhere(located, "evidence-lines", [])
        directory = pdh.ROOT / located.work
        head = pdh.git("rev-parse", "HEAD").decode().strip()
        written, sections = pdh.evidence_entries(directory / "evidence.md")
        try:
            inspect(located.work, [], {})
            key = None
        except Unmet as unmet:
            key = unmet.key
        except (Failed, pdh.GateError):
            key = None
        section = {"diff-review": "diff-review", "reread-limit": "diff-review", "reread-allowed": "diff-review",
                   "counterexample": "counterexample"}.get(key)
        if section:
            first, second = MIDDLE[section]
            line = f"- TODO: 判定を書く: {VERDICTS[section]} | {head} | {first} | {second} | {DISPOSAL}"
            if section in sections:
                print(line)
                print(f"`## {section}` の節の、今ある行と入れ替える。", end="", file=sys.stderr)
            else:
                print(f"\n## {section}\n{line}")
                print("evidence.md の末尾に足す。", end="", file=sys.stderr)
            print("節の中はこの1行だけにする（前の判定の行を残さない。経緯は progress.md に書く）。"
                  "欄は ` | ` で区切るので、欄の中に ` | ` を書かない", file=sys.stderr)
            return 0
        # In the order of scope.md, each on one line whatever the file's line ends are.
        for line in (directory / "scope.md").read_text(encoding="utf-8").splitlines():
            criterion = line[2:].strip() if line.startswith("- ") else ""
            if criterion and criterion not in written:
                print(f"- {criterion} | {head} | {UNOBSERVED}")
    except (Failed, pdh.GateError, OSError, ValueError) as error:
        print(f"pdh-evidence-lines: {one_line(error)}", file=sys.stderr)
        return FAILED
    return 0


REREADS = 2  # readings of a fix that `next` starts on its own; one more takes the human's answer
FIX_MARK = "pdh-material: kind=diff-fix"  # the first line of the material of such a reading (pdh_next.material)


def material_kind(text):
    """The kind on the first `pdh-material:` line of a prompt: the material's own first line, before any diff in it."""
    return next((line for line in text.split("\n") if line.startswith("pdh-material: ")), None)


def moment(text):
    try:
        return datetime.strptime(str(text), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def reread_limit(work, allowed, comparison, *, deliverables_only):
    """None while `next` may start a reading of a fix on its own. Otherwise what stands in the way:
    {"names": the readings of a fix that were received, "last": the last reading of the diff, "by": the id of
    the human's answer that allows one more, or None}. That answer is to a request opened while this limit
    was the step's (`reread-limit`); an answer to another question does not allow a reading.

    Counted are readings received as DONE. The output a reading left counts as well as its record
    (the same material as for workers that keep failing), so a record that was rewritten does not reset the count.
    """
    try:
        import pdh_worker
        readings = recorded(work, ("diff-full", "diff-fix"))
        fixes = {worker["name"]: moment(worker.get("ended_at")) for worker in readings if worker.get("kind") == "diff-fix"}
        runs = pdh_worker.places(work)[1]
        for run in sorted(runs.iterdir()) if runs.is_dir() else ():
            try:
                if run.name not in fixes and (run / "rc.txt").read_text(encoding="utf-8").strip() == "0" \
                        and (run / "result.md").read_text(encoding="utf-8").strip() \
                        and material_kind((run / "prompt.md").read_text(encoding="utf-8")) == FIX_MARK \
                        and not any(worker.get("name") == run.name for worker in readings):
                    fixes[run.name] = (run / "rc.txt").stat().st_mtime
            except (OSError, ValueError):
                continue
        if len(fixes) < REREADS or not readings:
            return None
        last = readings[-1]
        if not pdh.review_changes(work, str(last.get("commit")), allowed, comparison,
                                  deliverables_only=deliverables_only):
            return None  # the present product was read; nothing more is to be started
        since = max((when for when in fixes.values() if when is not None), default=0)
        used = {worker.get("allowed_by") for worker in readings}
        # Only an answer to the question asked at this limit: `request open` records the step's key, the PM does not.
        answer = next((entry["id"] for entry in requests(work)
                       if entry["state"] == "closed" and entry["to"] == "human" and entry["id"] not in used
                       and entry.get("reason") == "reread-limit"
                       and (moment(entry["opened"]) or 0) >= int(since)), None)
        return {"names": sorted(fixes, key=lambda name: (len(name), name)), "last": last, "by": answer}
    except Exception:  # an addition to the answer; it must never stop it
        return None


FAILURES = 2  # workers of one role that failed in a row before the human is asked: the default engine, then one other setting


def failing_workers(work, notes, roles=None):
    """(role, names, cause) when FAILURES or more workers of the same job failed in a row; else None.

    The output a worker left counts as well as the record, so that a record that was rolled back or
    rewritten does not hide the failures. A reader's prompt identifies its job if the record is missing.
    """
    def job_for(role, kind):
        if role != "review":
            return role, ""
        return role, "diff-full" if kind == "diff-fix" else kind

    try:
        import pdh_worker
        record_path, runs, _ = pdh_worker.places(work)
        ended = {}
        for path in pdh_worker.records(work):
            for worker in pdh_worker.read_record(path)["workers"]:
                if isinstance(worker, dict) and isinstance(worker.get("name"), str) and (
                        path == record_path or worker.get("ticket") == work):
                    code = worker.get("exit_code")
                    role = str(worker.get("role"))
                    job = job_for(role, str(worker.get("kind") or ""))
                    ended[worker["name"]] = (job, pdh_worker.run_directory(worker) if worker.get("dir") else None,
                                             "failed" if worker.get("state") in ("FAILED", "EMPTY") else
                                             "done" if code == 0 and worker.get("state") == "DONE" else "other")
        unrecorded = []
        for run in sorted(runs.iterdir()) if runs.is_dir() else ():
            named = re.fullmatch(r"(.+)-([0-9]+)", run.name)
            if not run.is_dir() or not named or run.name in ended:
                continue
            unrecorded.append(run.name)
            try:
                code = (run / "rc.txt").read_text(encoding="utf-8").strip()
            except OSError:
                code = ""
            role, kind = named[1], ""
            if role == "review":
                try:
                    material = material_kind((run / "prompt.md").read_text(encoding="utf-8"))
                    prefix = "pdh-material: kind="
                    if material and material.startswith(prefix):
                        kind = material.removeprefix(prefix)
                except (OSError, ValueError):
                    pass
            ended[run.name] = (job_for(role, kind), run, "done" if code == "0" else
                               "failed" if code.isdigit() and int(code) < 128 else "other")
        if unrecorded:
            notes.append(f"出力のディレクトリがあるのに {pdh_worker.display(record_path)} に記録が無い worker: "
                         + "、".join(unrecorded) + "。記録が巻き戻ったか、書き換えられている")
        for job in sorted({job for job, _, _ in ended.values() if roles is None or job[0] in roles}):
            names = sorted((name for name, (owner, _, _) in ended.items() if owner == job),
                           key=lambda name: (int(name.rsplit("-", 1)[1]) if name.rsplit("-", 1)[-1].isdigit() else 0, name))
            streak = []
            for name in reversed(names):
                if ended[name][2] != "failed":
                    break
                streak.insert(0, name)
            if len(streak) >= FAILURES:
                last = ended[streak[-1]][1]
                return job[0], streak, pdh_worker.cause_of(last) if last else None
    except Exception as error:  # an addition to the answer; it must never stop it
        notes.append(f"worker の終わり方を調べられなかった: {one_line(error)}")
    return None


def requests(work):
    """What `pdh.py request` recorded for the ticket; nothing when that command is not installed."""
    try:
        import pdh_request
        return pdh_request.load(work)
    except Exception:  # an addition to the answer; it must never stop it
        return []


def reagreement_request_needs(key, agreed):
    """Guide the PM when no human request is open."""
    if key == "ac-records" and agreed:
        return [f"変更を選んでもらう依頼を {REQUEST} open --file <質問のファイル> で開き、返された `<request>` を会話に出す。"
                "本文の中の番号は `{Q}` と書く（例: `{Q}=1`）。open が、取った番号に置き換える。"
                f"変更を選ぶ人の返事をすでに {REQUEST} close で残してあるなら、依頼は開かず、"
                "その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く"]
    return []


# What the agent does with an answer, by what the records were waiting for.
REFLECT = {
    "human-agreement": (f"合意なら `{INITIAL}` を progress.md に記録して commit する。"
                        "変更の求めなら、scope.md と `ac-check` の行を直して commit し、もう一度聞く"),
    "approval": (f"承認なら `{APPROVAL}` を progress.md に記録して commit し、./ticket.sh close を実行する。"
                 "差し戻しなら、理由に対応するステップへ戻る"),
    "stuck": f"worker を起こせる環境になったとの返事なら {NEXT} を実行する。そうでなければ、返事のとおりに進める",
}


def human_requests(work, context):
    """Separate open requests that can still be answered from stale requests."""
    entries = [entry for entry in requests(work) if entry["to"] == "human"]
    waiting_for, stale = [], []
    for entry in entries:
        if entry["state"] == "open":
            (stale if stale_request(work, entry, context) else waiting_for).append(entry)
    return entries, waiting_for, stale


def stale_request_needs(stale):
    reason = {
        "human-agreement": "AC（scope.md）か Brief が変わったので、初回合意の依頼を",
        "approval": "候補版が変わったので、完了承認の依頼を",
    }
    return [f"{reason[entry['reason']]} {REQUEST} cancel {entry['id']} <理由> で取り下げる"
            for entry in stale]


def human_turn(work, waiting, missing, action, needs, notes, context, key, recorded):
    """Put the recorded requests into the answer after blocking corrections have been made.

    Returns (waiting, missing, action, needs, asked). The other records keep the step. `asked` is what the
    Stop hook goes by on the human's turn: `open Qn` while the human has not answered; `none` otherwise.
    An open human request keeps the missing records and guidance visible while the agent can work.
    A closed request for this turn leaves the agent something to record while only allowed records have changed.
    For agreement and approval, a later cancelled request to the human leaves the turn with the human.
    """
    if key in AGENT_BLOCKERS:
        return waiting, missing, action, needs, "none"
    entries, waiting_for, stale = recorded
    answered = [entry for entry in entries if entry["state"] == "closed"]
    was_human, told = waiting == "human", "none"
    last = answered[-1] if answered else None
    cancelled_followup = last is not None and key in ("human-agreement", "approval") and any(
        int(entry["id"][1:]) > int(last["id"][1:])
        for entry in entries if entry["state"] == "cancelled")
    can_reflect = (was_human and key in REFLECT and last is not None and last.get("reason") == key
                   and not cancelled_followup and not any(entry["reason"] == key for entry in stale)
                   and settled(work, last, context, key))
    agent_action = action
    if can_reflect:
        first = one_line(next((line for line in (last["answer"] or "").split("\n") if line.strip()), ""))
        missing = f"人の返事（{last['id']}: {first}）を記録に反映していない。{missing}"
        agent_action = f"人の返事（{last['id']}）を記録に反映して進む。{REFLECT[key]}"
    if waiting_for:
        listed = "、".join(f"{entry['id']} {entry['subject']}" for entry in waiting_for)
        if context.get("agreed"):
            needs = [line for line in needs if line != AC_COMPARISON_BASE_GUIDANCE]
        if not was_human or can_reflect:
            needs = [f"返事を待つあいだに進められる作業: {agent_action}", *needs]
        waiting, missing = "human", f"人間（依頼者）の返事（開いている依頼: {listed}）。{missing}"
        action = (f"返事を待つ。受けたら {REQUEST} close {waiting_for[0]['id']} --file <返事のファイル> で残す"
                  "（短い返事は引数で渡せる）。返事に依存しない作業は進めてよい") + (f"。{action}" if was_human else "")
        told = "open " + "・".join(entry["id"] for entry in waiting_for)
    elif can_reflect:
        waiting, action = "agent", agent_action
    elif was_human:
        needs = needs + [f"{REQUEST} open --file <質問のファイル> で番号を取り、返された `<request>` を会話に出す。"
                         "本文の中の番号は `{Q}` と書く（例: `{Q}=1`）。open が、取った番号に置き換える"]
    else:
        needs += reagreement_request_needs(key, context.get("agreed"))
    if answered:
        notes.append("依頼の返事を書くのは agent なので、requests.md の記録は人が答えた証明にはならない")
    return waiting, missing, action, needs, told


def request_changes(work, revision, head, key, *, include_untracked=False):
    allowed = {f"{work}/requests.md", f"{work}/progress.md"}
    if key in ("human-agreement", "approval"):
        allowed.update({f"{work}/checklist.md", f"{work}/ticket.md"})
    since = pdh.changed_paths(revision, head) | pdh.changed_paths() | pdh.changed_paths("--cached", head)
    if include_untracked:
        untracked = pdh.git("ls-files", "--others", "--exclude-standard", "-z")
        since.update(os.fsdecode(path) for path in untracked.split(b"\0") if path)
    if key == "human-agreement":
        since = {path for path in since if not path.startswith("tickets/") or path.startswith(f"{work}/")}
    return since - allowed


def agreement_inputs_changed(work, revision, head):
    paths = (pdh.BRIEF, f"{work}/scope.md")
    diff = ("diff", "--no-renames", "--name-only", "-z")
    if pdh.git(*diff, revision, "--", *paths):
        return True
    # Also count staged edits that differ from the opening version even if the worktree was restored.
    staged = pdh.git(*diff, "--cached", head, "--", *paths)
    if staged:
        since_open = pdh.git(*diff, "--cached", revision, "--", *paths)
        if set(staged.split(b"\0")[:-1]) & set(since_open.split(b"\0")[:-1]):
            return True
    return bool(pdh.git("ls-files", "--others", "--exclude-standard", "-z", "--", *paths))


def stale_request(work, entry, context):
    reason = entry["reason"]
    if reason not in ("human-agreement", "approval"):
        return False
    head = context["head"]
    opened_at = entry.get("opened_at")
    # An amend can leave the opening commit in the repository but outside HEAD's history.
    if opened_at and pdh.git_result("cat-file", "-e", "--", f"{opened_at}^{{commit}}").returncode == 0:
        if reason == "human-agreement":
            return agreement_inputs_changed(work, opened_at, head)
        return bool(request_changes(work, opened_at, head, "approval", include_untracked=True))

    number = entry["id"]
    heading = f"## {number} open "
    # -G finds deletions too. Take the oldest patch that adds the heading.
    history = pdh.git("log", "--full-history", "--reverse", "--format=%x00%P",
                      "--patch", "--no-color", "--no-ext-diff", "--no-textconv",
                      f"-G^{heading}[|]", head, "--", f"{work}/requests.md")
    added = f"\n+{heading}|".encode()
    for patch in history.split(b"\0"):
        if added not in patch:
            continue
        parent = patch.partition(b"\n")[0].partition(b" ")[0].decode()
        # If close first saved the heading, settled already checks changes from this parent.
        if parent == entry.get("closed_at"):
            return False
        # Compare from the parent to include changes amended into the opening commit.
        base = parent or pdh.git("hash-object", "-t", "tree", os.devnull).decode().strip()
        if reason == "human-agreement":
            return agreement_inputs_changed(work, base, head)
        return bool(request_changes(work, base, head, "approval", include_untracked=True))
    return False


def settled(work, entry, context, key):
    """Agreement and approval answers must still refer to what the human was asked about."""
    try:
        return not stale_request(work, entry, context) and not request_changes(
            work, entry["closed_at"], context["head"], key)
    except (pdh.GateError, KeyError, TypeError):
        return False


def brief_diff_lines(work):
    """The changed Brief lines since the parent of the ticket's first commit."""
    try:
        commits = pdh.git("log", "--format=%H", "--reverse", "--", work).decode().splitlines()
        if not commits:
            return []
        parents = pdh.git("show", "-s", "--format=%P", commits[0]).decode().split()
        base = parents[0] if parents else pdh.git("hash-object", "-t", "tree", os.devnull).decode().strip()
        patch = pdh.git("diff", "--no-color", "--no-ext-diff", "--no-textconv",
                        base, "HEAD", "--", pdh.BRIEF).decode("utf-8")
    except (OSError, pdh.GateError, UnicodeError):
        return []
    # File headers precede the first hunk. A removed Markdown divider, for example, begins with four hyphens.
    hunks = patch.partition("\n@@ ")[2].partition("\n")[2]
    return [line for line in hunks.replace("\r\n", "\n").split("\n") if line.startswith(("-", "+"))]


AC_COMPARISON_BASE_GUIDANCE = (
    "AC で比べる起点は、作業中にベースのブランチを取り込んでも、ほかのチケットが閉じてベースのブランチが進んでも変わらない形で書く。"
    "変わるファイルは、ベースのブランチとの分かれ目から数える（`git diff <ベースのブランチ>...HEAD`。ベースのブランチが main なら `git diff main...HEAD`）。"
    "初回合意の版やベースのブランチとの差分（`git diff <版> HEAD`）で数えると、取り込んだ変更や、まだ取り込んでいないベースのブランチの変更まで入る。"
    "直す前の版は、ベースのブランチの名前ではなく完全SHA で書き、試すときはその版のファイルを組にして使う（1つのファイルだけを差し替えると、取り込んだほかのファイルと合わないことがある）"
)


def forms(key, work, agreed=None):
    """What the PM writes for the record that is missing: the form of the line and what goes into it.

    Only the step at hand is explained, one `needs:` line each. These were sentences of skills/pdh/SKILL.md.
    """
    allowed = "`accepted` の処置は `impact: 利用者への影響 / workaround: 回避 / revisit: 再判断の条件` の形で書く"
    issue_number = "起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）"
    if key == "ac-records" and not agreed:
        return ["`ac-check`・`alternatives`・`ac-read` の行は ` | ` で欄を区切るので、欄の中に ` | `（前後に空白のある縦棒）を書かない。"
                "コマンドの例は `a|b` のように空白を詰めるか、言葉で書く（合意のあとに見つかると、直すのに再合意が要る）",
                "`- ac-check | " + " | ".join(pdh.AC_CHECK_FORMAT) + "` を AC ごとに1行。前提にしている画面・API・データ・外部仕様を、"
                "コード・実データ・公式の仕様を開いて確かめる。確かめられなかった前提は結果に `未確認` と書き、AC と並べて人に伝える",
                AC_COMPARISON_BASE_GUIDANCE,
                ASK_ALTERNATIVES,
                "`- ac-read | " + " | ".join(pdh.AC_READING_FORMAT) + "` を1行。読み手の答えが意図と違う AC は書き直す。"
                "Brief にあって AC が扱っていないと読み手が挙げた場面のうち、依頼を果たすのに要る場面だけを AC に入れる。"
                "ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書く。"
                "バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。"
                "今の版で正しく動く場面なら、起票も known-limits への記入もしない。"
                f"この3つのどれにしたかと決めた決まりと、{issue_number}を `ac-read` の行の処置の欄に書く。"
                "`alternatives` の行の根本の原因と同じ原因から起きている場面は、起票か known-limits への記入に加えて合意の問いの広い案に入れる。"
                "同じ原因でない場面は依頼者への問いにはしない。"
                "読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる"]
    agreement_guidance = (
        "合意の依頼では、依頼の原文や issue の本文に書かれた直し方は、出典を添えた案の1つとして示す。"
        "前の問いで依頼者が選んだ答えは、問いの番号を添えて決まった向きとして示す。"
        "依頼者の言葉と PM が解釈して足した部分は見出しを分ける"
    )
    if agreed and key in ("ac-records", OPEN_AC_RANGE):
        needs = ["再" + agreement_guidance]
        if key == "ac-records":
            needs.append(AC_COMPARISON_BASE_GUIDANCE)
        return needs
    if key == "human-agreement":
        needs = [f"回答の欄には、{REQUEST} close で残した返事と同じ質問番号と、本人が選んだ内容を書く。完全SHA は Brief・scope・`ac-check`・`alternatives`・`ac-read` の行を含む commit",
                 agreement_guidance]
        changed = brief_diff_lines(work)
        if changed:
            needs.extend([f"合意の依頼に、下の Brief の差分の行を文字を変えずに入れ、変えた理由も書く。決まりは `{BRIEF_GUIDE}` を読む",
                          *changed])
        return needs
    if key == "checklist":
        return ["行の形は `- [ ] 試す操作…`。見出しと空行のほかに地の文を書かない（verify-checklist.sh が止める）。"
                "どこで作業し、どんな状態を引き継いで始めるかも、この行の中に書く",
                "各行に、試す操作、正しさを照合する別の事実、途中で何が見えれば失敗かを書く。既存試験があればその名前を使う",
                "実装が依存する未確認の仮定（外部 API の応答の形、既存データの状態、同時実行など）は1仮定1行で書き、"
                "その仮定に頼るコードを書く前に測る。AC が外部 API を通るなら、実際の接続で1経路を確かめる行を置く"]
    if key == "product":
        return ["依頼ファイルに書くもの: 利用者が得る結果、担当範囲。"
                "全体試験は最後の版で `pdh.py next` が回すので、依頼では求めず、変更に関わる試験に絞って回すよう書く",
                f"依頼ファイルは `{work}/tmp/` の下に置く（Git の無視対象で、worker も読める。記録にはリポジトリからの相対パスが入る）",
                SAME_ENGINE]
    if key in ("diff-review", "counterexample"):
        template = [f"行の雛形は python3 {pdh.SCRIPTS}/pdh.py evidence-lines が出す（今の commit と、欄の数が合った1行）。"
                    "節の中はこの1行だけにする。前の判定の行は残さず、経緯は progress.md に書く"]
    if key == "diff-review":
        return template + ["判定は `ok`・`accepted`・`needs-fix`・`rescope` のどれか。SHA は読ませた版の完全な commit SHA。" + allowed,
                "(1)・(2) は直し、直す前の版で落ちて直したあとの版で通る試験を足す。"
                + TEST_GUIDANCE + f"チケットの `{work}/tests/` に置く。"
                "(3) は、添えられた手順で、初回合意の版で動き今の版で動かないことを確かめてから直す。"
                "壊した所を触らない形に戻して直せるならそうし、その手順を試験にする。"
                "(4) は、その試験が確かめるはずの誤りを入れると落ちるように直す。(5) は消す。"
                "手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。"
                "そのうち今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書き、"
                f"{issue_number}を `progress.md` に書く。"
                "バグではないが今の版で思いどおりに動かない場面（制約）は known-limits に書く。"
                "今の版で正しく動く場面は、起票も known-limits への記入もしない"]
    if key == "reread-limit":
        lines = []
        try:
            import pdh_worker
            readings = recorded(work, ("diff-full", "diff-fix"))
            review = pdh.evidence_entries(pdh.ROOT / work / "evidence.md")[1].get("diff-review")
            fields = review[0][0].split(" | ") if review else []
            if readings:
                lines.append(f"残っている指摘: 最後の読み手 {readings[-1]['name']} の結果は "
                             f"{pdh_worker.display(pdh_worker.run_directory(readings[-1]) / 'result.md')}"
                             + (f"。`diff-review` の行の指摘と処置: {fields[3]} / {fields[4]}" if len(fields) == 5 else ""))
        except Exception:  # the form is an addition; it must never stop the answer
            pass
        return lines + ["人に聞くこと: 残っている指摘を、直す／`accepted` にする／範囲外として起票する／もう1回読ませる、のどれにするか。"
                        "製品が最後に読ませた版から変わっているあいだは、どれを選んでも、今の製品を読んだ読み手の記録が要る。"
                        "起票の手順は `pdh/skills/pdh-file-issue/SKILL.md`。"
                        f"範囲外として起票したら、{issue_number}を `progress.md` に書く"]
    if key == "evidence":
        return [f"行の雛形は python3 {pdh.SCRIPTS}/pdh.py evidence-lines が出す（まだ行の無い AC ごとに、原文と今の commit を入れた1行）。"
                "evidence.md の先頭（`## ` の節より前）に貼り、観察の欄だけを書く。AC の原文を自分で写すなら、行の途中で改行しない",
                "`- 条件の原文 | 観察した完全な commit SHA | どの入口で何と比べ何を観測したか` を1条件1行。"
                "実データは許可済みの隔離環境を使い、機密を除いて順序・差・時間を残す",
                "取り直すたび費用か人の時間がかかる確認は、観察欄の `deferred:` の後に費用を書く。"
                "PDH-check-readiness で今の版の証拠に書き換えるまで完了承認には進めない"] + coverage_forms(work)
    if key == "checks":
        return ["`checklist.md` は確認済みを `[x]`、対象外を `[-]` とし、直下の `  basis: …` に観察結果か対象外の理由を書く。"
                "確かめられない条件は `[ ]` に残し、候補版・必要な操作・観察したい結果を人に渡す",
                ] + coverage_forms(work)[1:]
    if key == "counterexample":
        return template + ["判定は `ok`・`accepted`・`needs-fix`・`rescope`・`unverified` のどれか。SHA は試した版の完全な commit SHA。"
                "`ok` は観察した範囲を示す。" + allowed + "。回避できなければその旨を書く",
                f"AC を満たして残る制約は製品の known-limits（{known_limits_place()}。無ければ作る）に1件1行: "
                "`- 何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り: 試験名か「試験なし」`",
                "今回の変更が起こした退行は直す。範囲外の欠陥は `pdh/skills/pdh-file-issue/SKILL.md` に従って1件ずつ起票するか known-limits に書き、"
                f"{issue_number}を `progress.md` に書き、close の依頼文に並べる"]
    return []


def approval_limit_line(line, document):
    # Remove code spans as check-links does, keeping offsets into the original line.
    offsets = []
    start = 0
    for span in re.finditer(r"`[^`]*`", line):
        offsets.extend(range(start, span.start()))
        start = span.end()
    offsets.extend(range(start, len(line)))
    visible = "".join(line[index] for index in offsets)
    directory = posixpath.dirname(document)
    result = []
    end = 0
    for match in re.finditer(r"\[([^\]]*)\]\(([^)\s]+)\)", visible):
        target = match[2]
        if target.startswith("/") or re.match(r"^[a-z][a-z0-9+.-]*:", target):
            continue
        opening = offsets[match.start()]
        closing = offsets[match.end(1)]
        label = line[opening + 1:closing]
        path, separator, fragment = target.partition("#")
        resolved = posixpath.normpath(posixpath.join(directory, path)) if path else document
        if path.endswith("/"):
            resolved += "/"
        result.extend((line[end:opening], f"{label}（{resolved}{separator}{fragment}）"))
        end = offsets[match.end() - 1] + 1
    result.append(line[end:])
    return "".join(result)


def approval_sections(context):
    """The same two sections for the request body and the PM's instructions, at the judged HEAD."""
    head, agreed, agreement, suite = (context[key] for key in ("head", "agreed", "agreement", "suite_pass"))
    added = []
    names = known_limits_paths()
    if names:
        with pdh.temporary_objects() as env:
            base = context["comparison"].base(agreed, env=env)
            diff = pdh.git("-c", "core.quotePath=false", "diff", "--no-ext-diff", "--no-textconv", "--no-color",
                           "--src-prefix=a/", "--dst-prefix=b/", base, head, "--", *names, env=env)
        in_hunk = False
        document = ""
        for line in diff.decode("utf-8").split("\n"):
            if line.startswith("diff --git "):
                in_hunk = False
            elif not in_hunk and line.startswith("+++ "):
                destination = line[4:].removesuffix("\t")
                if destination.startswith('"'):
                    destination = ast.literal_eval(destination)
                document = destination.removeprefix("b/")
            elif line.startswith("@@ "):
                in_hunk = True
            elif in_hunk and line.startswith("+") and line[1:].strip():
                added.append(approval_limit_line(line[1:], document))
    changed = sorted(pdh.changed_paths(suite, head))
    revised = f"。再合意で改訂した版 `{agreement}`" if agreement != agreed else ""
    files = "、".join(f"`{name}`" for name in changed) or "無い"
    omitted = "閉じたほかのチケットの検査と完了承認の照合" if context.get("prose") else "閉じたほかのチケットの検査"
    return ["## 合意のあとに known-limits に足した行",
            "閉じてよいと答えると、下の行の制約を受け入れたことになります。",
            *(added or ["合意のあとに足した行はありません。"]), "",
            "## 機械で確かめたこと",
            "`pdh.py request open` が記録から書いた内容です。",
            f"- 候補版 `{head}`。初回合意の版 `{agreed}`{revised}。",
            f"- 全体試験を通した版（`suite-pass`）`{suite}`。その版から候補版までに変わったファイルは {files}。",
            f"- 候補版で `pdh.py ready` の検査が通りました（{omitted}を除く）。",
            "- 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。"]


def approval_needs(work, context):
    import pdh_worker

    try:
        prompt = pdh_worker.report_prompt(pdh_worker.read_config())
    except pdh_worker.WorkerError as error:
        raise Failed("config", one_line(error)) from None
    if prompt is None:
        prompt = Path(__file__).with_name("report-prompt.txt").read_text(encoding="utf-8").splitlines()
    paths = "・".join(f"`{work}/{name}`" for name in ("scope.md", "progress.md", "evidence.md", "requests.md", "suite-pass"))
    diff = context["comparison"].diff_command(context["agreed"])
    return [f"報告を書く前に読む記録: {paths} と `{diff}`。"
            "このチケットで起票した issue の番号（`progress.md` に書いたもの。`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べる",
            *(" ".join(line.splitlines()) for line in prompt),
            "`pdh.py request open` が完了承認の依頼の本文の最後に下の2つの節を足す。",
            "PM が書く本文には2つの節を写さず、閉じてよいかを聞く文には候補版を示す。",
            "`pdh.py request open` が返した本文を2つの節ごと人に見せる。",
            *approval_sections(context)]


class Failed(Exception):
    def __init__(self, word, detail):
        super().__init__(detail)
        self.word, self.detail = word, detail


def one_line(text):
    return " ".join(str(text).split())


def frontmatter(ticket):
    """The fields of ticket.sh's frontmatter that say where a ticket stands, or None without one."""
    try:
        lines = ticket.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    if not lines or lines[0].strip() != "---":
        return None
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        field = re.match(r"(started_at|closed_at|cancell?ed_at|branch):\s*(.*?)\s*(?:#.*)?$", line)
        if field:
            fields[field[1]] = field[2].strip("\"'")
    # ticket.sh writes both fields into every ticket; one without them is not judged.
    return fields if {"started_at", "closed_at"} <= set(fields) else None


def blank(value):
    return value in ("", "null", "~")


def begun(entry):
    """True once somebody has worked on the agreement: an AC in scope.md, or a progress.md.

    `./ticket.sh new` leaves scope.md with its heading only and no progress.md, so a ticket
    that was only filed is not one the conversation has to carry on with.
    """
    try:
        scope = (entry / "scope.md").read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return False
    return any(re.match(r"- \s*\S", line) for line in scope) or (entry / "progress.md").is_file()


def not_started(work):
    """True for a PDH ticket that `./ticket.sh start` has not opened. A ticket without ticket.sh's frontmatter is not judged."""
    fields = frontmatter(pdh.ROOT / work / "ticket.md")
    return fields is not None and all(blank(value) for name, value in fields.items() if name != "branch")


def tickets():
    try:
        entries = sorted((pdh.ROOT / "tickets").iterdir())
    except OSError:
        return
    for entry in entries:
        if entry.name != "done" and entry.is_dir() and not entry.is_symlink() and (entry / "scope.md").is_file():
            fields = frontmatter(entry / "ticket.md")
            if fields is not None:
                yield entry, fields


def waiting_tickets():
    """PDH tickets that `./ticket.sh start` has not opened yet and whose agreement is being worked on."""
    return [f"tickets/{entry.name}" for entry, fields in tickets()
            if all(blank(value) for name, value in fields.items() if name != "branch") and begun(entry)]


def worktrees():
    """The checkouts of this repository as (path, branch), read the way ticket.sh finds a ticket's worktree."""
    try:
        listing = pdh.git("worktree", "list", "--porcelain").decode("utf-8", errors="replace")
    except pdh.GateError:
        return []
    found, path = [], None
    for line in listing.splitlines():
        if line.startswith("worktree "):
            path = Path(line[len("worktree "):])
            found.append([path, None])
        elif line.startswith("branch refs/heads/") and found:
            found[-1][1] = line[len("branch refs/heads/"):]
    return [(path, branch) for path, branch in found]


def started_tickets():
    """Started, unclosed PDH tickets with the worktree that holds each, or None when there is none.

    ticket.sh records the start on the base branch, so the original checkout sees `started_at`
    while `current-ticket` exists only in the ticket's worktree.
    """
    found = []
    places = None
    for entry, fields in tickets():
        if blank(fields["started_at"]) or not all(
                blank(value) for name, value in fields.items() if name not in ("started_at", "branch")):
            continue
        places = worktrees() if places is None else places
        place = None
        for path, branch in places:
            link = path / "current-ticket"
            named = fields.get("branch") if not blank(fields.get("branch", "")) else None
            if (link.is_symlink() and link.resolve() == (path / "tickets" / entry.name).resolve()) or (
                    branch and (branch == named or (not named and re.fullmatch(
                        rf"(?:.*/)?{re.escape(entry.name)}", branch)))):
                place = path.resolve()
                break
        found.append((f"tickets/{entry.name}", place))
    return found


class Located:
    """Which ticket a command is about, and what the caller has to print when there is not exactly one here."""

    def __init__(self):
        self.work, self.notes, self.candidates = None, [], []
        self.named = False          # the caller passed --ticket-dir, so the commands printed have to pass it too
        self.before_start = False   # found without the link: `./ticket.sh start` has not opened it
        self.elsewhere = None       # the worktree that holds the started ticket
        self.unlinked = None        # started in a worktree that has lost its link: (work, command)
        self.absent = None          # started, and no worktree of this repository holds it


def locate(ticket_dir):
    located = Located()
    located.named = ticket_dir is not None
    if ticket_dir is None:
        link = pdh.ROOT / "current-ticket"
        target = link.resolve() if link.is_symlink() else None
        # ticket.sh leaves no link, or a dangling one, once the ticket is closed.
        if target is None or not target.is_dir():
            waiting, started = waiting_tickets(), started_tickets()
            located.candidates = waiting + [work if place is None else f"{work} worktree={place}"
                                            for work, place in started]
            if len(located.candidates) != 1:
                return located
            if waiting:
                located.work, located.before_start = waiting[0], True
                located.notes.append("current-ticket のリンクが無いので、`./ticket.sh start` の前のチケット "
                                     f"{located.work} を調べた")
                return located
            work, place = started[0]
            name = Path(work).name
            if place is None:
                # Nothing here says that this conversation works on it: it may have been started on
                # another machine, or its worktree was removed. Nobody is held for it.
                located.absent = work
            elif place == pdh.ROOT.resolve():
                located.unlinked = (work, "./ticket.sh restore")
            else:
                located.work, located.elsewhere = work, place
            return located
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
    located.work = work
    if located.named:
        # Naming a ticket does not open it: where it stands is read from ticket.sh's frontmatter as without the name.
        if not_started(work):
            located.before_start = True
        else:
            place = next((place for started, place in started_tickets() if started == work), None)
            if place is not None and place != pdh.ROOT.resolve():
                located.elsewhere = place
    return located


def unlocated(located, prefix):
    """Print why no ticket of this checkout is examined, and return the exit code; None when one is."""
    count = len(located.candidates)
    if located.unlinked:
        work, command = located.unlinked
        problem = copied_file_problem(work) if prefix in ("pdh-status", "pdh-next") else ""
        print(f"{prefix}: ticket={Path(work).name} step=none waiting=agent" + (" did=none" if prefix == "pdh-next" else ""))
        if problem:
            print(f"missing: {problem}")
            print(f"next: {problem}")
            return EXIT["agent"]
        print(f"missing: 作業中のチケット {work} の current-ticket のリンク（started_at があり、"
              "worktree もあるが、リンクが無い）")
        print(f"next: {command} でリンクを戻し、そこで続ける")
        return EXIT["agent"]
    if located.work is None and count and not located.absent:
        print(f"{prefix}: ticket=none step=none waiting=none candidates={count}")
        print("missing: 調べるチケットを1つに決められない（current-ticket のリンクが無く、"
              f"作業が始まっていて閉じていない PDH のチケットが {count} 件ある）")
        print(f"next: python3 pdh/scripts/pdh.py {prefix.removeprefix('pdh-')} --ticket-dir <下の candidate のどれか> で、"
              "進めるチケットを指定する。worktree= があるチケットは、その worktree で実行する")
        for candidate in located.candidates:
            print(f"candidate: {candidate}")
        return SEVERAL_TICKETS
    if located.work is None:
        print(f"{prefix}: ticket=none step=none waiting=none")
        if located.absent:
            name = Path(located.absent).name
            print("missing: この checkout で作業中のチケット（current-ticket のリンクが無く、"
                  "`./ticket.sh start` の前で合意を進めているチケットも無い）")
            print(f"next: {located.absent} を続けるなら ./ticket.sh start {name} で worktree を作り、そこで実行する。"
                  "ほかのチケットなら --ticket-dir tickets/<名前> を渡す")
            print(f"note: {located.absent} は started_at があるが、worktree がこのリポジトリに無い。"
                  "この会話がそのチケットの作業かどうかは記録から分からないので、agent の番にはしていない")
            return NO_TICKET
        print("missing: 作業中のチケット（current-ticket のリンクが無く、AC か progress.md のある "
              "`./ticket.sh start` の前のチケットも、start 済みで閉じていないチケットも tickets/ に無い）")
        print("next: ./ticket.sh start <名前> で作業中にする。起票しただけのチケットの合意を進めるなら、AC を scope.md に書くと"
              "見つかる（それまでは --ticket-dir tickets/<名前> を渡す）")
        return NO_TICKET
    return None


def elsewhere(located, command, arguments, *, deadline=None):
    """Run the same command in the worktree that holds the started ticket, and pass its answer on."""
    script = located.elsewhere / pdh.SCRIPTS / "pdh.py"
    if not script.is_file():
        raise Failed("bad-ticket-dir", f"{located.elsewhere} に {pdh.SCRIPTS}/pdh.py が無い")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if deadline is not None:
        env[pdh.VALIDATION_DEADLINE] = str(deadline)
    result = subprocess.run([sys.executable, "-B", str(script), command, *arguments], cwd=located.elsewhere,
                            check=False, capture_output=True, text=True, env=env)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    print(f"note: この checkout に current-ticket のリンクが無いので、{located.work} を start した worktree "
          f"{located.elsewhere} で {command} を実行した。next: のコマンドと記録の編集は、その worktree で行う")
    print(f"{MOVED}: {located.elsewhere}")
    return result.returncode


def progress_lines(work, head):
    path = f"{work}/progress.md"
    if not pdh.git("ls-tree", "--name-only", head, "--", path):
        return []
    return pdh.git("show", f"{head}:{path}").decode("utf-8").splitlines()


def initial_agreement(work, head, lines):
    """Decide whether the committed record carries a human's answer.

    Returns (state, sha) where state is none, malformed, unanswered or answered. Whether an
    agreement needs the answer field at all is the gate's rule (`pdh.check_first_agreement`):
    one made before the gate had the field passes in the form of its time.
    """
    records = pdh.first_agreements(lines)
    if not records:
        return "none", None
    if len(records) != 1 or not pdh.SHA.fullmatch(records[0][0]):
        return "malformed", None
    try:
        pdh.check_first_agreement(work, records[0][0], head)
    except pdh.GateError:
        return "unanswered", records[0][0]
    return "answered", records[0][0]


def agreement_sha_problem(work, agreed, head):
    try:
        pdh.ancestor(agreed, head)
    except pdh.InvalidCommit:
        return "この repo の commit を指していない"
    except pdh.GateError:
        return "HEAD の祖先でない"
    try:
        pdh.scope_at_agreement(work, agreed)
    except pdh.GateError:
        return f"{work}/scope.md を含まない"
    return None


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


def check_coverage_with_deferred(work, agreed, head, deferred):
    import pdh_coverage

    try:
        pdh_coverage.verify(work, agreed, head, deferred=deferred)
    except pdh_coverage.ERRORS as error:
        return "coverage: " + one_line(error)
    return None


def require_merged_base(base, revision):
    try:
        pdh.ancestor(base, revision)
    except pdh.GateError:
        raise pdh.GateError(f"{revision} は取り込んだベースの版 {base} を含まない") from None


def check_coverage_base(work, base):
    import pdh_coverage

    try:
        results = pdh_coverage.load(pdh.ROOT / work / pdh_coverage.RESULTS)
        for result in results.values():
            require_merged_base(base, result["sha"])
    except pdh_coverage.ERRORS as error:
        return "coverage: " + one_line(error)
    return None


def run_ready(work, agreed, checked_head, *, lock_fd=None, deadline=None):
    # The product-wide checks of closed tickets say nothing about this step. Close still runs them.
    lock = pdh.validation_lock(work, deadline) if lock_fd is None else nullcontext((lock_fd, False))
    with lock as (held, waited), open(os.devnull, "w") as diagnostics, redirect_stderr(diagnostics):
        try:
            pdh.ready(work, agreed, lock_fd=held, deadline=deadline, quiet=True,
                      checked_head=None if waited else checked_head)
        except (pdh.GateError, OSError, ValueError, RuntimeError) as error:
            output = f"pdh: {error}"
        except Exception as error:
            output = "".join(traceback.format_exception(error))
        else:
            return None
    # Keep the reason the CLI used to take from the child's stderr.
    lines = [line for line in output.splitlines() if line.strip()]
    return one_line(lines[-1]).removeprefix("pdh: ") if lines else "ready が exit 1 で止まった"


def recorded(work, kinds, *, state="DONE"):
    """Workers that `next` started for this ticket and these kinds, in the order they were started."""
    import pdh_worker
    found = []
    for path in pdh_worker.records(work):
        try:
            entries = pdh_worker.read_record(path)["workers"]
        except (pdh_worker.WorkerError, OSError):
            continue
        found += [worker for worker in entries if isinstance(worker, dict) and worker.get("ticket") == work
                  and worker.get("kind") in kinds and worker.get("state") == state]
    return found


def reader_note(work, label, notes, covers=None):
    """Say when a reader's line has no record of a reader behind it. Nobody is held for it:
    a reader may have been started another way, and that leaves no record."""
    try:
        readers = recorded(work, READERS[label])
        if covers:
            readers = [worker for worker in readers if covers(worker)]
    except Exception as error:  # a note must never stop the answer
        notes.append(f"`{label}` の行と worker の記録を照合できなかった: {one_line(error)}")
        return
    if not readers:
        notes.append(f"`{label}` の行はあるが、{NEXT} が起こして DONE で受け取った読み手（{' / '.join(READERS[label])}）の記録が "
                     f"{work}/workers.json に無い" + ("（今の版の製品を読んだもの）" if covers else "")
                     + "。読み手を別の方法で起こしたのなら、このままでよい")


def unreflected_note(work, label, notes):
    """Name a reader that was received as DONE while the line its result goes into is missing."""
    try:
        import pdh_worker
        readers = recorded(work, READERS[label])
        if readers:
            last = readers[-1]
            notes.append(f"読み手 {last['name']}（commit {last['commit']}）を DONE で受け取ったが、`{label}` の行が無い。"
                         f"結果は {pdh_worker.display(pdh_worker.run_directory(last) / 'result.md')}")
    except Exception as error:  # a note must never stop the answer
        notes.append(f"`{label}` の読み手の記録を読めなかった: {one_line(error)}")


def move(unmet, agreed=None):
    """The first line's `next=`: the command to run next, or a fixed word when it is not one command."""
    if unmet.waiting == "human":
        return "ask-human"
    if unmet.key in ("diff-review", "counterexample", "suite") or (unmet.key == "ac-records" and not agreed):
        return NEXT
    if unmet.key == "product":
        return f"{NEXT} --request <依頼ファイル>"
    if unmet.key == "reread-allowed":
        return f"{NEXT} --allow-reread"
    if unmet.command:
        return unmet.command
    return "write-record"


def uncommitted_work(work, head, notes):
    """Say when the last implementing worker ended as DONE and what it changed is not committed.

    A worker started inside a sandbox may be unable to write into the Git directory of the checkout.
    """
    try:
        workers = recorded(work, ("implement",))
        if not workers:
            return
        last = workers[-1]
        if pdh.product_paths(pdh.changed_paths(str(last.get("commit")), head), head):
            return  # the product was committed after that worker was started
        untracked = pdh.git("ls-files", "--others", "--exclude-standard", "-z")
        staged, untracked_copies = pdh.uncommitted_copies(head, pdh.copy_paths())
        dirty = (pdh.changed_paths() | pdh.changed_paths("--cached", head)
                 | {os.fsdecode(path) for path in untracked.split(b"\0") if path})
        left = sorted(pdh.product_paths(dirty - staged - untracked_copies, head))
    except Exception:  # a note must never stop the answer
        return
    if left:
        notes.append(f"実装の worker {last.get('name')} は DONE で終わったが、製品の変更を commit していない。"
                     "作業ツリーに未 commit の変更がある: " + "、".join(left[:8]) + ("…" if len(left) > 8 else "")
                     + "。worker の結果を読み、内容を確かめて commit する")


STOPPED = re.compile(r"[\s#>*_`]*stop:")  # how an implementer's result begins when it stopped part of the work


def stopped_implementation(work):
    """(worker, first line, result path) when the last worker received for the ticket is an implementer whose
    result begins with `stop:`, else None. `next` starts no reader on it."""
    import pdh_worker
    try:
        workers = recorded(work, ("implement", "diff-full", "diff-fix", "counterexample"))
        if not workers or workers[-1].get("kind") != "implement":
            return None
        result = pdh_worker.run_directory(workers[-1]) / "result.md"
        first = next((line.strip() for line in result.read_text(encoding="utf-8").splitlines() if line.strip()), "")
    except Exception:  # what cannot be read is not a stop
        return None
    return (workers[-1], first[:200], pdh_worker.display(result)) if STOPPED.match(first) else None


def stopped_work(work, notes):
    """Say when the last implementer stopped part of the work (see `stopped_implementation`)."""
    stopped = stopped_implementation(work)
    if stopped:
        worker, first, result = stopped
        notes.append(f"実装の worker {worker.get('name')} は作業の一部を止めて返した（{first}）。結果 {result} を読み、"
                     "止めた理由を解消する。依頼を出し直すか、AC を変えるなら人に聞く")


def implementer_note(work, notes):
    """Say when the product changed after the agreement and no implementing worker was received as DONE.

    Nobody is held for it: how often this happens has not been counted yet.
    """
    try:
        if recorded(work, ("implement",)):
            return
    except Exception as error:  # a note must never stop the answer
        notes.append(f"製品の差分と実装の worker の記録を照合できなかった: {one_line(error)}")
        return
    notes.append("初回合意のあとに製品が変わっているが、実装の worker（implement）を DONE で受け取った記録が "
                 f"{work}/workers.json に無い。実装は {NEXT} --request <依頼ファイル> で起こした worker が行う")


def check_suite_revision(work, revision, head, allowed, agreement):
    observed = pdh.observation_exclusions(work, allowed)
    pdh.check_revision(revision, head, observed, agreement, ticket_tests=pdh.ticket_tests_prefix(work))


def check_suite_pass(work, head, allowed, agreement):
    marker = pdh.ROOT / work / "suite-pass"
    if not marker.is_file():
        raise pdh.GateError("suite-pass が無い")
    revision = marker.read_text(encoding="utf-8").strip()
    check_suite_revision(work, revision, head, allowed, agreement)
    return revision


def inspect(work, notes, context=None, *, parallel_readers=False, ready_check=run_ready):
    """Walk the flow in order and raise Unmet at the first missing record.

    `context` receives what was established on the way (head, agreed, agreement, allowed).
    """
    context = {} if context is None else context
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
        notes.append("commit されていない変更がある: " + ", ".join(sorted(dirty))
                     + "。progress.md は commit した内容を読み、scope.md・checklist.md・evidence.md・suite-pass は"
                       "作業ツリーのファイルを読んでいる")
    progress = progress_lines(work, head)
    context["head"] = head

    # PDH-agree-scope
    step = "PDH-agree-scope"
    state, agreed = initial_agreement(work, head, progress)
    problem = agreement_sha_problem(work, agreed, head) if agreed else None
    if agreed and not problem:
        comparison = pdh.BaseComparison(work, head)
        if changes := comparison.installation_changes(agreed):
            reason, action = changes
            raise Unmet("PDH-implement-change", "agent", reason, action, INSTALLATION_CHANGED)
    scope_path = directory / "scope.md"
    try:
        if not scope_path.is_file():
            raise pdh.GateError(f"{work}/scope.md が無い")
        ordered_scope = pdh.read_ordered_scope(scope_path)
        scope = set(ordered_scope)
        if not pdh.git("ls-tree", "--name-only", head, "--", f"{work}/scope.md") or not any(
                line.startswith("- ") for line in pdh.git("show", f"{head}:{work}/scope.md").decode("utf-8").splitlines()):
            raise pdh.GateError(f"{work}/scope.md が commit されていない")
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"scope.md の AC の行（{one_line(error)}）",
                    f"{work}/scope.md に AC を1条件1行の `- 条件` で書いて commit する", "scope") from None
    if state == "malformed":
        raise Unmet(step, "agent", f"`{INITIAL}` の形の行が1つだけあること",
                    f"{work}/progress.md の first-agreement の行を1つにし、完全な commit SHA を書いて commit する",
                    "agreement-shape")
    agreement = agreed or head
    context.update(scope=scope, agreed=agreed)
    if problem:
        raise Unmet(step, "agent", f"first-agreement の SHA {agreed}（{problem}）",
                    f"{work}/progress.md の first-agreement の行の SHA を、合意を聞いた版の完全な SHA に直して commit する",
                    "agreement-shape")
    try:
        if agreed:
            # Dirty paths are reported separately from the agreement and do not change it.
            agreement = pdh.check_tree(work, agreed, comparison=comparison, check_dirty=False)[2]
        # Before the agreement is recorded, the revision to be agreed is the current one.
        pdh.check_ac_confirmations(work, agreed or head, agreement, before_agreement=not agreed)
    except pdh.GateError as error:
        open_ac_range = isinstance(error, pdh.OpenACRange)
        if not agreed and open_ac_range:
            raise Unmet(step, "agent", str(error),
                        "`など` を消して AC に入る形を全部書くか入る形を決める条件を書く。"
                        "ファイルや画面の文をそのまま引く部分はバッククォートで囲む。直したら commit する",
                        OPEN_AC_RANGE) from None
        if not agreed:
            context["agreement_reader"] = "ac-read" if labelled(progress, "alternatives") else "alternatives"
            for label in ("alternatives", "ac-read"):
                if not labelled(progress, label):
                    unreflected_note(work, label, notes)
        if agreed:
            # After the first agreement: the reader of the AC is not started again (once, before the agreement).
            reason = str(error) if open_ac_range else one_line(error)
            raise Unmet(step, "agent", f"合意した版の Brief・scope・ac-check（{reason}）",
                        "変えた AC の `ac-check` の行を progress.md に書き直して commit し、人間（依頼者）に変更を選んでもらって、"
                        f"`- re-agreement | 最初の合意の完全SHA | 改訂後の完全SHA | {' | '.join(pdh.REAGREEMENT_FORMAT)}` を記録して commit する",
                        OPEN_AC_RANGE if open_ac_range else "ac-records") from None
        raise Unmet(step, "agent", f"合意前の AC の記録（{one_line(error)}）",
                    "AC ごとの `ac-check` の行を progress.md に書いて commit し、"
                    f"{NEXT} --alternatives <依頼の原文のファイル> で別の進め方を受け取って記録し、{NEXT} で `ac-read` の読み手を起こす",
                    "ac-records") from None
    context.update(agreement=agreement)
    for label in ("alternatives", "ac-read"):
        if labelled(progress, label):
            reader_note(work, label, notes)
    if state != "answered":
        missing = ("初回合意の記録が無い" if state == "none" else "初回合意に人の明示回答の欄が無いか空")
        raise Unmet(step, "human", f"{missing}（AC への人間の返事）",
                    "人間（依頼者）に、誰が何をできるようになるか・AC の全文・今回やらないこと・"
                    "確かめられなかった前提・PM が決まりで選んだこと（`progress.md` の `ac-read` の行の処置の欄と、"
                    "選んだことを書いた行にあるもの。AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む）"
                    f"を見せて返事を求める。{AGREEMENT_OPTIONS}。返事を受けたら "
                    f"`{INITIAL}` を {work}/progress.md に記録して commit する", "human-agreement")
    notes.append("初回合意の人の明示回答を書くのは agent なので、この記録は人が承認した証明にはならない")

    # PDH-plan-tests
    checklist = directory / "checklist.md"
    items = checklist.read_text(encoding="utf-8").splitlines() if checklist.is_file() else []
    if not any(re.match(r"^- \[[ x-]\] \s*\S", line) for line in items):
        raise Unmet("PDH-plan-tests", "agent", "checklist.md の試す操作の行",
                    f"{work}/checklist.md に、試す操作と照合する事実を `- [ ]` で書く。書けたら {NEXT}", "checklist")

    # PDH-implement-change
    try:
        allowed = pdh.exclusions(work, head)
        product, deliverables, prose = pdh.implementation_changes(work, agreed, comparison, allowed)
        allowed -= prose | deliverables
        uncommitted_work(work, head, notes)
        stopped_work(work, notes)
        coverage = pdh.coverage_required(work, agreed, head)
        coverage_work = work if coverage else None
        review_required = pdh.agreed_with(agreed, "AC_READING_FORMAT")
        criteria, sections = pdh.evidence_entries(directory / "evidence.md")
    except pdh.GateError as error:
        raise Unmet("PDH-verify-behavior", "agent", f"読める形の記録（{one_line(error)}）",
                    "上の理由を直して commit する", "records") from None
    deliverables_only = bool(deliverables)
    context.update(allowed=allowed, comparison=comparison, deliverables_only=deliverables_only, prose=prose)
    if not (product or deliverables or prose):
        raise Unmet("PDH-implement-change", "agent", f"初回合意 {agreed} からの製品の差分",
                    f"実装は worker が行う。依頼をファイルに書いて {NEXT} --request <依頼ファイル> を実行する",
                    "product")
    implementer_note(work, notes)
    # ready compares the observed revisions with these files left out.
    observed = pdh.observation_exclusions(work, allowed)
    approved = pdh.latest_approval(progress)

    def check_approval():
        # An approval before a re-agreement cannot count for it.
        pdh.check_approval_revision(work, approved, observed, agreement, comparison)

    records_base = None
    if approved and pdh.SHA.fullmatch(approved) and comparison.shared:
        shared = comparison.shared
        if pdh.git_result("merge-base", "--is-ancestor", shared, approved).returncode == 1:
            # Require refreshed records only when the approval can carry over.
            try:
                check_approval()
            except pdh.GateError:
                pass
            else:
                records_base = shared

    def reread(reason):
        """Past the readings of a fix that `next` starts on its own, the next one is the human's to decide."""
        limit = reread_limit(work, allowed, comparison, deliverables_only=deliverables_only)
        if not limit:
            return
        count = f"修正の差分を {len(limit['names'])} 回読ませたが、今の製品を読んだ読み手の記録が無い（{reason}）"
        if limit["by"]:
            raise Unmet("PDH-review-change", "agent", count,
                        f"人の返事（{limit['by']}）が記録にある。もう1回読ませるなら {NEXT} --allow-reread を実行する。"
                        "読ませないなら、製品を最後に読ませた版に戻す", "reread-allowed")
        raise Unmet("PDH-review-change", "human", count,
                    "人間（依頼者）に、残っている指摘をどうするかを決めてもらう。"
                    f"返事を {REQUEST} close で残したあと、もう1回読ませるなら {NEXT} --allow-reread を実行する",
                    "reread-limit")

    def section_record(name, step, action, key):
        entries = sections.get(name)
        if entries is None and name == "diff-review" and not review_required:
            return
        try:
            if not entries or len(entries) != 1:
                raise pdh.GateError(f"evidence.md の ## {name} に行が1つあること")
            revision = pdh.check_counterexample(
                *entries[0], head, observed, agreement, work, pdh.SECTIONS[name], coverage=coverage,
                comparison=comparison if name == "diff-review" else None, deliverables_only=deliverables_only)
            if name == "counterexample" and records_base:
                require_merged_base(records_base, revision)
        except pdh.UnwrittenReview:
            raise Unmet(step, "agent", f"`{name}` の行は、欄が雛形のまま（{entries[0][1]}）",
                        f"evidence.md の `## {name}` の行の、`TODO:` で始まる欄を書いて commit する", key) from None
        except pdh.GateError as error:
            if not entries:
                unreflected_note(work, name, notes)
            if name == "diff-review":
                reread(f"今の版を覆い、判定が通る `{name}` の行が無い: {one_line(error)}")
            raise Unmet(step, "agent", f"今の版を覆い、判定が通る `{name}` の行（{one_line(error)}）",
                        action, key) from None

        if name == "diff-review":
            unread = pdh.unread_product(work, observed, comparison, deliverables_only=deliverables_only)
            if unread:
                reread(unread)
                raise Unmet(step, "agent", unread, action, key)

        def read_this_product(worker):
            try:
                pdh.check_revision(worker["commit"], head, observed, agreement, evidence_work=work,
                                   coverage_work=coverage_work, comparison=comparison,
                                   deliverables_only=deliverables_only)
            except pdh.GateError:
                return False
            return True

        # A counterexample is looked for once and the fix is then checked by the PM, so that reader need not cover the present product.
        reader_note(work, name, notes, read_this_product if name == "diff-review" else None)

    # PDH-verify-behavior
    step = "PDH-verify-behavior"
    deferred = {}
    try:
        for criterion in sorted(scope):
            fields, _ = criteria.get(criterion, (None, None))
            cost = pdh.check_ac_observation(criterion, fields)
            if cost is not None:
                deferred[criterion] = cost
                continue
            pdh.check_revision(fields[1], head, observed, agreement, evidence_work=work, coverage_work=coverage_work,
                               deliverables_only=deliverables_only)
            if records_base:
                require_merged_base(records_base, fields[1])
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"今の版で観察した AC ごとの証拠（{one_line(error)}）",
                    "今の版で AC を確かめ、evidence.md に "
                    "`- 条件の原文 | 観察した完全な commit SHA | 観察` を書いて commit する。"
                    "違反は PDH-implement-change に戻す", "evidence") from None
    checks = [] if deferred else [pdh.CHECKLIST_CHECK]
    if coverage:
        checks.append(pdh.COVERAGE_CHECK)
    deferred_ids = {f"C{i}" for i, criterion in enumerate(ordered_scope, 1) if criterion in deferred}
    for name in checks:
        stopped = (check_coverage_with_deferred(work, agreed, head, deferred_ids) if deferred
                   else run_check(name, work, agreed))
        if not stopped and name == pdh.COVERAGE_CHECK and records_base:
            stopped = check_coverage_base(work, records_base)
        if stopped:
            raise Unmet(step, "agent", f"{name} が通る記録（{stopped}）",
                        "checklist.md の各行を `[x]` か `[-]` にして根拠を書き、"
                        "tests/coverage.tsv と結果を対応付けて commit する", "checks")

    def check_diff_review():
        section_record("diff-review", "PDH-review-change",
                       f"{NEXT} で、会話を引き継がない読み手に差分を読ませる。結果を読み、evidence.md の "
                       f"`## diff-review` に `- {pdh.SECTIONS['diff-review']}` を1行書いて commit する。"
                       f"{DIFF_REVIEW_GUIDANCE}", "diff-review")

    # PDH-review-counterexample
    try:
        section_record("counterexample", "PDH-review-counterexample",
                       f"{NEXT} で、会話を引き継がない読み手に反例を選ばせる。選ばれた反例を試し、evidence.md の "
                       f"`## counterexample` に `- {pdh.SECTIONS['counterexample']}` を1行書いて commit する。"
                       f"{COUNTEREXAMPLE_GUIDANCE}", "counterexample")
    except Unmet:
        # Keep the counterexample as the current step. Only next needs the prospective diff turn.
        if parallel_readers and review_required:
            try:
                check_diff_review()
            except Unmet as diff:
                context["diff_turn"] = diff
        raise

    # PDH-review-change
    check_diff_review()

    # PDH-check-readiness
    step = "PDH-check-readiness"
    try:
        suite_pass = check_suite_pass(work, head, allowed, agreement)
        if records_base:
            require_merged_base(records_base, suite_pass)
    except pdh.GateError as error:
        raise Unmet(step, "agent", f"今の版で全体試験が通った記録 suite-pass（{one_line(error)}）",
                    f"{NEXT} で全体試験を実行し、suite-pass を commit する", "suite") from None
    context["suite_pass"] = suite_pass
    stopped = None
    if deferred:
        # Full readiness requires the deferred evidence, but the close hook can be checked now.
        try:
            pdh.check_pre_close_command()
        except pdh.GateError as error:
            stopped = one_line(error)
    else:
        stopped = ready_check(work, agreed, head)
    if stopped:
        raise Unmet(step, "agent", f"ready が通る記録（{stopped}）",
                    "上の理由を担当するステップに戻って直す", "ready")

    if deferred:
        details = " / ".join(f"`{criterion}`（{cost}）" for criterion, cost in deferred.items())
        raise Unmet(step, "agent", f"後回しにした AC の証拠（{details}）",
                    "上の AC を今の版で確かめ、evidence.md の `deferred:` の行を証拠に書き換える。"
                    "checklist.md に根拠を、coverage が必要なら tests/coverage.tsv と coverage-results.json に対応と結果を記録し、"
                    "commit する", "deferred-evidence")

    # PDH-close-ticket
    step = "PDH-close-ticket"
    asking = ("人間（依頼者）に達成したことと対象の版を示して完了の承認を求める。返事を受けたら "
              f"`{APPROVAL}` を {work}/progress.md に記録して commit する")
    if not approved:
        raise Unmet(step, "human", "完了の承認の記録（対象の版と人間の返事）", asking, "approval")
    if not pdh.SHA.fullmatch(approved):
        # Without a revision there is nothing to compare the present one with, so this is not yet a record of an approval.
        raise Unmet(step, "agent", f"`{APPROVAL}` の行の2つ目の欄が完全な commit SHA であること（今の値: {one_line(approved)}）",
                    f"{work}/progress.md の approval の行に、人が承認した版の完全な commit SHA を書いて commit する。"
                    "承認の返事をまだ受けていなければ、" + asking, "approval-shape")
    try:
        if not records_base:
            check_approval()
    except pdh.GateError as error:
        raise Unmet(step, "human", f"今の版への完了の承認（記録は別の版への承認: {one_line(error)}）",
                    asking, "approval") from None
    notes.append("完了承認の人の返事を書くのは agent なので、この記録は人が承認した証明にはならない")
    raise Unmet(step, "agent", "なし（調べた記録に欠けは無い。チケットはまだ閉じられていない）", "./ticket.sh close",
                "close", "./ticket.sh close")


def wait_command(located, name):
    """The command that receives a worker of this ticket, from where the caller stands."""
    return f"{WORKER} wait {name}" + (f" --ticket-dir {located.work}" if located.named else "")


def recorded_workers(located, notes):
    """Return whose turn the recorded workers make it, with what is missing and the next move, or None.

    The entry `pdh.py worker` writes the records; this only reads them and the files a worker leaves.
    Only this ticket's record and the checkout's private one are read: another ticket's workers
    are not this ticket's turn.
    """
    try:
        import pdh_worker
    except ImportError:
        return None
    found = {"RUNNING": [], "UNRECEIVED": [], "LOST": []}
    try:
        paths = pdh_worker.records(located.work)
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
            if name and worker.get("role") == "suite" and (worker.get("ticket") != located.work or state != "RUNNING"):
                continue  # next receives the exit code and decides whether this HEAD can use it.
            if state in found and isinstance(name, str):
                found[state].append(name)
            elif state == "UNKNOWN":
                notes.append(f"worker {name} は出力のディレクトリが無く、状態を確かめられない（{pdh_worker.display(path)}）")
    if found["RUNNING"]:
        return ("worker", "worker の終了（実行中: " + ", ".join(found["RUNNING"]) + "）",
                wait_command(located, found['RUNNING'][0]))
    pending = [(label, names) for label, names in (("終わったが wait で結果を受け取っていない", found["UNRECEIVED"]),
                                                   ("終了コードを残さずに消えた", found["LOST"])) if names]
    if pending:
        return ("agent", "worker の結果を受け取った記録（" + "。".join(f"{label}: {', '.join(names)}"
                                                           for label, names in pending) + "）",
                wait_command(located, pending[0][1][0]))
    return None


def copied_file_problem(work):
    paths = pdh.copy_paths()
    if not paths:
        return ""
    try:
        head = pdh.git("rev-parse", "HEAD").decode().strip()
        uncommitted = pdh.copy_ignore_message(*pdh.uncommitted_copies(head, paths))
        history = pdh.copy_history_message(pdh.BaseComparison(work, head), paths)
    except pdh.GateError as error:
        raise Failed("git", one_line(error)) from None
    return "。".join(filter(None, (uncommitted, history)))


def examine(located, notes, context=None, *, parallel_readers=False, ready_check=run_ready,
            copy_problem=None):
    """What the ticket's own records say, then what its workers say: (unmet, worker turn or None)."""
    if copy_problem is None:
        copy_problem = copied_file_problem(located.work)
    try:
        # Establish the current step from the records without running ready,
        # which would report the same problem and hide the approval step.
        inspect(located.work, notes, context, parallel_readers=parallel_readers and not copy_problem,
                ready_check=(lambda *_: None) if copy_problem else ready_check)
        raise AssertionError("inspect always names what comes next")
    except Unmet as found:
        unmet = found
    if copy_problem:
        return Unmet(unmet.step, "agent", copy_problem, copy_problem, COPIED_FILES), None
    if unmet.key in AGENT_BLOCKERS:
        return unmet, None
    if located.before_start and unmet.key not in ("scope", "agreement-shape", "ac-records", "human-agreement"):
        name = Path(located.work).name
        unmet = Unmet(unmet.step, "agent", f"作業用の worktree（初回合意の記録はあるが、{name} は start されていない）",
                      f"./ticket.sh start {name} で worktree に移り、そこで続ける", "start", f"./ticket.sh start {name}")
    return unmet, recorded_workers(located, notes)


NEEDS_ROLE = {"product": ("implement",), "diff-review": ("review",), "reread-limit": ("review",),
              "reread-allowed": ("review",), "counterexample": ("review",)}


def judge(located, notes, context, *, ready_check=run_ready, copy_problem=None):
    """Whose turn the ticket's records and its workers make it, before the recorded requests are looked at.

    `key` names what is waited for; `pdh.py request open` keeps it with a question to the human, so that the
    answer can be told from an answer to something else.
    """
    unmet, first = examine(located, notes, context, ready_check=ready_check, copy_problem=copy_problem)
    turn = {"step": unmet.step, "waiting": unmet.waiting, "missing": unmet.missing, "action": unmet.action,
            "key": unmet.key, "first": first, "needs": forms(unmet.key, located.work, context.get("agreed")),
            "command": move(unmet, context.get("agreed"))}
    if first:
        waiting, missing, action = first
        return {**turn, "waiting": waiting, "missing": missing, "action": action, "needs": [], "command": action,
                "key": "worker"}
    # Only a role that the step at hand starts: failures of another one are left behind once the step has moved on.
    reader = context.get("agreement_reader") if unmet.key == "ac-records" else None
    roles = (reader,) if reader else NEEDS_ROLE.get(unmet.key, ())
    stuck = failing_workers(located.work, notes, roles)
    if stuck:
        role, names, cause = stuck
        return {**turn, "waiting": "human", "needs": [], "command": "ask-human", "key": "stuck",
                "missing": (f"起こせる worker（{role} の worker が続けて {len(names)} 回、0 以外で終わった（{'、'.join(names)}）。"
                            f"原因: {cause or '出力から見分けられなかった'}）"),
                "action": ("人間（依頼者）に、worker を起こせる環境にしてもらう。直ったら " + NEXT + " をもう一度実行する。"
                           "worker の記録（workers.json）は消さない")}
    return turn


def main(argv, *, deadline):
    parser = argparse.ArgumentParser(prog="pdh.py status", description=__doc__.splitlines()[0])
    parser.add_argument("--ticket-dir", metavar="DIR",
                        help="ticket directory, absolute or relative to the repository root; "
                             "defaults to the target of current-ticket")
    args = parser.parse_args(argv)
    name = "none"
    try:
        located = locate(args.ticket_dir)
        code = unlocated(located, "pdh-status")
        if code is not None:
            return code
        name = Path(located.work).name
        copy_problem = copied_file_problem(located.work) if located.elsewhere else None
        if located.elsewhere and not copy_problem:
            return elsewhere(located, "status", [], deadline=deadline)
        notes = located.notes
        context = {}
        turn = judge(located, notes, context, ready_check=partial(run_ready, deadline=deadline),
                     copy_problem=copy_problem)
        stale = pdh.relabel_hint(located.work)
        notes += [stale] if stale else []
        step, waiting, missing, action, needs, command, first = (
            turn[name_] for name_ in ("step", "waiting", "missing", "action", "needs", "command", "first"))
        recorded = human_requests(located.work, context)
        needs = stale_request_needs(recorded[2]) + needs
        if not first:
            if turn["key"] == "approval":
                needs += approval_needs(located.work, context)
            before = waiting
            waiting, missing, action, needs, asked = human_turn(located.work, waiting, missing, action, needs, notes, context,
                                                                turn["key"], recorded)
            command = "ask-human" if waiting == "human" else "write-record" if before == "human" else command
    except pdh.ValidationLockTimeout as error:
        print(f"pdh-status: ticket={name} step=none waiting=none error=busy")
        print(f"detail: {error}")
        return FAILED
    except Failed as failed:
        print(f"pdh-status: ticket={name} step=none waiting=none error={failed.word}")
        print(f"detail: {failed.detail}")
        return FAILED
    except (pdh.GateError, OSError, ValueError, RuntimeError) as error:
        print(f"pdh-status: ticket={name} step=none waiting=none error=internal")
        print(f"detail: {one_line(error)}")
        return FAILED
    print(f"pdh-status: ticket={name} step={step} waiting={waiting} next={command}")
    print(f"missing: {missing}")
    print(f"next: {action}")
    if waiting == "human" and not first:
        print(f"asked: {asked}")
    for line in needs:
        print(f"needs: {line}")
    for note in notes:
        print(f"note: {note}")
    print("note: status は記録の有無と記録が指す commit だけを見る。ステップが済んだかどうか、"
          "`pdh.py request` で記録していない依頼、作業の順序は分からない")
    return EXIT[waiting]
