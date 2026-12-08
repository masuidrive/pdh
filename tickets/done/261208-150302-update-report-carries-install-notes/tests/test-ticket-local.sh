#!/usr/bin/env bash
# REVISION defaults to HEAD. OLD_REVISION defaults to f21c3cb (the main this branch started from).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
report="${1:-$here/../tmp/junit/ticket-scenarios.xml}"
mkdir -p "$(dirname "$report")"
python3 -B "$here/junit.py" "$report" "$here/test_scenarios.py" tests.test_report_prompt
