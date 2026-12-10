#!/usr/bin/env bash
# このチケットの AC に当たる gate の試験を、tools/test-shared-gate.sh と同じ配置で回し、JUnit XML を書く。
# 使い方: bash gate-junit.sh <JUnit の出力先> [<scripts を取る commit。既定は作業ツリー>]
# 試験のファイル（tests/gate）はいつも作業ツリーのものを使う。直す前の版の scripts で同じ試験を回すときに commit を渡す。
set -eu
mkdir -p "$(dirname "$1")"
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
work=tickets/$(basename "$(dirname "$here")")
mkdir -p "$work/tmp"
test_root=$(mktemp -d "$PWD/$work/tmp/gate.XXXXXX")
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
if [ -n "${2:-}" ]; then
  git archive "$2" scripts checks skills | tar -x -C "$test_root/pdh"
else
  cp -R scripts checks skills "$test_root/pdh/"
fi
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$test_root/ticket.sh"
cd tests/gate
python3 -B "$here/junit.py" "$out" \
  test_pdh.GateTest.test_ready_refuses_uncommitted_copies_before_recommending_a_commit \
  test_pdh.GateTest.test_ready_reports_the_copy_addition_in_branch_history_only \
  test_pdh.GateTest.test_ready_refuses_copy_added_by_a_merge_commit \
  test_pdh_coverage.CoverageTest.test_collect_refuses_uncommitted_copies_before_recommending_a_commit \
  test_pdh_coverage.CoverageTest.test_collect_accepts_ignored_and_preexisting_tracked_copies \
  test_pdh_ticket.TicketIntegrationTest.test_status_identifies_the_same_paths_that_ticket_start_copies \
  test_pdh_ticket.TicketIntegrationTest.test_constraint_copy_file_argument_is_not_in_the_configured_list \
  test_pdh_ticket.TicketIntegrationTest.test_constraint_copy_removed_from_feature_config_is_not_identified \
  test_pdh_status.NextTest.test_uncommitted_copy_blocks_status_and_next_at_each_step \
  test_pdh_status.NextTest.test_staged_copy_stays_blocked_until_removed_from_the_index \
  test_pdh_status.NextTest.test_copy_added_while_the_suite_runs_blocks_next_before_receipt \
  test_pdh_status.NextTest.test_committed_copy_blocks_status_and_next_even_after_removal \
  test_pdh_status.NextTest.test_tracked_and_ignored_copies_keep_the_existing_status_next_and_ready
