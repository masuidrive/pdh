#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
before=7570966e
after=$(git rev-parse HEAD)
ticket_sh=$(bash tools/ticket-sh.sh)
real_git=$(command -v git)

mkdir -p "$ticket_dir/tmp"
trial_dir=$(mktemp -d "$ticket_dir/tmp/slow-git.XXXXXX")

# Match the layout of tools/test-shared-gate.sh, including integration dotfiles.
stage_gate() {
    local root=$1 revision=$2 test_file
    mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
    cp -R integration/. "$root/"
    cp "$ticket_sh" "$root/ticket.sh"
    cp -R scripts checks skills "$root/pdh/"
    cp tests/gate/test_pdh*.py "$root/tests/gate/"
    ln -s current-ticket "$root/current_ticket"
    printf '/tmp/\n' > "$root/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
    for test_file in tests/gate/test_pdh_status.py tests/gate/test_pdh_ticket.py; do
        git show "$revision:$test_file" > "$root/$test_file"
    done
}
stage_gate "$trial_dir/before" "$before"
stage_gate "$trial_dir/after" "$after"

mkdir "$trial_dir/bin"
cat > "$trial_dir/bin/git" <<'GIT_SH'
#!/bin/sh
/bin/sleep 0.25
exec "$PDH_SLOW_GIT_REAL_GIT" "$@"
GIT_SH
chmod +x "$trial_dir/bin/git"

filtered_path="$trial_dir/bin"
IFS=: read -r -a path_dirs <<< "$PATH"
for directory in "${path_dirs[@]}"; do
    [[ -n $directory && ! -e $directory/claude && ! -e $directory/codex ]] || continue
    filtered_path="$filtered_path:$directory"
done
export PDH_SLOW_GIT_REAL_GIT="$real_git"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

run_trial() (
    cd "$trial_dir/$1"
    PATH="$filtered_path" PYTHONPATH=tests/gate NO_COLOR=1 python3 -B - "$@" <<'PY'
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
import unittest


class TrialResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.reasons = []

    def record(self, error):
        kind, exception, stack = error
        frames = traceback.extract_tb(stack)
        if isinstance(exception, subprocess.TimeoutExpired):
            reason = f"TimeoutExpired ({exception.timeout:g}s)"
            outcome = f"timeout:{exception.timeout:g}"
        elif (issubclass(kind, AssertionError)
              and any(frame.name == "assert_lock_timeout"
                      and frame.line == "self.assertLess(elapsed, wait + 4, output)" for frame in frames)):
            numbers = re.match(r"[\d.]+ not less than [\d.]+", str(exception))
            reason = "assertLess (wait + 4)"
            if numbers:
                reason += f": {numbers[0]}"
            outcome = "upper-bound"
        else:
            reason = kind.__name__
            outcome = "unexpected"
        frame = next((frame for frame in reversed(frames) if Path(frame.filename).name in
                      {"test_pdh_status.py", "test_pdh_ticket.py"}), frames[-1])
        location = f"{Path(frame.filename).name}:{frame.lineno} in {frame.name}"
        self.reasons.append((outcome, f"{reason} at {location}"))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(err)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(err)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.record(err)


version, name, expected = sys.argv[1:]
result = TrialResult()
started = time.monotonic()
unittest.defaultTestLoader.loadTestsFromName(name).run(result)
elapsed = time.monotonic() - started

if result.testsRun != 1 or result.skipped or result.expectedFailures or result.unexpectedSuccesses:
    outcome = "unexpected"
elif result.reasons:
    outcomes = {outcome for outcome, _ in result.reasons}
    outcome = outcomes.pop() if len(outcomes) == 1 else "unexpected"
else:
    outcome = "pass"

print(f"{version} {name} elapsed={elapsed:.2f}s result={outcome} expected={expected}")
for _, reason in result.reasons:
    print(f"  {reason}")
if outcome == "unexpected":
    print(f"  ran={result.testsRun} skipped={len(result.skipped)} "
          f"expected_failures={len(result.expectedFailures)} unexpected_successes={len(result.unexpectedSuccesses)}")
sys.exit(outcome != expected)
PY
)

run_trials() {
    local version entry name expected failed=0
    local cases=(
        'test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close timeout:10'
        'test_pdh_status.NextTest.test_next_waits_to_start_suite_with_or_without_readers timeout:12'
        'test_pdh_status.NextTest.test_suite_lock_timeout_keeps_started_reader_results timeout:16.5'
        'test_pdh_status.NextTest.test_suite_lock_uses_the_time_left_after_locating_the_ticket timeout:8'
        'test_pdh_status.NextTest.test_suite_lock_timeout upper-bound'
        'test_pdh_status.ValidationLockTest.test_status_holds_the_lock_at_ready_launch timeout:12'
        'test_pdh_status.ValidationLockTest.test_status_next_and_ready_wait_for_the_lock timeout:12'
        'test_pdh_status.ValidationLockTest.test_approval_and_ready_lock_timeout upper-bound'
    )

    printf 'before=%s after=%s git_delay=0.25s\n' "$before" "$after"
    for version in before after; do
        for entry in "${cases[@]}"; do
            read -r name expected <<< "$entry"
            if [[ $version == after ]]; then
                expected=pass
            fi
            run_trial "$version" "$name" "$expected" || failed=1
        done
    done
    return "$failed"
}

printf 'results=%s/results.log\n' "${trial_dir#"$PWD"/}"
run_trials | tee "$trial_dir/results.log"
