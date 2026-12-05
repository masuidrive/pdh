#!/usr/bin/env python3
"""Stop hook for Claude Code and Codex CLI: keep the agent going while the next move is its own.

Reads the engine's Stop input on stdin and asks `pdh.py status` whose turn it is.
Printing nothing lets the agent stop; printing {"decision": "block", "reason": ...}
makes the engine continue with the reason as the next instruction. Both engines
accept that same output, and both pass `session_id` and `last_assistant_message`,
so the two need no separate code path here. Only the transcript they point to
differs: `shell_commands` reads both forms.

Every failure of the hook itself lets the agent stop: a broken hook must never
hold a conversation.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

LIMIT = 3  # blocks on the agent's turn in one chain; the next stop is let through
# A stop this soon after a block continues its chain, whatever `stop_hook_active` says: a loop
# of blocks that the engine does not announce turns faster than this.
CHAIN_WINDOW = 10 * 60  # seconds
# Blocks that wait for a worker are not counted, since one `worker wait` is 150 seconds and a
# worker runs for many of them. A worker that never ends must not hold the conversation forever.
WAIT_LIMIT = 2 * 60 * 60  # seconds since the chain began to wait
STATUS_TIMEOUT = 20  # seconds
STALE = 24 * 60 * 60  # seconds before a counter left by a killed session is removed
AGENT_TURN, HUMAN_TURN, WORKER_WAIT, SEVERAL_TICKETS = 0, 10, 11, 13  # `pdh.py status` exit codes
WORKER_MARK = "PDH_WORKER"  # set by `pdh.py worker` in the environment of the CLI it starts
SWITCH = "PDH_STOP_HOOK"  # `off` in the environment of a run that asks its questions elsewhere: the coding-bot
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.M | re.S)
SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", re.S)
OPENED = re.compile(r"<request(?=[\s>])([^>]*)>((?:(?!<request[\s>]).)*?)</request\s*>", re.S)
CLOSED = re.compile(r"<request-close(?=[\s>])([^>]*)>")
ID = re.compile(r'\bid="([^"]+)"')
# What a session runs when it works on a ticket: `pdh.py`, or the start and the close of one.
PDH_COMMAND = re.compile(r"(?<![\w.-])pdh\.py\b|\bticket\.sh[\s\"',\\]+(?:start|close)\b")
TICKET_NAME = r"[0-9]{6}-[0-9]{6}-[a-z0-9]+(?:-[a-z0-9]+)*"
# Where a command names the ticket it works on: the argument of `ticket.sh start`, and the last part of
# `--ticket-dir`. A name anywhere else in the command, such as in the text it writes, is not a choice.
NAMED = re.compile(r"\bticket\.sh[\s\"',\\]+start[\s\"',\\]+(" + TICKET_NAME + r")(?![\w/.-])"
                   r"|--ticket-dir[=\s\"',\\]+(?:[^\s\"',;&|]*/)?(" + TICKET_NAME + r")/?(?![\w/.-])")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1[^\n]*\n.*?(?:^\t*\2[ \t]*$|\Z)", re.M | re.S)
CHANGED = re.compile(r"(?:^|[;&|(]|\s)cd[ \t]+[\"']?(/[^\s\"';&|)]*)", re.M)  # an absolute directory that a command enters
ASSIGNED = re.compile(r"(?<![\w$])([A-Za-z_]\w*)=([\"']?)([^\s\"';&|]+)\2(?=[\s;&|]|$)")
# Where a command writes into a ticket's directory: the target of a redirection or of `tee`, and a file that a patch adds or
# updates (Codex CLI's apply_patch). Reading a ticket's files, or text that names one, is not writing into it.
WROTE = re.compile(r"(?:>|\btee(?:[ \t]+-a)?)[ \t]*[\"']?(?:[^\s\"';&|<>]*/)?tickets/(" + TICKET_NAME + r")/")
PATCHED = re.compile(r"\*\*\* (?:Add|Update) File: (?:[^\s\"'\\]*/)?tickets/(" + TICKET_NAME + r")/")
EDITORS = ("Write", "Edit", "MultiEdit", "NotebookEdit")  # Claude Code's tools that write a file
CLOSING = re.compile(r"\bticket\.sh[\s\"',\\]+close\b")
CLOSE = "./ticket.sh close"  # stands for the ticket that the session closed, whichever it was
CODEX_CALLS = ("function_call", "custom_tool_call", "local_shell_call")
CODEX_SHELL = re.compile(r"shell|exec")  # shell, shell_command, exec_command, exec; not apply_patch or send_message
CANDIDATE = re.compile(r"^candidate: (\S+)(?: worktree=(.+))?$", re.M)


def open_requests(message):
    """The ids of the <request> blocks in the reply that still wait for an answer.

    A request counts with an id, a closing tag and a body, outside of code: a reply that only
    names the tag, or quotes how to write one, asks nobody.
    """
    prose = SPAN.sub("\0", FENCE.sub("\0", message))
    closed = {match[1] for attrs in CLOSED.findall(prose) if (match := ID.search(attrs))}
    return {match[1] for attrs, body in OPENED.findall(prose)
            if (match := ID.search(attrs)) and body.strip() and match[1] not in closed}


RECORDED = re.compile(r"^## (Q[1-9][0-9]*) (open|closed) \| ", re.M)  # the headings `pdh.py request` writes into requests.md


def product_root(event):
    cwd = event.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and os.path.isdir(cwd) else Path.cwd()
    return next((base for base in (start, *start.parents) if (base / "pdh/scripts/pdh.py").is_file()),
                Path(__file__).resolve().parents[2])


def record_root(event, output):
    """The checkout that holds the ticket's records: a status that was run in the worktree of the started ticket says so."""
    moved = MOVED.search(output)
    return Path(moved[1]) if moved else product_root(event)


