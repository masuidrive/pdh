#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
python=$(command -v python3)
release=$("$ticket_dir/tests/make-release-copy.sh" "${1:?導入する commit を指定する}")
product=$(mktemp -d "$ticket_dir/tmp/ignored-instruction.XXXXXXXX")
trap 'rm -rf "$product" "$release"' EXIT

# リンクを追跡し、リンク先の製品固有の案内だけを Git の無視対象にする。
git -C "$product" init -q
printf '# 試験用の製品\n' > "$product/product-brief.md"
printf '/local.md\n' > "$product/.gitignore"
printf '使い捨てのデータベースで試験する。\n' > "$product/local.md"
ln -s local.md "$product/AGENTS.md"
git -C "$product" add .gitignore AGENTS.md product-brief.md
git -C "$product" -c user.name='PDH Test' -c user.email='pdh@example.invalid' \
    -c core.hooksPath=/dev/null -c commit.gpgSign=false commit -qm '無視対象のファイルを案内として読む'
git -C "$product" check-ignore -q -- local.md

PATH=/usr/bin:/bin "$python" -B "$release/install.py" --target "$product"
printf '%s\n' 'Git が無視するリンク先があっても PDH の導入が通った'
