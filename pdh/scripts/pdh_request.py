"""Keep what somebody was asked and what came back in the ticket, so that the next conversation can read it.

`request open` gives the next number and stores the question; `request update` replaces it;
`request close` stores the answer; `request cancel` stores the reason for withdrawing it.
`request show` reads the text back. The returned body is kept in requests.md, with one
line in progress.md per change.

The answer is written by the agent. The record does not prove that a human gave it.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import re
import sys

import pdh
import pdh_status

FILE = "requests.md"
ENTRY = "python3 pdh/scripts/pdh.py request"
HUMAN = "human"
# Text below each heading is indented so that it cannot be read as a heading or record line.
REQUEST_ID = r"Q[1-9][0-9]*"
HEADING = re.compile(rf"^## ({REQUEST_ID}) (open|updated|closed|cancelled) \| ([^|]*) \| ([^|]*) \| (.*)$")
INDENT = "    "
FAILED = 2
TURN_LOCK_WAIT = 60


class Refused(Exception):
    def __init__(self, word, detail):
        super().__init__(detail)
        self.word, self.detail = word, detail


def load(work):
    """The requests of a ticket in the order they were opened, read from the working tree."""
    try:
        lines = (pdh.ROOT / work / FILE).read_text(encoding="utf-8").split("\n")
    except (OSError, ValueError):
        return []
    found, text = {}, None
    for line in lines:
        heading = HEADING.match(line)
        if heading:
            number, state, to, moment, subject = (field.strip() for field in heading.groups())
            moment, _, at = moment.partition("@")
            moment, _, reason = moment.partition("#")
            text = []
            if state == "open":
                found[number] = {"id": number, "to": to, "subject": subject, "opened": moment, "body": text,
                                 "reason": reason or None, "opened_at": at or None,
                                 "state": "open", "answer": None, "closed": None}
            elif number not in found:
                continue
            elif state == "updated":
                found[number].update(subject=subject, body=text)
            elif state == "closed":
                found[number].update(state="closed", answer=text, closed=moment, closed_at=at or None)
            else:
                found[number].update(state="cancelled", cancellation=text, cancelled=moment)
        elif text is not None:
            text.append(line[len(INDENT):] if line.startswith(INDENT) else line.strip())
    for entry in found.values():
        for key in ("body", "answer", "cancellation"):
            if entry.get(key) is not None:
                entry[key] = "\n".join(entry[key]).rstrip("\n")
    return list(found.values())


def one_line(text):
    """A subject for a heading and for progress.md: one line without the character that separates fields."""
    return " ".join(str(text).replace("|", "／").split())


def append(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    before = path.read_text(encoding="utf-8") if path.exists() else ""
    # Other worktrees can scan requests.md while an update, close or cancel appends to it.
    with path.open("a", encoding="utf-8") as output:
        output.write(("" if not before or before.endswith("\n") else "\n") + text)


def store(work, number, state, to, subject, text, progress, reason=None):
    moment = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if reason:
        # What the records were waiting for when the human was asked. `status` goes by it; the agent does not write it.
        moment += "#" + reason
    if state == "closed" or (state == "open" and reason in ("human-agreement", "approval")):
        # Keep the comparison base even if the commit that saves this record is refused.
        try:
            moment += "@" + pdh.git("rev-parse", "HEAD").decode().strip()
        except pdh.GateError:
            pass
    block = f"## {number} {state} | {to} | {moment} | {subject}\n" + "".join(
        f"{INDENT}{line}\n" for line in text.split("\n")) + "\n"
    append(pdh.ROOT / work / FILE, block)
    append(pdh.ROOT / work / "progress.md", f"- request | {number} | {state} | {progress}\n")


def committed(work, message):
    """Commit the two files this command wrote, and nothing else; return why not when the commit is refused.

    A conversation may end right after the question, and the next one may start from a new clone.
    Other changes, staged or not, stay as they are.
    """
    paths = [f"{work}/{FILE}", f"{work}/progress.md"]
    try:
        pdh.git("add", "--", *paths)
        pdh.git("commit", "--quiet", "--only", "-m", message, "--", *paths)
    except pdh.GateError as error:
        return pdh_status.one_line(error) or "git commit が失敗した"
    return None


def closing_lines(work, refused):
    """What is left to do about the record: nothing when it is committed."""
    if refused is None:
        return [f"note: {work}/{FILE} と progress.md を commit した"]
    return [f"note: commit できなかった（{refused}）。{work}/{FILE} と {work}/progress.md を commit する"
            "（sandbox の中なら、commit を外で実行する許可を通す）。commit しないと、次の会話にこの依頼が残らない"]


def given(args):
    """The text from a file, standard input, or the positional argument."""
    if args.file is not None:
        try:
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise Refused("no-text", f"--file を読めない: {args.file}: {error}") from None
    else:
        text = args.body or ""
    text = text.replace("\r\n", "\n").strip("\n")
    if not text.strip():
        raise Refused("no-text", "本文が空。--file <ファイル>（- で標準入力）か、引数で渡す")
    return text


def first_line(body):
    return next(line for line in body.split("\n") if line.strip())


def question(number, body, subject):
    subject = subject or re.sub(r"^Q[0-9]+\.\s*", "", first_line(body))
    return body.replace("{Q}", number), one_line(subject).replace("{Q}", number)


def tagged(number, action, to, body):
    """The request as it goes into the conversation."""
    attribute = "" if to == HUMAN else f' to="{to}"'
    if action in ("open", "update") and not body.startswith(f"{number}. "):
        body = f"{number}. {body}"
    return f'<request id="{number}" action="{action}"{attribute}>\n{body}\n</request>'


class Serial:
    """Take the number or check its state, write and commit under the ticket's lock."""

    def __init__(self, work):
        import pdh_worker
        self.lock = pdh_worker.Locked(Path(pdh.git("rev-parse", "--absolute-git-dir").decode().strip()),
                                      pdh.ROOT / work / "workers.json")

    def __enter__(self):
        self.lock.__enter__()

    def __exit__(self, *details):
        self.lock.__exit__(*details)


