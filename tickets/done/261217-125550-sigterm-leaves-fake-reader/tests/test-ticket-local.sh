#!/usr/bin/env bash
# GitHub issue 259 の AC 1（macOS）: 写した木で試験を1つずつ回し、3 つの場面で SIGTERM を送る。
#   a: 偽の読み手が見えた直後に unittest のプロセスグループへ（2 つの試験）
#   b: 後始末が2つの偽の読み手の1つ目を止めた瞬間にプロセスグループへ（前の試験）
#   c: 偽の読み手が見えた直後に unittest のプロセスだけへ（2 つの試験）
# 引数に別の木（例: 直す前の版を写した所）を渡すと、その木の試験の仕組みで回す。
# 写した木はチケットの tmp/ の下に毎回新しく作り、消さない。
set -u
here=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$here/../../.." && pwd)
source=${1:-$repo}
runs="$here/../tmp/ticket-test-$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$runs"
runs=$(cd -- "$runs" && pwd -P)
status=0
n=0
first=test_readers_and_suite_start_together_and_block_all_new_work
second=test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader
for run in a:group:interrupt:$first a:group:interrupt:$second b:group:cleanup:$first \
           c:process:interrupt:$first c:process:interrupt:$second; do
    IFS=: read -r scene target mode test <<<"$run"
    n=$((n + 1))
    out=$(TARGET=$target python3 -I "$here/interrupt_one_test.py" "$source" "$runs/$n" "test_pdh_status.NextTest.$test" "$mode" SIGTERM 2>&1)
    if printf '%s\n' "$out" | grep -q '^RESULT ok$'; then
        echo "C1 ok $scene $test"
    else
        echo "C1 NG $scene $test"
        printf '%s\n' "$out" | sed 's/^/    /'
        status=1
        # stop what is left so the next run starts clean
        ps -axo pid=,command= | grep -F "$runs/$n/" | grep -v grep | awk '{print $1}' | xargs kill -9 2>/dev/null
    fi
done
exit $status
