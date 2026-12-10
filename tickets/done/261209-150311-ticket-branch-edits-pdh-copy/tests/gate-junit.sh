#!/usr/bin/env bash
# このチケット（GitHub issue 195）の AC に当たる gate の試験を、tools/test-shared-gate.sh と同じ配置で回し、JUnit XML を書く。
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
  test_pdh_status.StatusTest.test_pdh_update_without_a_local_base_lists_only_installed_paths \
  test_pdh_status.StatusTest.test_engine_config_change_still_requires_fresh_evidence \
  test_pdh_status.StatusTest.test_pdh_updated_under_a_ticket_agreed_before_the_answer_field_stops \
  test_pdh_status.NextTest.test_installed_changes_block_fresh_records_and_next_does_not_start_work \
  test_pdh_status.NextTest.test_installed_change_before_agreement_is_counted_from_merge_base \
  test_pdh_status.NextTest.test_installed_change_falls_back_to_agreement_when_configured_branch_is_missing \
  test_pdh_status.NextTest.test_constraint_merging_remote_pdh_update_with_stale_local_base_stops \
  test_pdh_status.NextTest.test_base_update_is_allowed_on_base_and_after_merge_resolved_to_base \
  test_pdh_status.NextTest.test_constraint_ticket_branch_as_its_own_base_allows_installed_changes \
  test_pdh_status.StatusTest.test_approval_reads_the_prompt_from_the_product_on_each_run \
  test_pdh_status.NextTest.test_product_check_addition_edit_and_deletion_can_reach_approval \
  test_pdh_status.NextTest.test_product_check_reaches_full_fix_and_counterexample_readers \
  test_pdh_ticket.TicketIntegrationTest.test_ticket_stopped_before_the_removed_acceptance_closes_after_the_update
