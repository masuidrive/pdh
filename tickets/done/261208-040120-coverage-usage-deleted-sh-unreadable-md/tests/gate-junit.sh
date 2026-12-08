#!/usr/bin/env bash
# tests/gate の試験（と、引数に .py のパスで渡したチケットの試験）を、repo に入っている pdh/（直す前の配布物の写し）ではなく、この版の scripts/ で回し、JUnit XML を書く。#134 のチケットの tests/ から写した（#141 は #140 の 261207-143547 のチケットから、#146・#147・#148 は #141 の 261207-230603 のチケットから写した）。
# 置き方は tools/test-shared-gate.sh と同じ。一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。
# GATE_SCRIPTS_REVISION=<commit> を渡すと、scripts/・checks/・skills/ をその commit のものにして回す（直す前の版と比べるため）。試験はこの版のもの。
# 使い方: bash gate-junit.sh <JUnit の出力先（絶対パス）> <unittest の試験の名前（例 test_pdh_status.NextTest.test_…）か、チケットの試験の .py のパス>...
set -euo pipefail
report=$1; shift
# 試験の名前のうち .py のパスは、下で一時ディレクトリへ移る前に、打った場所から見た絶対パスにする。
specs=()
for spec in "$@"; do
  case $spec in
    *.py) specs+=("$(cd "$(dirname "$spec")" && pwd -P)/$(basename "$spec")") ;;
    *) specs+=("$spec") ;;
  esac
done
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/gate.XXXXXXXX")
ticket_sh=$(cd "$repo" && bash tools/ticket-sh.sh)
cp -R "$repo/integration/." "$root/"
cp "$ticket_sh" "$root/ticket.sh"
mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
if [ -n "${GATE_SCRIPTS_REVISION:-}" ]; then
  git -C "$repo" archive "$GATE_SCRIPTS_REVISION" scripts checks skills | tar -x -C "$root/pdh"
else
  cp -R "$repo/scripts" "$repo/checks" "$repo/skills" "$root/pdh/"
fi
cp "$repo"/tests/gate/test_pdh*.py "$root/tests/gate/"
ln -sf current-ticket "$root/current_ticket"
echo '/tmp/' > "$root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
cd "$root"
# 一時ディレクトリはこの repo の中にあるので、試験の git がこの repo を見つけないようにする。
export GIT_CEILING_DIRECTORIES=$(dirname "$root")
export PDH_TICKET_SH=$ticket_sh PDH_WORKER=test-all PYTHONPATH=$root/tests/gate
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
python3 -B "$here/junit.py" "$report" "${specs[@]}"
