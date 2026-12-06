"""チケットの試験 test-ticket-local.sh を、JUnit の1件として回す。"""
from pathlib import Path
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().with_name("test-ticket-local.sh")


class TicketTest(unittest.TestCase):
    def test_ticket_local_sh(self):
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("AC2: Claude settings change reported on both revisions", result.stdout)
        self.assertEqual(result.stdout.count(": fields and paths"), 4, result.stdout)
