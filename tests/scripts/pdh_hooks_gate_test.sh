#!/usr/bin/env bash
# 人の確認が要る 3 か所（完了条件の合意・close・独立検収への送信）を、確認に出す前の版でしていないかを
# pdh-hooks.sh の gate が git の記録から数えること、push 前の hook と最終レポートに届くことを検査する。
set -uo pipefail
ROOT_DIR=${PDH_TEST_ROOT:?test-distributed-scripts.sh が作る導入先を指定する}
HOOKS="$ROOT_DIR/.github/coding-bot/pdh-hooks.sh"
RUNNER="$ROOT_DIR/.github/coding-bot/run-action.sh"
TMP_DIR=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP_DIR"' EXIT
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR PR_INSTRUCTION CODING_BOT_PDH_DECISION_SEND CODING_BOT_START_SHA
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
export GIT_AUTHOR_NAME='検査用' GIT_AUTHOR_EMAIL='test@example.invalid'
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
checks=0 failures=0
must() { "$@" || { printf 'FAIL: 準備コマンドが失敗しました: %s\n' "$*" >&2; exit 1; }; }
equal() {
  checks=$((checks + 1))
  if [ "$2" != "$3" ]; then
    printf 'FAIL: %s: expected <%s>, got <%s>\n' "$1" "$3" "$2" >&2
    failures=$((failures + 1))
  fi
}

T=tickets/260101-000000-issue-1
D=tickets/done/260101-000000-issue-1
repo=""
new_repo() {  # $1=github_bot.close
  repo="$TMP_DIR/repo-$checks-$RANDOM"
  must mkdir -p "$repo/tickets"
  must git -C "$repo" init -q -b main
  printf 'github_bot:\n  close: %s\n' "$1" > "$repo/.ticket-config.yaml"
  printf '# Brief\n' > "$repo/product-brief.md"
  commit seed >/dev/null
}
commit() { must git -C "$repo" add -A; must git -C "$repo" commit -q --allow-empty -m "$1"; git -C "$repo" rev-parse HEAD; }
put() { must mkdir -p "$(dirname "$repo/$1")"; printf '%s\n' "${@:2}" > "$repo/$1"; }
# 完了条件を書いたチケット（合意は未記録）。$1=ticket のパス  $2=frontmatter の branch
ticket() {
  put "$1/ticket.md" '---' "branch: ${2:-agent/issue-1}" '---' '[完了条件](scope.md)'
  put "$1/scope.md" '## 独立検収' '- 保存した内容が開き直しても残る'
}
agree() { put "$1/progress.md" '- 初回合意 | 0123456789012345678901234567890123456789'; }
receipt() {  # $1=ticket のパス  残り=判定に送った版
  local rows="" candidate
  for candidate in "${@:2}"; do rows="$rows${rows:+,}{\"candidate\":\"$candidate\",\"result\":{\"verdict\":\"present\"}}"; done
  put "$1/decision.json" "[$rows]"
}
gate() {  # $1=label  $2=start  $3=phase  $4=期待する exit  $5=期待する違反の先頭の語（無ければ空）
  local output rc
  output=$(cd "$repo" && bash "$HOOKS" gate "$2" HEAD "$3" 1 2>/dev/null); rc=$?
  equal "$1 exit" "$rc" "$4"
  equal "$1 violation" "$(printf '%s\n' "$output" | sed -n 's/:.*//p' | paste -sd, -)" "$5"
}

# --- 1. 完了条件の合意 ---
new_repo merge; start=$(git -C "$repo" rev-parse HEAD)
ticket "$T"; agree "$T"; commit 'ticket and agreement in one run' >/dev/null
gate 'チケットを作った run で合意を記録' "$start" push 1 '完了条件の合意'
gate 'チケットを作った run で合意を記録（final）' "$start" final 1 '完了条件の合意'

