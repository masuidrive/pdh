#!/usr/bin/env bash
# GitHub issue 255 の AC 1・3: 名前の挙がった2つの試験を、写した木でそれぞれ SIGINT で止める回と最後まで回す回。
# 引数に別の木（例: 初回合意の版を git archive で写した所）を渡すと、その木の試験の仕組みで回す。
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
# cleanup: 反例の読み手が選んだ場面。試験の後始末が1つ目の読み手を止め、2つ目をまだ止めていない瞬間に SIGINT を送る。
# 後始末で読み手を2つ止めるのは前の試験だけなので、cleanup はその試験だけで回す。
for run in interrupt:test_readers_and_suite_start_together_and_block_all_new_work \
           interrupt:test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader \
           cleanup:test_readers_and_suite_start_together_and_block_all_new_work \
           finish:test_readers_and_suite_start_together_and_block_all_new_work \
           finish:test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader; do
        mode=${run%%:*} test=${run#*:}
        n=$((n + 1))
        label=$([ "$mode" = finish ] && echo C3 || echo C1)
        out=$(python3 -I "$here/interrupt_one_test.py" "$source" "$runs/$n" "test_pdh_status.NextTest.$test" "$mode" 2>&1)
        if printf '%s\n' "$out" | grep -q '^RESULT ok$'; then
            echo "$label ok $mode $test"
        else
            echo "$label NG $mode $test"
            printf '%s\n' "$out" | sed 's/^/    /'
            status=1
            # stop what is left so the next run starts clean
            ps -axo pid=,command= | grep -F "$runs/$n/" | grep -v grep | awk '{print $1}' | xargs kill -9 2>/dev/null
        fi
done
exit $status
