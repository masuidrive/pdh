#!/usr/bin/env bash
# GitHub #130 のチケット試験。使い捨ての製品に、配布元の install.py（利用者の入口）で PDH を入れる（reproduce.sh）。
# - 基点（初回合意の commit）: 入口が残る製品は止まり、文のとおり作り直すと手で足した行が消える（ac1）。入口を手で消すと
#   手順書が残る（ac2）。手順書だけを消せない製品は、行が消えることを書かない文で止まる（ac3-*）。どれも終了コード 3。
# - 候補（引数の commit。既定は HEAD）: どの場面も AC のとおり（終了コード 0）。
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=49c4396698628bea7f244f1962bd7a2ba39f61e6
candidate=$(git -C "$here" rev-parse "${1:-HEAD}")
failed=0

run() {  # 期待する終了コード、配布元の commit、場面
  local expect=$1 commit=$2 scene=$3 out rc last
  out=$(bash "$here/reproduce.sh" "$commit" "$scene" 2>&1)
  rc=$?
  last=$(printf '%s\n' "$out" | tail -n 1)
  if [ "$rc" = "$expect" ]; then
    echo "ok   ${commit:0:7} ${scene}: rc=${rc} ${last}"
  else
    echo "FAIL ${commit:0:7} ${scene}: rc=${rc}（期待 ${expect}）"
    printf '%s\n' "$out" | sed 's/^/    /'
    failed=1
  fi
}

for scene in ac1 ac2 ac3-inside ac3-flow ac3-heading; do run 3 "$base" "$scene"; done
for scene in ac1 ac1-norules ac2 ac3-inside ac3-flow ac3-heading; do run 0 "$candidate" "$scene"; done
exit $failed
