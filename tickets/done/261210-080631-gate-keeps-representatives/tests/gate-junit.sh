#!/usr/bin/env bash
# このチケットの AC に当たる tests/gate の試験を、tools/test-shared-gate.sh と同じ配置で回し、JUnit XML を書く。
# 使い方: bash gate-junit.sh <JUnit の出力先> <unittest の試験の名前>...
set -eu
mkdir -p "$(dirname "$1")"
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
shift
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
work=tickets/$(basename "$(dirname "$here")")
mkdir -p "$work/tmp"
test_root=$(mktemp -d "$PWD/$work/tmp/gate.XXXXXX")
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R scripts checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$test_root/ticket.sh"
cd tests/gate
python3 -B "$here/junit.py" "$out" "$@"
