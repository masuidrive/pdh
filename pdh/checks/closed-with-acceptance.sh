#!/usr/bin/env bash
# check: 完了済みで AC または初回合意の記録があり、ready を通して閉じる方式のチケットに、全体試験の記録があるか。
# why: ticket.sh はベースブランチ上の close で pre_close_command を実行しないので、検収対象のチケットが全体試験なしで閉じられたら報告する。
set -euo pipefail
cd "$(dirname "$0")/../.."

# Keep in sync with CLOSED_TICKET_NOTICE in pdh.py.
readonly CLOSED_TICKET_NOTICE=42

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
    local ticket=$1 name=${1##*/} scope agreed created
    scope=$(git show "HEAD:$ticket/scope.md" 2>/dev/null) || scope=
    agreed=$(awk -F '\t' -v ticket="$ticket" '$1 == ticket { print $2 }' <<< "$agreements")
    if [[ -z $agreed ]] && ! grep -q '^- ' <<< "$scope"; then
        return 1
    fi
    if grep -qx '## independent-acceptance' <<< "$scope"; then
        return 0
    fi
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
        echo "$ticket: 全体試験の記録（suite-pass）なしで閉じられました。今のチケットでは直さず、別のチケットを起票してください。" >&2
        status=$CLOSED_TICKET_NOTICE
    fi
done
exit "$status"
