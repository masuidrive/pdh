"""Keep what somebody was asked and what came back in the ticket, so that the next conversation can read it.

`request open` gives the next number and stores the question; `request close` stores the answer;
`request show` reads them back. The text is kept as written, line breaks included, in the
ticket's requests.md. progress.md gets one line for each opening and closing.

The answer is written by the agent. The record does not prove that a human gave it.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

import pdh
import pdh_status

FILE = "requests.md"
ENTRY = "python3 pdh/scripts/pdh.py request"
HUMAN = "human"
# One heading for each opening and each closing; the text below it is indented by four spaces, so that
# nothing in a question or an answer can be read as a heading or as a record line.
HEADING = re.compile(r"^## (Q[1-9][0-9]*) (open|closed) \| ([^|]*) \| ([^|]*) \| (.*)$")
INDENT = "    "
FAILED = 2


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
                                 "reason": reason or None,
                                 "state": "open", "answer": None, "closed": None}
            elif number in found:
                found[number].update(state="closed", answer=text, closed=moment, closed_at=at or None)
        elif text is not None:
            text.append(line[len(INDENT):] if line.startswith(INDENT) else line.strip())
    for entry in found.values():
        for key in ("body", "answer"):
            if entry[key] is not None:
                entry[key] = "\n".join(entry[key]).rstrip("\n")
    return list(found.values())


def one_line(text):
    """A subject for a heading and for progress.md: one line without the character that separates fields."""
    return " ".join(str(text).replace("|", "／").split())


def append(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    before = path.read_text(encoding="utf-8") if path.exists() else ""
    path.write_text(before + ("" if not before or before.endswith("\n") else "\n") + text, encoding="utf-8")


def store(work, number, state, to, subject, text, progress, reason=None):
    moment = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if reason:
        # What the records were waiting for when the human was asked. `status` goes by it; the agent does not write it.
        moment += "#" + reason
    if state == "closed":
        # The commit at which it was closed: `status` tells from it whether anything else changed since the answer.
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


def given(args, name):
    """The text of a question or an answer: a file, standard input, or the one argument."""
    if args.file is not None:
        try:
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise Refused("no-text", f"--file を読めない: {args.file}: {error}") from None
    else:
        text = getattr(args, name) or ""
    text = text.replace("\r\n", "\n").strip("\n")
    if not text.strip():
        raise Refused("no-text", "本文が空。--file <ファイル>（- で標準入力）か、引数で渡す")
    return text


def tagged(number, to, body):
    """The question as it goes into the conversation."""
    attribute = "" if to == HUMAN else f' to="{to}"'
    lead = "" if body.startswith(f"{number}. ") else f"{number}. "
    return f'<request id="{number}"{attribute}>\n{lead}{body}\n</request>'


class Serial:
    """One opening or closing at a time: the number is taken, the files are written and committed under the ticket's lock."""

    def __init__(self, work):
        import pdh_worker
        self.lock = pdh_worker.Locked(Path(pdh.git("rev-parse", "--absolute-git-dir").decode().strip()),
                                      pdh.ROOT / work / "workers.json")

    def __enter__(self):
        self.lock.__enter__()

    def __exit__(self, *details):
        self.lock.__exit__(*details)


def opened(args, located):
    work = located.work
    body = given(args, "subject")
    with Serial(work):
        return write_opening(args, located, body)


def write_opening(args, located, body):
    work = located.work
    first = next(line for line in body.split("\n") if line.strip())
    subject = one_line(args.subject if args.file is not None and args.subject else re.sub(r"^Q[0-9]+\.\s*", "", first))
    recorded = load(work)
    numbers = [int(entry["id"][1:]) for entry in recorded]
    number = f"Q{max(numbers, default=0) + 1}"
    unnumbered = re.search(r"(?<![A-Za-z0-9{])Q=[0-9]", body)  # a choice written before the number was known
    to = one_line(args.to)
    turn, context = None, {}
    if to == HUMAN:
        try:
            turn = pdh_status.judge(located, [], context)
        except Exception:  # the question is recorded even when the ticket cannot be judged
            turn = None
    reason = turn["key"] if turn and turn["waiting"] == "human" else "question" if to == HUMAN else None
    if reason == "human-agreement":
        changed = pdh_status.brief_diff_lines(work)
        missing = [line for line in changed if line not in body]
        if missing and not any(all(line.replace("{Q}", entry["id"]) in entry["body"] for line in changed)
                               for entry in recorded if entry["to"] == HUMAN):
            detail = "\ndetail: ".join(["合意の依頼に次の Brief の差分の行を足す", *missing])
            raise Refused("brief-diff", detail)
    body, subject = body.replace("{Q}", number), subject.replace("{Q}", number)
    store(work, number, "open", to, subject, body, f"{to} | {subject}", reason)
    print(f"pdh-request: ticket={Path(work).name} id={number} state=open to={to}")
    print(tagged(number, to, body))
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


def closed(args, located):
    work = located.work
    with Serial(work):
        return write_closing(args, work)


def write_closing(args, work):
    entry = find(work, args.id)
    if entry["state"] == "closed":
        raise Refused("closed", f"{args.id} は {entry['closed']} に閉じてある。返事は {ENTRY} show {args.id} で読む")
    answer = given(args, "answer")
    first = one_line(next(line for line in answer.split("\n") if line.strip()))
    store(work, args.id, "closed", entry["to"], entry["subject"], answer, first)
    print(f"pdh-request: ticket={Path(work).name} id={args.id} state=closed to={entry['to']}")
    print(f'<request-close id="{args.id}">\n{first}\n</request-close>')
    refused = committed(work, f"[{Path(work).name}] 依頼 {args.id} を閉じる: {first}")
    print("next: 上の `<request-close>` を会話に出す")
    for line in closing_lines(work, refused):
        print(line)
    print("note: 返事を書くのは agent なので、この記録は人が答えた証明にはならない")
    return 0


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
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="pdh.py request", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    opening = commands.add_parser("open", help="次の番号を取り、依頼を記録する")
    opening.add_argument("subject", nargs="?", help="短い依頼の文。長い依頼は --file で渡す")
    opening.add_argument("--subject", dest="subject_option", metavar="件名", help="--file の本文の1行目の代わりに使う件名")
    opening.add_argument("--to", default=HUMAN, help="宛先。既定は human（人間。依頼者）。例 browser-agent")
    closing = commands.add_parser("close", help="依頼を閉じ、返事か、要らなくなった理由を記録する")
    closing.add_argument("id", metavar="番号")
    closing.add_argument("answer", nargs="?", help="短い返事。長い返事は --file で渡す")
    showing = commands.add_parser("show", help="開いている依頼の一覧か、番号を付けて依頼と返事の全文を出す")
    showing.add_argument("id", nargs="?", metavar="番号")
    for command in (opening, closing, showing):
        command.add_argument("--ticket-dir", metavar="DIR", help="チケット。既定は status と同じ決め方")
    for command in (opening, closing):
        command.add_argument("--file", metavar="FILE", help="本文のファイル。- で標準入力")
    args = parser.parse_args(argv)
    if args.command == "open" and args.file is not None:
        args.subject = args.subject_option or args.subject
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
        return {"open": opened, "close": closed, "show": shown}[args.command](args, located)
    except Refused as refused:
        number = getattr(args, "id", None) or "none"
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
