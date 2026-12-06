"""Run the ticket's three install scenarios as a single JUnit test case."""
from pathlib import Path
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().with_name("test-ticket-local.sh")


class TicketTest(unittest.TestCase):
    def test_ticket_local_sh(self):
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("チケットの試験に合格（AC1・AC2）", result.stdout)
