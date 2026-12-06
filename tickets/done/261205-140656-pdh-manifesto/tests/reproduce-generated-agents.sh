#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
python=$(command -v python3)
revision=${1:?導入する commit を指定する}
if [[ $# -gt 2 || (${2:-} != "" && ${2:-} != --modified-generator && ${2:-} != --modified-output) ]]; then
    printf '%s\n' '使い方  reproduce-generated-agents.sh <commit> [--modified-generator | --modified-output]' >&2
    exit 2
fi
release=$("$ticket_dir/tests/make-release-copy.sh" "$revision")
product=$(mktemp -d "$ticket_dir/tmp/generated-agents.XXXXXXXX")
trap 'rm -rf "$product" "$release"' EXIT

# 旧い PDH の取り込み行はなく、生成器と製品固有の rules が残る状態を作る。
git -C "$product" init -q
git -C "$product" config user.name 'PDH Test'
git -C "$product" config user.email 'pdh@example.invalid'
mkdir -p "$product/scripts" "$product/.claude/rules" "$product/.codex"
git -C "$repo" show 5bd6cf9:claude/templates/gen-agents-md.sh > "$product/scripts/gen-agents-md.sh"
if [[ ${2:-} == --modified-generator ]]; then
    printf '# project comment\n' >> "$product/scripts/gen-agents-md.sh"
elif [[ ${2:-} == --modified-output ]]; then
    sed -i.bak 's/手で直さない。/製品の生成器。/' "$product/scripts/gen-agents-md.sh"
    rm "$product/scripts/gen-agents-md.sh.bak"
fi
: > "$product/.codex/config.toml"
printf '@product-brief.md\n使い捨てのデータベースで試験する。\n' > "$product/CLAUDE.md"
printf '# 試験用の製品\n' > "$product/product-brief.md"
printf 'テーブルは削除しない。\n' > "$product/.claude/rules/db.md"
bash "$product/scripts/gen-agents-md.sh"
bash "$product/scripts/gen-agents-md.sh" --check
git -C "$product" add -A
git -C "$product" -c core.hooksPath=/dev/null -c commit.gpgSign=false commit -qm '製品の案内を生成する'

PATH=/usr/bin:/bin "$python" -B "$release/install.py" --target "$product"
git -C "$product" add -A
git -C "$product" -c core.hooksPath=/dev/null -c commit.gpgSign=false commit -qm 'PDH を導入する'
bash "$product/scripts/gen-agents-md.sh" --check
printf '%s\n' 'gen-agents-md.sh --check が通った'
