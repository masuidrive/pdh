#!/usr/bin/env bash
# check: 完了済みのチケットのうち ready を通して閉じる方式のものに、全体試験の記録があるか。
# why: ticket.sh はベースブランチ上の close で pre_close_command を実行しないので、ready を通らずに閉じたチケットをここで見つける。
set -euo pipefail
cd "$(dirname "$0")/../.."

# Tickets from before the gate checked every close are left as they were. The judge files mark
# the versions that had the removed acceptance by API; this check itself marks the later ones.
has_gate() {
    git cat-file -e "$1:pdh/checks/closed-with-acceptance.sh" 2>/dev/null ||
        git cat-file -e "$1:pdh/scripts/pdh_judge_api.py" 2>/dev/null ||
        git cat-file -e "$1:pdh/scripts/pdh_judge_codex.py" 2>/dev/null ||
        git cat-file -e "$1:scripts/pdh_judge_codex.py" 2>/dev/null
}

# The record is required when the scope carries the former heading, or when the ticket was
# created or agreed on a version that already had the gate.
uses_gate() {
    local ticket=$1 name=${1##*/} agreed created
    if git show "HEAD:$ticket/scope.md" 2>/dev/null | grep -qx '## independent-acceptance'; then
        return 0
    fi
    agreed=$(awk -F '\t' -v ticket="$ticket" '$1 == ticket { print $2 }' <<< "$agreements")
    if [[ $agreed =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] && has_gate "$agreed"; then
        return 0
    fi
    created=$(git log --diff-filter=A --format=%H HEAD -- "tickets/$name/ticket.md" | tail -n 1)
    [[ -n $created ]] && has_gate "$created"
}

tickets=()
while IFS= read -r -d '' file; do
    tickets+=("${file%/ticket.md}")
done < <(git ls-files -z -- 'tickets/done/*/ticket.md')
(( ${#tickets[@]} )) || exit 0
# pdh.py reads the first-agreement lines of every finished ticket in one run, as `<ticket>\t<commit>`,
# so that this check and the gate cannot disagree on the form of the line.
agreements=$(python3 -B pdh/scripts/pdh.py agreement "${tickets[@]}")
status=0
for ticket in "${tickets[@]}"; do
    [[ ${ticket##*/} != *-CANCELED-* ]] || continue
    uses_gate "$ticket" || continue
    if ! git cat-file -e "HEAD:$ticket/suite-pass" 2>/dev/null; then
        echo "$ticket: suite-pass がありません。./ticket.sh reopen ${ticket##*/} で戻し、チケットの worktree で全体試験を通してから close してください。" >&2
        status=1
    fi
done
exit "$status"
