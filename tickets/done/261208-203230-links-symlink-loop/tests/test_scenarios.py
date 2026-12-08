"""Compare the committed candidate and 232308f through the check-links CLI."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path.cwd()
CHECKER = "tools/check-links.py"
OLD_CHECKER = "tools/old-check-links.py"
REGRESSION = "test_reports_a_symlink_loop_and_keeps_checking_links"
ELOOP = "Too many levels of symbolic links"
LINK_EXAMPLE_DIR = "tickets/261208-204204-unagreed-done-and-limit-links"


def run(repo, *command, check=False):
    return subprocess.run(command, cwd=repo, capture_output=True, text=True,
                          check=check, timeout=30)


def git(repo, *args):
    return run(repo, "git", *args, check=True).stdout


def write_links(repo, filename, *targets):
    (repo / filename).write_text("".join(f"[link]({target})\n" for target in targets),
                                 encoding="utf-8")


def link_error(filename, line, target):
    return f"check-links: {filename}:{line}: cannot check link target: {target}: {ELOOP}"


def outcome(result):
    return result.returncode, result.stdout, sorted(result.stderr.splitlines(keepends=True))


class SymlinkLoopScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        python312 = shutil.which(os.environ.get("PYTHON312", ""))
        if not python312:
            raise RuntimeError("Set PYTHON312 to a Python 3.12 executable")
        cls.python312 = os.path.abspath(python312)
        cls.pythons = (cls.python312, sys.executable)
        for python, version in zip(cls.pythons, ("3.12", "3.14")):
            actual = run(ROOT, python, "-c", "import sys; print('%d.%d' % sys.version_info[:2])",
                         check=True).stdout.strip()
            if actual != version:
                raise RuntimeError(f"{python} is Python {actual}; expected {version}")

        cls.base = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.revision = git(ROOT, "rev-parse", "--verify",
                           f"{os.environ.get('REVISION', 'HEAD')}^{{commit}}").strip()
        cls.old_source = git(ROOT, "show", f"232308f:{CHECKER}")
        cls.source_clone = cls.base / "source"
        git(ROOT, "clone", "-q", "--no-checkout", str(ROOT), str(cls.source_clone))
        git(cls.source_clone, "checkout", "-q", "--detach", cls.revision)

    def clone(self):
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.base))) / "pdh"
        git(self.source_clone, "clone", "-q", str(self.source_clone), str(repo))
        (repo / OLD_CHECKER).write_text(self.old_source, encoding="utf-8")
        return repo

    def fixture_repo(self, base):
        repo = base / "repo"
        (repo / "tools").mkdir(parents=True)
        git(repo, "init", "-q")
        with (repo / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
            exclude.write("\n/*.md\n!/README.md\n!/bad.md\n")
        shutil.copyfile(self.source_clone / CHECKER, repo / CHECKER)
        (repo / OLD_CHECKER).write_text(self.old_source, encoding="utf-8")
        return repo

    def check_links(self, repo, python, script=CHECKER):
        return run(repo, python, "-B", script)

    def assert_old_traceback(self, repo):
        old = self.check_links(repo, self.python312, OLD_CHECKER)
        self.assertEqual((old.returncode, old.stdout), (1, ""))
        self.assertIn("Traceback (most recent call last):", old.stderr)
        self.assertIn("RuntimeError: Symlink loop", old.stderr)

    def assert_candidate_matches(self, repo, expected):
        for python in self.pythons:
            with self.subTest(python=python):
                result = self.check_links(repo, python)
                self.assertEqual(outcome(result), expected)

    def test_clone_continues_after_loop(self):
        repo = self.clone()
        with (repo / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
            exclude.write("\n/zz-loop.md\n")
        (repo / "zz-loop.md").symlink_to("zz-loop.md")
        (repo / "zz-bad.md").write_bytes(b"\xff")
        write_links(repo, "links-fixture.md", "zz-loop.md", "missing.md")
        old = self.check_links(repo, sys.executable, OLD_CHECKER)
        self.assertEqual((old.returncode, old.stdout), (1, ""))
        self.assertIn(link_error("links-fixture.md", 1, "zz-loop.md"), old.stderr.splitlines())
        self.assertIn("check-links: links-fixture.md:2: link target does not exist: missing.md",
                      old.stderr.splitlines())
        self.assertTrue(any(line.startswith("check-links: zz-bad.md: cannot read: ")
                            for line in old.stderr.splitlines()), old.stderr)
        self.assert_old_traceback(repo)
        self.assert_candidate_matches(repo, outcome(old))

    def test_eleven_path_shapes(self):
        outside_self = {"../outside/loop.md": "loop.md"}
        crossing = {"a.md": "../outside/b.md", "../outside/b.md": "../repo/a.md"}
        cases = (
            ("self", {"loop.md": "loop.md"}, "loop.md"),
            ("mutual", {"a.md": "b.md", "b.md": "a.md"}, "a.md"),
            ("under-loop-md", {"loopdir": "loopdir"}, "loopdir/x.md"),
            ("under-loop-tsv", {"loopdir": "loopdir"}, "loopdir/data.tsv"),
            ("parent-cancels-loop", {"loopdir": "loopdir"}, "loopdir/../real.md"),
            ("outside-direct", outside_self, "../outside/loop.md"),
            ("outside-via-link", {**outside_self, "out.md": "../outside/loop.md"}, "out.md"),
            ("crossing-from-inside", crossing, "a.md"),
            ("crossing-from-outside", crossing, "../outside/b.md"),
            ("outside-mutual", {"out.md": "../outside/b.md", "../outside/b.md": "c.md",
                                "../outside/c.md": "b.md"}, "out.md"),
            ("under-outside-loop", {"outdir": "../outside", "../outside/loopdir": "loopdir"},
             "outdir/loopdir/x.md"),
        )
        for name, symlinks, target in cases:
            with self.subTest(shape=name), tempfile.TemporaryDirectory(dir=self.base) as directory:
                base = Path(directory)
                (base / "outside").mkdir()
                repo = self.fixture_repo(base)
                for path, destination in symlinks.items():
                    (repo / path).symlink_to(destination)
                (repo / "real.md").write_text("# Heading\n", encoding="utf-8")
                (repo / "bad.md").write_bytes(b"\xff")
                write_links(repo, "README.md", target, "missing.md", "real.md#missing")
                old = self.check_links(repo, sys.executable, OLD_CHECKER)
                self.assertEqual((old.returncode, old.stdout), (1, ""))
                self.assertIn("check-links: README.md:2: link target does not exist: missing.md",
                              old.stderr.splitlines())
                self.assertIn("check-links: README.md:3: anchor not found: real.md#missing",
                              old.stderr)
                self.assertIn("check-links: bad.md: cannot read: ", old.stderr)
                if name == "parent-cancels-loop":
                    self.assertEqual(outcome(self.check_links(repo, self.python312, OLD_CHECKER)),
                                     outcome(old))
                    self.assertFalse(any(line.startswith("check-links: README.md:1:")
                                         for line in old.stderr.splitlines()), old.stderr)
                else:
                    self.assert_old_traceback(repo)
                self.assert_candidate_matches(repo, outcome(old))

    def test_diagnostic_lines_and_exit_status(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.base)))
        repo = self.fixture_repo(base)
        outside = base / "outside"
        outside.mkdir()
        (outside / "loop.md").symlink_to("loop.md")
        (repo / "out.md").symlink_to("../outside/loop.md")
        (repo / "loop.md").symlink_to("loop.md")
        (repo / "a.md").symlink_to("b.md")
        (repo / "b.md").symlink_to("a.md")
        (repo / "loopdir").symlink_to("loopdir")

        write_links(repo, "README.md", "../outside/loop.md", "out.md")
        success = (0, "check-links: 1 files, all intra-repo links resolve\n", [])
        self.assertEqual(outcome(self.check_links(repo, sys.executable, OLD_CHECKER)), success)
        self.assert_candidate_matches(repo, success)

        targets = ("loop.md", "loop.md#x", "a.md", "loopdir/x.md", "loopdir/data.tsv")
        write_links(repo, "README.md", *targets)
        errors = [link_error("README.md", line, target) + "\n"
                  for line, target in enumerate(targets, 1)]
        self.assert_candidate_matches(repo, (1, "", sorted(errors)))

        git(repo, "add", "-f", "--", "loop.md")
        errors.append(f"check-links: loop.md: cannot read: {ELOOP}\n")
        self.assert_candidate_matches(repo, (1, "", sorted(errors)))

    def test_parent_after_loop_can_change_target(self):
        cases = (
            ("outside-via-directory",
             {"loopdir": "loopdir", "ext": "../outside", "../outside/loop.md": "loop.md"},
             ("loopdir/../ext/loop.md",)),
            ("parent-inside-symlink", {"up": "up/.."},
             ("up/up/real.md#missing", "up/up/real.md", "up/up/nope.md", "up/up")),
            ("outside-via-file",
             {"loopdir": "loopdir", "out.md": "../outside/loop.md", "../outside/loop.md": "loop.md"},
             ("loopdir/../out.md",)),
            ("outside-back-inside",
             {"loopdir": "loopdir", "loop2.md": "loop2.md", "../outside/back2.md": "../repo/loop2.md"},
             ("loopdir/../../outside/back2.md",)),
        )
        for name, symlinks, targets in cases:
            with self.subTest(shape=name), tempfile.TemporaryDirectory(dir=self.base) as directory:
                base = Path(directory)
                (base / "outside").mkdir()
                repo = self.fixture_repo(base)
                for path, destination in symlinks.items():
                    (repo / path).symlink_to(destination)
                (repo / "real.md").write_text("# Heading\n", encoding="utf-8")
                write_links(repo, "README.md", *targets)
                self.assert_old_traceback(repo)
                old = self.check_links(repo, sys.executable, OLD_CHECKER)
                self.assert_candidate_matches(repo, outcome(old))

    def test_clean_clone_matches_baseline(self):
        repo = self.clone()
        old = self.check_links(repo, sys.executable, OLD_CHECKER)
        if old.returncode == 1:
            # The separate #178/#179 ticket introduced a literal link example.
            # Check the unmodified tree first, then supply its target in the clone.
            self.assertEqual(
                outcome(old),
                (1, "", [f"check-links: {LINK_EXAMPLE_DIR}/scope.md:5: "
                         "link target does not exist: 先\n"]),
            )
            self.assertEqual(outcome(self.check_links(repo, self.python312, OLD_CHECKER)),
                             outcome(old))
            self.assert_candidate_matches(repo, outcome(old))
            (repo / LINK_EXAMPLE_DIR / "先").touch()
            old = self.check_links(repo, sys.executable, OLD_CHECKER)
        self.assertEqual((old.returncode, old.stderr), (0, ""))
        self.assertRegex(old.stdout, r"\Acheck-links: [1-9][0-9]* files, all intra-repo links resolve\n\Z")
        self.assertEqual(outcome(self.check_links(repo, self.python312, OLD_CHECKER)), outcome(old))
        self.assert_candidate_matches(repo, outcome(old))

    def test_application_suite_and_its_regression_against_baseline(self):
        repo = self.clone()
        command = ("-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_check_links.py")
        for python in self.pythons:
            with self.subTest(python=python):
                result = run(repo, python, *command)
                self.assertEqual(result.returncode, 0, result.stderr)

        # Change only the script in this disposable clone; keep the candidate tests.
        shutil.copyfile(repo / OLD_CHECKER, repo / CHECKER)
        old312 = run(repo, self.python312, *command, "-k", REGRESSION)
        self.assertEqual(old312.returncode, 1, old312.stderr)
        self.assertIn(f"FAIL: {REGRESSION}", old312.stderr)
        self.assertIn("RuntimeError: Symlink loop", old312.stderr)
        old314 = run(repo, sys.executable, *command, "-k", REGRESSION)
        self.assertEqual(old314.returncode, 0, old314.stderr)
        self.assertIn("Ran 1 test", old314.stderr)