@contextmanager
def clone_number_lock():
    common = None
    try:
        git_dir = pdh.git("rev-parse", "--git-common-dir")
        common = (pdh.ROOT / os.fsdecode(git_dir.removesuffix(b"\n"))).resolve()
        lock = (common / "pdh-request.lock").open("a")
    except (pdh.GateError, OSError) as error:
        yield common, pdh_status.one_line(error)
        return
    with lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield common, None


def recorded_request_paths(work, common, scan_errors):
    own = pdh.ROOT / work / FILE
    yield own
    for pattern in (f"tickets/*/{FILE}", f"tickets/done/*/{FILE}"):
        yield from (path for path in pdh.ROOT.glob(pattern) if path != own)

    if common is None:
        scan_errors.append("Git の共通ディレクトリが分からない")
        return
    try:
        listing = pdh.git("worktree", "list", "--porcelain")
    except pdh.GateError as error:
        scan_errors.append(pdh_status.one_line(error))
        return
    # Plain porcelain can contain line breaks in the path. HEAD marks the end of a checkout path.
    for record in re.split(rb"\n\n(?=worktree |\Z)", listing):
        place, head, _ = record.rpartition(b"\nHEAD ")
        if not head or not place.startswith(b"worktree "):
            continue
        root = Path(os.fsdecode(place[len(b"worktree "):]))
        if root == common:
            # Git can list the Git directory in place of the main checkout of a submodule.
            try:
                setting = pdh.git("config", "--file", str(common / "config"), "--get", "core.worktree")
                root = (common / os.fsdecode(setting.removesuffix(b"\n"))).resolve()
            except pdh.GateError:
                git_dir = pdh.git_result("rev-parse", "--git-dir")
                if git_dir.returncode == 0:
                    own_git_dir = pdh.ROOT / os.fsdecode(git_dir.stdout.removesuffix(b"\n"))
                    if own_git_dir.resolve() == root:
                        continue
                scan_errors.append(f"{common}: core.worktree から作業ツリーの場所を特定できない")
                continue
        if root != pdh.ROOT:
            yield from root.glob(f"tickets/*/{FILE}")


