#!/usr/bin/env bash
set -euo pipefail

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
source_root=$PWD
before_fix=bfb6c1e6
test_root=$(mktemp -d "${TMPDIR:-/tmp}/pdh-accepted-placeholder.XXXXXXXX")
trap 'rm -rf -- "$test_root"' EXIT

IFS=: read -r -a path_entries <<< "$PATH"
safe_path=
for dir in "${path_entries[@]}"; do
    [[ $dir == /* && ! -x $dir/claude && ! -x $dir/codex ]] || continue
    safe_path=${safe_path:+$safe_path:}$dir
done
export PATH="${safe_path:?No PATH entries remain after removing claude and codex}"
unset OPENAI_API_KEY

cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R scripts checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -s current-ticket "$test_root/current_ticket"
printf '/tmp/\n' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

placeholder_tests=(
    test_pdh.GateTest.test_ready_rejects_accepted_disposition_placeholders
    test_pdh_status.StatusTest.test_status_rejects_accepted_disposition_placeholders
)
compatibility_tests=(
    test_pdh.GateTest.test_ready_requires_current_counterexample_with_a_passing_disposition
    test_pdh.GateTest.test_ready_explains_how_to_remove_an_accepted_disposition_preamble
    test_pdh_status.StatusTest.test_status_explains_how_to_remove_an_accepted_disposition_preamble
    test_pdh_status.StatusTest.test_status_keeps_the_format_error_for_malformed_accepted_dispositions
    test_pdh_status.StatusTest.test_ready_rejects_evidence_placeholders_at_their_line
    test_pdh_status.StatusTest.test_lines_of_the_two_readers_come_ready_to_fill_in_too
    test_pdh_status.StatusTest.test_status_accepts_written_values_containing_ellipsis
)
export PYTHONPATH="$PWD/tests/gate"

echo 'Current scripts/ checks/ skills/'
python3 -B -m unittest -v "${placeholder_tests[@]}" "${compatibility_tests[@]}"

echo "Before the fix ($before_fix)"
# 同じ版の scripts/・checks/・skills/ を組にして比較する。
rm -rf pdh/scripts pdh/checks pdh/skills
git -C "$source_root" archive "$before_fix" scripts checks skills | tar -x -C pdh
python3 -B -m unittest -v "${compatibility_tests[@]}"
python3 -B - "${placeholder_tests[@]}" <<'PYTHON'
import sys
import unittest

from test_pdh import ACCEPTED_PLACEHOLDER_CASES, ACCEPTED_PLACEHOLDER_FIX

missing_guidance = f"AssertionError: {ACCEPTED_PLACEHOLDER_FIX!r} not found in "
expected_failures = 2 * len(ACCEPTED_PLACEHOLDER_CASES)  # counterexample and diff-review

for name in sys.argv[1:]:
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (result.testsRun != 1 or result.errors or result.skipped
            or len(result.failures) != expected_failures
            or any(not trace.splitlines()[-1].startswith(missing_guidance) for _, trace in result.failures)):
        sys.exit(f"{name} did not fail in every case because the placeholder guidance is missing")

print("Before the fix: placeholder tests failed for the expected reason, and compatibility tests passed")
PYTHON
