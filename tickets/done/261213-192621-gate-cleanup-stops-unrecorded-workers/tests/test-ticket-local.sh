#!/bin/bash
# Usage: test-ticket-local.sh [--linux] [revision (default: HEAD)]
set -euo pipefail

require_no_cli() {
    local cli
    for cli in claude codex; do
        if command -v "$cli" >/dev/null; then
            echo "Refusing to run: $cli is already on PATH" >&2
            exit 2
        fi
    done
}

run_probe() {
    local platform=$1 revision=$2 tools=$3
    export PATH="${tools:+$tools:}/usr/bin:/bin:/usr/sbin:/sbin"
    require_no_cli
    if [[ $platform == linux ]]; then
        [[ $(uname -s) == Linux ]] && command -v setsid >/dev/null
    else
        [[ $(uname -s) == Darwin ]] && ! command -v setsid >/dev/null
    fi || { echo "Unexpected platform or setsid availability for $platform" >&2; return 2; }

    local scratch=$PWD
    mkdir home watchdog
    cat > watchdog/claude <<'WATCHDOG'
#!/bin/sh
printf '%s\n' "${0##*/}" >> "$PDH_WATCHDOG_LOG"
exit 1
WATCHDOG
    cp watchdog/claude watchdog/codex
    chmod +x watchdog/claude watchdog/codex

    local marker='injected failure after worker start'
    local target=test_pdh_worker.WorkerTest.test_spawn_goes_on_with_a_given_conversation
    python3 -B - "$marker" <<'PY'
from pathlib import Path
import sys

marker = sys.argv[1]
# Hold the selected child after cd and before exec until cleanup removes the fake CLI.
# If cleanup misses it, exec will reach the watchdog.
spawn = Path("gate/pdh/scripts/spawn-worker.sh")
source = spawn.read_text()
launch = 'cd "$first_cwd" && exec_worker "${first_command[@]}"'
definition = '  exec_worker() {\n'
assert source.count(launch) == 2, "expected both initial child launches"
assert source.count(definition) == 1, "expected one exec_worker definition"
barrier = '''  probe_before_exec() {
    [[ ${out##*/} == codex-run ]] || return 0
    : > "$PDH_PROBE_READY"
    local deadline=$((SECONDS + 10))
    while [[ -d "$FAKE_DIR/bin" && $SECONDS -lt $deadline ]]; do
      sleep 0.02
    done
    [[ ! -d "$FAKE_DIR/bin" ]]
  }

'''
# Keep the supervisor PID outside the gate's temporary fixture for fallback cleanup.
record = '''  if [[ ${out##*/} == codex-run ]]; then
    printf '%s\\n' "$$" > "$PDH_PROBE_READY.pid"
  fi

'''
spawn.write_text(source.replace(definition, record + barrier + definition)
                 .replace(launch, launch.replace("&&", "&& probe_before_exec &&", 1)))

path = Path("gate/tests/gate/test_pdh_worker.py")
header = "    def test_spawn_goes_on_with_a_given_conversation(self):\n"
before, found, rest = path.read_text().partition(header)
assert found, "missing conversation test"
body, next_test, after = rest.partition("\n    def ")
anchor = '''*command], cwd=self.repo, env=environment, check=True, capture_output=True)
'''
assert body.count(anchor) == 1, "expected one direct worker launch"
failure = f'''            if out.name == "codex-run":
                ready = Path(os.environ["PDH_PROBE_READY"])
                deadline = time.monotonic() + 5
                while not ready.exists():
                    self.assertLess(time.monotonic(), deadline, "worker did not reach exec")
                    time.sleep(0.02)
                self.fail({marker!r})
'''
path.write_text(before + found + body.replace(anchor, anchor + failure) + next_test + after)
PY

    # Leave the watchdog time to observe the old behavior before doing fallback cleanup.
    trap 'stop_probe_workers' EXIT
    local log="$scratch/watchdog.log" run output ready rc injected=0 failed=0
    : > "$log"
    echo "Revision $revision ($platform)"
    for run in {1..5}; do
        output="$scratch/run.$run.out"
        ready="$scratch/run.$run.ready"
        rc=0
        (cd gate && /usr/bin/env -i HOME="$scratch/home" PATH="$scratch/watchdog:$PATH" \
            PYTHONPATH=tests/gate PDH_WATCHDOG_LOG="$log" PDH_PROBE_READY="$ready" \
            python3 -B -m unittest "$target") > "$output" 2>&1 || rc=$?
        if [[ $rc == 1 ]] &&
            grep -Fxq "AssertionError: $marker" "$output" &&
            grep -Fxq 'FAILED (failures=1)' "$output"; then
            injected=$((injected + 1))
        else
            echo "AC1 run $run did not fail solely at the injected failure (exit $rc)" >&2
            cat "$output" >&2
            failed=1
        fi
    done
    sleep 3
    echo "AC1 injected failures: $injected/5"
    echo "AC1 watchdog lines: $(wc -l < "$log" | tr -d '[:space:]')"
    if [[ -s $log ]]; then failed=1; fi

    if [[ $platform == macos ]]; then
        probe_unrecorded || failed=1
    fi
    return "$failed"
}

