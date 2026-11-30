#!/usr/bin/env bash
# smoke-github-bot.sh — coding-bot を実際のリポジトリで 1 チケットぶん動かし、人に聞いて止まる所を外から確かめる。
#
# 起票 → 完了条件の合意で停止 → 承認 → 実装〜検収 →（ask なら独立検収の送信で停止 → 承認）→ 完了の承認で停止
# → 承認（pr-merge は Merge）→ Issue を閉じる、の順に人の役を演じ、各 run の後に次を確かめる:
#   - 合意の前: scope.md に完了条件がある / progress.md に「初回合意」が無い / Issue に待ち印 / 返事の例がある
#   - 完了の承認の前: 「初回合意」と decision.json がある / Issue は開いたまま / 待ち印
#   - 承認のあと（既定 merge）: PR を作らず Issue が CLOSED、main に tickets/done/<名前>/decision.json
#   - SMOKE_CLOSE=pr: PR が Refs #N と done への移動を含む → merge → 🤖 → Issue CLOSED
#   - SMOKE_CLOSE=pr-merge: PR が done への移動を含み待ち印は PR だけ → 閉じると Issue へ戻る → 開き直して merge → Issue CLOSED
#     （.ticket-config.yaml の github_bot.close は対象のリポジトリで合わせておく）
#
# 対象のリポジトリには PDH と bot が導入済みで、secret CODING_BOT_OPENAI_API_KEY があること。
# Actions の分数と時間（engine により 30〜60 分）を使い、OpenAI へ検収の資料を送るので、test-all.sh には入れない。
# usage: tools/smoke-github-bot.sh <owner/repo> <claude|codex> [title-suffix]
# 依存: gh（対象のリポジトリに issues/PR の write）。engine 変数を書き換えるので、終了時に元へ戻す。
set -uo pipefail
R="${1:?owner/repo}"; ENGINE="${2:?claude|codex}"; SUFFIX="${3:-$(date -u +%H%M)}"
fail=0; ok() { printf '  PASS %s\n' "$*"; }; ng() { printf '  FAIL %s\n' "$*"; fail=1; }
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }

wait_run() {  # $1: after-timestamp → run id を返し、完了まで待つ
  local after="$1" id=""
  for _ in $(seq 1 90); do
    id=$(gh run list --repo "$R" --limit 5 --json databaseId,createdAt -q "[.[] | select(.createdAt > \"$after\")] | .[0].databaseId" 2>/dev/null)
    [ -n "$id" ] && [ "$id" != "null" ] && break; sleep 10
  done
  [ -n "$id" ] && [ "$id" != "null" ] || { echo "run が始まらない"; return 1; }
  gh run watch "$id" --repo "$R" --exit-status >/dev/null 2>&1; local rc=$?
  printf '  run %s: %s\n' "$id" "$(gh run view "$id" --repo "$R" --json conclusion -q .conclusion)"
  return $rc
}
file_on() { gh api "repos/$R/contents/$2?ref=$1" -q .content 2>/dev/null | base64 -d 2>/dev/null; }
labels() { gh issue view "$N" --repo "$R" --json labels -q '[.labels[].name]|join(",")'; }
awaiting_on_issue() { labels | tr ',' '\n' | grep -qx awaiting-reply; }
last_comment() { gh issue view "$N" --repo "$R" --json comments -q '.comments[-1].body'; }

orig_engine=$(gh variable get CODING_BOT_ENGINE --repo "$R" 2>/dev/null || echo "")
gh variable set CODING_BOT_ENGINE --repo "$R" --body "$ENGINE"
trap '[ -n "$orig_engine" ] && gh variable set CODING_BOT_ENGINE --repo "$R" --body "$orig_engine" >/dev/null' EXIT

