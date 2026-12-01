#!/usr/bin/env bash
# Verify the GitHub bot follows the pdh skill, keeps its stops for human approval, and keeps the runner wiring.
set -uo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)" || exit 1

failed=0

# --- 骨格ファイルが在るか ---
required=(
  github-bot/_pdh.md
  github-bot/pdh-hooks.sh
  github-bot/INSTALL.md
  github-bot/.ticket-config.snippet.yaml
  github-bot/ROBOT.md
  github-bot/.github/workflows/coding-bot.yml
  github-bot/.github/coding-bot/run-in-container.sh
  github-bot/.github/coding-bot/run-action.sh
  github-bot/.github/coding-bot/notify-devbot.sh
  github-bot/.github/coding-bot/codex-auth.sh
  github-bot/.github/coding-bot/codex-requirements.sh
  github-bot/.github/coding-bot/siwc-browser-login.py
  github-bot/.github/workflows/coding-bot-codex-siwc-login.yml
)
for f in "${required[@]}"; do
  if [ ! -f "$f" ]; then
    printf 'github-bot: MISSING file — %s\n' "$f" >&2
    failed=1
  fi
done

# --- bot の指示文が、PDH の進め方を pdh/ の文書に任せ、人に聞いて止まる所を持っているか ---
# 守るのは 2 つ。(1) 進め方の原本は pdh/skills/pdh/SKILL.md と pdh/USAGE.md で、bot はそれを読んで従う。
# (2) 完了条件の合意・独立検収への送信・完了の承認で、bot は自分で承認せず Issue で聞いて止まる。
pdh=github-bot/_pdh.md
if [ -f "$pdh" ]; then
  for required in 'pdh/skills/pdh/SKILL.md' 'pdh/USAGE.md' \
    '## 必ず止まって、Issue で聞く所' '完了条件の合意（PDH-agree-scope）' \
    '独立検収の資料を送る前（PDH-check-readiness）' '完了の承認（PDH-close-ticket）' \
    '自分で承認したことにして先へ進まない'; do
    if ! grep -qF -- "$required" "$pdh"; then
      printf 'github-bot: _pdh.md に «%s» が無い\n' "$required" >&2
      failed=1
    fi
  done
fi

# --- stage 版の skill・agent・記録に頼っていないか ---
# 導入先には pdh と pdh-update 以外の skill が無い。bot の指示文とスクリプトが旧方式の名前を
# 指していると、その run は存在しないファイルを探して止まる。
stage_refs='pdh-pm|pdh-implement|pdh-review|pdh-verify|pdh-close|pdh-open|pdh-ticket-(write|review)|pdh-resume|pdh-decision-board|pdh-gh-pull|PDH-AGENTS|SKILLS_PATH|\.claude/agents/pdh-|decision-board|pdh-stage-checklist|check-pdh-ticket|pdh-review-range|_github-issue\.md|PDH-(ticket-write|open|ticket-review|ticket-human-review|implement|review|verify|human-review|close)([^A-Za-z-]|$)'
# INSTALL.md の移行手順だけは、消すファイルを名前で挙げるので除く。
stage_hits=$(
  grep -rnE --exclude=INSTALL.md -- "$stage_refs" github-bot
  awk '/^## 旧方式（stage 版）の bot から更新する$/ {skip=1; next} /^## / {skip=0}
       !skip {print FILENAME ":" FNR ":" $0}' github-bot/INSTALL.md | grep -E -- "$stage_refs"
)
if [ -n "$stage_hits" ]; then
  printf '%s\n' "$stage_hits" >&2
  printf 'github-bot: stage 版の skill・agent・記録を指している（上の行）\n' >&2
  failed=1
fi

