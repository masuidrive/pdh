#!/usr/bin/env bash
# GitHub #127 の場面: stage 版の gen-agents-md.sh で AGENTS.md を作り、手で1行書き足した製品に、
# 指定した commit の配布元から PDH を入れ、note が出たら note のとおりに作り直す。
# 使い方: bash reproduce-hand-edit.sh <配布元の commit> [--modified-generator | --no-rules]
#   --modified-generator: 生成器の末尾にコメントを1行足す（stage 版と違う生成器。出力は同じ）
#   --no-rules: .claude/rules/*.md を置かない
# 終了コード: 3 = 作り直しの note が出て、そのとおりにすると手で足した行が消えた。0 = note が出ず、手で足した行が残った。
#   2 = 導入の直後のファイルか二度目の --check が期待と違う。ほか（1 など）= 途中のコマンドが失敗した（set -e）。
# 使い捨ての製品はチケットの tmp/ に置く。最後の行に、導入のときに出た note を `note: ` に続けて出す。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
commit=$1
variant=${2:-}
mkdir -p "$here/../tmp"
work=$(mktemp -d "$here/../tmp/run.XXXXXX")
# インストーラーが Codex の設定を書かないよう、codex のあるディレクトリだけを PATH から外す。
kept=
IFS=: read -r -a dirs <<<"$PATH"
for d in "${dirs[@]}"; do [ -x "$d/codex" ] || kept="${kept:+$kept:}$d"; done
export PATH=$kept

git clone -q "$repo" "$work/dist"
git -C "$work/dist" checkout -q "$commit"
p=$work/product
git init -q -b main "$p"
git -C "$p" config user.name Fixture
git -C "$p" config user.email fixture@example.test
cd "$p"
mkdir -p scripts .codex .claude/rules
git -C "$repo" show 5bd6cf9:claude/templates/gen-agents-md.sh >scripts/gen-agents-md.sh
printf '# 製品\n' >product-brief.md
printf '@product-brief.md\n使い捨てのデータベースで試験する。\n' >CLAUDE.md
: >.codex/config.toml
[ "$variant" = --no-rules ] || printf 'テーブルは削除しない。\n' >.claude/rules/db.md
[ "$variant" != --modified-generator ] || printf '# 製品のコメント\n' >>scripts/gen-agents-md.sh
printf '#!/bin/sh\nexit 0\n' >scripts/test-all.sh
chmod +x scripts/test-all.sh
bash scripts/gen-agents-md.sh
hand='Codex だけに読ませる手書きの指示。'
printf '%s\n' "$hand" >>AGENTS.md
git add -A && git commit -qm "product with a hand-edited AGENTS.md"
before_agents=$(cat AGENTS.md; printf x)
before_claude=$(cat CLAUDE.md; printf x)

python3 "$work/dist/install.py" --target "$p" >"$work/install.out"
line='作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。'
# 導入の直後: 2つのファイルは「前のバイト列 + 1行 + 改行」に一致する（ほかの行は変わらない）。
[ "$(cat AGENTS.md; printf x)" = "${before_agents%x}$line"$'\n'x ] || { echo "AGENTS.md が前のバイト列 + 1行になっていない" >&2; exit 2; }
[ "$(cat CLAUDE.md; printf x)" = "${before_claude%x}$line"$'\n'x ] || { echo "CLAUDE.md が前のバイト列 + 1行になっていない" >&2; exit 2; }
git add -A && git commit -qm "install PDH"
checked=$(python3 "$work/dist/install.py" --target "$p" --check)
[ "$checked" = "PDH already up to date" ] || { echo "二度目の --check: $checked" >&2; exit 2; }

note=$(grep '^note	AGENTS.md:' "$work/install.out" || true)
if [ -z "$note" ]; then
  echo "note: (なし)"
  exit 0
fi
# note のとおり作り直し、commit の前の git diff AGENTS.md に手で足した行が `-` で出ることを確かめる。
bash scripts/gen-agents-md.sh
if grep -qF "$hand" AGENTS.md; then echo "作り直したあとも手で足した行が残った" >&2; exit 2; fi
git --no-pager diff AGENTS.md | grep -qxF -- "-$hand" || { echo "git diff AGENTS.md に手で足した行が出ない" >&2; exit 2; }
echo "note: ${note}"
exit 3
