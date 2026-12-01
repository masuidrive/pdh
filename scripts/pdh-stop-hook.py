#!/usr/bin/env python3
"""Stop hook for Claude Code and Codex CLI: keep the agent going while the next move is its own.

Reads the engine's Stop input on stdin and asks `pdh.py status` whose turn it is.
Printing nothing lets the agent stop; printing {"decision": "block", "reason": ...}
makes the engine continue with the reason as the next instruction. Both engines
accept that same output, and both pass `session_id`, `stop_hook_active` and
`last_assistant_message`, so the two need no separate code path here.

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

LIMIT = 3  # consecutive blocks in one chain; the next stop is let through
STATUS_TIMEOUT = 20  # seconds
STALE = 24 * 60 * 60  # seconds before a counter left by a killed session is removed
AGENT_TURN, WORKER_WAIT = 0, 11  # `pdh.py status` exit codes that hold the agent
WORKER_MARK = "PDH_WORKER"  # set by `pdh.py worker` in the environment of the CLI it starts
OPENED = re.compile(r'<request(?=[\s>])([^>]*)>')
CLOSED = re.compile(r'<request-close(?=[\s>])([^>]*)>')
ID = re.compile(r'\bid="([^"]*)"')


def open_request(message):
    """True when the reply still waits for an answer to one of its <request> blocks."""
    closed = {match[1] for attrs in CLOSED.findall(message) if (match := ID.search(attrs))}
    for attrs in OPENED.findall(message):
        match = ID.search(attrs)
        if match is None or match[1] not in closed:
            return True
    return False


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


def status(cwd):
    script = Path(__file__).resolve().parent / "pdh.py"
    if not script.is_file():
        return None, ""
    try:
        result = subprocess.run(
            [sys.executable, str(script), "status"], cwd=cwd, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            timeout=STATUS_TIMEOUT, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return result.returncode, result.stdout.strip()


def decide(event):
    """Return the reason to keep going, or None to let the agent stop."""
    # 1. Subagents answer to the agent that started them, not to the ticket. So does a worker
    #    that `pdh.py worker` started: it runs the same CLI in the same product, and holding it
    #    would have it wait for its own end.
    if event.get("agent_id") or event.get("hook_event_name") == "SubagentStop" or os.environ.get(WORKER_MARK):
        return None
    path = counter_path(event.get("session_id"))
    # 2. The reply is waiting for somebody's answer.
    message = event.get("last_assistant_message")
    if isinstance(message, str) and open_request(message):
        forget(path)
        return None
    # 6. `stop_hook_active` says this stop follows a block. Without it a new chain starts.
    blocked = 0
    if event.get("stop_hook_active"):
        try:
            blocked = int(path.read_text())
        except (AttributeError, OSError, ValueError):
            # The chain cannot be counted (no session id, unwritable directory, or
            # another hook started it): stop here instead of risking an endless loop.
            blocked = LIMIT
    if blocked >= LIMIT:
        forget(path)
        return None
    # 3.-5. Only an answer in the agreed form holds the agent.
    cwd = event.get("cwd")
    code, output = status(cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None)
    if code not in (AGENT_TURN, WORKER_WAIT) or not output.startswith("pdh-status:"):
        forget(path)
        return None
    try:
        path.write_text(str(blocked + 1))
    except (AttributeError, OSError):
        pass  # The next stop of this chain cannot read the count and is let through.
    if code == WORKER_WAIT:
        advice = ("worker の終了を待っています。worker が終わるまで待ち、結果を受け取ってから続けてください。"
                  "待つあいだに人の判断が要ることは `<request>` で聞いてください。")
    else:
        advice = ("次は agent の番です。上の `next:` から続けてください。"
                  "人の返事が要るなら `<request>` で聞いてください。")
    return (f"PDH: まだ止まれません（{blocked + 1}/{LIMIT} 回目）。`pdh.py status` の出力:\n\n"
            f"{output}\n\n{advice}")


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