echo "== smoke ($ENGINE) on $R"
T=$(now)
# 要望は run ごとに新しい option 名にする。同じ要望を 2 度出すと bot が «実装済みの重複» と判断して ticket を作らない（正しい振る舞い）。
OPT="--mark-$SUFFIX"
gh issue create --repo "$R" --title "smoke $SUFFIX: greet に $OPT で末尾に [$SUFFIX] を付けたい 🤖" --body "$(printf '## 要望\n`%s` を付けると挨拶の末尾に ` [%s]` を付けてほしい。無ければ従来どおり。既存の言語・オプションと組み合わせても破綻しないこと。\n\nPython 標準ライブラリのみ・`src/greet.py` の 1 ファイルで。\n\n🤖' "$OPT" "$SUFFIX")" >/dev/null
N=$(gh issue list --repo "$R" --limit 1 --json number -q '.[0].number'); B="agent/issue-$N"
echo "issue #$N"

echo "-- run 1: 起票 → 完了条件の合意で停止"; wait_run "$T" || ng "run 1 が失敗"
D=$(gh api "repos/$R/git/trees/$B?recursive=1" -q '.tree[].path' | grep -E "^tickets/[^/]+-issue-$N/ticket.md$" | sed 's#/ticket.md##' | head -1)
[ -n "$D" ] && ok "ticket dir $D" || ng "ticket dir が無い"
file_on "$B" "$D/scope.md" | grep -q '^- [^[:space:]]' && ok "scope.md に完了条件" || ng "scope.md に完了条件が無い"
file_on "$B" "$D/progress.md" | grep -q '^- 初回合意 | ' && ng "人が見る前に「初回合意」を記録している" || ok "「初回合意」は未記録"
awaiting_on_issue && ok "Issue に待ち印" || ng "Issue に待ち印が無い: $(labels)"
last_comment | grep -q '`🤖' && ok "返事の例" || ng "返事の例が無い"

echo "-- run 2: 承認 → 実装 → 検収"; T=$(now); gh issue comment "$N" --repo "$R" --body "🤖 承認" >/dev/null
wait_run "$T" || ng "run 2 が失敗"
file_on "$B" "$D/progress.md" | grep -q '^- 初回合意 | ' && ok "「初回合意」を記録" || ng "「初回合意」が無い"
if [ -z "$(file_on "$B" "$D/decision.json")" ] && [ -z "$(gh pr list --repo "$R" --head "$B" --state open --json number -q '.[0].number')" ]; then
  # CODING_BOT_PDH_DECISION_SEND が ask（既定）なら、送る前に止まっている。
  last_comment | grep -qi 'sha-256' && ok "送信の前に止まり、SHA-256 を出した" || ng "送信の確認が無い"
  echo "-- run 2b: 送信を承認 → 独立検収"; T=$(now); gh issue comment "$N" --repo "$R" --body "🤖 送ってください" >/dev/null
  wait_run "$T" || ng "run 2b が失敗"
fi
if [ "${SMOKE_CLOSE:-merge}" = "pr-merge" ]; then
  # pr-merge: 検収が通った run の中で PR を作り、done への移動を PR に載せる。Merge が完了の承認である。
  PR=$(gh pr list --repo "$R" --head "$B" --state open --json number -q '.[0].number')
  [ -n "$PR" ] && ok "PR #$PR" || ng "PR が無い"
  [ -n "$PR" ] && gh pr view "$PR" --repo "$R" --json files -q '.files[].path' | grep -q "^tickets/done/" && ok "PR に tickets/done/ の移動を含む" || ng "PR に done 移動が無い"
  pr_labels() { gh pr view "$PR" --repo "$R" --json labels -q '[.labels[].name]|join(",")'; }
  [ -n "$PR" ] && pr_labels | grep -qw awaiting-reply && ok "待ち印は PR に付く" || ng "PR に待ち印が無い: $(pr_labels)"
  labels | grep -qw awaiting-reply && ng "Issue にも待ち印: $(labels)" || ok "Issue には待ち印を付けない"
  # 導線の文面は bot が毎回書く。PR へのリンクと Merge の語があるかだけを見る
  last_comment | grep -q "pull/$PR" && last_comment | grep -q 'Merge' && ok "merge の承認導線" || ng "merge の承認導線が無い"
  echo "-- PR を merge せずに閉じる → finalize（closed-unmerged）"
  T=$(now); gh pr close "$PR" --repo "$R" >/dev/null
  wait_run "$T" || ng "closed-unmerged の run が失敗"
  labels | grep -qw awaiting-reply && ok "Issue に待ち印が戻る" || ng "Issue に待ち印が無い: $(labels)"
  pr_labels | grep -qw awaiting-reply && ng "閉じた PR に待ち印が残る" || ok "閉じた PR から待ち印を外す"
  last_comment | grep -q 'merge されずに閉じられました' && ok "Issue に閉じたことを知らせる" || ng "Issue へのコメントが無い"
  [ "$(gh issue view "$N" --repo "$R" --json state -q .state)" = "OPEN" ] && ok "Issue は開いたまま" || ng "Issue が閉じられた"
  echo "-- PR を開き直して merge → finalize（Issue を閉じる）"
  gh pr reopen "$PR" --repo "$R" >/dev/null
  T=$(now); gh pr merge "$PR" --repo "$R" --squash --delete-branch=false >/dev/null || ng "merge できない"
  wait_run "$T" || ng "finalize の run が失敗"
  sleep 10
  [ -z "$(labels)" ] && ok "ラベルが残っていない" || ng "ラベル: $(labels)"
