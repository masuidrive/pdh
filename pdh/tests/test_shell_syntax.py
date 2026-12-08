import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ShellSyntaxTest(unittest.TestCase):
    @unittest.skipIf(os.geteuid() == 0, "root can search a mode-000 directory")
    def test_reports_a_script_under_an_unsearchable_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            locked = repo / "locked"
            locked.mkdir()
            script = "locked/checked.sh"
            (repo / script).write_text("true\n", encoding="utf-8")
            subprocess.run(["git", "add", "--", script], cwd=repo, check=True)

            mode = locked.stat().st_mode
            locked.chmod(0)
            try:
                result = subprocess.run(
                    ["bash", str(ROOT / "tools/check-shell-syntax.sh")],
                    cwd=repo, capture_output=True, text=True,
                )
            finally:
                locked.chmod(mode)

            self.assertNotEqual(result.returncode, 0, result)
            self.assertIn(f"{script}:", result.stderr)

    def test_skips_only_absent_paths_and_checks_the_remaining_scripts(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            repo = base / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            tracked = repo / "tracked script.sh"
            tracked.write_text("true\n", encoding="utf-8")
            subprocess.run(["git", "add", "--", tracked.name], cwd=repo, check=True)
            tracked.rename(base / tracked.name)

            parent = repo / "replaced"
            parent.mkdir()
            (parent / "tracked.sh").write_text("true\n", encoding="utf-8")
            subprocess.run(["git", "add", "--", "replaced/tracked.sh"], cwd=repo, check=True)
            parent.rename(base / parent.name)
            parent.touch()

            command = ["bash", str(ROOT / "tools/check-shell-syntax.sh")]

            def check_syntax():
                return subprocess.run(command, cwd=repo, capture_output=True, text=True)

            result = check_syntax()
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

            invalid = repo / "invalid.sh"
            invalid.write_text("if true; then\n", encoding="utf-8")
            result = check_syntax()
            self.assertNotEqual(result.returncode, 0, result)
            self.assertIn("invalid.sh:", result.stderr)
            self.assertIn("syntax error", result.stderr)
            invalid.rename(base / invalid.name)

            tracked.symlink_to("missing.sh")
            result = check_syntax()
            self.assertNotEqual(result.returncode, 0, result)
            self.assertIn("tracked script.sh: No such file or directory", result.stderr)
            tracked.rename(base / "dangling")

            tracked.mkdir()
            result = check_syntax()
            self.assertNotEqual(result.returncode, 0, result)
            self.assertRegex(result.stderr, r"tracked script\.sh: [Ii]s a directory")
