"""Gate scenarios retained for this ticket’s regression checks."""
import os
import subprocess
import time
import unittest

from test_pdh import SHEBANG_CASES
from test_pdh_status import (
    AGENT, WORK, WORKER, NextTest, ParallelValidationTest, RequestTest, StatusTest,
    ValidationLockTest, held_validation_lock,
)


def direct_launch_history():
    unset_variable = 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n'
    return (
        ("#!/bin/bash", '[ "$BASH" = "$PDH_OTHER_BASH" ]\nexit $?\n'),
        ("#!/bin/bash", 'echo "test body failed" >&2\nexit 2\n'),
        ("#!/bin/sh", "cat <(printf 'substitution\\n')\n"),
        ("#!/usr/bin/env -S LC_ALL=C bash -eu", unset_variable),
        ("#!/usr/bin/env -S -i bash -eu", "exit 0\n"),
        ("#!/bin/bash -e -u", unset_variable),
        ("#!/usr/bin/env bash -eu", unset_variable),
        *(("#!/bin/bash " + " ".join(options), failing) for options, failing, _, _ in SHEBANG_CASES),
        ("#!/usr/bin/env bash", "exit 0\n"),
        ("#!/bin/bash -E", "exit 0\n"),
    )


def fallback_launch_history():
    unset_variable = 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n'
    return (
        ("#!/bin/bash -o errexit", ("-o", "errexit"), "false\n", 0o644),
        ("#!/bin/bash -eu", ("-eu",), unset_variable, 0o644),
        ("#!/bin/bash -e -o pipefail", ("-e", "-o", "pipefail"), "false | true\n", 0o644),
        ("#!/bin/zsh -eu", ("-e",), unset_variable, 0o644),
        ("#!/usr/bin/env -S LC_ALL=C bash -eu", ("-e",), unset_variable, 0o644),
        ("# no shebang", (), "false\n", 0o755),
    )


