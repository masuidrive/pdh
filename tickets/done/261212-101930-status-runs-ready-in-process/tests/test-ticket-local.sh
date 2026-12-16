#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$tests_dir/../../.."
# A finished ticket is one directory deeper.
if [[ ! -f tools/test-shared-gate.sh ]]; then
    cd ..
fi

stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R integration/. "$stage/"
cp "$(bash tools/ticket-sh.sh)" "$stage/ticket.sh"
mkdir -p "$stage/pdh" "$stage/before" "$stage/tickets" "$stage/tests/gate" "$stage/scripts"
cp -R scripts checks skills "$stage/pdh/"
cp tests/gate/test_pdh*.py "$stage/tests/gate/"
ln -sf current-ticket "$stage/current_ticket"
echo '/tmp/' > "$stage/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$stage/tickets/.gitignore"
git archive 1b8fc4f35d8110b450cc82fdc15801c74988736a scripts | tar -xf - -C "$stage/before"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
PYTHONPATH="$stage/tests/gate" python3 -B "$tests_dir/compare-ready.py" "$stage" "$@"
