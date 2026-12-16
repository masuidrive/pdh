#!/usr/bin/env bash
# Ticket test for GitHub issue 188: run the gate tests this ticket changed, in the staged layout
# that tools/test-shared-gate.sh builds, and write JUnit XML.
# Usage: test-ticket-local.sh [--junit OUTPUT]
#   BEFORE=1 stages scripts/ and checks/ of the first agreement (bbfd3b50) with the tests of HEAD,
#   to show which tests fail before the change.
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
if [[ ${1:-} == --junit && $# == 2 ]]; then
    report="$(python3 -c 'import sys; from pathlib import Path; print(Path(sys.argv[1]).resolve())' "$2")"
elif [[ $# != 0 ]]; then
    echo 'Usage: test-ticket-local.sh [--junit OUTPUT]' >&2
    exit 2
fi
for cli in claude codex; do
    if command -v "$cli" >/dev/null; then
        echo "remove $cli from PATH before running this test" >&2
        exit 2
    fi
done
cd "$tests_dir/../../.."
# A finished ticket is one directory deeper.
if [[ ! -f tools/test-shared-gate.sh ]]; then
    cd ..
fi
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R integration/. "$stage/"
cp "$(bash tools/ticket-sh.sh)" "$stage/ticket.sh"
mkdir -p "$stage/pdh" "$stage/tickets" "$stage/tests/gate" "$stage/scripts"
if [[ ${BEFORE:-} == 1 ]]; then
    git archive bbfd3b5076e6152f244cc5c39132ae5bf0336d21 scripts checks | tar -xf - -C "$stage/pdh"
    cp -R skills "$stage/pdh/"
else
    cp -R scripts checks skills "$stage/pdh/"
fi
cp tests/gate/test_pdh*.py "$stage/tests/gate/"
ln -sf current-ticket "$stage/current_ticket"
echo '/tmp/' > "$stage/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$stage/tickets/.gitignore"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$stage/ticket.sh"
cd "$stage/tests/gate"
python3 -B "$tests_dir/junit.py" "${report:-$stage/results.xml}" \
    test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close \
    test_pdh_ticket.TicketIntegrationTest.test_closed_check_requires_suite_for_ac_or_agreement \
    test_pdh.GateTest.test_added_check_runs_once_per_gate_even_for_a_name_exception \
    test_pdh.GateTest.test_closed_ticket_check_failure_still_stops_validation
