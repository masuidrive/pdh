#!/usr/bin/env bash
# gate-junit.sh と同じ配置の tests/gate を、Linux（docker の container）で回し、JUnit XML を書く。
# 配置は git archive で作るので、commit した版だけが入る。一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す。
# GATE_SCRIPTS_REVISION=<commit> を渡すと、scripts/・checks/・skills/ をその commit のものにする（試験は HEAD のもの）。
# PDH_LINUX_IMAGE で image を変えられる（既定は ubuntu:24.04 に python3・git・zsh を入れた pdh144-ubuntu-py:local）。
# 使い方: bash gate-linux.sh <JUnit の出力先> <unittest の試験の名前>...
set -euo pipefail
report=$1; shift
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/linux.XXXXXXXX")
mkdir -p "$root/layout/pdh" "$root/layout/tickets" "$root/layout/tests/gate" "$root/layout/scripts"
git -C "$repo" archive HEAD integration | tar -x -C "$root"
cp -R "$root/integration/." "$root/layout/"
git -C "$repo" archive "${GATE_SCRIPTS_REVISION:-HEAD}" scripts checks skills | tar -x -C "$root/layout/pdh"
git -C "$repo" archive HEAD tests/gate | tar -x -C "$root"
cp "$root"/tests/gate/test_pdh*.py "$root/layout/tests/gate/"
cp "$(cd "$repo" && bash tools/ticket-sh.sh)" "$root/layout/ticket.sh"
ln -sf current-ticket "$root/layout/current_ticket"
echo '/tmp/' > "$root/layout/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$root/layout/tickets/.gitignore"
cp "$here/junit.py" "$root/junit.py"
docker run --rm -v "$root":/in:ro -v "$(dirname "$report")":/out "${PDH_LINUX_IMAGE:-pdh144-ubuntu-py:local}" bash -c '
  set -eu
  cp -a /in/layout /work
  chown -R "$(id -u):$(id -g)" /work
  cd /work
  export PDH_TICKET_SH=/work/ticket.sh PDH_WORKER=test-all PYTHONPATH=/work/tests/gate
  export GIT_AUTHOR_NAME="PDH test" GIT_COMMITTER_NAME="PDH test"
  export GIT_AUTHOR_EMAIL=pdh@example.invalid GIT_COMMITTER_EMAIL=pdh@example.invalid
  head -2 /etc/os-release
  bash --version | head -1
  python3 -B /in/junit.py "/out/$0" "$@"
' "$(basename "$report")" "$@"
