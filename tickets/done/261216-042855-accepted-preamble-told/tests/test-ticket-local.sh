#!/usr/bin/env bash
set -euo pipefail

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
source_root=$PWD
agreement=7a67fce79c3be816f4a2f8e4fd038be358654f58
test_root=$(mktemp -d "${TMPDIR:-/tmp}/pdh-accepted-preamble.XXXXXXXX")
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

preamble_tests=(
    test_pdh.GateTest.test_ready_explains_how_to_remove_an_accepted_disposition_preamble
    test_pdh_status.StatusTest.test_status_explains_how_to_remove_an_accepted_disposition_preamble
)
format_tests=(
    test_pdh.GateTest.test_ready_requires_current_counterexample_with_a_passing_disposition
    test_pdh_status.StatusTest.test_status_keeps_the_format_error_for_malformed_accepted_dispositions
    test_pdh_status.StatusTest.test_ready_rejects_evidence_placeholders_at_their_line
)
export PYTHONPATH="$PWD/tests/gate"

echo 'Current scripts/pdh.py'
python3 -B -m unittest -v "${preamble_tests[@]}" "${format_tests[@]}"

echo "First agreement scripts/ ($agreement)"
# scripts/pdh.py の初回合意の版を、同じ版の scripts/・checks/・skills/ と組にして置く。
# ベースの取り込みで scripts/ のほかのファイルが変わり、pdh.py だけを差し替えると組み合わせが合わなくなるため。
rm -rf pdh/scripts pdh/checks pdh/skills
git -C "$source_root" archive "$agreement" scripts checks skills | tar -x -C pdh
python3 -B -m unittest -v "${format_tests[@]}"
python3 -B - "${preamble_tests[@]}" <<'PY'
import sys
import unittest

from test_pdh import ACCEPTED_FORMAT_ERROR, ACCEPTED_PREAMBLE_REASON

missing_guidance = f"AssertionError: {ACCEPTED_PREAMBLE_REASON!r} not found in "

for name in sys.argv[1:]:
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    diagnostics = [line.removeprefix(missing_guidance)
                   for _, trace in result.failures for line in trace.splitlines()
                   if line.startswith(missing_guidance)]
    if (result.testsRun != 1 or result.errors or result.skipped or not result.failures
            or len(diagnostics) != len(result.failures)
            or not all(ACCEPTED_FORMAT_ERROR in diagnostic or "欄が雛形のまま" in diagnostic
                       for diagnostic in diagnostics)):
        sys.exit(f"{name} did not fail solely because the previous diagnostic lacks the preamble guidance")

print("First agreement: preamble tests failed for the expected reason, and format tests passed")
PY
