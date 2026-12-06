#!/usr/bin/env bash
# GitHub #127 のチケット試験。使い捨ての製品に、配布元の install.py（利用者の入口）で PDH を入れる。
# - 基点（初回合意の commit）: 書き換えていない生成器で手で書き足した製品に note が出て、そのとおりにすると手で足した行が消える。
# - 候補（引数の commit。既定は HEAD）: 同じ製品に note は出ない（rules あり・なし）。
#   生成器にコメントを足しただけの製品には note が出て、その note に作り直すと消える行と git diff AGENTS.md のことがあり、
#   note のとおり作り直すと手で足した行が消え、git diff AGENTS.md にその行が `-` で出る。
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=1484b330537886d554878cbbfb59abe2ffd6b0d7
candidate=$(git -C "$here" rev-parse "${1:-HEAD}")
failed=0

run() {  # 期待する終了コード、配布元の commit、場面
  local expect=$1 commit=$2 variant=${3:-} out rc
  out=$(bash "$here/reproduce-hand-edit.sh" "$commit" $variant 2>&1)
  rc=$?
  last=$(printf '%s\n' "$out" | tail -n 1)
  if [ "$rc" = "$expect" ]; then
    echo "ok   ${commit:0:7} ${variant:-(rules あり)}: rc=$rc $last"
  else
    echo "FAIL ${commit:0:7} ${variant:-(rules あり)}: rc=${rc}（期待 ${expect}）"
    printf '%s\n' "$out" | sed 's/^/    /'
    failed=1
  fi
}

run 3 "$base"
case $last in "note: note	AGENTS.md:"*) ;; *) echo "FAIL 基点で AGENTS.md: の note が出ていない: ${last}"; failed=1 ;; esac
run 0 "$candidate"
run 0 "$candidate" --no-rules
run 3 "$candidate" --modified-generator
case $last in
  *"will remove lines that exist only in AGENTS.md"*"git diff AGENTS.md before committing"*) echo "ok   note に消える行と git diff AGENTS.md のことがある" ;;
  *) echo "FAIL note に消える行と git diff AGENTS.md のことが無い: ${last}"; failed=1 ;;
esac
exit $failed
