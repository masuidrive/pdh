#!/usr/bin/env bash
# GitHub issue 143 のチケット試験（前の版との比べ合わせと、install で届くかの確かめ）を回す。
# 引数は候補の commit（既定は HEAD）と、JUnit XML の出力先（既定はチケットの tmp/ の下）。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export CANDIDATE="${1:-HEAD}"
report="${2:-$here/../tmp/ticket-test-junit.xml}"
mkdir -p "$(dirname "$report")"
cd "$here"
python3 -B junit.py "$report" test_ticket.py
