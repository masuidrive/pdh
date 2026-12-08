"""Verify AC1 on an installed product and AC2–AC3 in disposable release clones."""
import errno
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
TMP = HERE.parent / "tmp"
REVISION = os.environ.get("REVISION", "HEAD")
OLD_REVISION = os.environ.get("OLD_REVISION", "45a1bd5")
REMOVED_SCRIPT = "tickets/done/261207-230603-links-skip-deleted-checklist-usage/tests/test-ticket-local.sh"
UNLINKED_MD = "tickets/done/261207-143547-request-tag-action/requests.md"
COVERAGE_CHECK = "pdh/checks/verify-coverage.sh"


def run(command, cwd, env=None, check=False):
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=check)


def git(cwd, *args):
    return run(["git", *args], cwd, check=True).stdout


REPO = Path(git(HERE, "rev-parse", "--show-toplevel").strip())


def outcome(result):
    return result.returncode, result.stdout, result.stderr


def clone_release():
    TMP.mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="scenario-", dir=TMP))
    clone = base / "pdh"
    git(base, "clone", "-q", "--no-checkout", str(REPO), str(clone))
    git(clone, "checkout", "--detach", "-q", git(REPO, "rev-parse", REVISION).strip())
    return base, clone


class InstalledCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base, source = clone_release()
        cls.product = product = base / "product"
        product.mkdir()
        git(product, "init", "-q")
        git(product, "config", "user.name", "PDH Test")
        git(product, "config", "user.email", "pdh@example.invalid")
        git(product, "config", "commit.gpgsign", "false")
        (product / "README.md").write_text("# Product\n", encoding="utf-8")
        git(product, "add", "--", "README.md")
        git(product, "commit", "-qm", "Product")
        cls.agreed = git(product, "rev-parse", "HEAD").strip()
        env = os.environ.copy()
        env.pop("OPENAI_API_KEY", None)
        env["PATH"] = os.pathsep.join(
            d for d in env.get("PATH", "").split(os.pathsep)
            if d and not os.access(Path(d) / "codex", os.X_OK)
        )
        result = run([sys.executable, "-B", str(source / "install.py"), "--target", str(product)],
                     base, env=env)
        if result.returncode:
            raise RuntimeError(f"install.py exited {result.returncode}\n{result.stdout}{result.stderr}")
        cls.ticket = "tickets/no-coverage"
        (product / cls.ticket).mkdir(parents=True)
        cls.old_script = base / "old-verify-coverage.sh"
        cls.old_script.write_text(git(REPO, "show", f"{OLD_REVISION}:checks/verify-coverage.sh"),
                                  encoding="utf-8")

    def invoke(self, script, *args, phase=None):
        env = os.environ.copy()
        env.pop("PDH_PHASE", None)
        if phase is not None:
            env["PDH_PHASE"] = phase
        return outcome(run(["bash", str(script), *args], self.product, env=env))

    def test_too_few_arguments_print_usage(self):
        for name in ("ticket-name.sh", "verify-checklist.sh"):
            with self.subTest(check=name):
                code, stdout, stderr = self.invoke(f"pdh/checks/{name}")
                self.assertEqual((code, stdout), (2, ""))
                self.assertRegex(stderr, rf"^Usage: bash pdh/checks/{re.escape(name)} [^\n]+\n\Z")
        for args in ((), (self.ticket,)):
            with self.subTest(args=args):
                self.assertEqual(self.invoke(COVERAGE_CHECK, *args),
                                 (2, "", f"Usage: bash {COVERAGE_CHECK} TICKET_DIR AGREED\n"))

    def test_test_phase_does_nothing(self):
        for args in ((), (self.ticket,), (self.ticket, self.agreed)):
            with self.subTest(args=args):
                self.assertEqual(self.invoke(COVERAGE_CHECK, *args, phase="test"), (0, "", ""))

    def test_two_or_more_arguments_behave_as_before(self):
        for agreed, expected_code in (("missing-agreement-sha", 1), (self.agreed, 0)):
            for extra in ((), ("unused",)):
                for phase in (None, "ready"):
                    args = (self.ticket, agreed, *extra)
                    with self.subTest(args=args, phase=phase):
                        before = self.invoke(self.old_script, *args, phase=phase)
                        self.assertEqual(before[0], expected_code, before)
                        self.assertEqual(self.invoke(COVERAGE_CHECK, *args, phase=phase), before)


