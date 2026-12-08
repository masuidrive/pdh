"""Verify the Markdown link checker from a committed candidate."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path


REPO = Path.cwd()
REVISION = os.environ.get("REVISION", "HEAD")
OLD_REVISION = os.environ.get("OLD_REVISION", "37bf17c")
PYTHON312 = os.environ.get("PYTHON312")
PYTHON314 = sys.executable if sys.version_info[:2] == (3, 14) else "python3.14"
SCRIPT = "tools/check-links.py"
OLD_SCRIPT = "tools/old-check-links.py"
UNLINKED_DIR = "tickets/done/261207-143547-request-tag-action"
UNLINKED_MD = f"{UNLINKED_DIR}/requests.md"
INVALID_UTF8 = "依頼\n[hidden](hidden-missing.md)\n".encode("shift_jis")
BROKEN_LINK = "check-links: links-fixture.md:1: link target does not exist: missing.md"
ROOT_SKIP = "root can search a mode-000 directory"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True,
                          capture_output=True, text=True).stdout


def check_links(repo, script=SCRIPT, python=sys.executable):
    result = subprocess.run([python, "-B", script], cwd=repo,
                            capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


@contextmanager
def without_search(path, mode):
    original_mode = path.stat().st_mode
    path.chmod(mode)
    try:
        yield
    finally:
        path.chmod(original_mode)


class ReleaseScenarioTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.clone = self.base / "pdh"
        revision = git(REPO, "rev-parse", "--verify", f"{REVISION}^{{commit}}").strip()
        git(REPO, "clone", "-q", "--no-checkout", str(REPO), str(self.clone))
        git(self.clone, "checkout", "-q", "--detach", revision)

    def install_old_checker(self, repo):
        (repo / OLD_SCRIPT).write_text(git(REPO, "show", f"{OLD_REVISION}:{SCRIPT}"),
                                       encoding="utf-8")

    def invalid_utf8_line(self, path):
        with self.assertRaises(UnicodeDecodeError) as error:
            INVALID_UTF8.decode("utf-8")
        return f"check-links: {path}: cannot read: {error.exception}"

    def add_broken_link(self):
        (self.clone / "links-fixture.md").write_text("[missing](missing.md)\n", encoding="utf-8")

    def assert_read_errors(self, *expected_lines):
        code, stdout, stderr = check_links(self.clone)
        self.assertEqual((code, stdout), (1, ""), (code, stdout, stderr))
        self.assertCountEqual(stderr.splitlines(keepends=True),
                              [f"{line}\n" for line in expected_lines])

    def assert_clean_result(self, result):
        code, stdout, stderr = result
        self.assertEqual((code, stderr), (0, ""), result)
        self.assertRegex(stdout, r"^check-links: [1-9][0-9]* files, all intra-repo links resolve\n\Z")

    def test_listed_invalid_utf8_before_and_after_staging(self):
        (self.clone / UNLINKED_MD).write_bytes(INVALID_UTF8)
        self.install_old_checker(self.clone)
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    git(self.clone, "add", "--", UNLINKED_MD)
                code, stdout, stderr = check_links(self.clone, OLD_SCRIPT)
                self.assertEqual((code, stdout), (1, ""), (code, stdout, stderr))
                self.assertTrue(stderr.startswith("Traceback "), stderr)
                self.assertIn("UnicodeDecodeError:", stderr.splitlines()[-1])
                self.assert_read_errors(self.invalid_utf8_line(UNLINKED_MD))

    def test_listed_invalid_utf8_with_anchor_links_and_a_broken_link(self):
        skill = (self.clone / "skills/pdh/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("](../../USAGE.md#", skill)
        (self.clone / "USAGE.md").write_bytes(INVALID_UTF8)
        self.add_broken_link()
        self.assert_read_errors(self.invalid_utf8_line("USAGE.md"), BROKEN_LINK)

    def test_ignored_invalid_utf8_anchor_target_and_symlink(self):
        with (self.clone / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
            exclude.write("\n/sj.md\n/sl.md\n")
        (self.clone / "sj.md").write_bytes(INVALID_UTF8)
        (self.clone / "sl.md").symlink_to("sj.md")
        (self.clone / "links-fixture.md").write_text("[direct](sj.md#x) [alias](sl.md#x)\n",
                                                   encoding="utf-8")
        self.assertEqual(git(self.clone, "ls-files", "--cached", "--others",
                             "--exclude-standard", "--", "sj.md", "sl.md"), "")
        self.assert_read_errors(self.invalid_utf8_line("sj.md"))

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_tracked_markdown_under_an_unsearchable_directory(self):
        paths = git(self.clone, "ls-files", "--", UNLINKED_DIR).splitlines()
        markdown = [path for path in paths if path.endswith(".md")]
        self.assertEqual(len(markdown), 6)
        self.install_old_checker(self.clone)
        old_before = check_links(self.clone, OLD_SCRIPT)
        self.assert_clean_result(old_before)
        original_count = int(old_before[1].split()[1])

        with without_search(self.clone / UNLINKED_DIR, 0o600):
            expected_old = f"check-links: {original_count - len(markdown)} files, all intra-repo links resolve\n"
            self.assertEqual(check_links(self.clone, OLD_SCRIPT), (0, expected_old, ""))
            self.add_broken_link()
            self.assert_read_errors(
                *(f"check-links: {path}: cannot read: Permission denied" for path in markdown),
                BROKEN_LINK,
            )

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_untracked_markdown_listed_under_an_unsearchable_directory(self):
        locked = self.clone / "zz-locked"
        locked.mkdir()
        path = "zz-locked/a.md"
        (self.clone / path).write_text("# A\n", encoding="utf-8")
        with without_search(locked, 0o600):
            self.assertEqual(git(self.clone, "ls-files", "--others", "--exclude-standard",
                                 "--", path), path + "\n")
            self.assert_read_errors(f"check-links: {path}: cannot read: Permission denied")

    def assert_unchanged_across_staging(self):
        self.install_old_checker(self.clone)
        expected = check_links(self.clone, OLD_SCRIPT)
        self.assert_clean_result(expected)
        self.assertEqual(check_links(self.clone), expected)
        git(self.clone, "add", "-A", "--", "tickets")
        self.assertEqual(check_links(self.clone, OLD_SCRIPT), expected)
        self.assertEqual(check_links(self.clone), expected)

    def test_removed_markdown_before_and_after_staging(self):
        path = self.clone / UNLINKED_MD
        path.rename(self.base / "requests.md")
        with self.assertRaises(FileNotFoundError):
            path.lstat()
        self.assert_unchanged_across_staging()

    def test_markdown_with_replaced_parent_before_and_after_staging(self):
        parent = self.clone / UNLINKED_DIR
        parent.rename(self.base / parent.name)
        parent.touch()
        with self.assertRaises(NotADirectoryError):
            (self.clone / UNLINKED_MD).lstat()
        self.assert_unchanged_across_staging()

    def compare_link_into_unsearchable_directory(self, python, minor):
        executable = shutil.which(python)
        self.assertIsNotNone(executable, f"Python 3.{minor} executable not found: {python}")
        python = str(Path(executable).absolute())
        version = subprocess.check_output(
            [python, "-c", "import sys; print(sys.version_info.minor)"], text=True,
        ).strip()
        self.assertEqual(version, str(minor))
        repo = self.base / "link-target"
        repo.mkdir()
        git(repo, "init", "-q")
        locked = repo / "locked"
        locked.mkdir()
        (locked / "a.md").write_text("# X\n", encoding="utf-8")
        (repo / "README.md").write_text("[x](locked/a.md#x)\n", encoding="utf-8")
        git(repo, "add", "--", "README.md", "locked/a.md")
        (repo / "tools").mkdir()
        shutil.copyfile(self.clone / SCRIPT, repo / SCRIPT)
        self.install_old_checker(repo)
        with without_search(locked, 0o600):
            old = check_links(repo, OLD_SCRIPT, python)
            candidate = check_links(repo, SCRIPT, python)
        return old, candidate

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    @unittest.skipUnless(PYTHON312, "PYTHON312 is unset")
    def test_link_into_unsearchable_directory_python312(self):
        old, candidate = self.compare_link_into_unsearchable_directory(PYTHON312, 12)
        for code, stdout, stderr in (old, candidate):
            self.assertEqual((code, stdout), (1, ""), (code, stdout, stderr))
            self.assertTrue(stderr.startswith("Traceback "), stderr)
            self.assertIn("PermissionError: [Errno 13] Permission denied:", stderr.splitlines()[-1])
        self.assertEqual(candidate[2].splitlines()[-1], old[2].splitlines()[-1])

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_link_into_unsearchable_directory_python314(self):
        old, candidate = self.compare_link_into_unsearchable_directory(PYTHON314, 14)
        missing = "check-links: README.md:1: link target does not exist: locked/a.md#x\n"
        unreadable = "check-links: locked/a.md: cannot read: Permission denied\n"
        self.assertEqual(old, (1, "", missing))
        self.assertEqual(candidate[:2], (1, ""), candidate)
        self.assertCountEqual(candidate[2].splitlines(keepends=True), [missing, unreadable])

    def test_clean_checkout(self):
        self.assert_clean_result(check_links(self.clone))
