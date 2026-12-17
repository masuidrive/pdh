#!/usr/bin/env bash
# GitHub issue 259 の AC 3: Docker の Ubuntu 24.04 で、AC 1 の a を前の試験で回す。
# repo を読み取り専用で入れ、写した木はコンテナの中に作る。数えるのもコンテナの中。
# コンテナの PID 1 は interrupt_one_test.py を起こす shell で、数え終わるまで残る（数えない）。
# コンテナは消さずに残す（名前は pdh259-ac3-<日時>）。
# 引数に別の木を渡すと、その木の試験の仕組みで回す（コンテナの /src に入る）。
set -u
here=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$here/../../.." && pwd)
source=${1:-$repo}
ticket=${here#"$repo"/}
docker build -q -t pdh259-ac3:local "$here" >/dev/null || exit 1
docker run --name "pdh259-ac3-$(date +%Y%m%d-%H%M%S)-$$" -v "$source":/src:ro -v "$here":/ticket-tests:ro pdh259-ac3:local \
    bash -c 'mkdir -p /work && cd /src && python3 -I /ticket-tests/interrupt_one_test.py /src /work/t1 test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work interrupt SIGTERM' \
    > "$here/../tmp/linux-$$.log" 2>&1
grep -E 'seen|rc=|naming|^ +[0-9]' "$here/../tmp/linux-$$.log" | cut -c1-200
if grep -q '^RESULT ok$' "$here/../tmp/linux-$$.log"; then echo "C3 ok linux"; else echo "C3 NG linux"; exit 1; fi
