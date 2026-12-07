#!/usr/bin/env bash
# #133 の再現: bot が「scope.md を push する前に first-agreement を記録した」を見つけたとき、
# 人が読む文に first-agreement の語が入るか、stderr に command not found が出るかを見る。
# usage: reproduce.sh <pdh の repo のルート> <作業場所（新しいディレクトリ）>
set -uo pipefail
SRC=$1 WORK=$2
mkdir -p "$WORK"
HOOKS="$SRC/github-bot/pdh-hooks.sh"
RUNNER="$SRC/github-bot/.github/coding-bot/run-action.sh"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
unset PR_INSTRUCTION CODING_BOT_START_SHA

repo="$WORK/repo"
mkdir -p "$repo/tickets"
git -C "$repo" init -q -b main
printf 'github_bot:\n  close: merge\n' > "$repo/.ticket-config.yaml"
printf '# Brief\n' > "$repo/product-brief.md"
git -C "$repo" add -A && git -C "$repo" commit -q -m seed
start=$(git -C "$repo" rev-parse HEAD)
T=tickets/260101-000000-issue-1
mkdir -p "$repo/$T"
printf -- '---\nbranch: agent/issue-1\n---\n' > "$repo/$T/ticket.md"
printf -- '- 保存した内容が開き直しても残る\n' > "$repo/$T/scope.md"
printf -- '- first-agreement | 0123456789012345678901234567890123456789\n' > "$repo/$T/progress.md"
git -C "$repo" add -A && git -C "$repo" commit -q -m 'ticket and agreement in one run'

echo "=== A. pdh-hooks.sh gate（push 前の hook と最終レポートが使う違反の行） ==="
(cd "$repo" && bash "$HOOKS" gate "$start" HEAD push 1 >"$WORK/gate.out" 2>"$WORK/gate.err"); echo "rc=$?"
echo "--- stdout"; cat "$WORK/gate.out"
echo "--- stderr"; cat "$WORK/gate.err"

echo "=== B. run-action.sh の install_pdh_pre_push_hook（毎 run で hook を置く） ==="
awk '/^install_pdh_pre_push_hook\(\)/{copy=1} copy{print} copy && /^}$/{exit}' "$RUNNER" > "$WORK/install.sh"
git clone -q --bare "$repo" "$WORK/origin.git"
git -C "$repo" remote add origin "$WORK/origin.git"
git -C "$repo" checkout -q -b agent/issue-1
(cd "$repo" && source "$WORK/install.sh" && SCRIPT_DIR=$(dirname "$HOOKS") CODING_BOT_START_SHA=$start ISSUE_NUMBER=1 install_pdh_pre_push_hook) 2>"$WORK/install.err"
echo "--- install の stderr"; cat "$WORK/install.err"
echo "--- 置いた hook の、取り消し方を書く行"
grep -n '取り消してから' "$repo/.git/hooks/pre-push"

echo "=== C. push（hook が断る。agent が読む stderr） ==="
git -C "$repo" push -q origin agent/issue-1 >"$WORK/push.log" 2>&1; echo "rc=$?"
cat "$WORK/push.log"

echo "=== D. final（Issue に出す最終レポート。人が読む） ==="
mkdir -p "$WORK/bin"
cat > "$WORK/bin/gh" <<'MOCK'
#!/usr/bin/env bash
case "${1:-} ${2:-}" in
  'issue view') echo OPEN ;;
  'label list') echo awaiting-reply ;;
  'api '*) echo true ;;
esac
MOCK
chmod +x "$WORK/bin/gh"
(cd "$repo" && PATH="$WORK/bin:$PATH" GITHUB_REPOSITORY=example/project CODING_BOT_START_SHA="$start" \
  bash "$HOOKS" final 1 agent/issue-1 100 <<< '完了条件に合意したので実装しました。' >"$WORK/final.out" 2>"$WORK/final.err")
echo "--- stdout（最終レポート）"; cat "$WORK/final.out"; echo
echo "--- stderr（Actions の log）"; cat "$WORK/final.err"
