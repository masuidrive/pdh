#!/usr/bin/env bash
# 反例 review-1 の場面: 文字コードが UTF-8 でないロケールで、新しい製品に install.py を --check、適用、--check の順に回す。
# 使い方: bash locale-repro.sh [install.py を取る commit（省略時は作業ツリーの install.py）]
# 製品と配布元の写しはチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。codex を PATH から外し、OPENAI_API_KEY を外す。
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
work=$(mktemp -d "$here/../tmp/locale.XXXXXXXX")
release=$work/release
mkdir -p "$release"
git -C "$repo" archive HEAD | tar -x -C "$release"
if [ -n "${1:-}" ]; then git -C "$repo" show "$1:install.py" > "$release/install.py"; fi
git -C "$release" init -q && git -C "$release" add -A && git -C "$release" -c user.name=F -c user.email=f@example.invalid commit -qm release
product=$work/product
git init -q --initial-branch=trunk "$product"
git -C "$product" -c user.name=F -c user.email=f@example.invalid commit -q --allow-empty -m empty
path=$(printf '%s' "$PATH" | tr ':' '\n' | while read -r d; do [ -x "$d/codex" ] || printf '%s\n' "$d"; done | paste -sd: -)
for flags in --check "" --check; do
  env -u OPENAI_API_KEY -u LANG -u PYTHONIOENCODING -u PYTHONUTF8 LC_ALL=en_US.ISO8859-1 PATH="$path" \
    python3 "$release/install.py" --target "$product" $flags > "$work/out" 2> "$work/err"
  rc=$?
  printf '== install.py %s: rc=%s\n' "${flags:-(apply)}" "$rc"
  grep -a -E '\.codex/hooks\.json|already up to date' "$work/out"
  head -c 300 "$work/err"
done
