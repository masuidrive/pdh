#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here" && python3 -B -m unittest -v test_remove_github_bot "$@")
bash "$here/approval-in-gate-layout.sh"
