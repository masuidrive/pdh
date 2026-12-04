#!/usr/bin/env bash
# ticket の対応付けと、対応付けた ticket の記録から決まる通知・ラベル・完了条件の表示を検査する。
set -uo pipefail
ROOT_DIR=${PDH_TEST_ROOT:?test-distributed-scripts.sh が作る導入先を指定する}
HOOKS="$ROOT_DIR/.github/coding-bot/pdh-hooks.sh"
TMP_DIR=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP_DIR"' EXIT
export LC_ALL=C GITHUB_REPOSITORY=example/project
unset CODING_BOT_GH_PAT
checks=0 failures=0
must() { "$@" || exit 1; }
equal() {
  checks=$((checks + 1))
  if [ "$2" != "$3" ]; then
    printf 'FAIL: %s: expected <%s>, got <%s>\n' "$1" "$3" "$2" >&2
    failures=$((failures + 1))
  fi
}
must mkdir -p "$TMP_DIR/bin"
cat > "$TMP_DIR/bin/gh" <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$GH_LOG"
case "$1 $2" in
  'pr list') printf '%s\n' "${FAKE_OPEN_PR-11}" ;;
  'issue view') echo OPEN ;;
  'issue edit') ;;
  'label list') printf '%s\n' awaiting-reply ;;
  'api '*) echo true ;;
  *) echo "Unexpected gh: $*" >> "$UNEXPECTED"; exit 1 ;;
esac
MOCK
# final が git で読むのは、suite-pass の版が今の版かどうかだけ（gate は CODING_BOT_START_SHA があるときだけ動く）。
# 読むだけの merge-base と diff は本物へ渡し、ほかは失敗にする。
REAL_GIT=$(command -v git) || exit 1
export REAL_GIT
cat > "$TMP_DIR/bin/git" <<'MOCK'
#!/usr/bin/env bash
case "$1" in merge-base|diff) exec "$REAL_GIT" "$@" ;; esac
echo "Unexpected git: $*" >> "$UNEXPECTED"
exit 1
MOCK
must chmod +x "$TMP_DIR/bin/gh" "$TMP_DIR/bin/git"
export PATH="$TMP_DIR/bin:$PATH"
export UNEXPECTED="$TMP_DIR/unexpected"

# phase: scope=完了条件を見せて合意待ち / work=合意済みで作業中 / ready=全体試験の記録がある
ticket() {
  local path=$1 branch=$2 phase=$3 marker=$4 issue=${5:-}
  must mkdir -p "$path"
  printf '%s\n' '---' > "$path/ticket.md"
  [ "$branch" = - ] || printf 'branch: %s\n' "$branch" >> "$path/ticket.md"
  [ -z "$issue" ] || printf 'issue: %s\n' "$issue" >> "$path/ticket.md"
  printf '%s\n' '---' '[完了条件](scope.md)' >> "$path/ticket.md"
  printf '%s\n' "- $marker complete" "- $marker pending" > "$path/scope.md"
  printf '%s\n' "- $marker complete | 0123456789012345678901234567890123456789 | 画面で確かめた" > "$path/evidence.md"
  printf '%s\n' '- 経緯' > "$path/progress.md"
  [ "$phase" = scope ] || printf '%s\n' '- first-agreement | 0123456789012345678901234567890123456789' >> "$path/progress.md"
  [ "$phase" != ready ] || printf '%s\n' '0123456789012345678901234567890123456789' > "$path/suite-pass"
}

