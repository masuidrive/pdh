"""チケットの試験 test-ticket-local.sh を、JUnit の1件として回す。

基点（初回合意の commit）の scripts では、足した・書き直した gate 試験が全部落ち、候補版の scripts では全部通ることを確かめる。
"""
from pathlib import Path
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().with_name("test-ticket-local.sh")


class TicketTest(unittest.TestCase):
    def test_ticket_local_sh(self):
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        base = [line for line in lines if line.startswith("base: ")]
        candidate = [line for line in lines if line.startswith("candidate: ")]
        self.assertEqual(len(base), 17, result.stdout)
        self.assertTrue(all(line.startswith("base: FAIL ") for line in base), result.stdout)
        self.assertEqual([line.split()[-1] for line in base], [line.split()[-1] for line in candidate])
        self.assertTrue(all(line.startswith("candidate: PASS ") for line in candidate), result.stdout)
