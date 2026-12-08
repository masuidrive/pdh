#!/usr/bin/env bash
# このチケットだけの試験。repo のルートで `pdh/scripts/test-ticket-local.sh <チケットの名前>` か `bash <このファイル>` で回す。
# 1・3・4・6つ目の AC の文書（test_docs.py）と、5つ目の AC の status と request show（test_resume_from_records.py。gate-junit.sh で
# この版の scripts/ を写した一時ディレクトリの Fixture を使う）。JUnit XML はチケットの tmp/junit/ に書く（Git の無視対象）。
# 直す前の版と比べるときは DOCS_REVISION を渡す。
# 本物の Claude Code を動かす2つ（count_tokens.py と compact_check.py）は、ログインと計算料金が要るので、ここでは回さない。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
out="$here/../tmp/junit"
mkdir -p "$out"
status=0
python3 -B "$here/junit.py" "$out/ticket-docs.xml" "$here/test_docs.py" || status=1
bash "$here/gate-junit.sh" "$out/ticket-gate.xml" "$here/test_resume_from_records.py" || status=1
exit $status
