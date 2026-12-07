#!/usr/bin/env bash
# Run the release's shared workflow, installer, and installed GitHub bot contracts.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -B -c 'from pathlib import Path; from install import check_suite_commands; check_suite_commands(Path("."))'
# Every test runs the ticket.sh that PDH ships (integration/ticket.sh), the one the installer puts in products,
# unless PDH_TICKET_SH already names another file.
PDH_TICKET_SH=$(bash tools/ticket-sh.sh)
export PDH_TICKET_SH
# Readers and implementers run this suite inside a worker, which carries PDH_WORKER; run it so here too,
# so that a test that leans on the variable being absent fails here and not only inside a worker.
export PDH_WORKER=test-all
bash tools/test-shared-gate.sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
bash tools/fast-checks.sh
FORCE_COLOR=3 bash tools/fast-checks.sh
python3 tools/check-links.py
bash tools/check-github-bot.sh
bash tools/test-bot-attachments.sh
bash tools/test-distributed-scripts.sh
bash tests/spawn-worker/test-spawn-worker-resume.sh
while IFS= read -r -d '' script; do
  bash -n "$script"
done < <(git ls-files -z --cached --others --exclude-standard -- '*.sh')
echo 'test-all: all checks passed'
