#!/usr/bin/env bash
# Run the release's shared workflow and installer contracts.
set -euo pipefail
cd "$(dirname "$0")/.."
# PDH does not ship ticket.sh; every test uses the script as published upstream.
PDH_TICKET_SH=$(bash tools/ticket-sh.sh)
export PDH_TICKET_SH
bash tools/test-shared-gate.sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
bash tools/fast-checks.sh
FORCE_COLOR=3 bash tools/fast-checks.sh
python3 tools/check-links.py
while IFS= read -r -d '' script; do
  bash -n "$script"
done < <(git ls-files -z --cached --others --exclude-standard -- '*.sh')
echo 'test-all: all checks passed'
