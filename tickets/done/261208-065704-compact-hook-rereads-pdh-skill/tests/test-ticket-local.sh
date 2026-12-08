#!/usr/bin/env bash
# このチケットだけの試験。repo のルートで `pdh/scripts/test-ticket-local.sh <チケットの名前>` か `bash <このファイル>` で回す。
# 1・2つ目の AC を install.py で入れた製品と linked worktree で見る（test_installed_hook.py）。4〜6つ目の AC の文書（test_docs.py）。
# JUnit XML はチケットの tmp/junit/ に書く（Git の無視対象）。直す前の版の文書と比べるときは DOCS_REVISION を渡す。
# 本物の Claude Code を動かす3つ目の AC（compact_hook_trial.py）は、ログインと計算料金が要るので、ここでは回さない。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$(git -C "$here" rev-parse --show-toplevel)"
out="$here/../tmp/junit"
mkdir -p "$out"
status=0
python3 -B "$here/junit.py" "$out/ticket-installed.xml" "$here/test_installed_hook.py" || status=1
python3 -B "$here/junit.py" "$out/ticket-docs.xml" "$here/test_docs.py" || status=1
exit $status
