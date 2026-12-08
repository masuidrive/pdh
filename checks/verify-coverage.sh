#!/usr/bin/env bash
# check: ready で各完了条件の場面と記録した試験結果が現在の版に対応するか。
# why: 未実施や別の製品版に対する試験で確認済みとすることを防ぐ。
set -euo pipefail
[[ ${PDH_PHASE:-ready} != test ]] || exit 0
if [[ $# -lt 2 ]]; then
  echo 'Usage: bash pdh/checks/verify-coverage.sh TICKET_DIR AGREED' >&2
  exit 2
fi
exec python3 -B pdh/scripts/pdh_coverage.py verify "$1" "$2"
