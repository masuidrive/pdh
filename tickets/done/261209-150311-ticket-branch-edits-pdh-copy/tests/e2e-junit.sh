#!/usr/bin/env bash
# install.py で PDH を入れた使い捨ての製品で GitHub issue 195 の場面を試し、JUnit XML を書く。
# 使い方: bash e2e-junit.sh <JUnit の出力先>。直す前の版で試すときは PDH_E2E_RELEASE にその版の checkout を渡す。
# codex を PATH から外し、OPENAI_API_KEY を外して動かす（e2e_installed_product.py が外す）。
set -eu
mkdir -p "$(dirname "$1")"
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
python3 -B "$here/junit.py" "$out" "$here/e2e_installed_product.py"