# suite-pass の版と、そのあとの commit を作る。how: fresh=記録だけ足す / product=試験のあとに製品を直す /
# reopened=done から戻す / unrelated=HEAD の祖先でない版を書く
suite_history() {
  local dir=$1 how=$2 done_dir sha
  local -a g=("$REAL_GIT" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false)
  done_dir="tickets/done/${dir##*/}"
  "${g[@]}" init -q . && printf 'v1\n' > product.txt || return 1
  if [ "$how" = reopened ]; then
    # close した版で試験を通し、そのあと reopen で作業中に戻した。製品は変えていない。
    mkdir -p tickets/done && mv "$dir" "$done_dir" && "${g[@]}" add -A && "${g[@]}" commit -qm closed || return 1
    "${g[@]}" rev-parse HEAD > "$done_dir/suite-pass"
    "${g[@]}" add -A && "${g[@]}" commit -qm suite || return 1
    mv "$done_dir" "$dir" && "${g[@]}" add -A && "${g[@]}" commit -qm reopen
    return
  fi
  "${g[@]}" add -A && "${g[@]}" commit -qm product || return 1
  sha=$("${g[@]}" rev-parse HEAD)
  # HEAD の祖先でない版。
  [ "$how" != unrelated ] || sha=$("${g[@]}" commit-tree "$("${g[@]}" write-tree)" -m other) || return 1
  printf '%s\n' "$sha" > "$dir/suite-pass"
  printf '%s\n' '- 全体試験' >> "$dir/progress.md"
  "${g[@]}" add -A && "${g[@]}" commit -qm records || return 1
  [ "$how" != product ] || { printf 'v2\n' > product.txt && "${g[@]}" commit -qam 'half fix'; }
}

