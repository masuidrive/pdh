import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "tools/run-shared-gate.py"


class SharedGateRunnerTest(unittest.TestCase):
    def test_killed_process_fails_the_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            gate = Path(directory) / "tests/gate"
            gate.mkdir(parents=True)
            (gate / "test_pdh_killed.py").write_text(
                "import os, signal, unittest\n"
                "class Interrupted(unittest.TestCase):\n"
                "    def test_killed(self):\n"
                "        os.kill(os.getpid(), signal.SIGKILL)\n"
            )
            result = subprocess.run(
                [sys.executable, "-B", str(RUNNER)], cwd=directory,
                capture_output=True, text=True, timeout=30,
            )
        self.assertNotEqual(result.returncode, 0, result)
        self.assertIn("failed (signal 9)", result.stderr)
        self.assertIn("test_pdh_killed", result.stderr)
        self.assertNotIn(" skipped", result.stdout)