# --- 配線: 指示文と検査が、実際に agent と push に届くか ---
# run-action.sh は PDH のリポジトリで _pdh.md を system prompt に連結し、push 前の hook と
# 最終レポートの両方で pdh-hooks.sh の gate を通す。どれかが消えると、止まる所が文だけになる。
ra="github-bot/.github/coding-bot/run-action.sh"
if [ -f "$ra" ]; then
  if ! grep -q 'product-brief.md' "$ra" || ! grep -q -- '-d tickets' "$ra"; then
    printf 'github-bot: run-action.sh の PDH 検出（product-brief.md && tickets/）が見当たらない\n' >&2
    failed=1
  fi
  if ! grep -q 'append_prompt "\$SCRIPT_DIR/_pdh.md"' "$ra"; then
    printf 'github-bot: run-action.sh が _pdh.md を system prompt へ append していない（止まる所が agent に届かない）\n' >&2
    failed=1
  fi
  if ! grep -q 'pdh-hooks.sh" final' "$ra"; then
    printf 'github-bot: run-action.sh が pdh-hooks.sh final を呼んでいない（待ち印・返事のしかた・gate が働かない）\n' >&2
    failed=1
  fi
  if ! grep -q '^export CODING_BOT_START_SHA=' "$ra" || ! grep -q 'pdh-hooks.sh") gate ' "$ra"; then
    printf 'github-bot: run-action.sh が run の開始時の版を渡して push 前の gate を置いていない\n' >&2
    failed=1
  fi
fi
# 独立検収の送信の設定は、workflow が container へ渡す。渡らないと auto を選んでも ask のままになる。
wf_main="github-bot/.github/workflows/coding-bot.yml"
if [ -f "$wf_main" ] && [ "$(grep -c 'CODING_BOT_PDH_DECISION_SEND' "$wf_main")" -lt 2 ]; then
  printf 'github-bot: coding-bot.yml が CODING_BOT_PDH_DECISION_SEND を env と -e の両方で渡していない\n' >&2
  failed=1
fi

# --- 所有と «直す場所» が ROBOT.md に書かれているか ---
# ⚠ かつてここは «取り込み元 commit（40 hex）が固定されているか» を検査していた。2026-09-17 に
# github-bots からの取り込みをやめ PDH が所有者になったので、固定する相手が消えた。代わりに
# «ここが直す場所である» と書いてあることを守る — それが消えると、次に読む人が上流を探しに行く。
if [ -f github-bot/ROBOT.md ] && ! grep -q '直すのはここである' github-bot/ROBOT.md; then
  printf 'github-bot: ROBOT.md に «直すのはここである» が無い（所有の宣言が消えている）\n' >&2
  failed=1
fi

# --- 認証切れ UX: 両 engine script が auth エラーを検出してコメントする処理を持つか ---
# missing/expired の credential で、bot が汎用エラーではなく «再ログインして secret 更新» を
# 案内できることが利用体験の要。machinery 側に既存（_claude.sh / _codex.sh の Authentication
# Error）。re-sync で消えると «認証切れが分かりにくい失敗» に戻るので、存在を守る。
# codex の認証の用意・確認・案内は engine と claude の委譲先で共有するので codex-auth.sh が持つ。
f="github-bot/.github/coding-bot/engines/_claude.sh"
if [ -f "$f" ]; then
  if ! grep -q 'Authentication Error' "$f"; then
    printf 'github-bot: %s に認証エラーコメント（Authentication Error）が無い\n' "$f" >&2
    failed=1
  fi
  # run 中の expired/invalid 検出（missing だけでなく «切れた» も拾うヒューリスティック）
  if ! grep -qi 'unauthorized\|invalid.*token\|invalid.*api.*key\|expired' "$f"; then
    printf 'github-bot: %s に run 中の認証失敗（expired/unauthorized）検出が無い\n' "$f" >&2
    failed=1
  fi
fi
f="github-bot/.github/coding-bot/codex-auth.sh"
if [ -f "$f" ]; then
  if ! grep -q 'codex の認証が切れています' "$f"; then
    printf 'github-bot: %s に認証切れの案内コメント（codex の認証が切れています）が無い\n' "$f" >&2
    failed=1
  fi
  if ! grep -qi 'could not be refreshed' "$f" || ! grep -q '401' "$f"; then
    printf 'github-bot: %s に認証失敗（refresh の失敗・401）の検出が無い\n' "$f" >&2
    failed=1
  fi
fi
# token の更新と書き戻しは、毎日動く更新の workflow だけが行う（run は更新しない）
f="github-bot/.github/coding-bot/codex-refresh.py"
if [ ! -f "$f" ] || ! grep -q "'gh', 'secret', 'set'" "$f"; then
  printf 'github-bot: %s に更新された token の書き戻しが無い\n' "$f" >&2
  failed=1
