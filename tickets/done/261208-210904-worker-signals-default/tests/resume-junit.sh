#!/usr/bin/env bash
# tests/spawn-worker/test-spawn-worker-resume.sh を回し、`PASS: <場面>` の行を JUnit XML の testcase にする（pdh_coverage.py collect に渡すため）。
# 落ちた場面は PASS の行を出さないので、testcase に入らない。試験全体の終了コードはそのまま返す。
# SPAWN_REVISION=<commit> を渡すと、scripts/spawn-worker.sh だけをその commit のものにして回す（直す前の版と比べるため）。試験はこの版のもの。
# 一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。
# 使い方: bash resume-junit.sh <JUnit の出力先>
set -uo pipefail
report=$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
root=$(mktemp -d "$here/../tmp/resume.XXXXXXXX")
mkdir -p "$root/scripts" "$root/tests"
if [ -n "${SPAWN_REVISION:-}" ]; then
  git -C "$repo" show "$SPAWN_REVISION:scripts/spawn-worker.sh" > "$root/scripts/spawn-worker.sh"
else
  cp "$repo/scripts/spawn-worker.sh" "$root/scripts/"
fi
cp -R "$repo/tests/spawn-worker" "$root/tests/"
bash "$root/tests/spawn-worker/test-spawn-worker-resume.sh" > "$root/output.txt" 2>&1
rc=$?
cat "$root/output.txt"
python3 - "$report" "$root/output.txt" <<'PY'
import sys
from xml.etree import ElementTree as ET
report, output = sys.argv[1:]
suite = ET.Element("testsuite", {"name": "spawn-worker-resume"})
for line in open(output, encoding="utf-8"):
    if line.startswith("PASS: "):
        ET.SubElement(suite, "testcase", {"classname": "spawn-worker-resume", "name": line[len("PASS: "):].rstrip("\n")})
suite.set("tests", str(len(suite)))
ET.ElementTree(suite).write(report, encoding="utf-8", xml_declaration=True)
PY
exit "$rc"
