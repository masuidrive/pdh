#!/usr/bin/env bash
# REVISION で試験する版を選ぶ（既定は HEAD）。直す前の版は OLD_REVISION（既定は 45a1bd5）。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
report="$here/../tmp/junit/ticket-scenarios.xml"
mkdir -p "$(dirname "$report")"
python3 -B "$here/junit.py" "$report" "$here/test_scenarios.py"
