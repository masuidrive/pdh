#!/usr/bin/env bash
# このチケット（GitHub issue 195）の試験をまとめて回す。
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bash "$here/gate-junit.sh" "$here/../tmp/junit-gate.xml"
bash "$here/e2e-junit.sh" "$here/../tmp/junit-e2e.xml"
