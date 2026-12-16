#!/bin/bash
# Usage: test-ticket-local.sh [revision]
set -euo pipefail

if [[ $(uname -s) != Darwin || $# -gt 1 ]]; then
    echo "Usage on macOS: $0 [revision]" >&2
    exit 2
fi

python=$(command -v python3)
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
mkdir -p tmp
scratch=$(mktemp -d "$PWD/tmp/zombie-cleanup.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

mkdir -p "$scratch/source" "$scratch/gate/pdh" "$scratch/gate/tickets" \
    "$scratch/gate/tests/gate" "$scratch/gate/scripts" "$scratch/tools" "$scratch/home"
git archive "$revision" scripts checks skills tests/gate integration | tar -xf - -C "$scratch/source"
cp -R "$scratch/source/integration/." "$scratch/gate/"
cp -R "$scratch/source/"{scripts,checks,skills} "$scratch/gate/pdh/"
cp "$scratch/source/tests/gate/"test_pdh*.py "$scratch/gate/tests/gate/"
ln -s current-ticket "$scratch/gate/current_ticket"
printf '/tmp/\n' > "$scratch/gate/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$scratch/gate/tickets/.gitignore"
ln -s "$python" "$scratch/tools/python3"

cd "$scratch/gate"
echo "Revision $revision (macOS)"
/usr/bin/env -i HOME="$scratch/home" PATH="$scratch/tools:/usr/bin:/bin:/usr/sbin:/sbin" \
    PYTHONPATH=tests/gate python3 -B - <<'PY'
from contextlib import ExitStack, suppress
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import time

from test_pdh_status import NextTest
from test_pdh_worker import WorkerTest


def wait_until(condition):
    deadline = time.monotonic() + 3
    while not condition():
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)
    return True


def group_running(pgid):
    with suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, 0)
        return True
    # On macOS, killpg returns EPERM if only unreaped zombies remain.
    return False


def stop_and_reap(process):
    with suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()


def probe(suite):
    with ExitStack() as cleanup:
        zombie = subprocess.Popen(["true"], start_new_session=True)
        cleanup.callback(stop_and_reap, zombie)
        # Observe exit without reaping the group leader.
        if not wait_until(lambda: not group_running(zombie.pid)):
            raise RuntimeError("first group leader did not exit")
        try:
            os.killpg(zombie.pid, signal.SIGKILL)
        except PermissionError:
            pass
        else:
            raise RuntimeError("zombie-only group did not return PermissionError")

        live = subprocess.Popen(
            ["bash", "-c", 'sleep 60 & printf "%s\\n" "$!"; wait'],
            start_new_session=True, stdout=subprocess.PIPE, text=True,
        )
        cleanup.enter_context(live.stdout)
        cleanup.callback(stop_and_reap, live)
        if not select.select([live.stdout], [], [], 3)[0]:
            raise RuntimeError("second group did not report its child")
        child = int(live.stdout.readline())
        if os.getpgid(child) != live.pid or not group_running(live.pid):
            raise RuntimeError("second group is missing its live child")

        case = suite()
        case.repo = Path(suite.__name__)
        case.started = ["zombie", "live"]
        workers = []
        for name, process in zip(case.started, (zombie, live)):
            run = case.repo / name
            run.mkdir(parents=True)
            (run / "pid.txt").write_text(f"{process.pid}\n")
            workers.append({"name": name, "dir": name})
        records = case.repo / ".git/pdh-workers/workers.json"
        records.parent.mkdir(parents=True)
        records.write_text(json.dumps({"workers": workers}))

        error = None
        try:
            case.stop_workers()
        except Exception as exc:
            error = exc
        stopped = wait_until(lambda: not group_running(live.pid))
        outcome = "no exception" if error is None else f"{type(error).__name__}: {error}"
        print(f"{suite.__name__}.stop_workers: {outcome}; live group left running: {not stopped}")
        return error is None and stopped


results = [probe(suite) for suite in (NextTest, WorkerTest)]
raise SystemExit(0 if all(results) else 1)
PY
