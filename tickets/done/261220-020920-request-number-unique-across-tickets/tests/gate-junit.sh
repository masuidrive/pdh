#!/usr/bin/env bash
# tests/gate の試験を、repo に入っている pdh/（直す前の配布物の写し）ではなく、指定した版の scripts/ で回し、JUnit XML を書く。
# 置き方は tools/test-shared-gate.sh と同じ。一時ディレクトリはチケットの tmp/（git が無視する）の下に作り、消さずに残す。
# 使い方: bash gate-junit.sh <JUnit の出力先> <unittest の試験の名前>...
# 環境変数 PDH_GATE_SCRIPTS_REV があれば、その版の scripts/・checks/・skills/ を写す（試験のファイルは今の版のまま）。
set -euo pipefail
report=$1; shift
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/gate.XXXXXXXX")
ticket_sh=$(cd "$repo" && bash tools/ticket-sh.sh)
cp -R "$repo/integration/." "$root/"
cp "$ticket_sh" "$root/ticket.sh"
mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
if [ -n "${PDH_GATE_SCRIPTS_REV:-}" ]; then
  git -C "$repo" archive "$PDH_GATE_SCRIPTS_REV" scripts checks skills | tar -xf - -C "$root/pdh"
else
  cp -R "$repo/scripts" "$repo/checks" "$repo/skills" "$root/pdh/"
fi
cp "$repo"/tests/gate/test_pdh*.py "$root/tests/gate/"
ln -sf current-ticket "$root/current_ticket"
echo '/tmp/' > "$root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
cd "$root"
export GIT_CEILING_DIRECTORIES=$(dirname "$root")
export PDH_TICKET_SH=$ticket_sh PDH_WORKER=test-all PYTHONPATH=$root/tests/gate
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
python3 -B "$here/junit.py" "$report" "$@"