def next_number(work, requested, common, scan_errors):
    highest = 0
    for path in recorded_request_paths(work, common, scan_errors):
        try:
            lines = path.read_text(encoding="utf-8").split("\n")
        except (OSError, ValueError):
            continue
        for line in lines:
            heading = HEADING.match(line)
            if heading:
                highest = max(highest, int(heading[1][1:]))
    if requested is None:
        return f"Q{highest + 1}"
    if int(requested[1:]) <= highest:
        raise Refused("bad-id", f"--id は記録の最大の番号 Q{highest} より大きい番号を渡す")
    return requested


def opened(args, located):
    work = located.work
    if args.id is not None and not re.fullmatch(REQUEST_ID, args.id):
        raise Refused("bad-id", "--id は Q に続けて 0 で始まらない正の整数を渡す（例: Q1491）")
    body = given(args)
    with Serial(work):
        return write_opening(args, located, body)


def opening_turn(located, context):
    return pdh_status.judge(located, [], context, ready_check=ready_for_open)


def ready_for_open(work, agreed, checked_head):
    """Wait for the directory lock, then lend the same open descriptor to ready."""
    with pdh.validation_lock(work, wait=TURN_LOCK_WAIT) as (lock_fd, waited):
        return pdh_status.run_ready(work, agreed, None if waited else checked_head, lock_fd=lock_fd)


def write_opening(args, located, body):
    work = located.work
    unnumbered = re.search(r"(?<![A-Za-z0-9{])Q=[0-9]", body)  # a choice written before the number was known
    to = one_line(args.to)
    reason = "question" if to == HUMAN else None
    turn, context = None, {}
    sections, judgment_error = [], None
    if to == HUMAN:
        try:
            turn = opening_turn(located, context)
            if turn["waiting"] == "human":
                if turn["key"] == "approval":
                    sections = pdh_status.approval_sections(context)
                reason = turn["key"]
        except Exception as error:  # the question is recorded even when the ticket cannot be judged
            turn = None
            judgment_error = pdh_status.one_line(error) or type(error).__name__
    changed = pdh_status.brief_diff_lines(work) if reason == "human-agreement" else []
    missing = [line for line in changed if line not in body]
    scan_errors = []
    with clone_number_lock() as (common, lock_error):
        number = next_number(work, args.id, common, scan_errors)
        if missing and not any(all(line.replace("{Q}", entry["id"]) in entry["body"] for line in changed)
                               for entry in load(work) if entry["to"] == HUMAN):
            detail = "\ndetail: ".join(["合意の依頼に次の Brief の差分の行を足す", *missing])
            raise Refused("brief-diff", detail)
        subject = (args.subject or args.body) if args.file is not None else None
        body, subject = question(number, body, subject)
        if sections:
            body += "\n\n" + "\n".join(sections)
        store(work, number, "open", to, subject, body, f"{to} | {subject}", reason)
    mark = f" for={reason}" if reason else ""
    print(f"pdh-request: ticket={Path(work).name} id={number} state=open to={to}{mark}")
    print(tagged(number, "open", to, body))
    if lock_error is not None:
        print(f"note: clone で共有する依頼番号の lock を開けなかった（{lock_error}）。同時に開くと番号が重なることがある")
    for error in scan_errors:
        print(f"note: ほかの作業ツリーの記録を数えられなかった（{error}）。番号が重なることがある")
    if judgment_error:
        print(f"note: 番を判定できなかった（{judgment_error}）。合意か完了承認を聞く依頼なら、"
              f"`pdh.py status` で番を確かめてから `pdh.py request cancel {number}` で取り下げて開き直す")
    if unnumbered:
        print(f"note: 本文に番号の無い `Q=…` がある。返し方は `{number}=1` の形で書く（質問のファイルには `{{Q}}=1` と書けば、"
              "open が番号に置き換える）。会話に出す `<request>` では、番号を入れて直す")
    # A question for the first agreement must not go out while the records it rests on are still to be put right.
    if turn and not context.get("agreed") and turn["waiting"] == "agent" and turn["step"] == "PDH-agree-scope":
        print(f"note: 初回合意の前の記録に欠けがある: {turn['missing']}。初回合意を求める依頼なら、先に直して commit する")
    refused = committed(work, f"[{Path(work).name}] 依頼 {number} を開く: {subject}")
    print(f"next: 上の `<request>` を会話に出す。返事を受けたら {ENTRY} close {number} --file <返事のファイル>"
          "（短い返事は引数で渡せる）")
    for line in closing_lines(work, refused):
        print(line)
    return 0


