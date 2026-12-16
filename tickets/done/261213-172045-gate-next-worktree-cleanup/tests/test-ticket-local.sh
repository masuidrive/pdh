#!/bin/bash
# Usage on macOS: test-ticket-local.sh [revision (default: HEAD)]
set -euo pipefail

if [[ $(uname -s) != Darwin || $# -gt 1 ]]; then
    echo "Usage on macOS: $0 [revision]" >&2
    exit 2
fi

require_no_real_cli() {
    local cli
    for cli in claude codex; do
        if command -v "$cli" >/dev/null; then
            echo "Refusing to run: $cli is already on PATH" >&2
            exit 2
        fi
    done
}
require_no_real_cli
python=$(command -v python3)
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
require_no_real_cli

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
scratch=$(cd "$scratch" && pwd -P)
mkdir -p "$scratch/source" "$scratch/gate/pdh" "$scratch/gate/tests/gate" \
    "$scratch/gate/tickets" "$scratch/gate/scripts" "$scratch/tools" "$scratch/home" "$scratch/watchdog"
git archive "$revision" scripts checks skills tests/gate integration | tar -xf - -C "$scratch/source"
cp -R "$scratch/source/integration/." "$scratch/gate/"
cp -R "$scratch/source/"{scripts,checks,skills} "$scratch/gate/pdh/"
cp "$scratch/source/tests/gate/"test_pdh*.py "$scratch/gate/tests/gate/"
ln -s current-ticket "$scratch/gate/current_ticket"
printf '/tmp/\n' > "$scratch/gate/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$scratch/gate/tickets/.gitignore"
ln -s "$python" "$scratch/tools/python3"

cat > "$scratch/watchdog/claude" <<'WATCHDOG'
#!/bin/sh
printf '%s\n' "${0##*/}" >> "$PDH_WATCHDOG_LOG"
exit 1
WATCHDOG
cp "$scratch/watchdog/claude" "$scratch/watchdog/codex"
chmod +x "$scratch/watchdog/claude" "$scratch/watchdog/codex"

test_name=test_next_from_the_original_checkout_runs_in_the_worktree
marker='injected failure after worker start'
failed=0
echo "Revision $revision (macOS)"
for worker in implement-1 review-1; do
    gate="$scratch/$worker"
    cp -R "$scratch/gate" "$gate"
    cd "$gate"
    "$python" -B - "$test_name" "$worker" "$marker" <<'PY'
from pathlib import Path
import sys

test_name, worker, marker = sys.argv[1:]

# Hold the selected child after cd and before exec. On the old revision it
# reaches exec after the fake CLI is removed. Cleanup must kill it on the fix.
spawn = Path("pdh/scripts/spawn-worker.sh")
launch = 'cd "$first_cwd" && exec_worker "${first_command[@]}"'
source = spawn.read_text()
assert source.count(launch) == 2, "expected both initial child launches"
exec_worker = '  exec_worker() {\n'
assert source.count(exec_worker) == 1, "expected one exec_worker definition"
barrier = f'''  probe_before_exec() {{
    [[ ${{out##*/}} == {worker} ]] || return 0
    : > "$PDH_PROBE_READY"
    local deadline=$((SECONDS + 10))
    while [[ -d "$FAKE_DIR/bin" && $SECONDS -lt $deadline ]]; do
      sleep 0.02
    done
  }}

'''
spawn.write_text(source.replace(exec_worker, barrier + exec_worker)
                 .replace(launch, launch.replace("&&", "&& probe_before_exec &&", 1)))

path = Path("tests/gate/test_pdh_status.py")
header = f"    def {test_name}(self):\n"
before, found, rest = path.read_text().partition(header)
assert found, f"missing {test_name}"
body, next_test, after = rest.partition("\n    def ")
anchor = {
    "implement-1": '"next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", "request.md")\n',
    "review-1": '        started = self.pdh("worker", "start", "review", "request.md", env=self.environment())\n',
}[worker]
assert body.count(anchor) == 1, f"expected one start for {worker}"
failure = f'''        ready = Path(os.environ["PDH_PROBE_READY"])
        deadline = time.monotonic() + 5
        while not ready.exists():
            self.assertLess(time.monotonic(), deadline, "worker did not reach exec")
            time.sleep(0.02)
        records = json.loads((place / WORK / "workers.json").read_text())["workers"]
        running, = (record for record in records if record["name"] == {worker!r})
        self.assertFalse((place / running["dir"] / "rc.txt").exists())
        self.fail({marker!r})
'''
if worker == "review-1":
    failure = (
        '        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)\n'
        '        self.assertTrue(started.stdout.startswith("STARTED name=review-1 "), started.stdout)\n'
        + failure
    )
path.write_text(before + found + body.replace(anchor, anchor + failure) + next_test + after)
PY

    log="$scratch/$worker.watchdog.log"
    : > "$log"
    injected=0
    for run in {1..10}; do
        output="$scratch/$worker.unittest.log"
        rc=0
        /usr/bin/env -i HOME="$scratch/home" PDH_WATCHDOG_LOG="$log" PYTHONPATH=tests/gate \
            PDH_PROBE_READY="$scratch/$worker.$run.ready" \
            PATH="$scratch/watchdog:$scratch/tools:$PATH" \
            python3 -B -m unittest "test_pdh_status.NextTest.$test_name" > "$output" 2>&1 || rc=$?
        if [[ $rc == 1 ]] &&
            grep -Fxq "FAIL: $test_name (test_pdh_status.NextTest.$test_name)" "$output" &&
            grep -Fxq "AssertionError: $marker" "$output" &&
            grep -Fxq 'FAILED (failures=1)' "$output"; then
            injected=$((injected + 1))
        else
            echo "$worker run $run did not fail solely at the injected failure (exit $rc)" >&2
            cat "$output" >&2
            failed=1
        fi
    done
    echo "$worker: injected failures $injected/10"
done

sleep 3
for worker in implement-1 review-1; do
    log="$scratch/$worker.watchdog.log"
    echo "$worker watchdog lines: $(wc -l < "$log" | tr -d '[:space:]')"
    if [[ -s $log ]]; then
        failed=1
    fi
done
exit "$failed"
