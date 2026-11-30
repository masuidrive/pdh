#!/usr/bin/env bash
# pdh-hooks.sh — coding-bot の runner が呼ぶ hook。PDH のリポジトリ（product-brief.md と tickets/ がある）でだけ動く。
#
# agent の申告に頼らず、runner が行うこと:
#   1. 人の返事を待って止まった Issue / PR に awaiting-reply を付け、run が始まったら外す
#   2. 最終レポートに返事のしかたが無ければ足す
#   3. 人の確認が要る 3 か所（完了条件の合意・独立検収への送信・close）で、確認に出した版が
#      run の開始前に push 済みだったかを git の記録から数える（gate）
#   4. 止まった理由を host の通知 step へ渡す
#   5. 導入検査（ラベル・Actions の PR 作成許可）
#
# usage:
#   pdh-hooks.sh final <issue> <branch> <comment-id>     # stdin: 最終レポート → stdout: 補った本文
#   pdh-hooks.sh start <issue> [branch]                  # run の開始: awaiting-reply を外す
#   pdh-hooks.sh failed <issue> [branch] [comment-id]    # engine 失敗: awaiting-reply を付ける
#   pdh-hooks.sh progress <issue>                        # 進捗コメント用の完了条件の一覧を stdout へ
#   pdh-hooks.sh gate <start-sha> <head-sha> <push|final> <issue>   # 違反を 1 行ずつ出し、あれば exit 1
#   pdh-hooks.sh setup [owner/repo]                      # 導入検査だけ。要追加があれば exit 1
# 依存: bash / git / awk / grep / sed / jq / gh。GITHUB_REPOSITORY を使う（setup は引数でも可）。
set -uo pipefail

# 既存 PR への指定仕事（PR_INSTRUCTION）は、チケットの進行もラベルも変えない。
if [ -n "${PR_INSTRUCTION:-}" ]; then exit 0; fi

REPO="${GITHUB_REPOSITORY:-}"
AWAITING_LABEL="awaiting-reply"
log() { printf 'pdh-hooks: %s\n' "$*" >&2; }

# 待ち印は表示だけに使う。起動の合図は 🤖 である。bot の PR が開いていれば PR にだけ付ける。
# AWAITING_PR は通知にも使うので、呼び手はこの関数をコマンド置換で実行しない。
AWAITING_PR=""
set_awaiting() {  # $1=add|remove  $2=issue  $3=branch  $4=理由
  local action="$1" issue="$2" branch="$3" reason="$4" issue_action="$1"
  AWAITING_PR=""
  if [ -n "$branch" ]; then
    AWAITING_PR=$(gh pr list --head "$branch" --state open --repo "$REPO" --json number --jq '.[0].number' 2>/dev/null || true)
    [ "$AWAITING_PR" = null ] && AWAITING_PR=""
  fi
  [ -z "$AWAITING_PR" ] || issue_action=remove
  gh issue edit "$issue" --repo "$REPO" "--${issue_action}-label" "$AWAITING_LABEL" >/dev/null 2>&1 \
    && log "$AWAITING_LABEL を Issue #$issue に ${issue_action} した（${reason}）" \
    || { [ "$issue_action" = remove ] || log "$AWAITING_LABEL を Issue #$issue に付けられない（ラベルが無いか権限不足。github-bot/INSTALL.md「3. ラベルを作る」）"; }
  if [ -n "$AWAITING_PR" ]; then
    gh issue edit "$AWAITING_PR" --repo "$REPO" "--${action}-label" "$AWAITING_LABEL" >/dev/null 2>&1 \
      && log "$AWAITING_LABEL を PR #$AWAITING_PR に ${action} した（${reason}）" \
      || { [ "$action" = remove ] || log "$AWAITING_LABEL を PR #$AWAITING_PR に付けられない（ラベルが無いか権限不足。github-bot/INSTALL.md「3. ラベルを作る」）"; }
  fi
}

