#!/usr/bin/env bash
# 検査の特例の試験を、tools/test-shared-gate.sh と同じ組み立ての一時ディレクトリで、候補版の scripts を相手に回す。
# 1つ目の引数に JUnit XML の出力先を渡すと pytest で回して書き出す。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
release=$(cd "$here/../../.." && pwd)
junit=${1:-}
test_root=$(mktemp -d)
trap 'rm -rf -- "$test_root"' EXIT
cd "$release"
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R scripts checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$here/test_approval_without_merge_exception.py" "$test_root/tests/gate/"
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
if [ -n "$junit" ]; then
  python3 -B -m pytest -q -p no:cacheprovider --rootdir tests/gate tests/gate/test_approval_without_merge_exception.py --junitxml "$junit"
else
  python3 -B -m unittest discover -v -s tests/gate -p test_approval_without_merge_exception.py
fi