class ReleaseScenarioTest(unittest.TestCase):
    def setUp(self):
        self.base, self.clone = clone_release()

    def check_links(self, script="tools/check-links.py"):
        return outcome(run([sys.executable, "-B", script], self.clone))

    def assert_read_error(self, path, error):
        self.assertEqual(self.check_links(), (1, "", f"check-links: {path}: cannot read: {error}\n"))

    def test_shell_syntax_before_and_after_staging_deletion(self):
        helper = "tools/check-shell-syntax.sh"
        if (self.clone / helper).is_file():
            command = ["bash", helper]
        else:
            # Before the extraction, the final syntax check was inline.
            lines = (self.clone / "tools/test-all.sh").read_text(encoding="utf-8").splitlines()
            start = next(i for i, line in enumerate(lines) if line.startswith("while IFS= read "))
            command = ["bash", "-euo", "pipefail", "-c", "\n".join(lines[start:start + 3])]

        removed = self.clone / REMOVED_SCRIPT
        removed.rename(self.base / removed.name)
        invalid = self.clone / "syntax-fixture.sh"
        unstaged_valid = outcome(run(command, self.clone))
        invalid.write_text("if true; then\n", encoding="utf-8")
        unstaged_invalid = outcome(run(command, self.clone))
        git(self.clone, "add", "--", REMOVED_SCRIPT)
        staged_invalid = outcome(run(command, self.clone))
        invalid.rename(self.base / invalid.name)
        staged_valid = outcome(run(command, self.clone))
        with self.subTest(syntax="valid"):
            self.assertEqual(staged_valid, (0, "", ""))
            self.assertEqual(unstaged_valid, staged_valid)
        with self.subTest(syntax="invalid"):
            self.assertNotEqual(staged_invalid[0], 0, staged_invalid)
            self.assertEqual(staged_invalid[1], "")
            self.assertIn(f"{invalid.name}:", staged_invalid[2])
            self.assertIn("syntax error", staged_invalid[2])
            self.assertEqual(unstaged_invalid, staged_invalid)

    def test_listed_dangling_symlink_before_and_after_staging(self):
        path = self.clone / UNLINKED_MD
        path.rename(self.base / path.name)
        path.symlink_to("missing.md")
        with self.subTest(staged=False):
            self.assert_read_error(UNLINKED_MD, "No such file or directory")
        git(self.clone, "add", "--", UNLINKED_MD)
        with self.subTest(staged=True):
            self.assert_read_error(UNLINKED_MD, "No such file or directory")

    def test_listed_directory_and_other_broken_link(self):
        path = self.clone / "USAGE.md"
        path.rename(self.base / path.name)
        path.mkdir()
        (self.clone / "links-fixture.md").write_text("[missing](missing.md)\n", encoding="utf-8")
        code, stdout, stderr = self.check_links()
        self.assertEqual((code, stdout), (1, ""))
        self.assertCountEqual(stderr.splitlines(), [
            "check-links: USAGE.md: cannot read: Is a directory",
            "check-links: links-fixture.md:1: link target does not exist: missing.md",
        ])

    def ignore(self, *paths):
        with (self.clone / ".git/info/exclude").open("a", encoding="utf-8") as out:
            out.write("\n" + "\n".join(f"/{path}" for path in paths) + "\n")

    def test_ignored_anchor_targets_are_reported_by_resolved_path(self):
        self.ignore("d.md", "s.md")
        (self.clone / "d.md").mkdir()
        (self.clone / "s.md").symlink_to("d.md")
        (self.clone / "links-fixture.md").write_text("[dir](d.md#x) [link](s.md#x)\n", encoding="utf-8")
        self.assert_read_error("d.md", "Is a directory")

    def test_dangling_link_destinations_behave_as_before(self):
        self.ignore("inside.md", "outside.md")
        inside = self.clone / "inside.md"
        inside.symlink_to("missing.md")
        (self.clone / "outside.md").symlink_to("../missing.md")
        (self.clone / "links-fixture.md").write_text(
            "[inside](inside.md#x) [outside](outside.md#x)\n", encoding="utf-8")
        old = "tools/old-check-links.py"
        (self.clone / old).write_text(git(REPO, "show", f"{OLD_REVISION}:tools/check-links.py"), encoding="utf-8")
        missing_link = "check-links: links-fixture.md:1: link target does not exist: inside.md#x"
        expected = (1, "", missing_link + "\n")
        self.assertEqual(self.check_links(old), expected)
        self.assertEqual(self.check_links(), expected)

        git(self.clone, "add", "-f", "--", inside.name)
        code, stdout, stderr = self.check_links()
        self.assertEqual((code, stdout), (1, ""))
        self.assertCountEqual(stderr.splitlines(), [
            missing_link, "check-links: inside.md: cannot read: No such file or directory",
        ])

    def test_listed_symlink_loop(self):
        (self.clone / "loop.md").symlink_to("loop.md")
        self.assert_read_error("loop.md", os.strerror(errno.ELOOP))

    @unittest.skipIf(os.geteuid() == 0, "root can read a mode-000 file")
    def test_listed_permission_denied(self):
        path = self.clone / "unreadable.md"
        path.touch()
        path.chmod(0)
        self.assert_read_error(path.name, os.strerror(errno.EACCES))

    def test_clean_checkout(self):
        code, stdout, stderr = self.check_links()
        self.assertEqual((code, stderr), (0, ""))
        self.assertRegex(stdout, r"^check-links: [1-9][0-9]* files, all intra-repo links resolve\n\Z")


if __name__ == "__main__":
    unittest.main()
