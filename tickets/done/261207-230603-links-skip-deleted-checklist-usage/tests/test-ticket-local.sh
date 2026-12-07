#!/usr/bin/env bash
# このチケットだけの試験。repo のルートで `pdh/scripts/test-ticket-local.sh <チケットの名前>` か `bash <このファイル>` で回す。
# AC1 は test_repo.py（この版の clone で、index に載せる前に消した .md と index に載せたあとの check-links.py を比べる）、
# AC2 は test_product.py（この版を install.py で使い捨ての製品に入れ、引数なしと引数ありの verify-checklist.sh を打つ）。
# JUnit XML はチケットの tmp/junit/ に書く（Git の無視対象）。直す前の版と比べるときは REVISION を渡す。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
out="$here/../tmp/junit"
mkdir -p "$out"
status=0
python3 -B "$here/junit.py" "$out/ticket-repo.xml" "$here/test_repo.py" || status=1
python3 -B "$here/junit.py" "$out/ticket-product.xml" "$here/test_product.py" || status=1
exit $status
