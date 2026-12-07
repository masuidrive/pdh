#!/usr/bin/env bash
# このチケットだけの試験。repo のルートで `pdh/scripts/test-ticket-local.sh <チケットの名前>` か `bash <このファイル>` で回す。
# 8つ目の AC の前の版の記録（test_old_records.py。gate-junit.sh でこの版の scripts を使い、PDH を入れ替える前の main 8c30a87 の
# scripts は試験がチケットの tmp/ に展開する）と、9つ目の AC の文書（test_docs.py）。
# JUnit XML はチケットの tmp/junit/ に書く（Git の無視対象）。直す前の版と比べるときは GATE_SCRIPTS_REVISION と DOCS_REVISION を渡す。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
out="$here/../tmp/junit"
mkdir -p "$out"
status=0
bash "$here/gate-junit.sh" "$out/ticket-gate.xml" "$here/test_old_records.py" || status=1
python3 -B "$here/junit.py" "$out/ticket-docs.xml" "$here/test_docs.py" || status=1
exit $status
