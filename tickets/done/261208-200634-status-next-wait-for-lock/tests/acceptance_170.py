"""Exercise issue 170 with real 60-second waits in a shared-gate layout.

Build the layout using layout.sh, then run this file from the new directory:
    python3 -B /path/to/acceptance_170.py -v
Pass unittest test names to run the independent scenarios separately.
"""
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "tests/gate"))
import test_pdh_status as status
import test_pdh_ticket as ticket


class ParallelTurns(status.ParallelValidationTest):
    def test_parallel_approval_turn(self):
        self.assert_parallel_turns(10, ready_fails=False)

    def test_parallel_failed_readiness_turn(self):
        self.assert_parallel_turns(10, ready_fails=True)


class Timeouts(status.Fixture):
    def assert_real_timeout(self, *command):
        with status.held_validation_lock(self.repo / status.WORK):
            started = time.monotonic()
            result = self.pdh(*command, timeout=66)
            elapsed = time.monotonic() - started
        print(f"{command[0]} ({self._testMethodName}): {elapsed:.2f} s", flush=True)
        self.assert_lock_timeout(result, elapsed, 60, ready=command[0] == "ready")

    def test_status(self):
        self.build("approval")
        self.assert_real_timeout("status")

    def test_next_at_approval(self):
        self.build("approval")
        self.assert_real_timeout("next")

    def test_next_at_suite(self):
        self.build("suite", "approval")
        self.assert_real_timeout("next")
        self.assertFalse((self.repo / ".git/pdh-workers/workers.json").exists())

    def test_ready(self):
        self.build("approval")
        self.assert_real_timeout("ready", status.WORK, self.agreed)


class CloseWithLock(unittest.TestCase):
    def setUp(self):
        fixture = ticket.TicketIntegrationTest()
        temporary = tempfile.TemporaryDirectory(prefix="pdh-170-close-")
        self.addCleanup(temporary.cleanup)
        base = self.base = fixture.make_base(temporary.name)
        work = ticket.WORK
        criterion = ticket.CRITERION
        fixture.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
        fixture.write(base, work / "scope.md", f"- {criterion}\n")
        progress = (f"- ac-check | {criterion} | 一覧の画面 | 表示できる\n"
                    "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
        fixture.write(base, work / "progress.md", progress)
        agreed = fixture.commit(base, "Agree on the scope")
        progress += f"- first-agreement | {agreed} | Q1=1 この AC で進める\n"
        fixture.write(base, work / "progress.md", progress)
        fixture.commit(base, "Record the agreement")
        fixture.run_command(base, "./ticket.sh", "start", ticket.TICKET)
        tree = self.tree = next(path.parent for path in Path(temporary.name).rglob(".post-start"))
        fixture.write(tree, work / "checklist.md", "- [x] 一覧を開く。\n  basis: 結果の名前が見えた。\n")
        fixture.write(tree, "app.txt", "The product shows a result.\n")
        revision = fixture.commit(tree, "Implement the result")
        fixture.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(work),
                            "一覧の表示", "結果の名前が見えた")
        fixture.write(tree, work / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
        fixture.commit(tree, "Map the observation to the AC")
        fixture.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(work))
        fixture.write(tree, work / "evidence.md",
                      f"- {criterion} | {revision} | 結果の名前が見えた\n"
                      f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                      f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
        tested = fixture.commit(tree, "Record observations")
        fixture.write(tree, work / "suite-pass", f"{tested}\n")
        approved = fixture.commit(tree, "Record suite-pass")
        fixture.write(tree, work / "progress.md", progress + f"- approval | {approved} | Q2=1 閉じてよい\n")
        self.head = fixture.commit(tree, "Record simulated human approval")
        result = subprocess.run([sys.executable, "-B", "pdh/scripts/pdh.py", "ready", str(work), agreed],
                                cwd=tree, capture_output=True, text=True, timeout=12)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def close(self, release_after=None):
        started = time.monotonic()
        with status.held_validation_lock(self.tree / ticket.WORK, release_after):
            result = subprocess.run(["./ticket.sh", "close"], cwd=self.tree, capture_output=True, text=True, timeout=75)
        elapsed = time.monotonic() - started
        print(f"close ({self._testMethodName}): {elapsed:.2f} s", flush=True)
        return result, elapsed

    def test_close_after_release(self):
        result, elapsed = self.close(release_after=3)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("Evidence and full suite recorded", output)
        self.assertGreaterEqual(elapsed, 3, output)
        self.assertTrue((self.base / "tickets/done" / ticket.TICKET / "ticket.md").is_file())

    def test_close_stops_on_timeout(self):
        result, elapsed = self.close()
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, output)
        self.assertIn("Running pre_close_command:", output)
        self.assertIn("pre_close_command failed (exit 1)", output)
        self.assertIn("チケットのディレクトリの lock が 60 秒以内に空かなかった", output)
        self.assertGreaterEqual(elapsed, 60, output)
        self.assertLess(elapsed, 70, output)
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.tree, text=True).strip(), self.head)
        self.assertFalse((self.base / "tickets/done" / ticket.TICKET).exists())


if __name__ == "__main__":
    unittest.main()
