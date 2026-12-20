#!/usr/bin/env bash
set -euo pipefail
for engine in claude codex; do
    if command -v "$engine" >/dev/null; then
        printf '%s\n' "Remove $engine from PATH for this test." >&2
        exit 2
    fi
done
exec python3 -B "${0%/*}/verify_requests.py" "$@"