def find(work, number):
    entry = next((entry for entry in load(work) if entry["id"] == number), None)
    if entry is None:
        raise Refused("no-request", f"{number} は {work}/{FILE} に無い。開いている依頼は {ENTRY} show で見る")
    return entry


def change(args, located):
    work = located.work
    with Serial(work):
        entry = find(work, args.id)
        if entry["state"] == "closed":
            raise Refused("closed", f"{args.id} は {entry['closed']} に閉じてある。返事は {ENTRY} show {args.id} で読む")
        if entry["state"] == "cancelled":
            raise Refused("closed", f"{args.id} は取り下げてある。理由は {ENTRY} show {args.id} で読む")
        if args.command == "update":
            return write_update(work, entry, args)
        return write_ending(work, entry, args)


def write_update(work, entry, args):
    number, to = entry["id"], entry["to"]
    if entry["reason"] in ("human-agreement", "approval"):
        raise Refused("reask", f"{ENTRY} cancel {number} で取り下げ、{ENTRY} open で新しい番号を取って聞き直す")
    body, subject = question(number, given(args), args.subject)
    store(work, number, "updated", to, subject, body, f"{to} | {subject}")
    report_change(work, number, "update", "open", to, body, f"更新する: {subject}")
    return 0


def write_ending(work, entry, args):
    number, to = entry["id"], entry["to"]
    body = given(args)
    first = one_line(first_line(body))
    state, verb = ("closed", "閉じる") if args.command == "close" else ("cancelled", "取り下げる")
    store(work, number, state, to, entry["subject"], body, first)
    report_change(work, number, args.command, state, to, first, f"{verb}: {first}")
    if state == "closed":
        print("note: 返事を書くのは agent なので、この記録は人が答えた証明にはならない")
    return 0


def report_change(work, number, action, state, to, body, summary):
    print(f"pdh-request: ticket={Path(work).name} id={number} state={state} to={to}")
    print(tagged(number, action, to, body))
    refused = committed(work, f"[{Path(work).name}] 依頼 {number} を{summary}")
    print("next: 上の `<request>` を会話に出す")
    for line in closing_lines(work, refused):
        print(line)


