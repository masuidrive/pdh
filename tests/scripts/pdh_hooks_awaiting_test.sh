#!/usr/bin/env bash
# awaiting-reply の宛先を、ネットワークを使わず gh の呼び出しで検査する。
set -uo pipefail
TMP_DIR=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP_DIR"' EXIT
checks=0
failures=0
fail() { printf 'FAIL: %s\n' "$*" >&2; failures=$((failures + 1)); }
must() { "$@" || { fail "準備コマンドが失敗しました: $*"; exit 1; }; }

# 呼び出し元の git 設定・index・hook が一時 repo に干渉しないようにする。
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GITHUB_BASE_REF GIT_CONFIG GIT_CONFIG_PARAMETERS
export GIT_CONFIG_COUNT=0 GIT_TEMPLATE_DIR=
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_NAME='検査用' GIT_AUTHOR_EMAIL='test@example.invalid'
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
export GIT_AUTHOR_DATE='2026-01-01T00:00:00Z'
export GIT_COMMITTER_DATE="$GIT_AUTHOR_DATE"
unset CODING_BOT_NOTIFY_FILE

ROOT_DIR=${PDH_TEST_ROOT:?test-distributed-scripts.sh が作る導入先を指定する}
HOOKS=""
for candidate in github-bot/pdh-hooks.sh .github/coding-bot/pdh-hooks.sh; do
  if [ -f "$ROOT_DIR/$candidate" ]; then
    HOOKS="$ROOT_DIR/$candidate"
    break
  fi
done
[ -n "$HOOKS" ] || { fail 'pdh-hooks.sh が見つかりません'; exit 1; }

must mkdir -p "$TMP_DIR/bin"
cat > "$TMP_DIR/bin/gh" <<'MOCK'
#!/usr/bin/env bash
set -uo pipefail
# %q で改行も escape し、1 呼び出しを必ず 1 行にする。引数境界は tab。
{ printf '%q\t' "$@"; printf '\n'; } >> "$GH_LOG"
case "${1:-} ${2:-}" in
  'pr list') printf '%s\n' "${FAKE_OPEN_PR:-}" ;;
  'issue view')
    [ "${FAKE_ISSUE_STATE-OPEN}" != fail ] || exit 1
    printf '%s\n' "${FAKE_ISSUE_STATE-OPEN}" ;;
  'issue edit') ;;
  'label list') printf '%s\n' awaiting-reply ;;
  'api '*) printf 'true\n' ;;
  *) printf '想定外の gh 呼び出し: %s\n' "$*" >&2; exit 1 ;;
esac
MOCK
must chmod +x "$TMP_DIR/bin/gh"
export PATH="$TMP_DIR/bin:$PATH"
export GITHUB_REPOSITORY=example/project
export GH_LOG="$TMP_DIR/gh.log"

# ticket: missing=未作成 / scope=完了条件を見せて合意待ち / work=合意済みで作業中 / done=done へ移動済み
expect() {
  local label=$1 cmd=$2 pr=$3 ticket=$4 expected=$5
  local repo dir output rc notify_kind
  checks=$((checks + 1))
  repo="$TMP_DIR/repo-$checks"
  must mkdir -p "$repo/tickets"
  must git -C "$repo" init -q -b main
  printf 'github_bot:\n  close: pr-merge\n' > "$repo/.ticket-config.yaml"
  if [ "$ticket" != missing ]; then
    dir="$repo/tickets/260101-000000-issue-1"
    [ "$ticket" != done ] || dir="$repo/tickets/done/260101-000000-issue-1"
    must mkdir -p "$dir"
    printf '# Issue 1\n' > "$dir/ticket.md"
    printf -- '- 保存した内容が開き直しても残る\n' > "$dir/scope.md"
    [ "$ticket" = scope ] || printf -- '- first-agreement | 0123456789012345678901234567890123456789\n' > "$dir/progress.md"
  fi
  : > "$GH_LOG"
  # final は stdin から最終レポートを読む。repo に remote は設定しない。
  output=$(cd "$repo" && FAKE_OPEN_PR="$pr" CODING_BOT_NOTIFY_FILE="$repo/notify" bash "$HOOKS" "$cmd" 1 test-branch 100 2>&1 <<< "${REPORT:-確認した結果を報告します。}"
  ); rc=$?
  if [ "$rc" -ne 0 ]; then
    fail "$label: exit ${rc}（期待 0）: $output"
    return
  fi
  expect_labels "$label" "$expected"
  if [ "$#" -ge 6 ]; then
    checks=$((checks + 1))
    notify_kind=$(sed -n 's/^kind=//p' "$repo/notify" 2>/dev/null)
    if [ "$notify_kind" != "$6" ]; then
      fail "$label: 通知 kind は <$6> を期待、実際は <$notify_kind>"
    else
      printf 'PASS: %s（通知 kind）\n' "$label"
    fi
  fi
  if [ "$#" -ge 7 ]; then
    checks=$((checks + 1))
    if [ "$(grep -c '^### 返事のしかた$' <<< "$output")" != "$7" ]; then
      fail "$label: 「返事のしかた」は $7 個を期待: $output"
    else
      printf 'PASS: %s（返事のしかた）\n' "$label"
    fi
  fi
}

