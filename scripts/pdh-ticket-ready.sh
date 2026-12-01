#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

command=ready
if [[ ${1:-} == decision ]]; then
    command=decision
    shift
    # ticket.sh links the started ticket here; the base branch has no such link.
    link=$(readlink current-ticket 2>/dev/null || :)
    work=${link%/}
    if [[ ! -f "$work/ticket.md" ]] || ! git symbolic-ref --quiet HEAD >/dev/null; then
        printf '%s\n' "Run pdh-ticket-ready.sh decision in the ticket's feature worktree." >&2
        exit 1
    fi
elif (( $# == 0 )); then
    work="tickets/${TICKET_NAME:?Run this check through ticket.sh close}"
    ticket_dir=${TICKET_DIR:-}
    ticket_file=${TICKET_FILE:-}
    if [[ ${ticket_dir#"$PWD/"} != "$work" ]] ||
       [[ -n "$ticket_file" && ${ticket_file#"$PWD/"} != "$work/ticket.md" ]]; then
        printf '%s\n' 'PDH close requires a ticket directory.' >&2
        exit 1
    fi
else
    printf '%s\n' 'Use pdh-ticket-ready.sh decision or ticket.sh close.' >&2
    exit 1
fi
if [[ ! "$work" =~ ^tickets/[^./][^/]*$ ]]; then
    printf '%s\n' "Invalid PDH ticket directory: $work" >&2
    exit 1
fi
# pdh.py reads the line, so that close and the gate cannot disagree on its form.
agreed=$(python3 -B pdh/scripts/pdh.py agreement "$work" | cut -f 2)
if [[ ! "$agreed" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]]; then
    printf '%s\n' "$work/progress.md: commit one '- 初回合意 | <full SHA> | <人の明示回答>' entry before close." >&2
    exit 1
fi
exec python3 pdh/scripts/pdh.py "$command" "$work" "$agreed" "$@"
