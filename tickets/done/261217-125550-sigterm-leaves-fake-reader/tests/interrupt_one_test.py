"""GitHub issue 259 (from the issue 255 ticket test): stage the shared gate tree like tools/test-shared-gate.sh,
run one gate test in its own process group, send a signal once the fake reader runs (interrupt) or the moment
the test's cleanup has stopped the first of two readers (cleanup), then count processes whose command line or
working directory names the staged tree. TARGET=process sends to the unittest process only instead of its group.
Inside a container (/.dockerenv) PID 1, the shell that started this script, is not counted. Nothing is deleted.

usage: python3 interrupt_one_test.py <source repo> <new empty staging dir> <test id> <mode: interrupt|cleanup|finish> [signal name, default SIGINT]
"""
import glob
import os
import select
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

source, stage, test, mode = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4]
send = getattr(signal, sys.argv[5] if len(sys.argv) > 5 else "SIGINT")
stage.mkdir(parents=True)
shutil.copytree(source / "integration", stage, dirs_exist_ok=True)
ticket_sh = subprocess.check_output(["bash", "tools/ticket-sh.sh"], cwd=source, text=True).strip()
shutil.copy(source / ticket_sh if not os.path.isabs(ticket_sh) else ticket_sh, stage / "ticket.sh")
for name in ("pdh", "tickets", "tests/gate", "scripts"):
    (stage / name).mkdir(parents=True, exist_ok=True)
for name in ("scripts", "checks", "skills"):
    shutil.copytree(source / name, stage / "pdh" / name)
for path in (source / "tests/gate").glob("test_pdh*.py"):
    shutil.copy(path, stage / "tests/gate" / path.name)
os.symlink("current-ticket", stage / "current_ticket")
(stage / ".gitignore").write_text("/tmp/\n")
(stage / "tickets/.gitignore").write_text("*/tmp/\ndone/*/tmp/\n")
env = dict(os.environ, GIT_AUTHOR_NAME="PDH test", GIT_COMMITTER_NAME="PDH test",
           GIT_AUTHOR_EMAIL="pdh@example.invalid", GIT_COMMITTER_EMAIL="pdh@example.invalid")
env.pop("OPENAI_API_KEY", None)


skip = {str(os.getpid())} | ({"1"} if os.path.exists("/.dockerenv") else set())


def ours():
    rows = subprocess.check_output(["ps", "-axo", "pid=,pgid=,command="], text=True).splitlines()
    return [row.strip() for row in rows if str(stage) in row and row.split()[0] not in skip]


def cwd_users():
    out = subprocess.run(["lsof", "-wnP", "-d", "cwd", "-Fpn"], capture_output=True, text=True).stdout
    owner, found = None, []
    for line in out.splitlines():
        if line.startswith("p"):
            owner = line[1:]
        elif line.startswith("n") and str(stage) in line and owner not in skip:
            found.append(f"{owner} cwd={line[1:]}")
    return found


def readers():
    return [row for row in ours() if "-fake/bin/claude" in row]


start = time.monotonic()
child = subprocess.Popen([sys.executable, "-B", "-m", "unittest", "-v", test], cwd=stage / "tests/gate", env=env,
                         stdout=open(stage / "unittest.log", "w"), stderr=subprocess.STDOUT, start_new_session=True,
                         preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))  # as in a terminal
if mode == "interrupt":
    while child.poll() is None and not readers() and time.monotonic() - start < 120:
        time.sleep(0.05)
    seen = readers()
    print(f"reader seen before {send.name}: {len(seen)} after {time.monotonic() - start:.1f}s")
    for row in seen:
        print("  ", row[:200])
    # The AC sends the signal while a fake reader runs; without one seen, the run proves nothing.
    (os.kill if os.environ.get('TARGET') == 'process' else os.killpg)(child.pid, send)
elif mode == "cleanup":
    # Counterexample from the counterexample reader: SIGINT lands while the test's cleanup has stopped one
    # reader and not yet the other. Wait for two reader supervisors, then signal the moment one of them ends.
    pids = []
    while child.poll() is None and len(pids) < 2 and time.monotonic() - start < 120:
        pids = [int(Path(f).read_text().strip()) for f in
                glob.glob(str(stage / "tmp/*/tickets/*/tmp/workers/review-*/pid.txt"))]
        time.sleep(0.02)
    seen = readers() if len(pids) >= 2 else []
    print(f"reader supervisors before {send.name}: {pids} after {time.monotonic() - start:.1f}s")
    if seen:
        queue = select.kqueue()
        queue.control([select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD, select.KQ_NOTE_EXIT)
                       for pid in pids], 0)
        queue.control(None, 1, 120)
        (os.kill if os.environ.get('TARGET') == 'process' else os.killpg)(child.pid, send)
        print(f"sent {send.name} when a reader supervisor ended, {time.monotonic() - start:.1f}s")
else:
    seen = None
sent = time.monotonic()
try:
    child.wait(timeout=300 if mode == "finish" else 60)
    ended = True
except subprocess.TimeoutExpired:
    ended = False
    print("unittest did not end in time")
print(f"unittest rc={child.returncode} after {time.monotonic() - sent:.1f}s")
time.sleep(10)
left = ours() + cwd_users()
print(f"processes naming the staged tree (command line or cwd) 10s after the test ended: {len(left)}")
for row in left:
    print("  ", row[:240])
if mode in ("interrupt", "cleanup"):
    ok = bool(seen) and ended and child.returncode != 0 and not left
else:
    ok = ended and child.returncode == 0 and not left
print("RESULT ok" if ok else "RESULT NG")
sys.exit(0 if ok else 1)
