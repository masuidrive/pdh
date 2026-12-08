import os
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

    def test_reports_a_symlink_loop_and_keeps_checking_links(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            (repo / "loop").symlink_to("loop")
            (repo / "README.md").write_text("[loop](loop/file.md#x)\n[missing](missing.md)\n",
                                            encoding="utf-8")
            result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                    capture_output=True, text=True)
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (1, "",
                 "check-links: README.md:1: cannot check link target: loop/file.md#x: "
                 "Too many levels of symbolic links\n"
                 "check-links: README.md:2: link target does not exist: missing.md\n"),
                result.stderr,
            )

    def test_checks_target_after_loop_followed_by_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            (repo / "up").symlink_to("up/..")
            (repo / "real.md").write_text("# Heading\n", encoding="utf-8")
            (repo / "README.md").write_text(
                "[anchor](up/up/real.md#missing)\n[file](up/up/real.md)\n"
                "[missing](up/up/nope.md)\n",
                encoding="utf-8",
            )
            result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                    capture_output=True, text=True)
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (1, "",
                 "check-links: README.md:1: anchor not found: up/up/real.md#missing"
                 "  (見出しが改名された可能性。real.md の見出しを確認)\n"
                 "check-links: README.md:3: link target does not exist: up/up/nope.md\n"),
                result.stderr,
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

    def assert_reports_invalid_utf8(self, repo, filename):
        data = "依頼\n".encode("shift_jis")
        (repo / filename).write_bytes(data)
        with self.assertRaises(UnicodeDecodeError) as error:
            data.decode("utf-8")

        result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                capture_output=True, text=True)
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr),
            (1, "", f"check-links: {filename}: cannot read: {error.exception}\n"),
        )

    def test_reports_a_listed_file_with_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assert_reports_invalid_utf8(self.init_repo(directory), "listed.md")

    def test_reports_an_ignored_anchor_target_with_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            with (repo / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
                exclude.write("\n/ignored.md\n")
            (repo / "README.md").write_text("[x](ignored.md#x) [y](ignored.md#y)\n",
                                            encoding="utf-8")
            self.assert_reports_invalid_utf8(repo, "ignored.md")

    @unittest.skipIf(os.geteuid() == 0, "root can search a mode-600 directory")
    def test_reports_links_into_an_unsearchable_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            locked = repo / "locked"
            locked.mkdir()
            (locked / "checked.md").write_text("# Checked\n", encoding="utf-8")
            (locked / "data.tsv").touch()
            subprocess.run(["git", "add", "--", "locked"], cwd=repo, check=True)
            (repo / "README.md").write_text(
                "[data](locked/data.tsv)\n[heading](locked/checked.md#checked)\n[missing](missing.md)\n",
                encoding="utf-8",
            )

            mode = locked.stat().st_mode
            locked.chmod(0o600)
            try:
                result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                        capture_output=True, text=True)
            finally:
                locked.chmod(mode)

            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertCountEqual(result.stderr.splitlines(), [
                "check-links: README.md:1: cannot check link target: locked/data.tsv: Permission denied",
                "check-links: README.md:2: cannot check link target: locked/checked.md#checked: Permission denied",
                "check-links: README.md:3: link target does not exist: missing.md",
                "check-links: locked/checked.md: cannot read: Permission denied",
            ])

    @unittest.skipIf(os.geteuid() == 0, "root can read a mode-300 directory")
    def test_reports_an_unreadable_directory_with_untracked_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            locked = repo / "locked"
            locked.mkdir()
            (locked / "untracked.md").write_text("[missing](missing.md)\n", encoding="utf-8")

            mode = locked.stat().st_mode
            locked.chmod(0o300)
            try:
                result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                        capture_output=True, text=True)
            finally:
                locked.chmod(mode)

            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (1, "", "check-links: locked/: cannot read: Permission denied\n"),
            )

    @unittest.skipIf(os.geteuid() == 0, "root can search a mode-000 directory")
    def test_reports_a_markdown_file_under_an_unsearchable_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = self.init_repo(directory)
            locked = repo / "locked"
            locked.mkdir()
            filename = "locked/checked.md"
            (repo / filename).write_text("# Checked\n", encoding="utf-8")
            subprocess.run(["git", "add", "--", filename], cwd=repo, check=True)

            mode = locked.stat().st_mode
            locked.chmod(0)
            try:
                result = subprocess.run([sys.executable, "tools/check-links.py"], cwd=repo,
                                        capture_output=True, text=True)
            finally:
                locked.chmod(mode)

            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertCountEqual(result.stderr.splitlines(), [
                "check-links: locked/: cannot read: Permission denied",
                f"check-links: {filename}: cannot read: Permission denied",
            ])
