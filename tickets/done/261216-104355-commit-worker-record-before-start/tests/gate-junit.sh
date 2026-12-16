#!/usr/bin/env bash
# 共有の gate 試験を tools/test-shared-gate.sh と同じ並べ方で用意し、名前を挙げた試験だけを junit.py で回す。
# 使い方: bash gate-junit.sh <JUnit の出力先> <試験の名前>...（例 test_pdh_status.NextTest.test_x）
# 並べた木はチケットの tmp/ の下に残る（Git の無視対象）。
set -eu
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); shift
here=$(cd "$(dirname "$0")" && pwd)
src=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/gate.XXXXXX")
cd "$src"
cp -R integration/. "$root/"
cp "$(bash tools/ticket-sh.sh)" "$root/ticket.sh"
mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
cp -R scripts checks skills "$root/pdh/"
cp tests/gate/test_pdh*.py "$root/tests/gate/"
ln -sf current-ticket "$root/current_ticket"
echo '/tmp/' > "$root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
cd "$root/tests/gate"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
exec python3 -B "$here/junit.py" "$out" "$@"
