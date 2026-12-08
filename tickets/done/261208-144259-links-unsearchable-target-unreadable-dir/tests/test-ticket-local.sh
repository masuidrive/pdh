#!/usr/bin/env bash
# REVISION defaults to HEAD. OLD_REVISION defaults to 04ce5bd.
# Set PYTHON312 for Python 3.12 and DOCKER_LOCALE=1 for the Debian locale test.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
report="$here/../tmp/junit/ticket-scenarios.xml"
mkdir -p "$(dirname "$report")"
python3 -B "$here/junit.py" "$report" "$here/test_scenarios.py"
