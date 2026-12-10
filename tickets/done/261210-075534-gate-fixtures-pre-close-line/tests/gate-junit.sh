#!/usr/bin/env bash
# GitHub issue 194・195 を合わせた版で失敗した gate の 26 メソッドを回し、JUnit XML を書く。
# 使い方: bash gate-junit.sh <JUnit の出力先> [<tests/gate/test_pdh*.py を取る commit。既定は作業ツリー>]
# scripts・checks・skills は常に作業ツリーから取り、修正前の試験用設定を再現するときは 27225a5 を渡す。
set -euo pipefail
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
cp -R scripts checks skills "$test_root/pdh/"
if [ -n "${2:-}" ]; then
  gate_files=$(git ls-tree --name-only "$2" tests/gate/)
  test_paths=()
  while IFS= read -r path; do
    case "$path" in
      tests/gate/test_pdh*.py) test_paths+=("$path") ;;
    esac
  done <<< "$gate_files"
  if [ "${#test_paths[@]}" -eq 0 ]; then
    printf 'No tests/gate/test_pdh*.py files in %s\n' "$2" >&2
    exit 1
  fi
  git archive "$2" -- "${test_paths[@]}" | tar -x -C "$test_root"
else
  cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
fi
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$test_root/ticket.sh"
cd tests/gate
python3 -B "$here/junit.py" "$out" \
  test_pdh.GateTest.test_added_check_runs_once_per_gate_even_for_a_name_exception \
  test_pdh.GateTest.test_agreement_before_the_answer_field_keeps_its_format \
  test_pdh.GateTest.test_agreement_requires_each_ac_confirmed_in_the_agreed_revision \
  test_pdh.GateTest.test_agreement_under_the_former_labels_is_read_through_the_table_after_relabel \
  test_pdh.GateTest.test_bad_name_is_rejected_by_both_commands_before_the_suite_runs \
  test_pdh.GateTest.test_changed_brief_requires_committed_current_reagreement \
  test_pdh.GateTest.test_check_headers_reject_missing_empty_or_misplaced_explanations \
  test_pdh.GateTest.test_first_agreement_requires_the_humans_answer \
  test_pdh.GateTest.test_moved_ticket_reads_original_scope_and_checks_current_scope \
  test_pdh.GateTest.test_name_exception_still_requires_fresh_passing_evidence \
  test_pdh.GateTest.test_new_paths_outside_tickets_are_rejected_even_with_exception \
  test_pdh.GateTest.test_ready_checks_each_qualitative_decision_without_repeating_the_suite \
  test_pdh.GateTest.test_ready_requires_current_counterexample_with_a_passing_disposition \
  test_pdh.GateTest.test_return_to_original_brief_requires_another_reagreement \
  test_pdh.GateTest.test_ticket_tests_retain_suite_pass_but_require_fresh_evidence \
  test_pdh.GateTest.test_worker_record_is_not_a_product_change \
  test_pdh_coverage.CoverageTest.test_agreement_with_legacy_check_path_requires_coverage_after_move \
  test_pdh_status.NextTest.test_base_update_is_allowed_on_base_and_after_merge_resolved_to_base \
  test_pdh_status.NextTest.test_constraint_merging_remote_pdh_update_with_stale_local_base_stops \
  test_pdh_status.NextTest.test_constraint_ticket_branch_as_its_own_base_allows_installed_changes \
  test_pdh_status.NextTest.test_installed_change_before_agreement_is_counted_from_merge_base \
  test_pdh_status.NextTest.test_installed_change_falls_back_to_agreement_when_configured_branch_is_missing \
  test_pdh_status.NextTest.test_installed_changes_block_fresh_records_and_next_does_not_start_work \
  test_pdh_status.NextTest.test_product_check_addition_edit_and_deletion_can_reach_approval \
  test_pdh_status.NextTest.test_product_check_reaches_full_fix_and_counterexample_readers \
  test_pdh_status.StatusTest.test_approval_reads_the_prompt_from_the_product_on_each_run