run_case() (
  # 各ケースは独立した cwd・通知ファイルを使う。親へは集計だけ返す。
  local scenario=$1 selected=$2 state=$3 phase=$4 duplicate=${5:-no}
  local repo="$TMP_DIR/$scenario" cmd output rc expected_kind labels expected_labels expected_guide
  checks=0 failures=0
  must mkdir -p "$repo/tickets"
  cd "$repo" || exit 1
  printf 'github_bot:\n  close: pr-merge\n' > .ticket-config.yaml
  case "$scenario" in
    named) ticket tickets/a-issue-1 unrelated work selected ;;
    adopted) ticket tickets/a-adopted agent/issue-1 work selected ;;
    gate) ticket tickets/a-adopted agent/issue-1 scope selected ;;
    ready-active) ticket tickets/a-adopted agent/issue-1 ready selected; must suite_history tickets/a-adopted fresh ;;
    ready-stale) ticket tickets/a-adopted agent/issue-1 ready selected; must suite_history tickets/a-adopted product ;;
    ready-reopened) ticket tickets/a-adopted agent/issue-1 ready selected; must suite_history tickets/a-adopted reopened ;;
    ready-unrelated) ticket tickets/a-adopted agent/issue-1 ready selected; must suite_history tickets/a-adopted unrelated ;;
    ready-uncommitted) ticket tickets/a-adopted agent/issue-1 ready selected ;;
    done-named) ticket tickets/done/a-issue-1 unrelated ready selected ;;
    done-adopted) ticket tickets/done/a-adopted agent/issue-1 ready selected ;;
    quoted) ticket tickets/a-adopted '"agent/issue-1" # adopted' work selected ;;
    single-quoted) ticket tickets/a-adopted "'agent/issue-1'" work selected ;;
    issue-only) ticket tickets/a-adopted - work selected 1 ;;
    issue-after-branch) ticket tickets/a-adopted unrelated work selected 1 ;;
    issue-quoted) ticket tickets/a-adopted - work selected '"1" # adopted' ;;
    issue-single-quoted) ticket tickets/a-adopted - work selected "'1'" ;;
    done-issue) ticket tickets/done/a-adopted - ready selected 1 ;;
    done-without-pr) ticket tickets/done/a-adopted agent/issue-1 ready selected ;;
    done-closed) ticket tickets/done/a-adopted agent/issue-1 ready selected ;;
    issue-body-only)
      ticket tickets/a-other - work wrong 10
      printf '\nissue: 1\n' >> tickets/a-other/ticket.md ;;
    issue-before-done-name)
      ticket tickets/done/a-issue-1 unrelated ready wrong
      ticket tickets/z-adopted - work selected 1 ;;
    mixed-frontmatter)
      ticket tickets/z-adopted agent/issue-1 work wrong
      ticket tickets/a-adopted unrelated work selected 1 ;;
    branch-with-other-issue) ticket tickets/a-adopted agent/issue-1 work selected 10 ;;
    missing) ;;
    body-only)
      ticket tickets/a-other agent/issue-10 work wrong
      printf '\nbranch: agent/issue-1\n' >> tickets/a-other/ticket.md ;;
    name-priority)
      ticket tickets/a-adopted agent/issue-1 work wrong
      ticket tickets/z-issue-1 unrelated work selected ;;
    done-name-priority)
      ticket tickets/a-adopted agent/issue-1 work selected
      ticket tickets/done/z-issue-1 unrelated ready wrong ;;
    adopted-after-done)
      ticket tickets/done/a-issue-1 agent/issue-1 ready wrong
      ticket tickets/z-adopted agent/issue-1 scope selected ;;
    done-name-before-frontmatter)
      ticket tickets/done/a-adopted agent/issue-1 work wrong
      ticket tickets/done/z-issue-1 unrelated ready selected ;;
    duplicate-names)
      ticket tickets/z-issue-1 unrelated work wrong
      ticket tickets/a-issue-1 unrelated work selected ;;
    duplicate-branches)
      ticket tickets/z-adopted agent/issue-1 work wrong
      ticket tickets/a-adopted agent/issue-1 work selected ;;
    active-done)
      ticket tickets/done/a-adopted agent/issue-1 work wrong
      ticket tickets/z-adopted agent/issue-1 work selected ;;
  esac
  export FAKE_OPEN_PR=11
  [ "$scenario" != done-without-pr ] || FAKE_OPEN_PR=''
  export GH_LOG="$repo/gh.log" CODING_BOT_NOTIFY_FILE="$repo/notify"
  for cmd in progress failed start final; do
    : > "$GH_LOG"
    rm -f "$CODING_BOT_NOTIFY_FILE"
    output=$(bash "$HOOKS" "$cmd" 1 agent/issue-1 100 2> "$repo/stderr" <<< 'Report'); rc=$?
    equal "$scenario/$cmd exit" "$rc" 0
    expected_kind='' expected_labels='' expected_guide=''
    case "$cmd" in
      progress)
        if [ "$state" = active ]; then
          equal "$scenario/progress" "$output" $'**完了条件 1/2**\n✅ selected complete\n⬜ selected pending'
        else
          equal "$scenario/progress" "$output" ''
        fi ;;
      start) expected_labels=$'1 remove awaiting-reply\n11 remove awaiting-reply' ;;
      failed)
        expected_kind=failed
        expected_labels=$'1 remove awaiting-reply\n11 add awaiting-reply' ;;
      final)
        expected_labels=$'1 remove awaiting-reply\n11 add awaiting-reply'
        expected_guide='🤖 を付けたコメントで返してください'
        case "$state/$phase" in
          missing/*) expected_kind=question ;;
          # done は、bot の PR が開いていれば Merge 待ち。pr-merge なので Merge の案内を足す。
          done/*) expected_kind=close_gate expected_guide='Merge が完了の承認です' ;;
          active/scope) expected_kind=ticket_gate ;;
          # done へ移す前の Merge では Issue が閉じないので、Merge は案内しない。
          active/ready) expected_kind=close_gate ;;
          # suite-pass が今の版を指さない（試験のあとに製品を直した、reopen した、版を読めない）。
          active/stale) expected_kind=blocked ;;
          *) expected_kind=blocked ;;
        esac ;;
    esac
    if [ "$scenario" = done-without-pr ]; then
      case "$cmd" in
        start) expected_labels='1 remove awaiting-reply' ;;
        failed) expected_labels='1 add awaiting-reply' ;;
        # PR が無い done は、閉じた仕事への再依頼として、質問への返事を待つ。
        final) expected_labels='1 add awaiting-reply' expected_kind=question expected_guide='🤖 を付けたコメントで返してください' ;;
      esac
    fi
    if [ "$cmd" = final ]; then
      equal "$scenario/final keeps report" "${output%%$'\n'*}" Report
      equal "$scenario/final guide" "$(grep -cF "$expected_guide" <<< "$output")" 1
    fi
    labels=$(awk '$1 == "issue" && $2 == "edit" {for(i=4;i<NF;i++) {if($i=="--add-label") print $3 " add " $(i+1); if($i=="--remove-label" && $(i+1)=="awaiting-reply") print $3 " remove " $(i+1)}}' "$GH_LOG")
    equal "$scenario/$cmd labels" "$labels" "$expected_labels"
    if [ -n "$expected_kind" ]; then
      equal "$scenario/$cmd notify" "$(cat "$CODING_BOT_NOTIFY_FILE" 2>/dev/null)" "$(printf 'issue=1\nkind=%s\ncomment_id=100\npr=%s\nstage=' "$expected_kind" "$FAKE_OPEN_PR")"
    else
      equal "$scenario/$cmd no notify" "$([ -f "$CODING_BOT_NOTIFY_FILE" ] && echo exists)" ''
    fi
    # start と failed は ticket を読まない。
    if [ "$duplicate" = yes ] && [ "$cmd" != start ] && [ "$cmd" != failed ]; then
      equal "$scenario/$cmd ambiguity log" "$(grep -c '複数' "$repo/stderr")" 1
      equal "$scenario/$cmd selected path log" "$(grep -cF "$selected" "$repo/stderr")" 1
    fi
  done
  printf '%s %s\n' "$checks" "$failures" > "$repo/counts"
)

while read -r scenario selected state phase duplicate; do
  must run_case "$scenario" "$selected" "$state" "$phase" "$duplicate"
  read -r case_checks case_failures < "$TMP_DIR/$scenario/counts"
  checks=$((checks + case_checks)); failures=$((failures + case_failures))
done <<'CASES'
named tickets/a-issue-1 active work no
adopted tickets/a-adopted active work no
gate tickets/a-adopted active scope no
ready-active tickets/a-adopted active ready no
ready-stale tickets/a-adopted active stale no
ready-reopened tickets/a-adopted active stale no
ready-unrelated tickets/a-adopted active stale no
ready-uncommitted tickets/a-adopted active stale no
done-named tickets/done/a-issue-1 done ready no
done-adopted tickets/done/a-adopted done ready no
quoted tickets/a-adopted active work no
single-quoted tickets/a-adopted active work no
issue-only tickets/a-adopted active work no
issue-after-branch tickets/a-adopted active work no
issue-quoted tickets/a-adopted active work no
issue-single-quoted tickets/a-adopted active work no
done-issue tickets/done/a-adopted done ready no
done-without-pr tickets/done/a-adopted done ready no
done-closed tickets/done/a-adopted done ready no
issue-body-only - missing - no
issue-before-done-name tickets/z-adopted active work no
mixed-frontmatter tickets/a-adopted active work yes
branch-with-other-issue tickets/a-adopted active work no
missing - missing - no
body-only - missing - no
name-priority tickets/z-issue-1 active work no
done-name-priority tickets/a-adopted active work no
adopted-after-done tickets/z-adopted active scope no
done-name-before-frontmatter tickets/done/z-issue-1 done ready no
duplicate-names tickets/a-issue-1 active work yes
duplicate-branches tickets/a-adopted active work yes
active-done tickets/z-adopted active work no
CASES
equal 'unexpected external operations' "$(cat "$UNEXPECTED" 2>/dev/null)" ''
printf 'SUMMARY: pdh-hooks ticket lookup: %s checks, %s failures\n' "$checks" "$failures"
[ "$failures" -eq 0 ]