expect_labels() {
  local label=$1 expected=$2 actual
  # awaiting-reply の操作だけを取り出し、番号と add/remove を引数単位で比較する。
  # 全操作を比較するので、期待する操作の欠落も、逆の操作の混入も検出する。
  actual=$(awk -F '\t' '
    $1 == "issue" && $2 == "edit" {
      for (i = 4; i < NF; i++) {
        if ($(i + 1) != "awaiting-reply") continue
        if ($i == "--add-label") print $3 " add"
        if ($i == "--remove-label") print $3 " remove"
      }
    }
  ' "$GH_LOG" | LC_ALL=C sort)
  expected=$(printf '%s\n' "$expected" | LC_ALL=C sort)
  if [ "$actual" != "$expected" ]; then
    fail "$label"
    printf '  期待:\n%s\n  実際:\n%s\n' "$expected" "$actual" >&2
  else
    printf 'PASS: %s\n' "$label"
  fi
}

expect_auth_failure() {
  local label=$1 engine=$2 branch=$3 expected=$4
  local engine_file="" candidate repo script_dir output rc
  checks=$((checks + 1))
  for candidate in "github-bot/.github/coding-bot/engines/_$engine.sh" ".github/coding-bot/engines/_$engine.sh"; do
    if [ -f "$ROOT_DIR/$candidate" ]; then
      engine_file="$ROOT_DIR/$candidate"
      break
    fi
  done
  if [ -z "$engine_file" ]; then
    fail "$label: engine ファイルが見つかりません"
    return
  fi
  repo="$TMP_DIR/repo-$checks"
  script_dir="$TMP_DIR/script-$checks"
  must mkdir -p "$repo/tickets" "$script_dir" "$TMP_DIR/home-$checks" "$TMP_DIR/codex-home-$checks"
  must git -C "$repo" init -q -b main
  must touch "$repo/product-brief.md"
  must cp "$HOOKS" "$script_dir/pdh-hooks.sh"
  : > "$GH_LOG"
  output=$({
    cd "$repo" || exit 2
    # run-action.sh と同様に、未設定の認証変数を空として評価する。
    set +u
    post_error_comment() { :; }
    ISSUE_NUMBER=1  # Codex は source 時にも参照する。
    source "$engine_file" || exit 2
    unset CLAUDE_CODE_OAUTH_TOKEN CODING_BOT_CODEX_AUTH_JSON OPENAI_API_KEY TRUSTED_LINKED_ISSUE
    export CODEX_HOME="$TMP_DIR/codex-home-$checks" HOME="$TMP_DIR/home-$checks"
    if [ -n "$branch" ]; then
      BRANCH_NAME="$branch"
    else
      unset BRANCH_NAME
    fi
    SCRIPT_DIR="$script_dir"
    export FAKE_OPEN_PR=11
    engine_setup_auth
  } 2>&1); rc=$?
  if [ "$rc" -ne 1 ]; then
    fail "$label: exit ${rc}（期待 1）: $output"
    return
  fi
  expect_labels "$label" "$expected"
}

expect '1. failed + open PR 11' failed 11 missing $'1 remove\n11 add' failed
expect '2. failed + PR 無し' failed '' missing '1 add' failed
expect '3. start + open PR 11' start 11 missing $'1 remove\n11 remove'
expect '4. start + PR 無し' start '' missing '1 remove'
# run が終わって Issue が開いていれば、チケットの状態に関わらず人の番である。
expect '5. final（合意待ち）+ PR 無し' final '' scope '1 add' ticket_gate 1
expect '6. final（作業中）+ open PR 11' final 11 work $'1 remove\n11 add' blocked 1
expect '7. final（作業中）+ PR 無し' final '' work '1 add' blocked 1
expect '8. final（ticket 未作成）+ PR 無し' final '' missing '1 add' question 1
expect '9. final（done 済み）+ open PR 11' final 11 done $'1 remove\n11 add' close_gate 1
expect '10. final（done 済み）+ PR 無し' final '' done '1 add' question 1
# Issue を閉じた run は、誰も待っていない。状態を読めないときは、人の番を消さない。
FAKE_ISSUE_STATE=CLOSED expect '11. final + issue CLOSED + PR 無し' final '' work '1 remove' '' 0
FAKE_ISSUE_STATE=CLOSED expect '12. final + issue CLOSED + open PR 11' final 11 done $'1 remove\n11 remove' '' 0
FAKE_ISSUE_STATE=fail expect '13. final + view 失敗' final '' missing '1 add' question 1
FAKE_ISSUE_STATE='' expect '14. final + view 空' final '' missing '1 add' question 1
# agent が返事の例を書いていれば、案内を重ねない。
REPORT='完了条件はこれでよいですか。返事は `🤖 Q1=1` です。' expect '15. final（返事の例あり）' final '' scope '1 add' ticket_gate 0
REPORT='PR の CI が緑になったら Merge を押してください。' expect '16. final（Merge の案内あり）' final 11 done $'1 remove\n11 add' close_gate 0

# 共通関数への集約を、コメント以外のラベル操作行が 2 行以下かで検査する。
# --add-label / --remove-label と "--${action}-label" の両方を数える。
checks=$((checks + 1))
label_lines=$(awk '
  /^[[:space:]]*#/ {next}
  /-label"?[[:space:]]+"\$AWAITING_LABEL"/ {n++}
  END {print n + 0}
' "$HOOKS")
if [ "$label_lines" -le 2 ]; then
  printf 'PASS: 構造検査（ラベル操作が 2 行以下）\n'
else
  fail "構造検査（ラベル操作が 2 行以下）: $label_lines 行"
fi

expect_auth_failure '17. codex の認証失敗 + open PR 11' codex test-branch $'1 remove\n11 add'
expect_auth_failure '18. claude の認証失敗 + open PR 11' claude test-branch $'1 remove\n11 add'
expect_auth_failure '19. codex の認証失敗 + BRANCH_NAME 未設定' codex '' '1 add'

if [ "$failures" -ne 0 ]; then
  printf 'FAIL: pdh-hooks awaiting-reply (%s/%s checks failed)\n' "$failures" "$checks" >&2
  exit 1
fi
printf 'PASS: pdh-hooks awaiting-reply (%s checks)\n' "$checks"