def recorded_requests(root, output):
    """The requests that the ticket's record holds open, or None when this checkout has no such ticket to record into."""
    ticket = re.match(r"pdh-status: ticket=(\S+)", output)
    directory = root / "tickets" / ticket[1] if ticket else None
    if directory is None or not directory.is_dir():
        return None
    try:
        text = (directory / "requests.md").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return set()
    state = {}
    for number, mark in RECORDED.findall(text):
        state[number] = mark
    return {number for number, mark in state.items() if mark == "open"}


REPORTED = re.compile(r"<report(?=\s)[^>]*>")
FINISHED = re.compile(r'\bfinished="([^"]+)"')
NUMBER = re.compile(r'\bn="([0-9]+)"')
ASKED = re.compile(r"^asked: (open|none)\b", re.M)  # what `status` says the record holds of the human's turn
MOVED = re.compile(r"^moved-worktree: (.+)$", re.M)  # `status` names the worktree of the started ticket where it ran


def assistant_texts(transcript):
    """What the agent wrote to the conversation, as far as the transcript names a report."""
    if not isinstance(transcript, str) or not transcript:
        return
    try:
        with open(transcript, "rb") as lines:
            for line in lines:
                if b"<report" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(entry, dict):
                    continue
                payload = entry.get("payload")
                if isinstance(payload, dict):
                    # Codex CLI: a message sent to the user in the middle of a turn is a call of its message tool
                    # and an event, not a message of the assistant.
                    if payload.get("type") == "function_call" and str(payload.get("name", "")).startswith("send_message_to_user"):
                        try:
                            sent = json.loads(payload.get("arguments") or "{}")
                        except (TypeError, ValueError):
                            sent = {}
                        if isinstance(sent, dict) and isinstance(sent.get("message"), str):
                            yield sent["message"]
                        continue
                    item = payload.get("item")
                    if isinstance(item, dict) and item.get("type") == "AgentMessage":
                        for block in item.get("content") if isinstance(item.get("content"), list) else ():
                            if isinstance(block, dict) and isinstance(block.get("text"), str):
                                yield block["text"]
                        continue
                message = entry.get("message") if entry.get("type") == "assistant" else payload
                if not isinstance(message, dict) or (entry.get("type") != "assistant" and message.get("role") != "assistant"):
                    continue
                for block in message.get("content") if isinstance(message.get("content"), list) else ():
                    if isinstance(block, dict) and isinstance(block.get("text"), str):
                        yield block["text"]
    except OSError:
        return


