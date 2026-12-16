"""このチケット（GitHub issue 199）の反例の場面: ベースが product-brief.md を変えたあと、取り込んで再合意と記録を取り直すと close できるか。"""
import sys
import tempfile
from test_pdh_ticket import ROOT, WORK, TicketIntegrationTest


class BriefFromBaseTest(TicketIntegrationTest):
    def test_brief_changed_on_base_needs_reagreement_then_closes(self):
        (ROOT / "tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-199-brief-", dir=ROOT / "tmp") as temporary:
            base, tree, agreed, progress, revision = self.start_close_candidate(temporary)
            candidate = self.record_close_candidate(tree, revision)
            self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q2=1 閉じてよい\n")
            self.commit(tree, "Record approval before the base advances")
            with (base / "product-brief.md").open("a", encoding="utf-8") as brief:
                brief.write("- another ticket changed the Brief\n")
            self.commit(base, "Squash a Brief change from another ticket")
            ready = (sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed)
            self.assertIn("product-brief.md", self.run_command(tree, *ready, success=False))

            self.run_command(tree, "git", "merge", "--no-edit", "main")
            merged = self.run_command(tree, "git", "rev-parse", "HEAD").strip()
            code, output = self.status(tree)
            print("\nAFTER MERGE:", output.splitlines()[0])
            self.assertIn("step=PDH-agree-scope", output.splitlines()[0])

            progress += (f"- re-agreement | {agreed} | {merged} | ベースが Brief を変えた | 今の AC のまま | "
                         "新しい Brief で同じ AC | Q3=1 同じ AC で進める\n")
            self.write(tree, WORK / "progress.md", progress)
            self.commit(tree, "Record the re-agreement for the Brief from the base")
            code, output = self.status(tree)
            print("AFTER RE-AGREEMENT:", output.splitlines()[0])
            candidate = self.record_close_candidate(tree, merged)
            tested = (tree / WORK / "suite-pass").read_text().strip()
            code, output = self.status(tree)
            print("AFTER RECORDS:", output.splitlines()[0])
            self.assertIn("step=PDH-close-ticket waiting=human", output.splitlines()[0])
            self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q4=1 閉じてよい\n")
            self.commit(tree, "Approve the candidate that includes the Brief from the base")
            self.assertIn("Evidence and full suite recorded", self.run_command(tree, *ready))
            self.run_command(tree, "./ticket.sh", "close")
            self.assertEqual(self.run_command(base, "git", "diff", "--name-only", tested, "HEAD",
                                              "--", ".", ":(exclude)tickets/", ":(exclude)docs/known-limits.md"), "")


def load_tests(loader, tests, pattern):
    # Run only this scenario, not the tests inherited from TicketIntegrationTest.
    return loader.loadTestsFromNames(["test_brief_changed_on_base_needs_reagreement_then_closes"], BriefFromBaseTest)
