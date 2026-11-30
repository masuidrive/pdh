#!/usr/bin/env bash
# Print the path of the upstream ticket.sh used by the tests. PDH does not ship ticket.sh.
set -euo pipefail
if [[ -n ${PDH_TICKET_SH:-} ]]; then
    [[ -f $PDH_TICKET_SH ]] || { echo "PDH_TICKET_SH does not name a file: $PDH_TICKET_SH" >&2; exit 1; }
    printf '%s\n' "$PDH_TICKET_SH"
    exit 0
fi
cache="${TMPDIR:-/tmp}/pdh-upstream-ticket-sh.$(id -u)"
mkdir -p "$cache"
curl -fsSL https://raw.githubusercontent.com/masuidrive/ticket.sh/main/ticket.sh -o "$cache/ticket.sh.new"
mv "$cache/ticket.sh.new" "$cache/ticket.sh"
chmod +x "$cache/ticket.sh"
printf '%s\n' "$cache/ticket.sh"
