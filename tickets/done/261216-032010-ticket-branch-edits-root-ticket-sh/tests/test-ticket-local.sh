#!/usr/bin/env bash
set -euo pipefail

for cli in claude codex; do
    if command -v "$cli" >/dev/null; then
        echo "Remove $cli from PATH before running this test." >&2
        exit 2
    fi
done
unset OPENAI_API_KEY ANTHROPIC_API_KEY PDH_TICKET_SH
exec python3 -B "$(dirname "$0")/check_ticket_script.py" "$@"
