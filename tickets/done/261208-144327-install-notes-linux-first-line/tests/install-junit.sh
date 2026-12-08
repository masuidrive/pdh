#!/usr/bin/env bash
# tests/test_install_minimal.py の試験を、この版の配布物を取り出したディレクトリで回し、JUnit XML を書く。
# INSTALL_REVISION=<commit> を渡すと、install.py だけをその commit のものにする（試験はこの版のもの。前の版で落ちるかを見るため）。
# PDH_LINUX_IMAGE を渡すと、同じものを docker の container（既定 ubuntu:24.04 に python3・git・zsh を入れた image）で回す。
# 取り出しは git archive なので、commit した版だけが入る。一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す。
# 使い方: bash install-junit.sh <JUnit の出力先> <unittest の試験の名前>...
set -euo pipefail
report=$1; shift
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp" "$(dirname "$report")"
root=$(mktemp -d "$here/../tmp/install.XXXXXXXX")
git -C "$repo" archive HEAD | tar -x -C "$root"
if [ -n "${INSTALL_REVISION:-}" ]; then
  git -C "$repo" show "$INSTALL_REVISION:install.py" > "$root/install.py"
fi
cp "$here/junit.py" "$root/junit.py"
if [ -z "${PDH_LINUX_IMAGE:-}" ]; then
  cd "$root"
  # 一時ディレクトリはこの repo の中にあるので、試験の git がこの repo を見つけないようにする。
  export GIT_CEILING_DIRECTORIES=$(dirname "$root")
  env -u OPENAI_API_KEY python3 -B junit.py "$(cd "$(dirname "$report")" && pwd -P)/$(basename "$report")" "$@"
else
  docker run --rm -v "$root":/in:ro -v "$(cd "$(dirname "$report")" && pwd -P)":/out "$PDH_LINUX_IMAGE" bash -c '
    set -eu
    cp -a /in /work && cd /work
    head -2 /etc/os-release
    command -v codex >/dev/null && { echo "codex is on PATH" >&2; exit 1; }
    python3 -B junit.py "/out/$0" "$@"
  ' "$(basename "$report")" "$@"
fi
