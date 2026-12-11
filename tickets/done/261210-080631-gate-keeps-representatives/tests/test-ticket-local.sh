#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
# The extra level for a closed ticket is the tickets/done directory.
cd ../../..
if [[ ${PWD##*/} == tickets ]]; then
  cd ..
fi

mkdir -p "$here/../tmp"
test_root=$(mktemp -d "$here/../tmp/gate.XXXXXX")
trap 'rm -rf -- "$test_root"' EXIT

cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R scripts checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
cp "$here"/moved_test_*.py "$test_root/tests/gate/"
ln -s current-ticket "$test_root/current_ticket"
printf '/tmp/\n' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"

junit="$here/junit.py"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$test_root/ticket.sh"
cd "$test_root/tests/gate"
python3 -B "$junit" "$here/../tmp/gate-moves.junit.xml" moved_test_pdh_status