stop_probe_workers() {
    local file pid
    for file in run.*.ready.pid; do
        [[ -f $file ]] || continue
        read -r pid < "$file" || continue
        kill -KILL -- "-$pid" 2>/dev/null || true
    done
}

probe_unrecorded() {
    PYTHONPATH=gate/tests/gate python3 -B - <<'PY'
from contextlib import suppress
import os
from pathlib import Path
import select
import signal
import subprocess
import tempfile
import time

from test_pdh_status import NextTest
from test_pdh_worker import WorkerTest


def group_exists(pgid):
    try:
        os.killpg(pgid, 0)
    except (ProcessLookupError, PermissionError):
        # macOS can return EPERM when only unreaped zombies remain.
        return False
    return True


def probe(suite, run_path, overflow):
    with tempfile.TemporaryDirectory(dir=".") as temporary:
        root = Path(temporary).resolve()
        case = suite()
        case.repo = root / "product"
        case.repo.mkdir()
        case.started = []  # The old cleanup reads this attribute.
        run = root / run_path
        run.mkdir(parents=True)
        if overflow:
            (run.parent / "pid.txt").write_text("99999999999999999999\n")
        live = subprocess.Popen(
            ["bash", "-c", 'sleep 60 & printf "%s\\n" "$!"; wait'],
            start_new_session=True, stdout=subprocess.PIPE, text=True,
        )
        try:
            assert select.select([live.stdout], [], [], 3)[0], "child did not start"
            child = int(live.stdout.readline())
            assert os.getpgid(child) == live.pid, "child is outside the supervisor group"
            (run / "pid.txt").write_text(f"{live.pid}\n")
            error = None
            try:
                case.stop_workers()
            except Exception as exc:
                error = exc
            deadline = time.monotonic() + 3
            while group_exists(live.pid) and time.monotonic() < deadline:
                live.poll()
                time.sleep(0.01)
            left = group_exists(live.pid)
            variant = " (overflow)" if overflow else ""
            print(f"AC2 {suite.__name__}{variant}: error={error!r}, live group left running: {left}")
            return error is None and not left
        finally:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(live.pid, signal.SIGKILL)
            live.wait()
            live.stdout.close()


results = []
for overflow in (False, True):
    results.append(probe(NextTest, "product/tickets/done/x/tmp/workers/implement-1", overflow))
    worker_run = "stale/codex-run" if overflow else "codex-run"
    results.append(probe(WorkerTest, worker_run, overflow))
raise SystemExit(0 if all(results) else 1)
PY
}

if [[ ${1:-} == --run ]]; then
    # Internal entry from the staged probe.
    run_probe "$2" "$3" "$4"
    exit
fi
require_no_cli

platform=macos
if [[ ${1:-} == --linux ]]; then
    platform=linux
    shift
fi
if [[ $# -gt 1 || ( $platform == macos && $(uname -s) != Darwin ) ]]; then
    echo "Usage: $0 [--linux] [revision (default: HEAD)]" >&2
    exit 2
fi

if [[ $platform == linux ]]; then
    docker=$(command -v docker)
else
    python=$(command -v python3)
fi
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
require_no_cli

script="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
cd "$(git -C "$(dirname "$script")" rev-parse --show-toplevel)"
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
scratch=$(cd "$scratch" && pwd -P)
mkdir -p "$scratch/source" "$scratch/probe/gate/"{pdh,tickets,tests/gate,scripts}
gate="$scratch/probe/gate"
git archive "$revision" scripts checks skills tests/gate integration | tar -xf - -C "$scratch/source"
cp -R "$scratch/source/integration/." "$gate/"
cp -R "$scratch/source/"{scripts,checks,skills} "$gate/pdh/"
cp "$scratch/source/tests/gate/"test_pdh*.py "$gate/tests/gate/"
ln -s current-ticket "$gate/current_ticket"
printf '/tmp/\n' > "$gate/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$gate/tickets/.gitignore"
cp "$script" "$scratch/probe/run-probe.sh"

if [[ $platform == linux ]]; then
    COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C "$scratch/probe" . |
        "$docker" run --rm -i --pull never --network none --user 65534:65534 \
            --entrypoint /bin/bash pdh144-ubuntu-py:local -c '
                set -eu
                cd "$(mktemp -d /tmp/gate-cleanup.XXXXXX)"
                tar -xf -
                exec env -i /bin/bash run-probe.sh --run linux "$1" ""
            ' bash "$revision"
else
    mkdir "$scratch/tools"
    ln -s "$python" "$scratch/tools/python3"
    cd "$scratch/probe"
    /usr/bin/env -i /bin/bash run-probe.sh --run macos "$revision" "$scratch/tools"
fi
