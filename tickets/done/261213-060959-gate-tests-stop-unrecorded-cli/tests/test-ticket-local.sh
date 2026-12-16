#!/bin/bash
# Usage: test-ticket-local.sh [--linux] [revision]
# Run the same probe on f408f835 and on the candidate commit. Exit 1 on a
# watchdog invocation or a unittest failure.
set -euo pipefail

run_probe() {
    local mode=$1 revision=$2 tool_path=$3
    export PATH="${tool_path:+$tool_path:}/usr/bin:/bin:/usr/sbin:/sbin"
    export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
    export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
    export PYTHONPATH="$PWD/tests/gate"
    local cli
    for cli in claude codex; do
        if command -v "$cli"; then
            echo "Refusing to run: $cli is already on PATH" >&2
            return 2
        fi
    done
    if [[ $mode == linux ]]; then
        [[ $(uname -s) == Linux ]] && command -v setsid >/dev/null
    else
        [[ $(uname -s) == Darwin ]] && ! command -v setsid >/dev/null
    fi || { echo "Unexpected platform or setsid availability for $mode" >&2; return 2; }

    mkdir -p watchdog
    cat > watchdog/claude <<'PY'
#!/usr/bin/env python3
import json
import os
import sys

try:
    cwd = os.getcwd()
except FileNotFoundError:
    # The worker's fixture can be gone by the time the watchdog runs.
    cwd = os.environ.get("PWD")
entry = {"cli": os.path.basename(sys.argv[0]), "cwd": cwd, "argv": sys.argv[1:]}
with open(os.environ["PDH_WATCHDOG_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(entry, ensure_ascii=False) + "\n")
sys.exit(1)
PY
    cp watchdog/claude watchdog/codex
    chmod +x watchdog/claude watchdog/codex
    export PATH="$PWD/watchdog:$PATH"
    for cli in claude codex; do
        [[ $(command -v "$cli") == "$PWD/watchdog/$cli" && -x watchdog/$cli ]] || return 2
    done

    python3 -B - <<'PY'
from pathlib import Path

spawn = Path("pdh/scripts/spawn-worker.sh")
source = spawn.read_text()
launch = '(cd "$first_cwd" && exec_worker "${first_command[@]}")'
record = """  child=$!
  printf '%s\\n' "$child" > "$out/child-pid.txt" """
assert source.count(launch) == 2, "expected both initial child launches"
assert record in source, "expected the first child PID write"
source = source.replace(launch, launch.replace("&&", "&& sleep 0.5 &&", 1))
spawn.write_text(source.replace(record, record.replace("\n", "\n  sleep 1\n", 1), 1))

for module, suite in (("worker", "WorkerTest"), ("status", "NextTest")):
    file = Path(f"tests/gate/test_pdh_{module}.py")
    before, suite_header, rest = file.read_text().partition(f"class {suite}(")
    assert suite_header, f"missing {suite}"
    body, next_class, after = rest.partition("\nclass ")
    cleanup = "    def stop_workers(self):\n"
    assert body.count(cleanup) == 1, f"expected one cleanup in {suite}"
    file.write_text(before + suite_header + body.replace(cleanup, cleanup + "        time.sleep(0.3)\n")
                    + next_class + after)
PY

    echo "Revision $revision ($mode)"
    local failed=0 suite
    for suite in WorkerTest NextTest; do
        export PDH_WATCHDOG_LOG="$PWD/$suite.watchdog.jsonl"
        : > "$PDH_WATCHDOG_LOG"
        if [[ $suite == WorkerTest ]]; then
            python3 -B -m unittest \
                test_pdh_worker.WorkerTest.test_claude_worker_reads_stdin_and_returns_the_last_event_as_the_result \
                test_pdh_worker.WorkerTest.test_second_worker_of_a_running_role_is_not_started \
                test_pdh_worker.WorkerTest.test_implementation_is_not_started_before_the_human_agreed || failed=1
        else
            python3 -B -m unittest test_pdh_status.NextTest || failed=1
        fi
        sleep 3
        echo "$suite watchdog lines: $(wc -l < "$PDH_WATCHDOG_LOG" | tr -d '[:space:]')"
        cat "$PDH_WATCHDOG_LOG"
        if [[ -s $PDH_WATCHDOG_LOG ]]; then
            failed=1
        fi
    done
    return "$failed"
}

if [[ ${1:-} == --run ]]; then
    # Internal entry used after staging the snapshot.
    run_probe "$2" "$3" "$4"
    exit
fi

mode=macos
if [[ ${1:-} == --linux ]]; then
    mode=linux
    shift
fi
if [[ ${1:-} == --help || $# -gt 1 ]]; then
    echo "Usage: $0 [--linux] [revision (default: HEAD)]"
    exit
fi
script="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
cd "$(git -C "$(dirname "$script")" rev-parse --show-toplevel)"
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
mkdir -p tmp
scratch=$(mktemp -d "$PWD/tmp/worker-cleanup.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

mkdir -p "$scratch/source" "$scratch/gate/pdh" "$scratch/gate/tickets" \
    "$scratch/gate/tests/gate" "$scratch/gate/scripts"
git archive "$revision" scripts checks skills tests/gate integration | tar -xf - -C "$scratch/source"
cp -R "$scratch/source/integration/." "$scratch/gate/"
cp -R "$scratch/source/"{scripts,checks,skills} "$scratch/gate/pdh/"
cp "$scratch/source/tests/gate/"test_pdh*.py "$scratch/gate/tests/gate/"
ln -s current-ticket "$scratch/gate/current_ticket"
printf '/tmp/\n' > "$scratch/gate/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$scratch/gate/tickets/.gitignore"
cp "$script" "$scratch/gate/run-probe.sh"

if [[ $mode == linux ]]; then
    # Run without root so the sandbox test can observe a write being refused.
    COPYFILE_DISABLE=1 tar -cf - -C "$scratch/gate" . |
        docker run --rm -i --pull never --network none --user 65534:65534 \
            --entrypoint /bin/bash pdh144-ubuntu-py:local -c '
                set -eu
                gate=$(mktemp -d /tmp/worker-cleanup.XXXXXX)
                cd "$gate"
                tar -xf -
                mkdir home
                exec env -i HOME="$gate/home" /bin/bash run-probe.sh --run linux "$1" ""
            ' bash "$revision"
else
    # Expose just Python from the caller's PATH. The probe checks the clean PATH before adding watchdogs.
    mkdir "$scratch/tools" "$scratch/home"
    ln -s "$(command -v python3)" "$scratch/tools/python3"
    cd "$scratch/gate"
    /usr/bin/env -i HOME="$scratch/home" /bin/bash run-probe.sh --run macos "$revision" "$scratch/tools"
fi
