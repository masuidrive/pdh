#!/usr/bin/env bash
# Print the path of the ticket.sh the tests use: the file PDH_TICKET_SH names, or else the copy PDH ships.
# The copy is integration/ticket.sh; tools/update-ticket-sh.sh replaces it. Nothing here goes to the network.
set -euo pipefail
if [[ -n ${PDH_TICKET_SH:-} ]]; then
    [[ -f $PDH_TICKET_SH ]] || { echo "PDH_TICKET_SH does not name a file: $PDH_TICKET_SH" >&2; exit 1; }
    printf '%s\n' "$PDH_TICKET_SH"
    exit 0
fi
copy="$(cd "$(dirname "$0")/.." && pwd -P)/integration/ticket.sh"
[[ -f $copy ]] || { echo "the ticket.sh PDH ships is missing: $copy" >&2; exit 1; }
printf '%s\n' "$copy"