fi
if ! grep -q 'queue: max' github-bot/.github/workflows/coding-bot-codex-auth.yml 2>/dev/null; then
  printf 'github-bot: coding-bot-codex-auth.yml が更新を 1 本ずつ流していない（queue: max）\n' >&2
  failed=1
fi

# --- 移植性パッチ: devcontainer の workspaceFolder が固定パスか（re-sync で戻ると任意 repo で落ちる）---
# upstream は repo 名依存の ${localWorkspaceFolderBasename} で、compose の既定(/workspaces/project)と
# 食い違い devcontainer exec が落ちる（smoke 実測。VENDOR.md「PDH 側の移植性パッチ」）。固定形を守る。
dc="github-bot/.devcontainer/devcontainer.json"
if [ -f "$dc" ] && grep -q 'workspaceFolder.*localWorkspaceFolderBasename' "$dc"; then
  printf 'github-bot: devcontainer.json の workspaceFolder が repo 名依存に戻っている（compose mount と食い違い任意 repo で落ちる。VENDOR.md 参照）\n' >&2
  failed=1
fi

# --- 止まったことの知らせ: 秘密は host 側の step だけが持つか ---
# 守るのは «署名の秘密が agent の動く devcontainer と command line に届かないこと» である。
# agent は run-action.sh と同じ container で動くので、container の env に足すと agent から読める。
wf="github-bot/.github/workflows/coding-bot.yml"
nd="github-bot/.github/coding-bot/notify-devbot.sh"
if [ -f "$wf" ]; then
  agent_env=$(awk '/- name: Run Agent/{f=1;next} f && /^      - name:/{exit} f' "$wf")
  if printf '%s\n' "$agent_env" | grep -q 'CODING_BOT_NOTIFY_'; then
    printf 'github-bot: coding-bot.yml の Run Agent step に CODING_BOT_NOTIFY_ が渡っている（秘密が agent から読める）\n' >&2
    failed=1
  fi
  if ! grep -q 'name: Tell devbot why the run stopped' "$wf" || ! grep -q 'RUNNER_TEMP/notify-devbot.sh' "$wf"; then
    printf 'github-bot: coding-bot.yml に host 側の知らせ step（退避した notify-devbot.sh を使う）が無い\n' >&2
    failed=1
  fi
fi
if [ -f "$wf" ]; then
  # agent は workflow_dispatch で自分の branch を指せる。その run の workspace の script を秘密付きで走らせない
  grep -q 'git show "origin/${{ github.event.repository.default_branch }}:.github/coding-bot/notify-devbot.sh"' "$wf" \
    || { printf 'github-bot: notify-devbot.sh を default branch から退避していない\n' >&2; failed=1; }
  awk '/- name: Tell devbot why the run stopped/{getline; print; exit}' "$wf" | grep -q "github.event_name != 'workflow_dispatch'" \
    || { printf 'github-bot: 知らせ step が workflow_dispatch でも走る\n' >&2; failed=1; }
fi
# cwd の hmac.py を import させない（host の cwd は agent が書ける workspace）
if [ -f "$nd" ] && grep -v '^[[:space:]]*#' "$nd" | grep 'python3' | grep -vq -- 'python3 -I'; then
  printf 'github-bot: notify-devbot.sh が python3 を -I なしで呼んでいる（workspace の module を import する）\n' >&2
  failed=1
fi
if [ -f "$nd" ] && grep -v '^[[:space:]]*#' "$nd" | grep -q -- '-hmac'; then
  printf 'github-bot: notify-devbot.sh が openssl -hmac を使っている（秘密が command line に載る）\n' >&2
  failed=1
fi
if [ -f "$nd" ] && ! out=$(CODING_BOT_NOTIFY_URL= bash "$nd" 1 ticket_gate 2>&1); then
  printf 'github-bot: notify-devbot.sh が URL 未設定で非 0 を返した（知らせは run の結果を変えてはならない）: %s\n' "$out" >&2
  failed=1
fi

# --- stale の再混入検出: machinery 側に古い _pdh.md が紛れていないか ---
if [ -f github-bot/.github/coding-bot/_pdh.md ]; then
  printf 'github-bot: machinery 側に _pdh.md がある（PDH は github-bot/_pdh.md を持ち、machinery 側には置かない）\n' >&2
  failed=1
fi

