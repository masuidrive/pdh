"""GitHub #133: bot の配布スクリプトの試験（tools/test-distributed-scripts.sh）を回し、JUnit に出すための包み。

広げた tests/scripts/pdh_hooks_gate_test.sh が、gate・final・hook を置くとき・push の文に `first-agreement` が
残ることと、stderr に command not found が無いことを数える。ここでは、その試験が通り、検査の数が広げたあとの
数であり、配布スクリプトの試験の出力のどこにも command not found が無いことを見る。
"""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[3]


class TicketTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = subprocess.run(["bash", "tools/test-distributed-scripts.sh"], cwd=ROOT,
                                    capture_output=True, text=True)
        cls.output = cls.result.stdout + cls.result.stderr

    def test_distributed_scripts_pass(self):
        self.assertEqual(self.result.returncode, 0, self.output[-4000:])

    def test_gate_test_runs_the_widened_checks_without_failures(self):
        summary = re.search(r"SUMMARY: pdh-hooks gate: (\d+) checks, (\d+) failures", self.output)
        self.assertIsNotNone(summary, self.output[-4000:])
        self.assertEqual(summary.group(2), "0")
        # 広げる前は 32、広げたあとは 55。
        self.assertGreaterEqual(int(summary.group(1)), 55)

    def test_no_command_not_found_in_the_output(self):
        self.assertNotIn("command not found", self.output)
