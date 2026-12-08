#!/usr/bin/env bash
# Ticket test for GitHub issue 178 and 179.
# Usage: test-ticket-local.sh [<JUnit XML output>]
#   PRODUCT (default HEAD) chooses the product revision tested with the tests of HEAD.
#   PRODUCT=5c2277b (the agreed revision) shows which tests fail before the change.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
report=${1:-"$here/../tmp/junit/ticket-scenarios.xml"}
mkdir -p "$(dirname "$report")"
python3 -B "$here/junit.py" "$report" "$here/test_scenarios.py"
