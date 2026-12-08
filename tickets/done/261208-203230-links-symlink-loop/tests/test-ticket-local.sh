#!/usr/bin/env bash
# Run under Python 3.14 with PYTHON312 pointing to Python 3.12.
# REVISION defaults to HEAD. The optional argument overrides the JUnit path.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
report=${1:-"$here/../tmp/junit/ticket-scenarios.xml"}
mkdir -p "$(dirname "$report")"
report=$(cd "$(dirname "$report")" && pwd -P)/$(basename "$report")
cd "$(git -C "$here" rev-parse --show-toplevel)"
exec python3 -B "$here/junit.py" "$report" "$here/test_scenarios.py"