new_repo merge; ticket "$T"; start=$(commit 'propose scope')
agree "$T"; commit 'agreement after a human turn' >/dev/null
gate '完了条件を push した次の run で合意を記録' "$start" push 0 ''

new_repo merge; ticket "$T"; put "$T/scope.md" '## 独立検収'; start=$(commit 'ticket without criteria')
ticket "$T"; agree "$T"; commit 'criteria and agreement in one run' >/dev/null
gate '条件が空だったチケットに、条件と合意を同じ run で記録' "$start" push 1 '完了条件の合意'

new_repo merge; start=$(git -C "$repo" rev-parse HEAD)
ticket tickets/260101-000000-issue-9 agent/issue-9; agree tickets/260101-000000-issue-9; commit 'another issue' >/dev/null
gate 'ほかの Issue のチケットは数えない' "$start" push 0 ''

new_repo merge; start=$(git -C "$repo" rev-parse HEAD)
ticket tickets/250101-000000-adopted agent/issue-1; agree tickets/250101-000000-adopted; commit 'adopted ticket' >/dev/null
gate '名指しで引き継いだチケットも frontmatter で数える' "$start" push 1 '完了条件の合意'

# --- 2. close ---
closing_repo() {  # $1=close の設定  $2=start に decision.json を置くか（yes|no）
  new_repo "$1"; ticket "$T"; agree "$T"
  tested=$(commit 'candidate')
  put "$T/suite-pass" "$tested"
  [ "$2" = no ] || receipt "$T" "$tested"
  start=$(commit 'records before the run')
}
move_done() { must mkdir -p "$repo/tickets/done"; must git -C "$repo" mv "$T" "$D"; commit 'close' >/dev/null; }

closing_repo merge yes; move_done
gate '検収の記録を push した次の run で close' "$start" push 0 ''

closing_repo merge no; receipt "$T" "$tested"; move_done
gate '判定を取った run で close' "$start" push 1 'close'

closing_repo merge yes
printf 'fix\n' > "$repo/product.txt"; fixed=$(commit 'fix after the approval request')
put "$T/suite-pass" "$fixed"; move_done
gate '承認を求めた後に直した版で close' "$start" push 1 'close'

closing_repo pr-merge no; receipt "$T" "$tested"; move_done
gate 'pr-merge は done への移動を承認の前に載せる' "$start" push 0 ''

closing_repo merge no
must mkdir -p "$repo/tickets/done"; must git -C "$repo" mv "$T" "tickets/done/260101-000000-CANCELED-issue-1"; commit cancel >/dev/null
gate 'cancel は数えない' "$start" push 0 ''

new_repo merge; put "$T/ticket.md" '---' 'branch: agent/issue-1' '---' '# 旧方式'; start=$(commit 'legacy ticket')
move_done
gate '旧方式のチケット（scope.md 無し）は数えない' "$start" push 0 ''

# --- 3. 独立検収への送信 ---
new_repo merge; ticket "$T"; agree "$T"; start=$(commit 'candidate shown to a person')
receipt "$T" "$start"; commit 'receipt' >/dev/null
gate '人に見せた版を送った' "$start" final 0 ''

new_repo merge; ticket "$T"; agree "$T"; start=$(commit 'before the run')
printf 'work\n' > "$repo/product.txt"; made=$(commit 'made in this run')
receipt "$T" "$made"; commit 'receipt' >/dev/null
gate 'この run で作った版を送った' "$start" final 1 '独立検収への送信'
gate '送信は push を止めない' "$start" push 0 ''
equal 'auto では数えない' "$(cd "$repo" && CODING_BOT_PDH_DECISION_SEND=auto bash "$HOOKS" gate "$start" HEAD final 1 2>/dev/null; echo $?)" 0

new_repo merge; ticket "$T"; agree "$T"; first=$(commit 'first candidate')
receipt "$T" "$first"; start=$(commit 'first receipt, held')
printf 'recheck\n' > "$repo/product.txt"; second=$(commit 'recheck made in this run')
receipt "$T" "$first" "$second"; commit 'second receipt' >/dev/null
gate '再確認の版もこの run で作って送った（前の行は数え直さない）' "$start" final 1 '独立検収への送信'

