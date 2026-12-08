import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CheckLinksTest(unittest.TestCase):
    def init_repo(self, directory):
        repo = Path(directory)
        (repo / "tools").mkdir()
        shutil.copyfile(ROOT / "tools/check-links.py", repo / "tools/check-links.py")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        return repo

    def test_checks_tracked_files_with_spaces_and_non_ascii_names(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            subprocess.run(["git", "config", "--local", "core.quotepath", "true"], cwd=repo, check=True)
            (repo / "a b.md").write_text("[x](nope.md)\n", encoding="utf-8")
            (repo / "資料.md").write_text("[y](missing.md)\n", encoding="utf-8")
            subprocess.run(["git", "add", "--", "a b.md", "資料.md"], cwd=repo, check=True)

            result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                    capture_output=True, text=True, encoding="utf-8")

            expected = (
                1,
                "",
                "check-links: a b.md:1: link target does not exist: nope.md\n"
                "check-links: 資料.md:1: link target does not exist: missing.md\n",
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr), expected)

    def test_unstaged_deletion_or_rename_matches_staged_result(self):
        for rename in (False, True):
            for linked in (False, True):
                with self.subTest(rename=rename, linked=linked), tempfile.TemporaryDirectory() as directory:
                    repo = self.init_repo(directory)
                    readme = "[Old](old.md)\n" if linked else "# Readme\n"
                    (repo / "README.md").write_text(readme, encoding="utf-8")
                    old = repo / "old.md"
                    old.write_text("# Old\n", encoding="utf-8")
                    subprocess.run(["git", "add", "--", "README.md", "old.md"], cwd=repo, check=True)

                    if rename:
                        old.rename(repo / "new.md")
                    else:
                        old.unlink()
                    command = [sys.executable, "tools/check-links.py"]
                    unstaged = subprocess.run(command, cwd=repo, capture_output=True, text=True)
                    subprocess.run(["git", "add", "-A", "--", "*.md"], cwd=repo, check=True)
                    staged = subprocess.run(command, cwd=repo, capture_output=True, text=True)

                    if linked:
                        expected = (1, "", "check-links: README.md:1: link target does not exist: old.md\n")
                    else:
                        count = 2 if rename else 1
                        expected = (0, f"check-links: {count} files, all intra-repo links resolve\n", "")
                    self.assertEqual((staged.returncode, staged.stdout, staged.stderr), expected)
                    self.assertEqual((unstaged.returncode, unstaged.stdout, unstaged.stderr), expected)

    def test_reports_a_listed_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            (repo / "dangling.md").symlink_to("missing.md")
            subprocess.run(["git", "add", "--", "dangling.md"], cwd=repo, check=True)
            result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                    capture_output=True, text=True)
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (1, "", "check-links: dangling.md: cannot read: No such file or directory\n"),
            )

    def test_reports_a_directory_once_when_listed_and_linked(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            target = repo / "directory.md"
            target.touch()
            subprocess.run(["git", "add", "--", target.name], cwd=repo, check=True)
            target.rename(repo / ".git" / target.name)
            target.mkdir()
            (repo / "README.md").write_text("[x](directory.md#x) [y](directory.md#y)\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                    capture_output=True, text=True)
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (1, "", "check-links: directory.md: cannot read: Is a directory\n"),
            )