# --- gh repo view は repo を引数で受け取る。--repo は無く、run が起動直後に落ちる（2026-09-26 に実際に起きた） ---
if grep -rnE 'gh repo view[^|;]*--repo' github-bot >&2; then
  printf 'github-bot: gh repo view に --repo は無い。repo は引数で渡す（gh repo view "$GITHUB_REPOSITORY" --json …）\n' >&2
  failed=1
fi

# --- pr-merge の push は PAT で出る。runner が agent の起動前に origin の認証を差し替える ---
# agent に認証を外させ push ごとに PAT を指定させる手順は、agent が認証を GITHUB_TOKEN へ戻すと崩れ、
# 以降の push が起こす CI が «Approve and run» 待ちで止まった（2026-09-26）。
ra=github-bot/.github/coding-bot/run-action.sh
set_line=$(grep -n '^  use_pat_for_origin$' "$ra" | head -1 | cut -d: -f1)
engine_line=$(grep -n '^source "\$ENGINE_FILE"' "$ra" | head -1 | cut -d: -f1)
if [ -z "$set_line" ] || [ -z "$engine_line" ] || [ "$set_line" -gt "$engine_line" ]; then
  printf 'github-bot: run-action.sh が agent の起動前に origin の認証を CODING_BOT_GH_PAT へ差し替えていない\n' >&2
  failed=1
fi
if grep -n 'unset-all' github-bot/_pdh.md >&2; then
  printf 'github-bot: _pdh.md が agent に origin の認証を外させている（runner が差し替える。agent は触らない）\n' >&2
  failed=1
fi

# --- bot の run では PDH の Stop hook を働かせない ---
# hook は人の番で `<request>` を書かせるが、_pdh.md は Issue のコメントを `<request>` で囲まないと決めている。
switch_line=$(grep -n '^export PDH_STOP_HOOK=off$' "$ra" | head -1 | cut -d: -f1)
run_line=$(grep -n '^engine_run$' "$ra" | head -1 | cut -d: -f1)
if [ -z "$switch_line" ] || [ -z "$run_line" ] || [ "$switch_line" -gt "$run_line" ]; then
  printf 'github-bot: run-action.sh が engine の起動前に PDH_STOP_HOOK=off を渡していない\n' >&2
  failed=1
fi

# --- 削除した代入だけを参照する ${VAR} を検出する（set -u の静的な補助） ---
# 単純な ${VAR} が対象。default 付き展開・配列・制御フローや scope は解析しない。
# コメントを除いた runner の代入/export/read と workflow の env キーを照合する。
# ATTACH_TOKEN のような、機能削除に巻き込まれた定義の取りこぼしを捕まえる。
runner_code=$(grep -v '^[[:space:]]*#' "$ra")
workflow_env=$(awk '
  /^[[:space:]]*env:[[:space:]]*$/ {indent=match($0, /[^ ]/); in_env=1; next}
  in_env && /[^[:space:]]/ {
    if (match($0, /[^ ]/) <= indent) in_env=0
    else if ($0 ~ /^[[:space:]]*[A-Za-z_][A-Za-z_0-9]*:/) {
      key=$1; sub(/:$/, "", key); print key
    }
  }
' "$wf")
while IFS= read -r var; do
  [ -n "$var" ] || continue
  if ! printf '%s\n' "$runner_code" | grep -E "(^|[[:space:];])${var}\\+?=|(^|[[:space:];])export[[:space:]]+${var}([[:space:]]|$)" >/dev/null \
    && ! printf '%s\n' "$runner_code" | grep -E "(^|[[:space:];])read[[:space:]]+(-r[[:space:]]+)?${var}([[:space:];]|$)" >/dev/null \
    && ! printf '%s\n' "$workflow_env" | grep -qx "$var"; then
    printf 'github-bot: run-action.sh: ${%s} に代入/export/workflow env が無い\n' "$var" >&2
    failed=1
  fi
done < <(printf '%s\n' "$runner_code" | grep -oE '\$\{[A-Za-z_][A-Za-z_0-9]*\}' | sed 's/^${//; s/}$//' | sort -u)

if [ "$failed" -ne 0 ]; then
  printf 'check-github-bot: FAILED\n' >&2
  exit 1
fi
printf 'check-github-bot: files present, stops for human approval present and wired, no stage-version references, ownership declared\n'