# stdin の ticket.md の frontmatter が、この Issue のチケットだと言っていれば matched を出す。
frontmatter_match() {  # $1=issue
  awk -v issue="$1" '
    NR == 1 {if ($0 != "---") exit; next}
    /^---[[:space:]]*$/ {exit}
    /^(branch|issue):[[:space:]]*/ {
      key=$0; sub(/:.*/, "", key)
      sub(/^(branch|issue):[[:space:]]*/, ""); sub(/[[:space:]]+#.*/, "")
      sub(/[[:space:]]+$/, "")
      if ($0 ~ /^".*"$/ || $0 ~ /^\047.*\047$/) $0=substr($0, 2, length($0)-2)
      if ((key == "branch" && $0 == "agent/issue-" issue) ||
          (key == "issue" && $0 == issue)) { print "matched"; exit }
    }'
}

# 呼び手はコマンド置換を使わず、TICKET_DIR / TICKET_STATE（active|done|空）を読む。
# 作業中の名前 → 作業中の frontmatter → done の名前 → done の frontmatter の順。同じ優先度では名前順。
find_ticket() {
  local issue="$1" root mode d
  local LC_ALL=C
  local -a candidates matches
  TICKET_DIR="" TICKET_STATE=""
  for root in tickets tickets/done; do
    for mode in name frontmatter; do
      matches=()
      if [ "$mode" = name ]; then
        candidates=("$root"/*-issue-"$issue")
      else
        candidates=("$root"/*)
      fi
      for d in "${candidates[@]}"; do
        [ -f "$d/ticket.md" ] || continue
        if [ "$mode" = frontmatter ]; then
          [ "$(frontmatter_match "$issue" < "$d/ticket.md")" = matched ] || continue
        fi
        matches+=("$d")
      done
      [ "${#matches[@]}" -gt 0 ] || continue
      TICKET_DIR="${matches[0]}"
      case "$TICKET_DIR" in tickets/done/*) TICKET_STATE=done ;; *) TICKET_STATE=active ;; esac
      if [ "${#matches[@]}" -gt 1 ]; then
        log "issue #$issue の ticket が複数（$mode 一致 ${#matches[@]} 件）。最初の $TICKET_DIR を使う"
      fi
      return 0
    done
  done
  return 0
}

# stdin の .ticket-config.yaml から github_bot.close を読む（引用符と行末コメントを許す）。未設定は merge。
close_mode() {
  local mode
  mode=$(awk '
    /^github_bot:[[:space:]]*(#.*)?$/ { section=1; next }
    section && /^[^[:space:]#]/ { section=0 }
    section && /^  close:/ {
      sub(/^  close:[[:space:]]*/, ""); sub(/[[:space:]]+#.*/, "")
      gsub(/[\047\042[:space:]]/, ""); print; exit
    }')
  printf '%s' "${mode:-merge}"
}

# --- gate ---
# 人の確認が要る操作を、確認に出す前の版でしていないかを git の記録から数える。
# 数えるのは «確認に出した版が、run の開始前に push 済みだったか» だけである。run は人の 🤖 でしか
# 始まらないので、これが成り立てば、出した版と操作の間に人の番が 1 回あったと言える。
# 人の返事が承認だったかどうかは数えない。それは agent が読む。
ticket_file_at() {  # $1=rev  $2=ticket 名  $3=ファイル → stdout
  git show "$1:tickets/$2/$3" 2>/dev/null || git show "$1:tickets/done/$2/$3" 2>/dev/null
}
owned_at() {  # $1=rev  $2=ticket 名  $3=issue
  local dir
  [[ "$2" == *-issue-"$3" ]] && return 0
  for dir in "tickets/$2" "tickets/done/$2"; do
    [ "$(git show "$1:$dir/ticket.md" 2>/dev/null | frontmatter_match "$3")" = matched ] && return 0
  done
  return 1
}
gate_check() {  # $1=run 開始時の SHA  $2=調べる SHA  $3=push|final  $4=issue
  local start="$1" head="$2" phase="$3" issue="$4" path name suite had candidate found=0
  if ! git cat-file -e "$start^{commit}" 2>/dev/null || ! git cat-file -e "$head^{commit}" 2>/dev/null; then
    log "gate: 比べる版を読めない（start=${start} head=${head}）。数えない"
    return 0
  fi

  # 1. 完了条件の合意: 「初回合意」を記録した run の開始前に、完了条件が push されていたか。
  while IFS= read -r path; do
    [[ "$path" =~ ^tickets/(done/)?([^/]+)/progress\.md$ ]] || continue
    name="${BASH_REMATCH[2]}"
    # cancel は done の下に別名で移すだけで、合意も close もしていない。
    [[ "$name" != *-CANCELED-* ]] || continue
    owned_at "$head" "$name" "$issue" || continue
    git show "$head:$path" 2>/dev/null | grep -q '^- 初回合意 | ' || continue
    ticket_file_at "$start" "$name" progress.md | grep -q '^- 初回合意 | ' && continue
    ticket_file_at "$start" "$name" scope.md | grep -q '^- [^[:space:]]' && continue
    printf '%s\n' "完了条件の合意: $name に「初回合意」を記録していますが、完了条件（scope.md）はこの run より前に push されていません。人は完了条件を見ていません。"
    found=1
  done < <(git diff --no-renames --name-only "$start" "$head" -- 'tickets/*/progress.md')

  # 2. close: done へ移した版の全体試験と判定が、run の開始前に push されていたか。
  #    pr-merge は人の Merge が承認なので、done への移動を承認の前に PR へ載せる。ここでは数えない。
  if [ "$(git show "$head:.ticket-config.yaml" 2>/dev/null | close_mode)" != pr-merge ]; then
    while IFS= read -r path; do
      [[ "$path" =~ ^tickets/done/([^/]+)/ticket\.md$ ]] || continue
      name="${BASH_REMATCH[1]}"
      [[ "$name" != *-CANCELED-* ]] || continue
      owned_at "$head" "$name" "$issue" || continue
      # scope.md が無いのは旧方式のチケット。新方式の検収の記録を持たないので数えない。
      git cat-file -e "$head:tickets/done/$name/scope.md" 2>/dev/null || continue
      suite=$(git show "$head:tickets/done/$name/suite-pass" 2>/dev/null | head -n 1)
      if git cat-file -e "$start:tickets/$name/decision.json" 2>/dev/null &&
         [[ "$suite" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] &&
         git merge-base --is-ancestor "$suite" "$start" 2>/dev/null; then
        continue
      fi
      printf '%s\n' "close: $name を done へ移していますが、全体試験に通った版と独立検収の判定は、この run より前に push されていません。人はその版への完了承認を求められていません。"
      found=1
    done < <(git diff --no-renames --diff-filter=A --name-only "$start" "$head" -- 'tickets/done/*/ticket.md')
  fi

  # 3. 独立検収への送信: 送った版が run の開始前に push されていたか。
  #    送った資料は取り消せないので push は止めず、最終レポートで知らせる。
  if [ "$phase" = final ] && [ "${CODING_BOT_PDH_DECISION_SEND:-ask}" != auto ]; then
    while IFS= read -r path; do
      [[ "$path" =~ ^tickets/(done/)?([^/]+)/decision\.json$ ]] || continue
      name="${BASH_REMATCH[2]}"
      [[ "$name" != *-CANCELED-* ]] || continue
      owned_at "$head" "$name" "$issue" || continue
      had=$(ticket_file_at "$start" "$name" decision.json | jq 'length' 2>/dev/null)
      [[ "$had" =~ ^[0-9]+$ ]] || had=0
      while IFS= read -r candidate; do
        [ -n "$candidate" ] || continue
        git merge-base --is-ancestor "$candidate" "$start" 2>/dev/null && continue
        printf '%s\n' "独立検収への送信: $name の検収資料を、この run の中で作った版（${candidate:0:12}）で送っています。送る資料を人が確かめる前でした（CODING_BOT_PDH_DECISION_SEND が auto ではありません）。"
        found=1
      done < <(git show "$head:$path" 2>/dev/null | jq -r --argjson n "$had" '.[$n:][] | .candidate' 2>/dev/null)
    done < <(git diff --no-renames --name-only "$start" "$head" -- 'tickets/*/decision.json')
  fi
  return "$found"
}

setup_check() {
  # 出力: 要追加の行（無ければ空）。exit code は呼び手が判断する。
  local repo="$1" have perm
  have=$(gh label list --repo "$repo" --limit 200 --json name -q '.[].name' 2>/dev/null || echo "__gh_failed__")
  if [ "$have" = "__gh_failed__" ]; then
    printf '%s\n' "- ラベルを確認できない（gh label list が失敗）"
  elif ! grep -qx "$AWAITING_LABEL" <<<"$have"; then
    printf '%s\n' "- ラベルが無い: ${AWAITING_LABEL}（github-bot/INSTALL.md「3. ラベルを作る」）"
  fi
  perm=$(gh api "repos/$repo/actions/permissions/workflow" -q .can_approve_pull_request_reviews 2>/dev/null || echo "unknown")
  case "$perm" in
    true) ;;
    false) printf '%s\n' "- Actions が PR を作成できない設定（github-bot/INSTALL.md「Actions に PR 作成を許可する」）" ;;
    *) ;;  # 権限不足で読めないときは黙る（誤報しない）
  esac
}

