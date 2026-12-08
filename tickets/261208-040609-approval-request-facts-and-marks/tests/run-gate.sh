#!/usr/bin/env bash
# tests/gate の Fixture を使う試験のファイルを、ある pdh の checkout の scripts/・checks/・skills/ で回す（置き方は tools/test-shared-gate.sh と同じ）。一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。
# 使い方: bash run-gate.sh <pdh の checkout> <試験のファイル> [引数...]
set -euo pipefail
repo=$(cd "$1" && pwd -P); shift
spec=$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1"); shift
here=$(cd "$(dirname "$0")" && pwd -P)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/gate.XXXXXXXX")
ticket_sh=$(cd "$repo" && bash tools/ticket-sh.sh)
cp -R "$repo/integration/." "$root/"
cp "$ticket_sh" "$root/ticket.sh"
mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
cp -R "$repo/scripts" "$repo/checks" "$repo/skills" "$root/pdh/"
cp "$repo"/tests/gate/test_pdh*.py "$root/tests/gate/"
ln -sf current-ticket "$root/current_ticket"
echo '/tmp/' > "$root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
cd "$root/tests/gate"
export GIT_CEILING_DIRECTORIES=$(dirname "$root")
export PDH_TICKET_SH=$ticket_sh PDH_WORKER=test-all PYTHONPATH=$root/tests/gate
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
python3 -B "$spec" "$@"