class MovedNextTest(NextTest):
    def test_direct_launch_history_with_helper(self):
        self.check_suite_worker_launch_cases(direct_launch_history(), helper=True)

    def test_direct_launch_history_without_helper(self):
        self.check_suite_worker_launch_cases(direct_launch_history(), helper=False)

    def test_fallback_launch_history_with_helper(self):
        self.check_suite_worker_preserves_bash_fallback(fallback_launch_history(), helper=True)

    def test_fallback_launch_history_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(fallback_launch_history(), helper=False)

    @unittest.skipUnless(os.access("/bin/zsh", os.X_OK), "requires /bin/zsh")
    def test_suite_worker_matches_direct_launch_for_zsh_shebang(self):
        self.check_suite_worker_matches_direct_launch(
            [("#!/bin/zsh", 'print -r -- "zsh ${ZSH_VERSION}"\n')], helper=False)

    def test_direct_bin_bash_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash', '[ "$BASH" = "$PDH_OTHER_BASH" ]\nexit $?\n')], helper=True)

    def test_direct_body_failure_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash', 'echo "test body failed" >&2\nexit 2\n')], helper=True)

    def test_direct_env_assigns_locale_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env -S LC_ALL=C bash -eu', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=True)

    def test_direct_env_clears_environment_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env -S -i bash -eu', 'exit 0\n')], helper=True)

    def test_direct_separate_bash_flags_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash -e -u', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=True)

    def test_direct_env_without_split_flag_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env bash -eu', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=True)

    def test_direct_errexit_with_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[0][0]), SHEBANG_CASES[0][1])], helper=True)

    def test_direct_errexit_nounset_with_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[1][0]), SHEBANG_CASES[1][1])], helper=True)

    def test_direct_errexit_pipefail_with_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[2][0]), SHEBANG_CASES[2][1])], helper=True)

    def test_direct_env_bash_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env bash', 'exit 0\n')], helper=True)

    def test_direct_errtrace_with_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash -E', 'exit 0\n')], helper=True)

    def test_fallback_errexit_nounset_with_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/bin/bash -eu', ('-eu',), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644)], helper=True)

    def test_fallback_errexit_pipefail_with_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/bin/bash -e -o pipefail', ('-e', '-o', 'pipefail'), 'false | true\n', 0o644)], helper=True)

    def test_fallback_env_with_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/usr/bin/env -S LC_ALL=C bash -eu', ('-e',), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644)], helper=True)

    def test_direct_bin_bash_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash', '[ "$BASH" = "$PDH_OTHER_BASH" ]\nexit $?\n')], helper=False)

    def test_direct_body_failure_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash', 'echo "test body failed" >&2\nexit 2\n')], helper=False)

    def test_direct_bin_sh_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/sh', "cat <(printf 'substitution\\n')\n")], helper=False)

    def test_direct_env_assigns_locale_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env -S LC_ALL=C bash -eu', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=False)

    def test_direct_env_clears_environment_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env -S -i bash -eu', 'exit 0\n')], helper=False)

    def test_direct_separate_bash_flags_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash -e -u', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=False)

    def test_direct_env_without_split_flag_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/usr/bin/env bash -eu', 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n')], helper=False)

    def test_direct_errexit_without_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[0][0]), SHEBANG_CASES[0][1])], helper=False)

    def test_direct_errexit_nounset_without_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[1][0]), SHEBANG_CASES[1][1])], helper=False)

    def test_direct_errexit_pipefail_without_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/bash " + " ".join(SHEBANG_CASES[2][0]), SHEBANG_CASES[2][1])], helper=False)

    def test_direct_errtrace_without_helper(self):
        self.check_suite_worker_launch_cases(
            [('#!/bin/bash -E', 'exit 0\n')], helper=False)

    def test_fallback_errexit_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/bin/bash -o errexit', ('-o', 'errexit'), 'false\n', 0o644)], helper=False)

    def test_fallback_errexit_pipefail_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/bin/bash -e -o pipefail', ('-e', '-o', 'pipefail'), 'false | true\n', 0o644)], helper=False)

    def test_fallback_zsh_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/bin/zsh -eu', ('-e',), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644)], helper=False)

    def test_fallback_env_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [('#!/usr/bin/env -S LC_ALL=C bash -eu', ('-e',), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644)], helper=False)

    def test_suite_retries_after_the_body_creates_an_untracked_file(self):
        self.check_suite_retries_after_a_product_file_changes("generated.txt")

    def test_suite_retries_after_the_pm_modifies_a_file_during_the_body(self):
        self.check_suite_retries_after_a_product_file_changes("app.txt", during_run=True)

    def test_finished_suite_does_not_cover_a_different_head(self):
        self.configure_counting_suite('until [ -f .git/suite-continue ]; do sleep 0.1; done\n')
        self.build("suite", "approval")
        self.start_suite("suite-1")
        self.wait_for_suite_body()
        self.write("app.txt", "different\n")
        head = self.commit("Change the product while the suite is running")
        self.write(".git/suite-continue", "")
        self.wait_suite("suite-1", 1, "FAILED")
        code, lines, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertIn("reason=head-changed", lines[0])
        self.assertIn("HEAD が変わった", output)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())
        self.evidence((), head)
        self.commit("Record the observations of the new product")
        self.start_suite("suite-2")
        self.wait_suite("suite-2", 0, "DONE", 0)
        self.assertEqual(self.next()[0], AGENT)
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run", "run"])

    def test_suite_does_not_reuse_a_manual_run_with_arguments(self):
        self.configure_counting_suite()
        self.build("suite", "approval")
        subprocess.run(["bash", "scripts/test-all.sh", "quick"], cwd=self.repo, check=True)
        self.start_suite("suite-1")
        self.receive_passing_suite("suite-1")
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run", "run"])

    def test_suite_that_fails_at_the_end_goes_back_to_the_implementer_and_on_to_the_readers(self):
        # A failure can send work back to implementation; the fixed version is reviewed and tested together.
        self.build("suite", "approval")
        self.start_suite("suite-1", PDH_FIXTURE_SUITE="1")
        self.wait_suite("suite-1", 1, "FAILED", 1)
        self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent reason=test-failed next=write-record")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "全体試験で落ちた所を直す。\n")
        self.advance(WORKER, "step=PDH-check-readiness did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request)
        prompt = self.receive("implement-1")
        self.assertIn("全体試験は最後の版で `pdh.py next` が回すので、自分では回さず", prompt)
        self.write("app.txt", "fixed\n")
        fixed = self.commit("Fix what the suite found")
        self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
        self.record_observations_for_review(fixed)
        # The changed product is read and tested after the observations.
        head = self.git("rev-parse", "HEAD")
        output = self.advance(WORKER, "step=PDH-review-change did=started-worker waiting=worker "
                              "next=python3 pdh/scripts/pdh.py worker wait review-1")
        self.assertIn("needs: python3 pdh/scripts/pdh.py worker wait suite-2 ", output)
        self.assertIn("全体試験は最後の版で `pdh.py next` が回すので、自分では回さず", self.receive("review-1"))
        self.evidence((), fixed)
        self.commit("Record the observations of the fix")
        commit = f'git add {WORK}/suite-pass && git commit -m "Record suite-pass"'
        self.wait_suite("suite-2", 0, "DONE", 0)
        output = self.advance(AGENT, f"step=PDH-check-readiness did=ran-test waiting=agent next={commit}")
        self.assertIn(f"commit {head} の全体試験が exit 0 で終わった", output)


class MovedRequestTest(RequestTest):
    def test_approval_reasks_evidence_committed(self):
        self.check_approval_reasks((f"{WORK}/evidence.md",), "committed")

    def test_approval_reasks_known_limits(self):
        self.check_approval_reasks(("docs/known-limits.md",), "committed")

    def test_approval_reasks_workers(self):
        self.check_approval_reasks((f"{WORK}/workers.json",), "committed")

    def test_approval_reasks_checklist_and_evidence(self):
        self.check_approval_reasks((f"{WORK}/checklist.md", f"{WORK}/evidence.md"), "committed")

    def test_first_agreement_reasks_brief_committed(self):
        self.check_first_agreement_reasks(("product-brief.md",), "committed")

    def test_first_agreement_reasks_known_limits(self):
        self.check_first_agreement_reasks(("docs/known-limits.md",), "committed")

    def test_first_agreement_reasks_product(self):
        self.check_first_agreement_reasks(("app.txt",), "committed")

    def test_first_agreement_reasks_ticket_and_brief(self):
        self.check_first_agreement_reasks((f"{WORK}/ticket.md", "product-brief.md"), "committed")

    def test_first_agreement_reasks_brief_staged(self):
        self.check_first_agreement_reasks(("product-brief.md",), "staged")

    def test_first_agreement_reasks_scope_unstaged(self):
        self.check_first_agreement_reasks((f"{WORK}/scope.md",), "unstaged")

    def test_first_agreement_reasks_new_file_staged(self):
        self.check_first_agreement_reasks(("new.txt",), "staged")

    def test_first_agreement_allows_other_ticket_active_staged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[0],), "staged")

    def test_first_agreement_allows_other_ticket_active_unstaged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[0],), "unstaged")

    def test_first_agreement_allows_other_ticket_done_committed(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[1],), "committed")

    def test_first_agreement_allows_other_ticket_done_staged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[1],), "staged")

    def test_first_agreement_allows_other_ticket_done_unstaged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[1],), "unstaged")

    def test_first_agreement_allows_other_ticket_similarly_named_committed(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[2],), "committed")

    def test_first_agreement_allows_other_ticket_similarly_named_staged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[2],), "staged")

    def test_first_agreement_allows_other_ticket_similarly_named_unstaged(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[2],), "unstaged")

    def test_first_agreement_allows_other_ticket_own_ticket_and_other(self):
        self.check_first_agreement_allows_other_ticket((f"{WORK}/ticket.md", self.OTHER_TICKETS[0]), "committed")

    def test_first_agreement_allows_own_record_checklist_committed(self):
        self.check_first_agreement_allows_own_record((f"{WORK}/checklist.md",), "committed", False)

    def test_first_agreement_allows_own_record_ticket_and_checklist(self):
        self.check_first_agreement_allows_own_record((f"{WORK}/ticket.md", f"{WORK}/checklist.md"), "committed", False)

    def test_first_agreement_allows_own_record_ticket_unstaged(self):
        self.check_first_agreement_allows_own_record((f"{WORK}/ticket.md",), "unstaged", False)

    def test_first_agreement_allows_own_record_ticket_staged(self):
        self.check_first_agreement_allows_own_record((f"{WORK}/ticket.md",), "staged", False)

    def test_first_agreement_allows_own_record_ticket_started(self):
        self.check_first_agreement_allows_own_record((f"{WORK}/ticket.md",), "committed", True)

    def test_approval_allows_record_checklist_and_ticket(self):
        self.check_approval_allows_record(("checklist.md", "ticket.md"))

    def test_cancel_followup_agreement(self):
        self.check_cancelling_a_followup("agreement", "PDH-agree-scope", "初回合意")

    def test_cancel_approval(self):
        self.check_cancel_leaves_human_turn("approval", "PDH-close-ticket")

    def test_open_followup_agreement(self):
        self.check_open_followup("agreement", "PDH-agree-scope", "human-agreement")

    def test_open_human_request_counterexample(self):
        self.check_open_human_request_needs("counterexample", "PDH-review-counterexample")

    def test_open_human_request_readiness(self):
        self.check_open_human_request_needs("approval", "PDH-check-readiness")

    def test_answer_leaves_agent_approval(self):
        self.check_answer_leaves_agent_something_to_record(("approval",), "`- approval | 対象の版の完全SHA | 人の返事` を")

    def test_first_agreement_original_candidate_after_similarly_named_ticket(self):
        self.check_first_agreement_records_original_candidate(self.OTHER_TICKETS[2], "ほかのチケットを起票した。\n")

    def test_first_agreement_original_candidate_after_done_ticket(self):
        self.check_first_agreement_records_original_candidate(self.OTHER_TICKETS[1], "ほかのチケットを起票した。\n")

    def test_first_agreement_original_candidate_after_active_ticket(self):
        self.check_first_agreement_records_original_candidate(self.OTHER_TICKETS[0], "ほかのチケットを起票した。\n")

    def test_first_agreement_original_candidate_after_checklist(self):
        self.check_first_agreement_records_original_candidate(f"{WORK}/checklist.md", "- [ ] 一覧の件数を照合する。\n")