# 進捗コメントに出す完了条件の一覧。条件は scope.md、確かめた記録は evidence.md にあるので、そこだけを読む。
# evidence.md に同じ条件の行（- 条件の原文 | SHA | 観察）があれば確認済みとして出す。
progress_block() {
  local issue="$1" lines total done_n
  find_ticket "$issue"
  [ "$TICKET_STATE" = active ] && [ -f "$TICKET_DIR/scope.md" ] || return 0
  lines=$(awk -v evidence="$TICKET_DIR/evidence.md" '
    BEGIN {
      while ((getline line < evidence) > 0)
        if (line ~ /^- /) { sub(/ [|] .*/, "", line); seen[line] = 1 }
    }
    /^- [^[:space:]]/ { printf "%s %s\n", (($0 in seen) ? "✅" : "⬜"), substr($0, 3) }
  ' "$TICKET_DIR/scope.md" 2>/dev/null | awk 'NR <= 12')
  [ -n "$lines" ] || return 0
  total=$(printf '%s\n' "$lines" | grep -c .)
  done_n=$(printf '%s\n' "$lines" | grep -c '^✅')
  printf '**完了条件 %s/%s**\n%s\n' "$done_n" "$total" "$lines"
}

# host へ渡すのはデータだけ。ローカル実行では通知先ファイルを作らない。
# stage は旧方式の受け口との互換のために残した欄で、いつも空にする。
write_notify() {  # issue kind comment_id pr
  [ -n "${CODING_BOT_NOTIFY_FILE:-}" ] || return 0
  local key value
  {
    for key in issue kind comment_id pr; do
      value="${1:-}"; shift
      value="${value//$'\n'/}"; value="${value//$'\r'/}"; value="${value//=/}"
      printf '%s=%s\n' "$key" "$value"
    done
    printf 'stage=\n'
  } > "$CODING_BOT_NOTIFY_FILE" || log '通知ファイルを書けない（続行）'
}

cmd="${1:-}"
case "$cmd" in
  setup)
    repo="${2:-$REPO}"; [ -n "$repo" ] || { log "owner/repo が要る"; exit 2; }
    out=$(setup_check "$repo")
    if [ -n "$out" ]; then printf '%s\n' "$out"; exit 1; fi
    echo "pdh-hooks setup: ok（ラベル・PR 作成許可）"; exit 0 ;;
  progress)
    issue="${2:-}"; [ -n "$issue" ] || exit 0
    progress_block "$issue"; exit 0 ;;
  gate)
    [ "$#" -eq 5 ] || { log "usage: pdh-hooks.sh gate <start-sha> <head-sha> <push|final> <issue>"; exit 2; }
    gate_check "$2" "$3" "$4" "$5"; exit $? ;;
  start|failed)
    issue="${2:-}"; branch="${3:-}"
    [ -n "$issue" ] && [ -n "$REPO" ] || { log "$cmd: issue / GITHUB_REPOSITORY が要る"; exit 2; }
    if [ "$cmd" = start ]; then
      # run が始まった＝bot の番。いま人を待ってはいない。
      set_awaiting remove "$issue" "$branch" "run 開始"
    else
      # engine が失敗した＝止まっていて人の手が要る（認証・利用枠・環境）。final は呼ばれない。
      set_awaiting add "$issue" "$branch" "engine 失敗"
      write_notify "$issue" failed "${4:-}" "$AWAITING_PR"
    fi
    exit 0 ;;
  final) ;;
  *) log "usage: pdh-hooks.sh final <issue> <branch> <comment-id> | start <issue> [branch] | failed <issue> [branch] [comment-id] | progress <issue> | gate <start-sha> <head-sha> <push|final> <issue> | setup [owner/repo]"; exit 2 ;;