def unreported(event, root, asking=False, ticket=None):
    """The reports that `pdh.py next` returned and the conversation does not show, as the reason to hold; else None.

    `next` leaves them in the ticket's uncommitted tmp/, in the checkout where it ran. Each has a number, which the
    report carries, so that leaving the same step twice makes two reports. Held once: the second stop lets them go.
    """
    texts = None
    reasons = []
    for path in ([root / "tickets" / ticket / "tmp/pdh-reports.json"] if ticket else []):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            pending = [entry for entry in state.get("pending", []) if isinstance(entry, dict) and entry.get("text")]
        except (OSError, ValueError, AttributeError):
            continue
        if not pending:
            continue
        if texts is None:
            message = event.get("last_assistant_message")
            texts = [*assistant_texts(event.get("transcript_path")), message if isinstance(message, str) else ""]
            tags = [tag for text in texts for tag in REPORTED.findall(SPAN.sub("\0", FENCE.sub("\0", text)))]
            shown = {(number[1] if (number := NUMBER.search(tag)) else None, name[1])
                     for tag in tags if (name := FINISHED.search(tag))}
        left = [] if state.get("held") else [
            entry for entry in pending
            if (str(entry["n"]) if "n" in entry else None, entry.get("finished")) not in shown]
        state["pending"], state["held"] = left, bool(left)
        try:
            path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError:
            continue  # without the mark this would hold at every stop
        reasons += [str(entry["text"]) for entry in left]
    if not reasons:
        return None
    return ("PDH: ステップが変わったことを、まだ人に伝えていません。次の `<report>` を、タグの `n=` も含めてそのまま会話に出してから"
            "続けてください（複数あれば、まとめて出します）。"
            + ("人への質問が返答の最後に来るように、`<report>` を先に、`<request>` を最後に書いてください。" if asking else "")
            + "\n\n" + "\n\n".join(reasons))


def shell_commands(entry):
    """The shell commands that one transcript line records the agent as running."""
    if not isinstance(entry, dict):
        return
    if entry.get("type") == "assistant":  # Claude Code
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Bash":
                command = block.get("input")
                yield str(command.get("command", "")) if isinstance(command, dict) else ""
    elif entry.get("type") == "response_item":  # Codex CLI
        item = entry.get("payload")
        if isinstance(item, dict) and item.get("type") in CODEX_CALLS and (
                item["type"] == "local_shell_call" or CODEX_SHELL.search(str(item.get("name")))):
            try:
                arguments = json.loads(item.get("arguments") or "null")
            except (TypeError, ValueError):
                arguments = None
            # The command of exec_command and shell, decoded, so that a here-document in it keeps its lines.
            command = arguments.get("cmd", arguments.get("command")) if isinstance(arguments, dict) else None
            if isinstance(command, list):
                command = " ".join(map(str, command))
            if isinstance(command, str) and isinstance(arguments.get("workdir"), str):
                command = f"cd {arguments['workdir']} && {command}"
            yield command if isinstance(command, str) else \
                " ".join(str(item[key]) for key in ("arguments", "input", "action") if key in item)


def edits(entry):
    """What one transcript line records the agent as writing with a tool other than the shell, in the form of a patch."""
    if entry.get("type") == "assistant":  # Claude Code
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in EDITORS \
                    and isinstance(block.get("input"), dict):
                yield f"*** Update File: {block['input'].get('file_path') or block['input'].get('notebook_path')}"
    elif entry.get("type") == "response_item" and isinstance(entry.get("payload"), dict) \
            and entry["payload"].get("name") == "apply_patch":  # Codex CLI
        yield str(entry["payload"].get("input") or entry["payload"].get("arguments") or "")


def words(command):
    """The command without the bodies of its here-documents, which are text it writes, and with each variable set in
    the same command, as in `T=tickets/<name> && pdh.py status --ticket-dir $T`, replaced by its value."""
    head = HEREDOC.sub(lambda match: match[0].split("\n", 1)[0] + "\n", command)
    values = {name: value for name, _, value in ASSIGNED.findall(head)}
    return re.sub(r"\$\{?([A-Za-z_]\w*)\}?", lambda match: values.get(match[1], match[0]), head)


