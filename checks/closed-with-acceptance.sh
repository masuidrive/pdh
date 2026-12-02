#!/usr/bin/env bash
# 検査: 完了済みのチケットのうち独立検収を使うものに、全体試験と検収の記録があるか。
# 理由: ticket.sh はベースブランチ上の close で pre_close_command を実行しないので、ready を通らずに閉じたチケットをここで見つける。
set -euo pipefail
cd "$(dirname "$0")/../.."

has_judge() {
    git cat-file -e "$1:pdh/scripts/pdh_judge_api.py" 2>/dev/null ||
        git cat-file -e "$1:pdh/scripts/pdh_judge_codex.py" 2>/dev/null ||
        git cat-file -e "$1:scripts/pdh_judge_codex.py" 2>/dev/null
}

# Independent acceptance applies when the scope selects it, or when the ticket was
# created or agreed on a version that already had the judge.
uses_acceptance() {
    local ticket=$1 name=${1##*/} agreed created
    if git show "HEAD:$ticket/scope.md" 2>/dev/null | grep -qx '## 独立検収'; then
        return 0
    fi
    agreed=$(awk -F '\t' -v ticket="$ticket" '$1 == ticket { print $2 }' <<< "$agreements")
    if [[ $agreed =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] && has_judge "$agreed"; then
        return 0
    fi
    created=$(git log --diff-filter=A --format=%H HEAD -- "tickets/$name/ticket.md" | tail -n 1)
    [[ -n $created ]] && has_judge "$created"
}

tickets=()
while IFS= read -r -d '' file; do
    tickets+=("${file%/ticket.md}")
done < <(git ls-files -z -- 'tickets/done/*/ticket.md')
(( ${#tickets[@]} )) || exit 0
# pdh.py reads the 初回合意 lines of every finished ticket in one run, as `<ticket>\t<commit>`,
# so that this check and the gate cannot disagree on the form of the line.
agreements=$(python3 -B pdh/scripts/pdh.py agreement "${tickets[@]}")
status=0
for ticket in "${tickets[@]}"; do
    [[ ${ticket##*/} != *-CANCELED-* ]] || continue
    uses_acceptance "$ticket" || continue
    for record in suite-pass decision.json; do
        if ! git cat-file -e "HEAD:$ticket/$record" 2>/dev/null; then
            echo "$ticket: $record がありません。./ticket.sh reopen ${ticket##*/} で戻し、チケットの worktree で検収してから close してください。" >&2
            status=1
        fi
    done
done
exit "$status"