# --- 最終レポートに届く ---
must mkdir -p "$TMP_DIR/bin"
cat > "$TMP_DIR/bin/gh" <<'MOCK'
#!/usr/bin/env bash
case "${1:-} ${2:-}" in
  'issue view') echo OPEN ;;
  'label list') echo awaiting-reply ;;
  'api '*) echo true ;;
esac
MOCK
must chmod +x "$TMP_DIR/bin/gh"
new_repo merge; start=$(git -C "$repo" rev-parse HEAD)
ticket "$T"; agree "$T"; commit 'ticket and agreement in one run' >/dev/null
report=$(cd "$repo" && PATH="$TMP_DIR/bin:$PATH" GITHUB_REPOSITORY=example/project CODING_BOT_START_SHA="$start" \
  bash "$HOOKS" final 1 agent/issue-1 100 2>/dev/null <<< '完了条件に合意したので実装しました。')
equal 'final は違反を最終レポートに足す' "$(grep -c '^### ⚠ 人の確認より先に進んだ記録があります$' <<< "$report")" 1
equal 'final は違反の中身を書く' "$(grep -c '^- 完了条件の合意: ' <<< "$report")" 1
report=$(cd "$repo" && PATH="$TMP_DIR/bin:$PATH" GITHUB_REPOSITORY=example/project CODING_BOT_START_SHA="$(git -C "$repo" rev-parse HEAD)" \
  bash "$HOOKS" final 1 agent/issue-1 100 2>/dev/null <<< '続きを報告します。')
equal 'final は違反が無ければ足さない' "$(grep -c '人の確認より先に進んだ' <<< "$report")" 0

# --- push 前の hook: runner が置く hook が、違反の push を断り、取り消した push を通す ---
must awk '/^install_pdh_pre_push_hook\(\)/{copy=1} copy{print} copy && /^}$/{exit}' "$RUNNER" > "$TMP_DIR/install.sh"
new_repo merge; start=$(git -C "$repo" rev-parse HEAD)
must git clone -q --bare "$repo" "$TMP_DIR/origin.git"
must git -C "$repo" remote add origin "$TMP_DIR/origin.git"
must git -C "$repo" checkout -q -b agent/issue-1
(
  cd "$repo" || exit 1
  source "$TMP_DIR/install.sh"
  SCRIPT_DIR=$(dirname "$HOOKS") CODING_BOT_START_SHA=$start ISSUE_NUMBER=1 install_pdh_pre_push_hook
) || { printf 'FAIL: hook を置けない\n' >&2; exit 1; }
equal 'hook を置いた' "$(grep -c '^# coding-bot-pdh-pre-push$' "$repo/.git/hooks/pre-push")" 1
ticket "$T"; agree "$T"; commit 'ticket and agreement in one run' >/dev/null
rc=0; git -C "$repo" push -q origin agent/issue-1 > "$TMP_DIR/push.log" 2>&1 || rc=$?
equal '合意を先に記録した push を断る' "$rc" 1
equal '断った理由を出す' "$(grep -c '^完了条件の合意: ' "$TMP_DIR/push.log")" 1
equal 'origin に届いていない' "$(git -C "$TMP_DIR/origin.git" rev-parse --verify -q refs/heads/agent/issue-1 || echo none)" none
must git -C "$repo" rm -q "$T/progress.md"; commit 'take the agreement back' >/dev/null
rc=0; git -C "$repo" push -q origin agent/issue-1 > "$TMP_DIR/push.log" 2>&1 || rc=$?
equal '合意の行を取り消した push は通る' "$rc" 0

printf 'SUMMARY: pdh-hooks gate: %s checks, %s failures\n' "$checks" "$failures"
[ "$failures" -eq 0 ]