def named_tickets(command):
    """The tickets that one PDH command names as the one it works on, CLOSE for a close, and the directories it enters
    by their absolute paths: a worktree that `status` names among its candidates is the ticket started there."""
    head = words(command)
    return ({first or second for first, second in NAMED.findall(head)} | {os.path.realpath(place) for place in CHANGED.findall(head)}
            | ({CLOSE} if CLOSING.search(head) else set()))


def session_tickets(transcript):
    """Tickets that this session touched; None when it ran no PDH command.

    A PDH command touches the ticket it names as the one it works on, and the close of one touches the session's own
    ticket, whichever it was. Any command or editing tool touches the tickets whose files it writes. A transcript that
    is absent or cannot be read tells nothing, and the session is taken to have run one: an empty set. Only lines that
    name a command or a ticket are parsed, so a transcript of a gigabyte takes a few seconds.
    """
    names, wrote = None, set()
    if not isinstance(transcript, str) or not transcript:
        return set()
    try:
        with open(transcript, "rb") as lines:
            for line in lines:
                if b"pdh.py" not in line and b"ticket.sh" not in line and b"tickets/" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue  # cut short while the engine was writing it
                if not isinstance(entry, dict):
                    continue
                for command in shell_commands(entry):
                    if PDH_COMMAND.search(command):
                        names = (names or set()) | named_tickets(command)
                    wrote |= set(WROTE.findall(words(command))) | set(PATCHED.findall(command))
                for patch in edits(entry):
                    wrote |= set(PATCHED.findall(patch))
    except OSError:
        return set()
    return names if names is None else names | wrote


def touched(names, work=None, place=None):
    """Whether the session touched the ticket `work` (by its name, or by the worktree `place` it entered); without one,
    whether it touched any ticket at all. A directory that it only entered is not a ticket it touched."""
    if work is None:
        return any(not os.path.isabs(name) for name in names)
    return Path(work).name in names or bool(place) and os.path.realpath(place) in names


def linked():
    """Whether the checkout that `status` examines links to its ticket: then `status` reports that ticket and not one it
    found by looking through tickets/."""
    link = Path(__file__).resolve().parents[2] / "current-ticket"
    return link.is_symlink() and link.resolve().is_dir()


def counter_path(session):
    """Per-user file that holds how many times this session's current chain was blocked."""
    if not isinstance(session, str) or not session:
        return None
    directory = Path(tempfile.gettempdir()) / f"pdh-stop-hook-{os.getuid()}"
    try:
        directory.mkdir(mode=0o700, exist_ok=True)
        if directory.is_symlink() or directory.lstat().st_uid != os.getuid():
            return None
        now = time.time()
        for old in directory.iterdir():
            if now - old.lstat().st_mtime > STALE:
                old.unlink(missing_ok=True)
    except OSError:
        return None
    return directory / hashlib.sha256(session.encode()).hexdigest()


def forget(path):
    if path is not None:
        path.unlink(missing_ok=True)


def chain(path, active):
    """What the chain of blocks that this stop continues has done so far: {} when the stop
    starts a new chain, None when the chain cannot be counted."""
    try:
        recent = time.time() - path.stat().st_mtime <= CHAIN_WINDOW
    except (AttributeError, OSError):
        # No session id, an unwritable directory, or another hook that continued the turn.
        return None if active else {}
    if not active and not recent:
        return {}
    try:
        state = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(state, dict) or not isinstance(state.get("blocked", 0), int) \
            or not isinstance(state.get("waiting", 0), (int, float)):
        return None
    return state


def status(cwd, *arguments, script=None):
    script = script or Path(__file__).resolve().parent / "pdh.py"
    if not script.is_file():
        return None, ""
    try:
        # Its own session, so that a status that takes too long is stopped together with what it started
        # (the gate it runs holds the ticket's lock until it ends).
        process = subprocess.Popen(
            [sys.executable, str(script), "status", *arguments], cwd=cwd, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True,
        )
    except OSError:
        return None, ""
    try:
        output = process.communicate(timeout=STATUS_TIMEOUT)[0]
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            process.kill()
        process.communicate()
        return None, ""
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return process.returncode, output.strip()


