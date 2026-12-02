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
TICKET_NAME = re.compile(r"[0-9]{6}-[0-9]{6}-[a-z0-9]+(?:-[a-z0-9]+)*")
CODEX_CALLS = ("function_call", "custom_tool_call", "local_shell_call")
CODEX_SHELL = re.compile(r"shell|exec")  # shell, shell_command, exec_command, exec; not apply_patch or send_message
CANDIDATE = re.compile(r"^candidate: (\S+)(?: worktree=(.+))?$", re.M)


def open_request(message):
    """True when the reply still waits for an answer to one of its <request> blocks.

    A request counts with an id, a closing tag and a body, outside of code: a reply that only
    names the tag, or quotes how to write one, asks nobody.
    """
    prose = SPAN.sub("\0", FENCE.sub("\0", message))
    closed = {match[1] for attrs in CLOSED.findall(prose) if (match := ID.search(attrs))}
    for attrs, body in OPENED.findall(prose):
        match = ID.search(attrs)
        if match and body.strip() and match[1] not in closed:
            return True
    return False


REPORTED = re.compile(r'<report(?=\s)[^>]*\bfinished="([^"]+)"')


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
                message = entry.get("message") if entry.get("type") == "assistant" else entry.get("payload")
                if not isinstance(message, dict) or (entry.get("type") != "assistant" and message.get("role") != "assistant"):
                    continue
                for block in message.get("content") if isinstance(message.get("content"), list) else ():
                    if isinstance(block, dict) and isinstance(block.get("text"), str):
                        yield block["text"]
    except OSError:
        return


def unreported(event):
    """The reports that `pdh.py next` returned and the conversation does not show, as the reason to hold; else None.

    `next` leaves them in the ticket's uncommitted tmp/. Held once: the second stop lets them go.
    """
    cwd = event.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and os.path.isdir(cwd) else Path.cwd()
    root = next((base for base in (start, *start.parents) if (base / "pdh/scripts/pdh.py").is_file()),
                Path(__file__).resolve().parents[2])
    texts = None
    reasons = []
    for path in sorted(root.glob("tickets/*/tmp/pdh-reports.json")):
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
            shown = {name for text in texts for name in REPORTED.findall(SPAN.sub("\0", FENCE.sub("\0", text)))}
        left = [] if state.get("held") else [entry for entry in pending if entry.get("finished") not in shown]
        state["pending"], state["held"] = left, bool(left)
        try:
            path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError:
            continue  # without the mark this would hold at every stop
        reasons += [str(entry["text"]) for entry in left]
    if not reasons:
        return None
    return ("PDH: ステップが変わったことを、まだ人に伝えていません。次の `<report>` を会話に出してから続けてください"
            "（複数あれば、まとめて出します）。\n\n" + "\n\n".join(reasons))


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
            yield " ".join(str(item[key]) for key in ("arguments", "input", "action") if key in item)


