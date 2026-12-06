#!/usr/bin/env bash
set -euo pipefail
ticket_dir=$(cd "$(dirname "$0")/.." && pwd)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
base=5e5a607c5937682d81e013bb59b813821d4c0759
mkdir -p "$ticket_dir/tmp"
scratch=$(mktemp -d "$ticket_dir/tmp/compare-gate.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

cd "$repo"
mkdir -p "$scratch"/{base,candidate}
for version in base candidate; do
    test_root="$scratch/$version"
    cp -R integration/. "$test_root/"
    cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
    mkdir -p "$test_root"/{pdh,tickets,tests/gate,scripts}
    cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
    ln -s current-ticket "$test_root/current_ticket"
    printf '/tmp/\n' > "$test_root/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
done
git archive "$base" scripts checks skills | tar -xf - -C "$scratch/base/pdh"
cp -R scripts checks skills "$scratch/candidate/pdh/"

export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
failed=0
for version in base candidate; do
    if ! (cd "$scratch/$version" && python3 -B - "$version" <<'PY'
import sys
import unittest

sys.path.insert(0, "tests/gate")
import test_pdh_status

version = sys.argv[1]
expected = "FAIL" if version == "base" else "PASS"
tests = """
SkillTest.test_skill_describes_evidence_and_counterexample_before_diff_review
StatusTest.test_each_missing_record_comes_with_the_form_of_the_line_to_write
StatusTest.test_pdh_updated_after_the_agreement_is_not_a_change_of_the_product
StatusTest.test_reagreement_that_needs_no_change_of_the_product_keeps_the_records_of_that_product
StatusTest.test_diff_review_of_an_earlier_product
StatusTest.test_pdh_updated_under_a_ticket_agreed_before_the_answer_field_requires_new_evidence
NextTest.test_agreement_gets_one_reader_and_then_waits_for_the_human
NextTest.test_implementation_is_the_workers_and_the_request_items_are_returned
NextTest.test_implementer_that_stops_part_of_the_work_holds_next_until_the_reason_is_resolved
NextTest.test_whole_diff_is_read_once_and_then_only_the_fix
NextTest.test_each_fix_goes_on_with_the_conversation_before_it
NextTest.test_missing_worker_output_starts_new_conversations
NextTest.test_changed_criteria_start_a_new_review_conversation
NextTest.test_fix_is_read_twice_and_the_third_time_is_the_humans_to_decide
NextTest.test_report_that_the_reply_carries_is_not_asked_for_again
NextTest.test_counterexample_is_looked_for_once
NextTest.test_suite_that_fails_at_the_end_goes_back_to_the_implementer_and_on_to_the_readers
""".split()

ok = True
for name in tests:
    cls, method = name.split(".")
    test = getattr(test_pdh_status, cls)(method)
    result = unittest.TestResult()
    test.run(result)
    if result.testsRun != 1 or result.errors or result.skipped:
        outcome = "ERROR"
    elif result.failures:
        outcome = "FAIL"
    else:
        outcome = "PASS"
    print(f"{version}: {outcome} {name}", flush=True)
    if outcome != expected:
        ok = False
        for _, detail in result.errors + result.failures:
            print(detail, flush=True)
sys.exit(0 if ok else 1)
PY
    ); then
        failed=1
    fi
done
exit "$failed"