def shown(args, located):
    work = located.work
    if args.id is None:
        waiting = [entry for entry in load(work) if entry["state"] == "open"]
        print(f"pdh-request: ticket={Path(work).name} open={len(waiting)}")
        for entry in waiting:
            print(f"{entry['id']} | open | {entry['to']} | {entry['subject']}")
        print(f"note: 全文は {ENTRY} show <番号>。閉じた依頼も番号で読める")
        return 0
    entry = find(work, args.id)
    print(f"pdh-request: ticket={Path(work).name} id={entry['id']} state={entry['state']} to={entry['to']}")
    print(f"subject: {entry['subject']}")
    print(f"--- 依頼（{entry['opened']}）---")
    print(entry["body"])
    if entry["answer"] is not None:
        print(f"--- 返事（{entry['closed']}）---")
        print(entry["answer"])
    if entry["state"] == "cancelled":
        print(f"--- 取り下げ（{entry['cancelled']}）---")
        print(entry["cancellation"])
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="pdh.py request", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    opening = commands.add_parser("open", help="次の番号を取り、依頼を記録する")
    opening.add_argument("body", nargs="?", metavar="本文", help="短い依頼の文。長い依頼は --file で渡す")
    opening.add_argument("--to", default=HUMAN, help="宛先。既定は human（人間。依頼者）。例 browser-agent")
    opening.add_argument("--id", metavar="Q<n>", help="記録の最大より大きい番号を指定する")
    updating = commands.add_parser("update", help="開いている依頼の本文と件名を差し替える")
    closing = commands.add_parser("close", help="依頼を閉じ、返事を記録する")
    cancelling = commands.add_parser("cancel", help="依頼を取り下げ、理由を記録する")
    for command in (updating, closing, cancelling):
        command.add_argument("id", metavar="番号")
        command.add_argument("body", nargs="?", metavar="本文", help="短い本文。長いときは --file で渡す")
    for command in (opening, updating):
        command.add_argument("--subject", metavar="件名", help="本文の1行目の代わりに使う件名")
    showing = commands.add_parser("show", help="開いている依頼の一覧か、番号を付けて依頼と返事・取り下げ理由の全文を出す")
    showing.add_argument("id", nargs="?", metavar="番号")
    for command in (opening, updating, closing, cancelling, showing):
        command.add_argument("--ticket-dir", metavar="DIR", help="チケット。既定は status と同じ決め方")
    for command in (opening, updating, closing, cancelling):
        command.add_argument("--file", metavar="FILE", help="本文のファイル。- で標準入力")
    changes = {"update": updating, "close": closing, "cancel": cancelling}
    start = 1 if argv[:1] == ["--"] else 0
    verb = argv[start] if start < len(argv) else None
    if verb in changes:
        command = changes[verb]
        words = argv[start + 1:]
        boundary = words.index("--") if "--" in words else len(words)
        # Protect literals from intermixed parsing's second pass and use Python 3.14's
        # negative-number recognition on older versions. A CLI argument cannot contain NUL.
        escaped = ["\0" + word if index > boundary or re.match(r"-\.?\d", word) else word
                   for index, word in enumerate(words)]
        before_separator = None
        if 0 < boundary == len(words) - 1:
            class BeforeSeparator(str):
                pass

            # Track the token without changing how argparse classifies it.
            before_separator = BeforeSeparator(escaped[-2])
            escaped[-2] = before_separator
        args, extras = command.parse_known_intermixed_args(escaped)
        # A trailing separator is extra when an option follows the supplied body.
        if not extras and before_separator is not None and args.body is not None and args.body is not before_separator:
            extras = ["--"]
        if extras:
            parser.error("unrecognized arguments: " + " ".join(word.removeprefix("\0") for word in extras))
        for key, value in vars(args).items():
            if value is not None:
                setattr(args, key, value.removeprefix("\0"))
        args.command = verb
    else:
        args = parser.parse_args(argv)
    name = "none"
    try:
        located = pdh_status.locate(args.ticket_dir)
        code = pdh_status.unlocated(located, "pdh-request")
        if code is not None:
            return code
        name = Path(located.work).name
        if located.elsewhere:
            # The record lies in the worktree that holds the started ticket: the same command is run there.
            forwarded, skip = [], False
            for index, item in enumerate(argv):
                if skip:
                    skip = False
                elif item == "--ticket-dir":
                    skip = True
                elif not item.startswith("--ticket-dir="):
                    following_file = index > 0 and argv[index - 1] == "--file" and item != "-"
                    forwarded.append(str(Path(item).resolve()) if following_file else item)
            return pdh_status.elsewhere(located, "request", forwarded)
        return {"open": opened, "update": change, "close": change, "cancel": change, "show": shown}[args.command](args, located)
    except Refused as refused:
        number = getattr(args, "id", None) or "none"
        if refused.word == "bad-id" and not re.fullmatch(REQUEST_ID, number):
            number = "none"
        print(f"pdh-request: ticket={name} id={number} state=none error={refused.word}")
        print(f"detail: {refused.detail}")
        return FAILED
    except pdh_status.Failed as failed:
        print(f"pdh-request: ticket={name} id=none state=none error={failed.word}")
        print(f"detail: {failed.detail}")
        return FAILED
    except OSError as error:
        print(f"pdh-request: ticket={name} id=none state=none error=internal")
        print(f"detail: {pdh_status.one_line(error)}")
        return FAILED