def session_tickets(transcript):
    """Ticket names in the PDH commands this session ran; None when it ran none.

    A transcript that is absent or cannot be read tells nothing, and the session is taken to
    have run one: an empty set. Only lines that name a command are parsed, so a transcript of
    a gigabyte takes about a second.
    """
    names = None
    if not isinstance(transcript, str) or not transcript:
        return set()
    try:
        with open(transcript, "rb") as lines:
            for line in lines:
                if b"pdh.py" not in line and b"ticket.sh" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue  # cut short while the engine was writing it
                for command in shell_commands(entry):
                    if PDH_COMMAND.search(command):
                        names = (names or set()) | set(TICKET_NAME.findall(command))
    except OSError:
        return set()
    return names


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
        result = subprocess.run(
            [sys.executable, str(script), "status", *arguments], cwd=cwd, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            timeout=STATUS_TIMEOUT, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return result.returncode, result.stdout.strip()


def chosen(output, names, cwd):
    """The status of the one candidate that this session's commands name, when `status` could not choose."""
    touched = [match for match in CANDIDATE.finditer(output) if Path(match[1]).name in names]
    if len(touched) != 1:
        return SEVERAL_TICKETS, output
    work, place = touched[0].groups()
    if place:
        # `pdh.py` examines the checkout it lies in, so the worktree's own copy is asked.
        code, output = status(place, script=Path(place) / "pdh/scripts/pdh.py")
        where = f"その worktree {place} で"
    else:
        code, output = status(cwd, "--ticket-dir", work)
        where = "`--ticket-dir` を付けて"
    return code, (f"{output}\nnote: 閉じていないチケットが複数あるので、この会話が実行したコマンドにある {work} を"
                  f"{where}調べた。next: のコマンドも同じ場所・同じ指定で実行する")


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
    # A step that changed is told to the human, whoever's turn it is: held once, apart from the counts below.
    report = unreported(event)
    if report:
        return report
    # 2. The reply is waiting for somebody's answer.
    message = event.get("last_assistant_message")
    if isinstance(message, str) and open_request(message):
        forget(path)
        return None
    # 4. Without a count, only the engine's word ends a chain of blocks. An engine that gives
    #    neither would be held at every stop.
    state = chain(path, event.get("stop_hook_active"))
    if state is None or (path is None and "stop_hook_active" not in event):
        forget(path)
        return None
    # 5. Only an answer in the agreed form holds the agent.
    cwd = event.get("cwd")
    cwd = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None
    code, output = status(cwd)
    if code == SEVERAL_TICKETS and names:
        code, output = chosen(output, names, cwd)
    if code not in (AGENT_TURN, HUMAN_TURN, WORKER_WAIT) or not output.startswith("pdh-status:"):
        forget(path)
        return None
    now = time.time()
    if code == HUMAN_TURN:
        # 6. The human's turn, and the reply asks nothing: said once, then the stop is let through.
        if state.get("asked"):
            forget(path)
            return None
        state["asked"] = True
        title = "止まる前に、人に聞くことを書いてください"
        advice = ("次は人の番ですが、この返答には閉じていない `<request>` がありません。"
                  "上の `next:` が求める人の返事を、`<request id=\"Q1\">` と `</request>` で囲んで聞いてから止まってください。"
                  "本文の先頭にも `Q1. ` と番号を書きます。返事を受けたら `<request-close id=\"…\">` で閉じ、受け取った返事を1行書きます。"
                  "すでに聞いて返事を待っているか、返事を受けてもう聞くことが無いなら、何を待っているかを1行添えて同じ依頼をもう一度書いてください。"
                  "新しい選択肢は作りません。")
    elif code == WORKER_WAIT:
        # 7. Waiting for a worker is limited by time, not by the count.
        if now - state.setdefault("waiting", now) > WAIT_LIMIT:
            forget(path)
            return None
        title = "まだ止まれません（worker の終了待ち）"
        advice = ("worker の終了を待っています。worker が終わるまで待ち、結果を受け取ってから続けてください。"
                  "待つあいだに人の判断が要ることは `<request>` で聞いてください。")
    else:
        # 8. The agent's own turn, at most LIMIT times in a row.
        blocked = state.get("blocked", 0)
        if blocked >= LIMIT:
            forget(path)
            return None
        state["blocked"] = blocked + 1
        title = f"まだ止まれません（{blocked + 1}/{LIMIT} 回目）"
        advice = ("次は agent の番です。上の `next:` から続けてください。"
                  "人の返事が要るなら `<request>` で聞いてください。")
    if code != WORKER_WAIT:
        state.pop("waiting", None)  # the next wait starts its own clock
    try:
        path.write_text(json.dumps(state))
    except (AttributeError, OSError):
        pass  # The next stop of this chain cannot read the count and is let through.
    return f"PDH: {title}。`pdh.py status` の出力:\n\n{output}\n\n{advice}"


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
