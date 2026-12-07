#!/usr/bin/env bash
# GitHub #130 の場面: CLAUDE.md に stage 版の入口（@PDH-AGENTS.md）が残り、stage 版の生成器で作った AGENTS.md に
# 手で1行足した製品に、指定した commit の配布元の install.py（利用者の入口）で PDH を入れる。
# 使い方: bash reproduce.sh <配布元の commit> <場面>
#   ac1           AGENTS.md の末尾に手で1行足した（.claude/rules/db.md あり）
#   ac1-norules   同じ、.claude/rules/*.md なし
#   ac2           ac1 の製品で @PDH-AGENTS.md の行を先に手で消して commit した
#   ac3-inside    ac1 の製品で、手順書の中の1行も手で直した
#   ac3-flow      stage 版の製品に pdh-flow.md を配った 3554f6a を入れ（CLAUDE.md は @pdh-flow.md を取り込む）、手で1行足した
#   ac3-heading   ac1 の製品で、手順書の見出しの行頭に `#` を1字足した（反例 review-1。行の途中から一致させない）
# 終了コード: 0 = AC のとおり。3 = #130 が起きた（ac1: 止まり、文のとおり作り直すと手で足した行が消える。ac2: 手順書が残る。
#   ac3-*: 作り直すと行が消えることを書かない文で止まる）。2 = どちらとも違う。
# 最後の行に、導入のときに stderr に出た1行（無ければ (なし)）を `stopped: ` に続けて出す。
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
commit=$1; scene=$2
mkdir -p "$here/../tmp"
work=$(mktemp -d "$here/../tmp/run.XXXXXX")
# インストーラーが Codex の設定を書かないよう、codex のあるディレクトリを PATH から外す。
kept=; IFS=: read -r -a dirs <<<"$PATH"
for d in "${dirs[@]}"; do [ -x "$d/codex" ] || kept="${kept:+$kept:}$d"; done
export PATH=$kept
unset OPENAI_API_KEY
line='作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。'
hand='Codex だけに読ませる手書きの指示。'
fail() { echo "$*" >&2; echo "stopped: ${stopped:-(なし)}"; exit 2; }

git clone -q "$repo" "$work/dist" && git -C "$work/dist" checkout -q "$commit" || exit 1
p=$work/product; git init -q -b main "$p"; cd "$p" || exit 1
git config user.name Fixture; git config user.email fixture@example.test
mkdir -p scripts .codex
git -C "$repo" show 5bd6cf9:claude/templates/gen-agents-md.sh >scripts/gen-agents-md.sh
git -C "$repo" show 5bd6cf9:docs/PDH-AGENTS.md >PDH-AGENTS.md
printf '# 製品\n' >product-brief.md
claude_own='# プロジェクト概要\n\n@product-brief.md\n%s\n# 開発環境\n\n使い捨てのデータベースで試験する。\n'
printf "$claude_own" '@PDH-AGENTS.md
' >CLAUDE.md
[ "$scene" = ac1-norules ] || { mkdir -p .claude/rules; printf 'テーブルは削除しない。\n' >.claude/rules/db.md; }
printf 'project_doc_max_bytes = 65536\n' >.codex/config.toml
{ printf '#!/usr/bin/env bash\n'
  python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import install; print(install.SUITE_HEADER)' "$work/dist"
  printf 'exit 0\n'; } >scripts/test-all.sh
chmod +x scripts/test-all.sh
bash scripts/gen-agents-md.sh || exit 1
git add -A && git commit -qm "stage product" || exit 1
if [ "$scene" = ac3-flow ]; then
  git clone -q "$repo" "$work/former" && git -C "$work/former" checkout -q 3554f6a || exit 1
  python3 "$work/former/install.py" --target "$p" >/dev/null || exit 1
  git add -A && git commit -qm "install 3554f6a" || exit 1
  grep -qx '@pdh-flow.md' CLAUDE.md && bash scripts/gen-agents-md.sh --check || fail "3554f6a のあとの製品が想定と違う"
fi
printf '%s\n' "$hand" >>AGENTS.md
if [ "$scene" = ac3-heading ]; then
  python3 - <<'PY' || exit 1
from pathlib import Path
p = Path("AGENTS.md"); t = p.read_text()
heading = Path("PDH-AGENTS.md").read_text().splitlines()[0]
assert heading.startswith("# ") and t.count("\n" + heading + "\n") == 1
p.write_text(t.replace("\n" + heading + "\n", "\n#" + heading + "\n", 1))
PY
fi
if [ "$scene" = ac3-inside ]; then
  python3 - <<'PY' || exit 1
from pathlib import Path
p = Path("AGENTS.md"); t = p.read_text()
assert t.count("pdh-pm") >= 1
p.write_text(t.replace("pdh-pm", "pdh-pm（製品の注）", 1))
PY
fi
git commit -qam "hand edit" || exit 1
if [ "$scene" = ac2 ]; then
  printf "$claude_own" '' >CLAUDE.md
  git commit -qam "remove the stage import by hand" || exit 1
