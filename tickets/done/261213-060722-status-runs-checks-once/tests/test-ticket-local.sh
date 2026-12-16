#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
if [[ ${1:-} == --junit && $# == 2 ]]; then
    report="$(python3 -c 'import sys; from pathlib import Path; print(Path(sys.argv[1]).resolve())' "$2")"
elif [[ $# != 0 ]]; then
    echo 'Usage: test-ticket-local.sh [--junit OUTPUT]' >&2
    exit 2
fi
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
git archive 2566cf584b40a3d43f4963738d32608efffaf915 scripts checks | tar -xf - -C "$stage/before"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
cd "$stage/tests/gate"
python3 -B "$tests_dir/junit.py" "${report:-$stage/results.xml}" "$tests_dir/compare_ready.py"