def chosen(output, names, cwd):
    """The status of the one candidate that this session touched, when `status` could not choose, and the worktree it
    was asked in (None when it was asked here). No status when the session touched other tickets and none of these."""
    mine = [match for match in CANDIDATE.finditer(output) if touched(names, *match.groups())]
    if not mine and touched(names):
        return None, output, None
    if len(mine) != 1:
        return SEVERAL_TICKETS, output, None
    work, place = mine[0].groups()
    if place:
        # `pdh.py` examines the checkout it lies in, so the worktree's own copy is asked.
        code, output = status(place, script=Path(place) / "pdh/scripts/pdh.py")
        where = f"その worktree {place} で"
    else:
        code, output = status(cwd, "--ticket-dir", work)
        where = "`--ticket-dir` を付けて"
    return code, (f"{output}\nnote: 閉じていないチケットが複数あるので、この会話のコマンドが指定したか書き込んだ {work} を"
                  f"{where}調べた。next: のコマンドも同じ場所・同じ指定で実行する"), (Path(place) if place else None)


def decide(event):
    """Return the reason to keep going, or None to let the agent stop."""
    # 1. Subagents answer to the agent that started them, not to the ticket. So does a worker
    #    that `pdh.py worker` started: it runs the same CLI in the same product, and holding it
    #    would have it wait for its own end.
    #    A run that switched the hook off is left alone as well.
    if event.get("agent_id") or event.get("hook_event_name") == "SubagentStop" or os.environ.get(WORKER_MARK) \
            or os.environ.get(SWITCH) == "off":
        return None
    path = counter_path(event.get("session_id"))
    # 3. A conversation about something else is not held for a ticket it never touched.
    names = session_tickets(event.get("transcript_path"))
    if names is None:
        forget(path)
        return None
    # 2. The reply is waiting for somebody's answer. Whether the record knows the request is asked below.
    message = event.get("last_assistant_message")
    asked = open_requests(message) if isinstance(message, str) else set()
    # 4. Without a count, only the engine's word ends a chain of blocks. An engine that gives
    #    neither would be held at every stop.
    state = chain(path, event.get("stop_hook_active"))
    if state is None or (path is None and "stop_hook_active" not in event):
        forget(path)
        return None

    def hold(reason):
        # Every hold leaves the state, so that the stop after it is still counted as part of the chain.
        try:
            path.write_text(json.dumps(state))
        except (AttributeError, OSError):
            pass  # The next stop of this chain cannot read the count and is let through.
        return reason

    # 5. Only an answer in the agreed form holds the agent.
    cwd = event.get("cwd")
    cwd = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None
    code, output = status(cwd)
    place = None
    if code == SEVERAL_TICKETS and names:
        code, output, place = chosen(output, names, cwd)
    elif code in (AGENT_TURN, HUMAN_TURN, WORKER_WAIT) and touched(names) and not linked():
        # `status` found its ticket by looking through tickets/: a ticket left before its agreement, say, or the one
        # left open after this session closed its own. It is not this session's unless the session touched it.
        found, moved = re.match(r"pdh-status: ticket=(\S+)", output), MOVED.search(output)
        if not (found and touched(names, found[1], moved and moved[1])):
            forget(path)
            return None
    if code == SEVERAL_TICKETS and output.startswith("pdh-status:"):
        # Neither `status` nor this session's commands choose a ticket: asked once in the session which one it works on,
        # whatever the chain. A ticket named by a command from then on is examined by `chosen` at the next stop.
        picked = path.with_name(path.name + ".picked") if path is not None else None
        try:
            if picked is None or picked.exists():
                if picked is not None:
                    picked.touch()  # kept while the session goes on, apart from the counter of the chain
                forget(path)
                return None
            picked.write_text("")
        except OSError:
            forget(path)
            return None
        return hold("PDH: 閉じていないチケットが複数あり、この会話がどのチケットの作業をしているかを決められません。"
                    f"`pdh.py status` の出力:\n\n{output}\n\n"
                    "チケットの作業をしているなら、上の `next:` のとおりに作業中のチケットを指定して `pdh.py status` を実行し、"
                    "どのチケットかを示してください（worktree= があるチケットは、その worktree で実行します）。"
                    "次に返答を終えるときから、そのチケットを調べます。"
                    "チケットの作業でなければ、このまま返答を終えてかまいません（この会話でこの確認をするのは1回だけです）。")
    if code not in (AGENT_TURN, HUMAN_TURN, WORKER_WAIT) or not output.startswith("pdh-status:"):
        forget(path)
        return None
    # A step that changed is told to the human, whoever's turn it is: held once, apart from the counts below.
    # `next` ran in the original checkout before `./ticket.sh start` and runs in the worktree after it: both are asked.
    # The worktree where the status was asked holds the records, whether the hook or `status` itself went there.
    root = place or record_root(event, output)
    roots = list(dict.fromkeys((root, product_root(event))))
    # Only the ticket that the status is about: what another ticket or a broken-off conversation left is not this one's to say.
    about = re.match(r"pdh-status: ticket=(\S+)", output)
    reports = [found for found in (unreported(event, where, bool(asked), about[1] if about else None) for where in roots) if found]
    report = reports[0] + "".join("\n\n" + more.split("\n\n", 1)[1] for more in reports[1:]) if reports else None
    if report:
        return hold(report)
    told = ASKED.search(output)
    told = told[1] if told else None
    if code == HUMAN_TURN and told == "open":
        # The record says that the human is asked and has not answered: there is nothing more to put before stopping.
        forget(path)
        return None
    if asked:
        # The reply asks somebody. With the request in the ticket's record the next conversation can read it,
        # so a request the record does not hold is sent back once to be recorded.
        recorded = recorded_requests(root, output)
        if recorded is None or asked & recorded:
            forget(path)
            return None
        if not state.get("unrecorded"):
            state["unrecorded"] = True
            return hold("PDH: この返答の `<request>` の番号（" + "、".join(sorted(asked)) + "）は、チケットの記録に開いている依頼としてありません。"
                        "`python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で番号を取り、返された `<request>` を"
                        "会話に出してください。記録に残すと、次の会話でも質問と返事を読めます。")
        # Asked for once and not recorded: the request does not count, and the turn is judged as without it.
    now = time.time()
    if code == HUMAN_TURN:
        # 6. The human's turn, and nobody was asked: said once, then the stop is let through.
        if state.get("asked"):
            forget(path)
            return None
        state["asked"] = True
        title = "止まる前に、人に聞くことを書いてください"
        advice = ("次は人の番ですが、この返答には閉じていない `<request>` がありません。"
                  "上の `next:` が求める人の返事を、`python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で番号を取り、"
                  "返された `<request>` を会話に出して聞いてから止まってください。返事を受けたら `pdh.py request close <番号>` で残します。")
    elif code == WORKER_WAIT:
        # 7. Waiting for a worker is limited by time, not by the count.
        if now - state.setdefault("waiting", now) > WAIT_LIMIT:
            forget(path)
            return None
        title = "まだ止まれません（worker の終了待ち）"
        advice = ("worker の終了を待っています。worker が終わるまで待ち、結果を受け取ってから続けてください。"
                  "待つあいだに人の判断が要ることは `pdh.py request open` で聞いてください。")
    else:
        # 8. The agent's own turn, at most LIMIT times in a row.
        blocked = state.get("blocked", 0)
        if blocked >= LIMIT:
            forget(path)
            return None
        state["blocked"] = blocked + 1
        title = f"まだ止まれません（{blocked + 1}/{LIMIT} 回目）"
        advice = ("次は agent の番です。この製品で返答を終えてよいのは、`status` が人の番を返したときだけです。"
                  "聞かれたことに答えたうえで、上の `next:` の作業を続けてください。続けるべきでない・続けられないなら、黙って終えず、"
                  "`python3 pdh/scripts/pdh.py request open` で人に聞きます（人の番になり、返答を終えられます）。")
        if blocked + 1 == LIMIT:
            advice += "これ以上は止めません。続けないなら、`pdh.py request open` で理由を人に伝えてください。"
    if code != WORKER_WAIT:
        state.pop("waiting", None)  # the next wait starts its own clock
    return hold(f"PDH: {title}。`pdh.py status` の出力:\n\n{output}\n\n{advice}")


def main():
    try:
        event = json.load(sys.stdin)
        reason = decide(event) if isinstance(event, dict) else None
    except Exception:  # noqa: BLE001 - see the module docstring
        reason = None
    if reason:
        json.dump({"decision": "block", "reason": reason}, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
