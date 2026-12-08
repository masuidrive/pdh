#!/usr/bin/env bash
# このチケットで足した試験を、install.py だけを別の commit のものにした写しで回す（試験が前の版の誤りを見分けるかを確かめるため）。
# 写しはチケットの tmp/ の下に git archive で作り、消さずに残す（tmp/ は Git の無視対象）。作業ツリーは変えない。
# 使い方: bash old-install.sh <install.py を取る commit> <JUnit の出力先> <unittest の試験の名前>...
# codex を PATH から外し、OPENAI_API_KEY を外して回す。
set -euo pipefail
revision=$1 report=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/old-install.XXXXXXXX")
git -C "$repo" archive HEAD | tar -x -C "$root"
git -C "$repo" show "$revision:install.py" > "$root/install.py"
printf 'install.py from %s\n' "$(git -C "$repo" rev-parse "$revision")" > "$root/REVISION.txt"
path=$(printf '%s' "$PATH" | tr ':' '\n' | while read -r d; do [ -x "$d/codex" ] || printf '%s\n' "$d"; done | paste -sd: -)
cd "$root"
export GIT_CEILING_DIRECTORIES=$(dirname "$root")
env -u OPENAI_API_KEY PATH="$path" python3 -B "$here/junit.py" "$report" "$@"
