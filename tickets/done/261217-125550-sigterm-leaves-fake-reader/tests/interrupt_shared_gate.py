"""GitHub issue 259 (from the issue 255 ticket test). Run on macOS:
SEND=SIGTERM python3 -I interrupt_shared_gate.py <repo> <new log directory> [seconds a reader must run, default 1].
SEND names the signal sent to the process group of scripts/test-all.sh (default SIGINT)."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import time

SEND = getattr(signal, os.environ.get('SEND', 'SIGINT'))


def processes():
    rows = subprocess.check_output(["ps", "-axww", "-o", "pid=,pgid=,command="], text=True)
    return [line.split(None, 2) for line in rows.splitlines() if line.strip()]


def working_directories(pid=None):
    command = ["lsof", "-wnP", "-d", "cwd", "-Fpn"]
    if pid is not None:
        command.extend(["-a", "-p", pid])
    output = subprocess.run(command, capture_output=True, text=True, check=False)
    if output.returncode and (pid is None or output.stderr):
        raise RuntimeError(f"lsof exited {output.returncode}: {output.stderr}")
    for line in output.stdout.splitlines():
        if line.startswith("p"):
            owner = line[1:]
        elif line.startswith("n"):
            yield owner, line[1:]


def interrupt_when_reader_is_running(suite, seconds):
    root = None
    readers_since = {}
    longest = 0.0
    deadline = time.monotonic() + 900
    while suite.poll() is None and time.monotonic() < deadline:
        rows = processes()
        if root is None:
            for pid, group, command in rows:
                if group == str(suite.pid) and "run-shared-gate.py" in command:
                    root = next((cwd for _, cwd in working_directories(pid)), None)
                    if root is not None:
                        break
        if root is not None:
            now = time.monotonic()
            # mktemp names the root /var/folders/..., lsof reports it as /private/var/folders/...
            names = (root, root.removeprefix("/private"))
            readers_since = {
                pid: readers_since.get(pid, now) for pid, _, command in rows
                if any(name in command for name in names) and "-fake/bin/claude" in command
            }
            longest = max([longest, *(now - since for since in readers_since.values())])
            for pid, since in readers_since.items():
                if now - since >= seconds:
                    print(f"Sending {SEND.name}: test root {root}, reader {pid} running for {now - since:.2f}s")
                    os.killpg(suite.pid, SEND)
                    return root
        time.sleep(0.1)
    if suite.poll() is None:
        os.killpg(suite.pid, signal.SIGINT)
        suite.wait(timeout=180)
    raise SystemExit(f"No fake reader observed for {seconds} seconds (suite exit {suite.returncode}, test root {root}, "
                     f"longest reader seen {longest:.2f}s)")


def main(repo, log_dir, seconds=1.0):
    log_dir.mkdir(parents=True)
    with (log_dir / "test-all.log").open("w") as log:
        suite = subprocess.Popen(
            ["bash", "scripts/test-all.sh"], cwd=repo, env={**os.environ, "PDH_SUITE_RERUN": "1"},
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
            preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL),
        )
        root = interrupt_when_reader_is_running(suite, seconds)
        start = time.monotonic()
        status = suite.wait(timeout=180)
        print(f"test-all exit {status} after {time.monotonic() - start:.2f}s")
    time.sleep(10)
    names = (root, root.removeprefix("/private"))
    left = {pid: command for pid, _, command in processes() if any(name in command for name in names)}
    left.update({pid: cwd for pid, cwd in working_directories() if any(name in cwd for name in names)})
    print(f"Processes naming the test root after 10s: {len(left)}")
    for pid, detail in left.items():
        print(f"  {pid} {detail}")
    return int(status == 0 or bool(left))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), *map(float, sys.argv[3:4])))
