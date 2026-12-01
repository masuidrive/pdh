"""Remove one record at a time from a ticket and see which step and whose turn status reports."""

import fcntl
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
NAME = "261201-000000-status"
WORK = f"tickets/{NAME}"
CRITERION = "利用者が結果を確認できる"
AGENT, HUMAN, NO_TICKET, FAILED = 0, 10, 12, 2
JUDGE = f'''
def judge(packet, criteria):
    return {{"verdict": os.environ.get("PDH_FIXTURE_VERDICT", "present"), "criterion": {CRITERION!r},
            "reason": "一覧に期待した結果が表示された", "next": "担当者に判定を渡す"}}
'''


class StatusTest(unittest.TestCase):
    def setUp(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="pdh-status-", dir=temporary_root)
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        self.git("init", "-q")
        self.git("config", "user.name", "PDH Test")
        self.git("config", "user.email", "pdh@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        for name in ("pdh/scripts/pdh.py", "pdh/scripts/pdh_status.py", "pdh/scripts/pdh_decision.py",
                     "pdh/scripts/pdh_judge_api.py", "pdh/scripts/pdh-prose.txt",
                     "pdh/scripts/check_ticket_name.py", "pdh/checks/ticket-name.sh",
                     "pdh/checks/check-headers.sh", "pdh/checks/verify-checklist.sh"):
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        with (self.repo / "pdh/scripts/pdh_judge_api.py").open("a", encoding="utf-8") as transport:
            transport.write(JUDGE)
        # The installer puts the ticket links into the product's .gitignore.
        self.write(".gitignore", "/current-ticket\n")
        self.write("product-brief.md", "# Brief\n")
        self.write("docs/known-limits.md", "# 現在の制約\n")
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\nexit 0\n")
        self.write("app.txt", "before\n")
        self.commit("Install PDH")

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True)
        return result.stdout.strip()

    def write(self, name, contents, *, append=False):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a" if append else "w", encoding="utf-8") as output:
            output.write(contents)

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def pdh(self, *args, verdict="present"):
        return subprocess.run([sys.executable, "pdh/scripts/pdh.py", *args], cwd=self.repo, capture_output=True,
                              text=True, check=False, env={**os.environ, "PDH_FIXTURE_VERDICT": verdict})

    def judge(self, verdict="present"):
        preview = self.pdh("decision", WORK, self.agreed)
        signature = re.search(r"--send ([0-9a-f]{64})\b", preview.stderr)
        if not signature:
            return False
        self.pdh("decision", WORK, self.agreed, "--send", signature[1], verdict=verdict)
        self.commit("Record the judgment")
        return True

    def evidence(self, omit, revision, observation="一覧に期待した結果が表示された"):
        text = "" if "evidence" in omit else f"- {CRITERION} | {revision} | {observation}\n"
        if "counterexample" not in omit:
            text += f"\n## 反例確認\n- 問題なし | {revision} | 一覧を再読込した | 結果が残った | 継続\n"
        if "review" not in omit:
            verdict = "要修正" if "review-verdict" in omit else "問題なし"
            text += f"\n## 差分レビュー\n- {verdict} | {revision} | 合意からの差分全体 | 指摘なし | 継続\n"
        self.write(f"{WORK}/evidence.md", text)

    def build(self, *omit, link=True):
        """Record everything a closed ticket has, except what is named in omit."""
        self.write(f"{WORK}/ticket.md", "[完了条件](scope.md)\n")
        self.write(f"{WORK}/scope.md", "## 独立検収\n\n" + ("" if "scope" in omit else f"- {CRITERION}\n"))
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        progress = "" if "ac-check" in omit else f"- AC確認 | {CRITERION} | 一覧の画面と保存の処理 | 表示できる\n"
        if "ac-reading" not in omit:
            progress += "- AC通読 | 利用者が結果を見られる | 指摘なし | 直しなし\n"
        self.write(f"{WORK}/progress.md", progress + "作業の経緯。\n")
        self.agreed = self.commit("Agree on the scope")
        if "agreement" not in omit:
            answer = "" if "answer" in omit else " | Q1=1 この AC で進める"
            self.write(f"{WORK}/progress.md", f"- 初回合意 | {self.agreed}{answer}\n", append=True)
            self.commit("Record the agreement")
        if link:
            (self.repo / "current-ticket").symlink_to(WORK)
        if "product" not in omit:
            self.write("app.txt", "after\n")
            self.commit("Change the product")
        self.candidate = self.git("rev-parse", "HEAD")
        self.evidence(omit, self.candidate)
        if "checklist" not in omit:
            box = " " if "checked" in omit else "x"
            self.write(f"{WORK}/checklist.md", f"- [{box}] 一覧を開き、結果の名前を照合する。\n  根拠: 名前が一致した。\n")
        self.commit("Record the observations")
        if "suite" not in omit:
            if self.pdh("test", WORK, self.agreed).returncode:
                # The gate refuses to run on this ticket; leave the record it would have left.
                self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
            self.commit("Record the suite")
        if "decision" not in omit:
            self.judge()
        if "approval" not in omit:
            approved = self.candidate if "approved-version" in omit else self.git("rev-parse", "HEAD")
            self.write(f"{WORK}/progress.md", f"- 完了承認 | {approved} | Q2=1 閉じてよい\n", append=True)
            self.commit("Record the approval")

    def status(self, *args):
        result = self.pdh("status", *args)
        return result.returncode, result.stdout.splitlines(), result.stdout + result.stderr

    def expect(self, step, waiting, code, missing, *args):
        returncode, lines, output = self.status(*args)
        self.assertEqual(lines[0], f"pdh-status: ticket={NAME} step={step} waiting={waiting}", output)
        self.assertEqual(returncode, code, output)
        self.assertTrue(lines[1].startswith("missing: "), output)
        self.assertTrue(lines[2].startswith("next: "), output)
        self.assertIn(missing, lines[1], output)
        return output

    def test_all_records_present_leaves_the_close_to_the_agent(self):
        self.build()
        output = self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.assertIn("next: ./ticket.sh close", output)
        self.assertIn("人が承認した証明にはならない", output)

    def test_scope_without_criteria(self):
        self.build("scope")
        self.expect("PDH-agree-scope", "agent", AGENT, "scope.md")

    def test_agreement_without_ac_check(self):
        self.build("ac-check")
        self.expect("PDH-agree-scope", "agent", AGENT, "AC確認")

    def test_agreement_without_independent_reading(self):
        self.build("ac-reading")
        self.expect("PDH-agree-scope", "agent", AGENT, "AC通読")

    def test_ac_check_is_required_before_the_agreement_is_recorded(self):
        self.build("ac-check", "agreement")
        self.expect("PDH-agree-scope", "agent", AGENT, "AC確認")

    def test_no_recorded_agreement_waits_for_the_human(self):
        self.build("agreement")
        output = self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.assertNotIn("証明にはならない", output)

    def test_agreement_without_a_human_answer_waits_for_the_human(self):
        self.build("answer")
        self.expect("PDH-agree-scope", "human", HUMAN, "人の明示回答の欄が無いか空")
        self.write(f"{WORK}/progress.md", f"- 初回合意 | {self.agreed} | \n- 完了承認 | x | y\n")
        self.commit("Leave the answer empty")
        self.expect("PDH-agree-scope", "human", HUMAN, "人の明示回答の欄が無いか空")

    def test_scope_changed_after_the_agreement(self):
        self.build()
        self.write(f"{WORK}/scope.md", "## 独立検収\n\n- 別の条件\n")
        self.commit("Change the scope without asking")
        self.expect("PDH-agree-scope", "agent", AGENT, "no committed re-agreement")

    def test_checklist_without_planned_operations(self):
        self.build("checklist")
        self.expect("PDH-plan-tests", "agent", AGENT, "checklist.md")

    def test_no_product_change_since_the_agreement(self):
        self.build("product")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")

    def test_no_diff_review(self):
        self.build("review")
        self.expect("PDH-review-change", "agent", AGENT, "差分レビュー")

    def test_diff_review_asks_for_a_fix(self):
        self.build("review-verdict")
        self.expect("PDH-review-change", "agent", AGENT, "要修正")

    def test_diff_review_of_an_earlier_product(self):
        self.build()
        self.write("app.txt", "later\n")
        self.commit("Change the product after the review")
        self.expect("PDH-review-change", "agent", AGENT, "validated files differ")

    def test_no_evidence_for_a_criterion(self):
        self.build("evidence")
        self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)

    def test_unchecked_checklist_item(self):
        self.build("checked")
        self.expect("PDH-verify-behavior", "agent", AGENT, "未チェック")

    def test_no_counterexample(self):
        self.build("counterexample")
        self.expect("PDH-review-counterexample", "agent", AGENT, "反例確認")

    def test_no_suite_pass(self):
        self.build("suite")
        output = self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
        self.assertIn(f"pdh.py test {WORK} {self.agreed}", output)

    def test_no_decision(self):
        self.build("decision")
        self.expect("PDH-check-readiness", "agent", AGENT, "decision.json")

    def test_first_hold_stays_with_the_agent_and_second_goes_to_the_human(self):
        self.build("decision", "approval")
        self.assertTrue(self.judge("hold"))
        self.expect("PDH-check-readiness", "agent", AGENT, "hold")
        self.evidence((), self.candidate, "再試験で時刻も表示された")
        self.commit("Observe again")
        self.assertTrue(self.judge("hold"))
        self.expect("PDH-check-readiness", "human", HUMAN, "再確認でも保留")
        receipt = re.findall(r'"receipt_sha256": "([0-9a-f]{64})"',
                             (self.repo / WORK / "decision.json").read_text(encoding="utf-8"))[-1]
        self.write(f"{WORK}/progress.md", f"- 独立検収再開 | {receipt} | Q3=1 同じ AC で観察を足す\n", append=True)
        self.commit("Record the restart")
        self.expect("PDH-check-readiness", "agent", AGENT, "ready")

    def test_no_approval_waits_for_the_human(self):
        self.build("approval")
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")

    def test_approval_of_an_earlier_product_waits_for_the_human(self):
        self.build("approved-version")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.write("app.txt", "later\n")
        revised = self.commit("Change the product after the approval")
        self.evidence((), revised)
        self.commit("Observe the later product")
        self.assertEqual(self.pdh("test", WORK, self.agreed).returncode, 0)
        self.commit("Record the suite again")
        self.assertTrue(self.judge())
        self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")

    def test_no_active_ticket(self):
        self.build(link=False)
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]), (NO_TICKET, "pdh-status: ticket=none step=none waiting=none"), output)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし", "--ticket-dir", WORK)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし", "--ticket-dir", str(self.repo / WORK))

    def test_cannot_run(self):
        self.build("approval")
        returncode, lines, output = self.status("--ticket-dir", "tickets/absent")
        self.assertEqual(returncode, FAILED, output)
        self.assertEqual(lines[0], "pdh-status: ticket=none step=none waiting=none error=bad-ticket-dir", output)
        lock = os.open(self.repo / WORK, os.O_RDONLY)
        self.addCleanup(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX)
        returncode, lines, output = self.status()
        self.assertEqual(returncode, FAILED, output)
        self.assertEqual(lines[0], f"pdh-status: ticket={NAME} step=none waiting=none error=busy", output)

    def test_status_writes_nothing_and_ignores_uncommitted_records(self):
        self.build("approval")
        self.write(f"{WORK}/progress.md", "- 完了承認 | PR の Merge で受ける | 未 commit\n", append=True)

        def snapshot():
            files = sorted(str(path.relative_to(self.repo)) for path in self.repo.rglob("*")
                           if ".git" not in path.relative_to(self.repo).parts)
            return files, self.git("status", "--porcelain", "--ignored"), self.git("rev-parse", "HEAD")

        before = snapshot()
        output = self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        self.assertIn(f"commit されていない変更は数えない: {WORK}/progress.md", output)
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
