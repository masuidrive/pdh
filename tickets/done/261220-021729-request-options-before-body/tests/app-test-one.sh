#!/usr/bin/env bash
# Run one gate test the way tools/test-shared-gate.sh lays the files out, against the tree in $1.
# Usage: app-test-one.sh <tree> <test-name-pattern> <work-dir>
set -eu
tree=$1 pattern=$2 root=$3
mkdir -p "$root"
cp -R "$tree/integration/." "$root/"
cp "$(cd "$tree" && bash tools/ticket-sh.sh)" "$root/ticket.sh"
mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
cp -R "$tree/scripts" "$tree/checks" "$tree/skills" "$root/pdh/"
cp "$tree"/tests/gate/test_pdh*.py "$root/tests/gate/"
ln -sf current-ticket "$root/current_ticket"
echo '/tmp/' > "$root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
cd "$root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
python3 --version
python3 -B -m unittest discover -s tests/gate -p 'test_pdh_status.py' -k "$pattern" -v
