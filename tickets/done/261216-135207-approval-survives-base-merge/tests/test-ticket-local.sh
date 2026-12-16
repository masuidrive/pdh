#!/usr/bin/env bash
# Usage: test-ticket-local.sh [revision|before]
# With no argument, use scripts from the current worktree.
set -euo pipefail

if (( $# > 1 )); then
    echo "Usage: test-ticket-local.sh [revision|before]" >&2
    exit 2
fi
revision=${1:-}
ticket_dir=$(cd "$(dirname "$0")/.." && pwd)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
mkdir -p "$ticket_dir/tmp"
test_root=$(mktemp -d "$ticket_dir/tmp/approval-merge.XXXXXX")
trap 'rm -rf -- "$test_root"' EXIT

cd "$repo"
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -s current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
case "$revision" in
    before) git archive 31bc23c2 scripts | tar -xf - -C "$test_root/pdh" ;;
    '') cp -R scripts "$test_root/pdh/" ;;
    *) git archive "$revision" scripts | tar -xf - -C "$test_root/pdh" ;;
esac

test_path=$(printf '%s\n' "$PATH" | tr : '\n' | while IFS= read -r entry; do
    if [[ -n "$entry" && ! -e "$entry/claude" && ! -e "$entry/codex" ]]; then
        printf '%s:' "$entry"
    fi
done)
export PATH=${test_path%:}
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

cd "$test_root/tests/gate"
test_class=test_pdh_status.RecordedApprovalBaseMergeTest
if [[ "$revision" != before ]]; then
    python3 -B -m unittest -v "$test_class"
else
    rc=0
    python3 -B -m unittest -v "$test_class.test_approval_survives_two_base_merges_after_refreshing_records" \
        > "$test_root/before.log" 2>&1 || rc=$?
    if [[ "$rc" != 1 ]] || ! grep -q '^FAILED (failures=2)$' "$test_root/before.log" ||
        ! grep -q '^missing: 今の版への完了の承認（記録は別の版への承認: .*other-1.txt' "$test_root/before.log"; then
        cat "$test_root/before.log"
        echo "Expected the pre-fix scripts to ask for approval again after both merges" >&2
        exit 1
    fi
    grep '^missing: 今の版への完了の承認' "$test_root/before.log"
    echo "Confirmed: 31bc23c2 asks for approval again after merging main"
fi