esac

ISSUE="${2:-}"; BRANCH="${3:-}"; CID="${4:-}"
[ -n "$ISSUE" ] && [ -n "$BRANCH" ] && [ -n "$REPO" ] || { log "final: issue / branch / GITHUB_REPOSITORY が要る"; cat; exit 1; }
report=$(cat)

# --- 1. 待ち印と通知 ---
# run は人の 🤖（か Merge）でしか始まらない。だから run が終わって Issue が開いていれば、次は人の番である。
# 状態が読めない・空のときも、依頼者の番であることを消さない。
issue_state=$(gh issue view "$ISSUE" --repo "$REPO" --json state -q .state 2>/dev/null) || issue_state=""
if [ "$issue_state" = CLOSED ]; then
  set_awaiting remove "$ISSUE" "$BRANCH" "Issue を閉じた"
  printf '%s' "$report"; exit 0
fi
find_ticket "$ISSUE"
set_awaiting add "$ISSUE" "$BRANCH" "run が終わり、Issue は開いている"
# 何を待っているかは、チケットの記録から決める。
kind=question
if [ "$TICKET_STATE" = done ]; then
  [ -z "$AWAITING_PR" ] || kind=close_gate
elif [ "$TICKET_STATE" = active ]; then
  if ! grep -q '^- 初回合意 | ' "$TICKET_DIR/progress.md" 2>/dev/null; then
    kind=ticket_gate
  elif [ "$(jq -r '.[-1].result.verdict' "$TICKET_DIR/decision.json" 2>/dev/null)" = present ]; then
    kind=close_gate
  else
    kind=blocked
  fi
