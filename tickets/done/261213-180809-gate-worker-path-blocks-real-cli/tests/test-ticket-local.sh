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
    local variants=(next-implement-1 next-review-1 worker-implement-1)
    local variant worker target shellopts options group log output ready run rc injected failed=0
    echo "Revision $revision ($platform)"
    for variant in "${variants[@]}"; do
        cp -R gate "$variant"
        worker=${variant#*-}
        target=test_pdh_status.NextTest.test_next_from_the_original_checkout_runs_in_the_worktree
        if [[ $variant == worker-implement-1 ]]; then
            target=test_pdh_worker.WorkerTest.test_codex_worker_is_started_detached_and_its_result_is_collected
        fi
        python3 -B - "$variant" "$worker" "$target" "$marker" <<'PY'
from pathlib import Path
import sys

directory, worker, target, marker = sys.argv[1:]
gate = Path(directory)
module, _, test_name = target.split(".")

# Hold the selected child after cd and before exec until cleanup removes
# the fake CLI. If cleanup misses the child, exec will reach the watchdog.
spawn = gate / "pdh/scripts/spawn-worker.sh"
source = spawn.read_text()
launch = 'cd "$first_cwd" && exec_worker "${first_command[@]}"'
exec_worker = '  exec_worker() {\n'
assert source.count(launch) == 2, "expected both initial child launches"
assert source.count(exec_worker) == 1, "expected one exec_worker definition"
barrier = f'''  probe_before_exec() {{
    [[ ${{out##*/}} == {worker} ]] || return 0
    : > "$PDH_PROBE_READY"
    local deadline=$((SECONDS + 10))
    while [[ -d "$FAKE_DIR/bin" && $SECONDS -lt $deadline ]]; do
      sleep 0.02
    done
    [[ ! -d "$FAKE_DIR/bin" ]]
  }}

'''
spawn.write_text(source.replace(exec_worker, barrier + exec_worker)
                 .replace(launch, launch.replace("&&", "&& probe_before_exec &&", 1)))

path = gate / f"tests/gate/{module}.py"
header = f"    def {test_name}(self):\n"
before, found, rest = path.read_text().partition(header)
assert found, f"missing {test_name}"
body, next_test, after = rest.partition("\n    def ")
anchor = {
    "next-implement-1": '"next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", "request.md")\n',
    "next-review-1": '        self.assertTrue(started.stdout.startswith("STARTED name=review-1 "), started.stdout)\n',
    "worker-implement-1": '        self.assertEqual(name, "implement-1")\n',
}[directory]
assert body.count(anchor) == 1, f"expected one successful start for {directory}"
failure = f'''        ready = Path(os.environ["PDH_PROBE_READY"])
        deadline = time.monotonic() + 5
        while not ready.exists():
            self.assertLess(time.monotonic(), deadline, "worker did not reach exec")
            time.sleep(0.02)
        self.fail({marker!r})
'''
path.write_text(before + found + body.replace(anchor, anchor + failure) + next_test + after)
PY

        for options in shellopts shellopts-m; do
            shellopts=braceexpand:hashall:interactive-comments
            if [[ $options == shellopts-m ]]; then shellopts=$shellopts:monitor; fi
            group=$variant.$options
            log="$scratch/$group.watchdog.log"
            : > "$log"
            injected=0
            for run in {1..5}; do
                output="$scratch/$group.$run.out"
                ready="$scratch/$group.$run.ready"
                rc=0
                (cd "$variant" && /usr/bin/env -i HOME="$scratch/home" SHELLOPTS="$shellopts" \
                    PATH="$scratch/watchdog:$PATH" PYTHONPATH=tests/gate \
                    PDH_WATCHDOG_LOG="$log" PDH_PROBE_READY="$ready" \
                    python3 -B -m unittest "$target") > "$output" 2>&1 || rc=$?
                if [[ $rc == 1 ]] &&
                    grep -Fxq "AssertionError: $marker" "$output" &&
                    grep -Fxq 'FAILED (failures=1)' "$output"; then
                    injected=$((injected + 1))
                else
                    echo "$group run $run did not fail solely at the injected failure (exit $rc)" >&2
                    cat "$output" >&2
                    failed=1
                fi
            done
            echo "$group injected failures: $injected/5"
        done
    done

    sleep 3
    for variant in "${variants[@]}"; do
        for options in shellopts shellopts-m; do
            group=$variant.$options
            log="$scratch/$group.watchdog.log"
            echo "$group watchdog lines: $(wc -l < "$log" | tr -d '[:space:]')"
            if [[ -s $log ]]; then failed=1; fi
        done
    done
    return "$failed"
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
    COPYFILE_DISABLE=1 tar -cf - -C "$scratch/probe" . |
        "$docker" run --rm -i --pull never --network none --user 65534:65534 \
            --entrypoint /bin/bash pdh144-ubuntu-py:local -c '
                set -eu
                cd "$(mktemp -d /tmp/worker-job-control.XXXXXX)"
                tar -xf -
                exec env -i /bin/bash run-probe.sh --run linux "$1" ""
            ' bash "$revision"
else
    mkdir "$scratch/tools"
    ln -s "$python" "$scratch/tools/python3"
    cd "$scratch/probe"
    /usr/bin/env -i /bin/bash run-probe.sh --run macos "$revision" "$scratch/tools"
fi