else
  [ -n "$(file_on "$B" "$D/decision.json")" ] && ok "decision.json がある" || ng "decision.json が無い"
  [ "$(gh issue view "$N" --repo "$R" --json state -q .state)" = "OPEN" ] && ok "承認の前は Issue が開いている" || ng "承認の前に Issue が閉じた"
  awaiting_on_issue && ok "Issue に待ち印" || ng "Issue に待ち印が無い: $(labels)"
  last_comment | grep -q '`🤖' && ok "返事の例" || ng "返事の例が無い"

  if [ "${SMOKE_CLOSE:-merge}" = "pr" ]; then
    echo "-- run 3: 完了の承認 → done へ移動 → PR（github_bot.close: pr）"; T=$(now); gh issue comment "$N" --repo "$R" --body "🤖 承認" >/dev/null
    wait_run "$T" || ng "run 3 が失敗"
    PR=$(gh pr list --repo "$R" --head "$B" --state open --json number -q '.[0].number')
    [ -n "$PR" ] && ok "PR #$PR" || ng "PR が無い"
    [ -n "$PR" ] && gh pr view "$PR" --repo "$R" --json body -q .body | grep -q "Refs #$N" && ok "PR 本文に Refs #$N" || ng "Refs #$N が無い"
    [ -n "$PR" ] && gh pr view "$PR" --repo "$R" --json files -q '.files[].path' | grep -q "^tickets/done/" && ok "PR に tickets/done/ の移動を含む" || ng "PR に done 移動が無い"
    echo "-- merge → run 4: issue close"
    [ -n "$PR" ] && gh pr merge "$PR" --repo "$R" --merge --delete-branch=false >/dev/null && sleep 15
    T=$(now); gh issue comment "$N" --repo "$R" --body "🤖 続行（PR を merge しました）" >/dev/null
    wait_run "$T" || ng "run 4 が失敗"
  else
    echo "-- run 3: 完了の承認 → ticket.sh close（squash merge）→ Issue を閉じる（github_bot.close: merge）"; T=$(now); gh issue comment "$N" --repo "$R" --body "🤖 承認" >/dev/null
    wait_run "$T" || ng "run 3 が失敗"
    [ -z "$(gh pr list --repo "$R" --head "$B" --state all --json number -q '.[0].number')" ] && ok "PR を作っていない" || ng "PR が作られた"
  fi
fi
[ "$(gh issue view "$N" --repo "$R" --json state -q .state)" = "CLOSED" ] && ok "issue CLOSED" || ng "issue が閉じていない"
gh api "repos/$R/git/trees/main?recursive=1" -q '.tree[].path' | grep -q "^tickets/done/[^/]*-issue-$N/decision.json$" && ok "main に tickets/done/…/decision.json" || ng "main に done が無い"

echo "== smoke ($ENGINE): $([ $fail -eq 0 ] && echo PASS || echo FAIL)"
exit $fail
