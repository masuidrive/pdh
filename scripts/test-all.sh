#!/usr/bin/env bash
if [ "${_PDH_SUITE_BODY:-}" = "$0" ]; then unset _PDH_SUITE_BODY; else exec python3 -B -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); import pdh; sys.exit(pdh.suite_entry(sys.argv[4:], sys.argv[1], sys.argv[2], sys.argv[3]))' "$(dirname "$0")/../scripts" "${BASH:-}" "$-" "$(if [ -n "${BASH:-}" ]; then set +o; shopt -p; fi)" "$0" "$@"; fi
cd "$(dirname "$0")/.." && bash tools/test-all.sh
