#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
source_repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
scratch=$(mktemp -d "$here/../tmp/suite-skips-tickets.XXXXXXXX")
echo "AC 2 logs: $scratch"

P=$(printf %s "$PATH" | tr : '\n' | while read d; do [ -e "$d/claude" ] || [ -e "$d/codex" ] || printf '%s:' "$d"; done)
P=${P%:}
export PATH="${P:?claude と codex を除くと PATH が空になる}"
unset OPENAI_API_KEY PDH_WORKER _PDH_SUITE_BODY
if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "AC 2 FAIL: claude または codex が PATH に残っている" >&2
    exit 1
fi
mkdir "$scratch/bin"
cat > "$scratch/bin/claude" <<'FAKE'
#!/usr/bin/env bash
cat >/dev/null
printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"指摘なし"}'
FAKE
chmod +x "$scratch/bin/claude"
export PATH="$scratch/bin:$PATH" PDH_PM_ENGINE=claude
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

fail() {
    printf 'AC 2 FAIL (%s): %s\n' "$mode" "$*" >&2
    exit 1
}

wait_for_file() {
    local attempt
    for ((attempt = 0; attempt < 300; attempt++)); do
        [[ ! -f "$1" ]] || return 0
        sleep 0.1
    done
    fail "待ち時間内に $1 が作られなかった"
}

write_suite() {
    local header
    header=$(sed -n '1,2p' scripts/test-all.sh)
    printf '%s\n' "$header" 'set -euo pipefail' > scripts/test-all.sh

    if [[ $mode == include ]]; then
        cat >> scripts/test-all.sh <<'SUITE'
status_paths() { git status --porcelain --untracked-files=all; }
commit_paths() { git diff --name-only "$1" HEAD; }
SUITE
    else
        cat >> scripts/test-all.sh <<'SUITE'
status_paths() { git status --porcelain --untracked-files=all -- ':/' ':(top,exclude)tickets'; }
commit_paths() { git diff --no-relative --name-only "$1" HEAD -- ':/' ':(top,exclude)tickets'; }
SUITE
    fi

    cat >> scripts/test-all.sh <<'SUITE'
before_head=$(git rev-parse HEAD)
before_status=$(status_paths)

# 比較の前半が済んでから PM を起こし、PM の操作が終わるまで本体を待たせる。
printf '%s\n' "$before_head" > "$suite_sync/head"
touch "$suite_sync/body-started"
for ((attempt = 0; attempt < 300; attempt++)); do
    sleep 0.1
    [[ ! -f "$suite_sync/pm-finished" ]] || break
done
if [[ ! -f "$suite_sync/pm-finished" ]]; then
    echo 'Timed out waiting for PM' >&2
    exit 2
fi

after_status=$(status_paths)
changed=$(commit_paths "$before_head")
if [[ "$before_status" != "$after_status" || -n "$changed" ]]; then
    printf 'FAIL: working tree changed during the suite\n%s\n%s\n' "$after_status" "$changed" >&2
    exit 1
fi
SUITE
}

run_case() (
    mode=$1
    export suite_sync="$scratch/$mode"
    mkdir -p "$suite_sync/product"
    cd "$suite_sync/product"
    git init -q -b main
    python3 -B "$source_repo/install.py" --target "$PWD" > "$suite_sync/install.log" 2>&1 ||
        fail "PDH の導入に失敗: $suite_sync/install.log"
    write_suite
    git add -A
    git commit -qm 'Install PDH and set up the product suite'
    ticket=261216-120000-suite-example
    ./ticket.sh new suite-example --created-at 261216-120000 > "$suite_sync/ticket.log" 2>&1 ||
        fail "ticket.sh new に失敗: $suite_sync/ticket.log"
    ./ticket.sh start "$ticket" >> "$suite_sync/ticket.log" 2>&1 ||
        fail "ticket.sh start に失敗: $suite_sync/ticket.log"
    worktree=$(git worktree list --porcelain | sed -n 's/^worktree //p' | sed -n '2p')
    cd "${worktree:?ticket.sh start did not create a worktree}"
    [[ -L current-ticket && -d "tickets/$ticket" ]] || fail '作業中のチケットが見つからない'

    pdh() { python3 -B pdh/scripts/pdh.py "$@"; }
    pdh request open '試験中にこの依頼を閉じますか。'
    printf '%s\n' '読み手の試験です。' > "$suite_sync/review.md"
    pdh worker start review "$suite_sync/review.md"
    record="tickets/$ticket/workers.json"
    git add -- "$record"
    git commit -qm 'Record the review worker start'
    wait_for_file "tickets/$ticket/tmp/workers/review-1/rc.txt"

    before_head=$(git rev-parse HEAD)
    PDH_SUITE_RERUN=1 ./scripts/test-all.sh > "$suite_sync/suite.log" 2>&1 &
    suite_pid=$!
    wait_for_file "$suite_sync/body-started"
    [[ $(cat "$suite_sync/head") == "$before_head" ]] || fail '試験開始時の HEAD が違う'
    pdh request close Q1 'Q1=1 閉じます。'
    closed_head=$(git rev-parse HEAD)
    [[ "$closed_head" != "$before_head" ]] || fail 'request close の commit が無い'
    git merge-base --is-ancestor "$before_head" "$closed_head" || fail 'request close が試験開始時の HEAD より後に無い'
    if ! git diff --quiet -- "$record"; then
        fail 'worker wait の前に workers.json が変わった'
    fi

    wait_rc=0
    pdh worker wait review-1 > "$suite_sync/wait.log" || wait_rc=$?
    read -r state _ < "$suite_sync/wait.log"
    case "$state:$wait_rc" in
        DONE:0|EMPTY:4) ;;
        *) fail "worker wait の結果が想定外: $(cat "$suite_sync/wait.log")" ;;
    esac
    if git diff --quiet -- "$record"; then
        fail 'worker wait で workers.json が変わらなかった'
    fi
    touch "$suite_sync/pm-finished"

    suite_rc=0
    wait "$suite_pid" || suite_rc=$?
    cat "$suite_sync/suite.log"
    if [[ $mode == include ]]; then
        [[ $suite_rc == 1 ]] || fail "比較による終了値は 1 のはず: $suite_rc"
        for path in workers.json requests.md progress.md; do
            grep -Fq "tickets/$ticket/$path" "$suite_sync/suite.log" || fail "$path が出力にない"
        done
    else
        [[ $suite_rc == 0 ]] || fail "tickets/ を除いた回の終了値は 0 のはず: $suite_rc"
    fi
    printf 'AC 2 PASS (%s): suite exit=%s, request close=%s, worker wait=%s\n' "$mode" "$suite_rc" "$closed_head" "$state"
)

run_case include
run_case exclude