class MovedStatusTest(StatusTest):
    def test_approval_ignores_null_config(self):
        self.check_approval_ignores_invalid_worker_settings(None, "使えるキーは")

    def test_approval_ignores_array_config(self):
        self.check_approval_ignores_invalid_worker_settings([], "使えるキーは")

    def test_approval_ignores_unknown_config_key(self):
        self.check_approval_ignores_invalid_worker_settings({"_comment": "x"}, "使えるキーは")

    def test_approval_ignores_invalid_worker_effort(self):
        self.check_approval_ignores_invalid_worker_settings({"workers": {"review": {"effort": "very high"}}}, "workers.review.effort")

    def test_reject_report_config_empty_line(self):
        self.check_report_config_rejected('{"prompts": {"report": [""]}}', "prompts.report")

    def test_reject_report_config_line_not_string(self):
        self.check_report_config_rejected('{"prompts": {"report": [1]}}', "prompts.report")

    def test_reject_report_config_report_not_array(self):
        self.check_report_config_rejected('{"prompts": {"report": "例"}}', "prompts.report")

    def test_reject_report_config_unknown_prompt(self):
        self.check_report_config_rejected('{"prompts": {"other": ["例"]}}', "prompts に書けるのは report")

    def test_reject_report_config_prompts_not_mapping(self):
        self.check_report_config_rejected('{"prompts": ["report"]}', "prompts に書けるのは report")