fi
write_notify "$ISSUE" "$kind" "$CID" "$AWAITING_PR"

# --- 2. 返事のしかた ---
mode=$(close_mode < .ticket-config.yaml 2>/dev/null)
# Merge を案内するのは、done への移動が PR に載っているときだけ。載る前の Merge では Issue が閉じない。
if [ "$TICKET_STATE" = done ] && [ "$mode" = pr-merge ] && [ -n "$AWAITING_PR" ]; then
  if ! grep -qi 'merge' <<<"$report"; then
    # 人が押す回数は CODING_BOT_GH_PAT の有無で変わる。GITHUB_TOKEN が作った PR の CI は承認待ちで止まる。
    if [ -n "${CODING_BOT_GH_PAT:-}" ]; then
      guide="PR #$AWAITING_PR の CI が緑になったら Merge を押してください。Merge が完了の承認です。直してほしい点があれば、Merge せずに \`🤖 修正して: …\` とコメントしてください。"
    else
      guide="PR #$AWAITING_PR で 2 つ押してください。(1) Checks タブの «Approve and run»（bot が作った PR の CI は承認待ちで止まります）、(2) 緑になったら Merge。Merge が完了の承認です。直してほしい点があれば、Merge せずに \`🤖 修正して: …\` とコメントしてください。"
    fi
    report="$report

### 返事のしかた
$guide"
    log "Merge の案内を足した（agent の報告に無かった）"
  fi
elif ! grep -q '`🤖' <<<"$report"; then
  report="$report

### 返事のしかた
この Issue に 🤖 を付けたコメントで返してください（例: \`🤖 Q1=1\`、\`🤖 承認\`、\`🤖 修正して: …\`）。🤖 が無いコメントは bot に届きません。"
  log "返事のしかたを足した（agent の報告に無かった）"
fi

# --- 3. gate ---
if [ -n "${CODING_BOT_START_SHA:-}" ]; then
  violations=$(gate_check "$CODING_BOT_START_SHA" HEAD final "$ISSUE")
  if [ -n "$violations" ]; then
    log "⚠ gate: 人の確認より先に進んだ記録がある"
    report="$report

### ⚠ 人の確認より先に進んだ記録があります
$(printf '%s\n' "$violations" | sed 's/^/- /')

runner が git の記録から数えた結果です。内容を見て、取り消すか、このまま認めるかを 🤖 で返してください。"
  fi
fi

# --- 4. 導入検査 ---
setup=$(setup_check "$REPO")
if [ -n "$setup" ]; then
  report="$report

### ⚠ 導入検査で要追加
$setup"
fi

printf '%s' "$report"
