"""test-ticket-local.sh（AC1・AC2・AC3 の新しく入れる場面・AC5・AC6）を、JUnit に1件として出すための包み。"""
from pathlib import Path
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().parent / "test-ticket-local.sh"


class TicketTest(unittest.TestCase):
    def test_ticket_local_sh(self):
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("チケットの試験に合格（AC1・AC2・AC3・AC5・AC6）", result.stdout)