fi
before_agents=$(cat AGENTS.md; printf x); before_claude=$(cat CLAUDE.md; printf x)
stage=; if [ -e PDH-AGENTS.md ]; then stage=$(cat PDH-AGENTS.md; printf x); stage=${stage%x}; fi

python3 "$work/dist/install.py" --target "$p" >"$work/install.out" 2>"$work/install.err"; rc=$?
stopped=$(cat "$work/install.err")

check_current() {  # commit したあとの --check が変更の予定を出さずに「PDH already up to date」を出す
  git add -A && git commit -qm "$1" || exit 1
  local checked
  checked=$(python3 "$work/dist/install.py" --target "$p" --check) || fail "--check が失敗した"
  printf '%s\n' "$checked" | grep -qE $'^(create|update|delete|retain)\t' && fail "--check が変更を予定した: $checked"
  printf '%s\n' "$checked" | grep -qx 'PDH already up to date' || fail "--check: $checked"
}

case $scene in
  ac1|ac1-norules|ac2)
    if [ "$rc" != 0 ]; then
      [ "$scene" != ac2 ] || fail "ac2 で導入が止まった (rc=$rc)"
      case $stopped in *"run bash scripts/gen-agents-md.sh first"*) ;; *) fail "想定と違う文で止まった (rc=$rc)" ;; esac
      git status --porcelain | grep -q . && fail "止まったのに作業ツリーが変わった"
      bash scripts/gen-agents-md.sh || exit 1
      grep -qF "$hand" AGENTS.md && fail "文のとおり作り直しても手で足した行が残った"
      echo "stopped: $stopped"; exit 3
    fi
    if [ "$scene" = ac2 ] && grep -q 'pdh-pm' AGENTS.md; then echo "stopped: (なし)"; exit 3; fi
    [ ! -e PDH-AGENTS.md ] || fail "PDH-AGENTS.md が残った"
    grep -q $'^note\tAGENTS.md:' "$work/install.out" && fail "AGENTS.md: の note が出た"
    # AGENTS.md: 前から手順書（PDH-AGENTS.md の中身。この版は改行で終わる）の1か所を除き、末尾に1行足したもの。
    python3 - "${before_agents%x}" "$stage" "$line" <<'PY' || fail "AGENTS.md が「前 - 手順書 + 1行」と違う"
import sys
from pathlib import Path
before, stage, line = sys.argv[1:4]
assert stage.endswith("\n") and before.count(stage) == 1
assert Path("AGENTS.md").read_text() == before.replace(stage, "", 1) + line + "\n"
PY
    # CLAUDE.md: 入口の行を消し（ac2 は手で消してある）、末尾に1行足したもの。手で書き足していない製品と同じ。
    printf "$claude_own" '' >"$work/claude.expected"; printf '%s\n' "$line" >>"$work/claude.expected"
    cmp -s CLAUDE.md "$work/claude.expected" || fail "CLAUDE.md が「入口を消し1行を足したもの」と違う"
    grep -qF "$hand" AGENTS.md || fail "手で足した行が消えた"
    check_current "install PDH"
    echo "stopped: (なし)"; exit 0 ;;
  ac3-inside|ac3-flow|ac3-heading)
    [ "$rc" = 1 ] || fail "止まらなかった (rc=$rc)"
    git status --porcelain | grep -q . && fail "止まったのに作業ツリーが変わった"
    case $stopped in
      *"run bash scripts/gen-agents-md.sh first") echo "stopped: $stopped"; exit 3 ;;
    esac
    for phrase in "bash scripts/gen-agents-md.sh" "remove lines that exist only in AGENTS.md" "git diff AGENTS.md" "commit" "After installing PDH, restore the lines"; do
      case $stopped in *"$phrase"*) ;; *) fail "止まったときの文に「${phrase}」が無い: $stopped" ;; esac
    done
    # 文のとおりにする: 作り直し、git diff AGENTS.md で消えた行を見て commit し、入れ、残したい行を書き戻す。
    bash scripts/gen-agents-md.sh || exit 1
    git --no-pager diff AGENTS.md | grep -qxF -- "-$hand" || fail "git diff AGENTS.md に手で足した行が出ない"
    git commit -qam "regenerate AGENTS.md" || exit 1
    python3 "$work/dist/install.py" --target "$p" >/dev/null || fail "文のとおりにしたあとの導入が止まった"
    grep -qF "$hand" AGENTS.md && fail "作り直したのに手で足した行が残っている"
    printf '%s\n' "$hand" >>AGENTS.md
    check_current "install PDH and restore the hand-written line"
    grep -qF "$hand" AGENTS.md || fail "書き戻した行が消えた"
    echo "stopped: $stopped"; exit 0 ;;
  *) echo "unknown scene: $scene" >&2; exit 1 ;;
esac
