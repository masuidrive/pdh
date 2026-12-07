#!/usr/bin/env bash
# GitHub #136 のチケット試験を回す。引数は候補の commit（既定は HEAD）。JUnit XML の出力先を2つ目の引数で渡せる。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export CANDIDATE="${1:-HEAD}"
report="${2:-$here/../tmp/ticket-test-junit.xml}"
mkdir -p "$(dirname "$report")"
cd "$here"
python3 -B junit.py "$report" test_ticket.py