class MovedParallelValidationTest(ParallelValidationTest):
    def test_parallel_approval_status_next_round_2(self):
        self.assert_parallel_turns(ready_fails=False, pairs=(('status', 'next'),), rounds=2)

    def test_parallel_approval_status_status_round_1(self):
        self.assert_parallel_turns(ready_fails=False, pairs=(('status', 'status'),))

    def test_parallel_approval_status_status_round_2(self):
        self.assert_parallel_turns(ready_fails=False, pairs=(('status', 'status'),), rounds=2)

    def test_parallel_approval_next_next_round_1(self):
        self.assert_parallel_turns(ready_fails=False, pairs=(('next', 'next'),))

    def test_parallel_approval_next_next_round_2(self):
        self.assert_parallel_turns(
            ready_fails=False, pairs=(("status", "next"), ("status", "status"), ("next", "next")), rounds=2
        )

    def test_parallel_failed_readiness_status_next_round_2(self):
        self.assert_parallel_turns(ready_fails=True, pairs=(('status', 'next'),), rounds=2)

    def test_parallel_failed_readiness_status_status_round_1(self):
        self.assert_parallel_turns(ready_fails=True, pairs=(('status', 'status'),))

    def test_parallel_failed_readiness_status_status_round_2(self):
        self.assert_parallel_turns(ready_fails=True, pairs=(('status', 'status'),), rounds=2)

    def test_parallel_failed_readiness_next_next_round_1(self):
        self.assert_parallel_turns(ready_fails=True, pairs=(('next', 'next'),))

    def test_parallel_failed_readiness_next_next_round_2(self):
        self.assert_parallel_turns(
            ready_fails=True, pairs=(("status", "next"), ("status", "status"), ("next", "next")), rounds=2
        )


class MovedValidationLockTest(ValidationLockTest):
    def test_stop_hook_times_out_while_status_waits(self):
        self.build("approval")
        with held_validation_lock(self.repo / WORK):
            started = time.monotonic()
            self.assertIsNone(self.stop())
            elapsed = time.monotonic() - started
        self.assertGreaterEqual(elapsed, 20)
        self.assertLess(elapsed, 24)

    def test_status_next_and_ready_wait_for_the_lock_ready(self):
        self.build("approval")
        for command in ("status", "next", "ready"):
            with self.subTest(command=command):
                self.check_validation_lock_wait(command)

    def test_status_next_and_ready_wait_for_the_lock_next(self):
        self.build("approval")
        for command in ("status", "next"):
            with self.subTest(command=command):
                self.check_validation_lock_wait(command)


def load_tests(loader, standard_tests, pattern):
    """Run the methods moved here. The base classes provide their fixtures."""
    moved = (MovedNextTest, MovedRequestTest, MovedStatusTest,
             MovedParallelValidationTest, MovedValidationLockTest)
    return unittest.TestSuite(
        case(name)
        for case in moved
        for name in case.__dict__
        if name.startswith(loader.testMethodPrefix)
    )
