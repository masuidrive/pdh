#!/usr/bin/env bash
# Run the named gate tests in the tree that tools/test-shared-gate.sh builds, and write JUnit XML.
# usage: bash gate-junit.sh <JUnit output> <unittest name>...
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
report=$1
shift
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
cp -R scripts checks skills "$stage/pdh/"
cp tests/gate/test_pdh*.py "$stage/tests/gate/"
ln -sf current-ticket "$stage/current_ticket"
echo '/tmp/' > "$stage/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$stage/tickets/.gitignore"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
cd "$stage/tests/gate"
python3 -B "$tests_dir/junit.py" "$report" "$@"
