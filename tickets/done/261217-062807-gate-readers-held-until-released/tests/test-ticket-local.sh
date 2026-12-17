#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
before=$(git merge-base main HEAD)
after=$(git rev-parse HEAD)
real_git=$(command -v git)

mkdir -p "$ticket_dir/tmp"
trial_dir=$(mktemp -d "$ticket_dir/tmp/slow-git.XXXXXX")

# Match tools/test-shared-gate.sh using each revision's bundled ticket.sh.
stage_gate() {
    local root=$1 revision=$2
    mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
    git archive "$revision:integration" | tar -xf - -C "$root"
    git archive "$revision" scripts checks skills | tar -xf - -C "$root/pdh"
    git archive "$revision" 'tests/gate/test_pdh*.py' | tar -xf - -C "$root"
    ln -s current-ticket "$root/current_ticket"
    printf '/tmp/\n' > "$root/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
}
stage_gate "$trial_dir/before" "$before"
stage_gate "$trial_dir/after-025" "$after"
stage_gate "$trial_dir/after-050" "$after"

mkdir "$trial_dir/bin"
cat > "$trial_dir/bin/git" <<'GIT_SH'
#!/bin/sh
/bin/sleep "$PDH_SLOW_GIT_DELAY"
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
    PATH="$filtered_path" PDH_SLOW_GIT_DELAY="$2" PYTHONPATH=tests/gate NO_COLOR=1 \
        python3 -B - "$1" <<'PYTHON'
import re
import subprocess
import sys
import unittest
from pathlib import Path

trial = sys.argv[1]
test_name = (
    "test_pdh_status.NextTest."
    "test_readers_and_suite_start_together_and_block_all_new_work"
)
suite = unittest.defaultTestLoader.loadTestsFromName(test_name)
result = unittest.TextTestRunner(verbosity=2).run(suite)

if result.testsRun != 1 or result.skipped or result.expectedFailures or result.unexpectedSuccesses:
    sys.exit("Expected one test to run without skips or expected failures")

if trial == "before":
    if not result.errors and len(result.failures) == 1:
        failed_test, traceback = result.failures[0]
        status_failure = (
            "self.assertIn(missing, lines[1], output)" in traceback
            and "AssertionError: 'review-1, review-2, suite-1' not found in 'missing: " in traceback
        )
        next_failure = (
            "self.assertEqual(lines[0], f\"pdh-next: ticket={NAME} {first}\", output)" in traceback
            and re.search(
                r"^AssertionError: 'pdh-.* worker wait (?!review-1')[^'\s]+'"
                r" != 'pdh-.* worker wait review-1'$",
                traceback, re.MULTILINE,
            )
        )
        if failed_test.id() == test_name and (status_failure or next_failure):
            print("Reproduced the missing readers in status" if status_failure
                  else "Reproduced next waiting for a different reader")
            sys.exit(0)
    sys.exit("Expected a status or next assertion about the running readers to fail")

commands = subprocess.check_output(["ps", "-axww", "-o", "command="], text=True)
fixture_prefix = f"{Path.cwd()}/tmp/pdh-status-"
remaining = sum(fixture_prefix in command and "-fake/bin/claude " in command
                for command in commands.splitlines())
print(f"Remaining fake claude processes: {remaining}")
sys.exit(not result.wasSuccessful() or remaining != 0)
PYTHON
)

printf 'before=%s (0.5s) after=%s (0.25s and 0.5s)\n' "$before" "$after"
printf 'logs=%s/{before,after-025,after-050}.log\n' "${trial_dir#"$PWD"/}"
run_trial before 0.5 > "$trial_dir/before.log" 2>&1 &
before_pid=$!
run_trial after-025 0.25 > "$trial_dir/after-025.log" 2>&1 &
after_025_pid=$!
run_trial after-050 0.5 > "$trial_dir/after-050.log" 2>&1 &
after_050_pid=$!

failed=0
wait "$before_pid" || failed=1
wait "$after_025_pid" || failed=1
wait "$after_050_pid" || failed=1
cat "$trial_dir/before.log" "$trial_dir/after-025.log" "$trial_dir/after-050.log"
exit "$failed"
