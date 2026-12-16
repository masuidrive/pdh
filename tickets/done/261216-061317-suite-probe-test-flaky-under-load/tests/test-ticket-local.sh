#!/usr/bin/env bash
set -euo pipefail

exec python3 - <<'PY'
import ast
from pathlib import Path
import subprocess
import sys


def tty_helper(source):
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "RUN_ON_SUITE_TTY" for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError("RUN_ON_SUITE_TTY assignment not found")


def capture_stderr(helper, writer):
    return subprocess.run(
        [sys.executable, "-S", "-c", helper, sys.executable, "-S", "-c", writer],
        stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=20,
    ).stderr


if sys.platform != "darwin":
    print("skip: the PTY queue-boundary reproduction requires macOS")
    sys.exit(0)

gate_test = Path("tests/gate/test_pdh.py")
before = tty_helper(subprocess.check_output(["git", "show", f"c81307fb:{gate_test}"], encoding="utf-8"))
after = tty_helper(gate_test.read_text(encoding="utf-8"))
# With ONLCR, 24 lines occupy 984 bytes, then 39 more bytes precede the newline.
expected = b"".join(b"%05d " % i + b"x" * 33 + b"\n" for i in range(60))
writer = f"""import os
payload = {expected!r}
if os.write(2, payload) != len(payload):
    raise OSError("short stderr write")
"""
attempts = 10
with_extra_cr = sum(b"\r\r\n" in capture_stderr(before, writer) for _ in range(attempts))
unchanged = sum(capture_stderr(after, writer) == expected for _ in range(attempts))
print(f"c81307fb: {with_extra_cr}/{attempts} runs contained CR CR LF")
print(f"worktree: {unchanged}/{attempts} runs matched all {len(expected)} bytes")

sys.exit(0 if with_extra_cr == unchanged == attempts else 1)
PY
