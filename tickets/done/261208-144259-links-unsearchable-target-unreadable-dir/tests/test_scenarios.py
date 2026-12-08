"""Run the link checker scenarios against a committed candidate."""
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
OLD_REVISION = os.environ.get("OLD_REVISION", "04ce5bd")
PYTHON312 = os.environ.get("PYTHON312")
SCRIPT = "tools/check-links.py"
OLD_SCRIPT = "tools/old-check-links.py"
FIXTURE = "links-fixture.md"
LOCKED_TICKET = "tickets/done/261207-143547-request-tag-action"
ROOT_SKIP = "root can bypass directory permissions"
C_LOCALE = {**os.environ, "LC_ALL": "C"}


def run(repo, *args, **kwargs):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True, **kwargs)


def git(repo, *args):
    return run(repo, "git", *args, check=True).stdout


@contextmanager
def directory_mode(path, mode):
    original_mode = path.stat().st_mode
    path.chmod(mode)
    try:
        yield
    finally:
        path.chmod(original_mode)


def read_error(path):
    return f"check-links: {path}: cannot read: Permission denied"


def missing_link(line, target):
    return f"check-links: {FIXTURE}:{line}: link target does not exist: {target}"


class CandidateTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.clone = self.base / "pdh"
        revision = git(REPO, "rev-parse", "--verify", f"{REVISION}^{{commit}}").strip()
        git(REPO, "clone", "-q", "--no-checkout", str(REPO), str(self.clone))
        git(self.clone, "checkout", "-q", "--detach", revision)

    def assert_failure(self, result, *lines):
        self.assertEqual((result.returncode, result.stdout), (1, ""), result)
        self.assertCountEqual(result.stderr.splitlines(keepends=True),
                              [f"{line}\n" for line in lines])

    def assert_success(self, result):
        self.assertEqual((result.returncode, result.stderr), (0, ""), result)
        self.assertRegex(result.stdout, r"^check-links: [1-9][0-9]* files, all intra-repo links resolve\n\Z")


class Python314Scenarios(CandidateTest):
    python_command = sys.executable
    version = "3.14"

    def setUp(self):
        if not self.python_command:
            self.skipTest("PYTHON312 is unset")
        executable = shutil.which(self.python_command)
        self.assertIsNotNone(executable, f"Python {self.version} not found")
        self.python = os.path.abspath(executable)
        version = run(REPO, self.python, "-c",
                      "import sys; print('%d.%d' % sys.version_info[:2])", check=True).stdout.strip()
        self.assertEqual(version, self.version)
        super().setUp()
        self.old_checker = git(REPO, "show", f"{OLD_REVISION}:{SCRIPT}")
        (self.clone / OLD_SCRIPT).write_text(self.old_checker, encoding="utf-8")

    def check_links(self, script=SCRIPT):
        return run(self.clone, self.python, "-B", script)

    def fixture_links(self, *targets):
        (self.clone / FIXTURE).write_text(
            "".join(f"[link]({target})\n" for target in targets), encoding="utf-8",
        )

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_links_into_unsearchable_directory(self):
        markdown = git(self.clone, "ls-files", "--", f"{LOCKED_TICKET}/*.md").splitlines()
        self.assertEqual(len(markdown), 6)
        # Git can read LOCKED_TICKET but cannot open its tests/ subdirectory.
        # Exclude that traversal to isolate the link-target and Markdown errors.
        with (self.clone / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
            exclude.write(f"\n/{LOCKED_TICKET}/tests/\n")
        targets = (f"{LOCKED_TICKET}/tests/coverage.tsv", f"{LOCKED_TICKET}/requests.md#x")
        self.fixture_links(*targets, "missing.md")
        with directory_mode(self.clone / LOCKED_TICKET, 0o600):
            old = self.check_links(OLD_SCRIPT)
            candidate = self.check_links()

        file_errors = [read_error(path) for path in markdown]
        if self.version == "3.12":
            self.assertEqual((old.returncode, old.stdout), (1, ""), old)
            self.assertTrue(old.stderr.startswith("Traceback "), old.stderr)
            self.assertIn("PermissionError: [Errno 13] Permission denied:", old.stderr.splitlines()[-1])
        else:
            self.assert_failure(old, missing_link(1, targets[0]), missing_link(2, targets[1]),
                                missing_link(3, "missing.md"), *file_errors)
        self.assert_failure(
            candidate,
            *(f"check-links: {FIXTURE}:{line}: cannot check link target: {target}: Permission denied"
              for line, target in enumerate(targets, 1)),
            missing_link(3, "missing.md"), *file_errors,
        )

    def test_missing_target_and_file_used_as_parent(self):
        self.fixture_links("missing.md", "README.md/x.md")
        self.assert_failure(self.check_links(), missing_link(1, "missing.md"),
                            missing_link(2, "README.md/x.md"))

    def test_symlink_loop(self):
        with (self.clone / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
            exclude.write("\n/loop.md\n")
        (self.clone / "loop.md").symlink_to("loop.md")
        self.fixture_links("loop.md")
        old, candidate = self.check_links(OLD_SCRIPT), self.check_links()
        if self.version == "3.12":
            for result in (old, candidate):
                self.assertEqual((result.returncode, result.stdout), (1, ""), result)
                self.assertTrue(result.stderr.startswith("Traceback "), result.stderr)
                self.assertTrue(result.stderr.splitlines()[-1].startswith("RuntimeError: Symlink loop"))
            self.assertEqual(candidate.stderr.splitlines()[-1], old.stderr.splitlines()[-1])
        else:
            self.assert_failure(old, missing_link(1, "loop.md"))
            self.assert_failure(
                candidate, f"check-links: {FIXTURE}:1: cannot check link target: loop.md: "
                "Too many levels of symbolic links",
            )

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_link_outside_repo(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "a.md").write_text("# A\n", encoding="utf-8")
        self.fixture_links("../outside/a.md")
        with directory_mode(outside, 0):
            old, candidate = self.check_links(OLD_SCRIPT), self.check_links()
        self.assert_success(old)
        self.assertEqual((candidate.returncode, candidate.stdout, candidate.stderr),
                         (old.returncode, old.stdout, old.stderr))

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_unreadable_directory_with_untracked_markdown(self):
        locked = self.clone / "zz-noread"
        locked.mkdir()
        (locked / "untracked.md").write_text("[missing](missing.md)\n", encoding="utf-8")
        with directory_mode(locked, 0o300):
            git_result = run(self.clone, "git", "ls-files", "--others", "--exclude-standard",
                             "*.md", env=C_LOCALE, check=True)
            old, candidate = self.check_links(OLD_SCRIPT), self.check_links()
        self.assertNotIn("zz-noread/untracked.md", git_result.stdout.splitlines())
        self.assertIn("warning: could not open directory 'zz-noread/': Permission denied",
                      git_result.stderr.splitlines())
        self.assert_success(old)
        self.assert_failure(candidate, read_error("zz-noread/"))

    @unittest.skipIf(os.geteuid() == 0, ROOT_SKIP)
    def test_unreadable_directory_variants(self):
        for name, filename, tracked, mode, expected in (
            ("zz-tracked", "checked.md", True, 0o300, [read_error("zz-tracked/")]),
            ("zz-no-markdown", "data.tsv", False, 0o300, [read_error("zz-no-markdown/")]),
            ("zz-no-access", "untracked.md", False, 0, [read_error("zz-no-access/")]),
            ("zz-no-access-tracked", "checked.md", True, 0,
             [read_error("zz-no-access-tracked/"), read_error("zz-no-access-tracked/checked.md")]),
            ("github-bot/.github", "unknown.md", False, 0o300, []),
            ("github-bot/.github/zz-hidden", "unknown.md", False, 0o300, []),
            ("zz-ignored", "ignored.md", False, 0, []),
        ):
            with self.subTest(directory=name):
                locked = self.clone / name
                locked.mkdir(exist_ok=True)
                path = locked / filename
                path.write_text("# Fixture\n", encoding="utf-8")
                if tracked:
                    git(self.clone, "add", "--", f"{name}/{filename}")
                if name == "zz-ignored":
                    with (self.clone / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
                        exclude.write(f"\n/{name}/\n")

                with directory_mode(locked, mode):
                    result = self.check_links()
                    if not expected:
                        old = self.check_links(OLD_SCRIPT)
                        warning = run(
                            self.clone, "git", "ls-files", "--cached", "--others",
                            "--exclude-standard", "*.md", env=C_LOCALE, check=True,
                        ).stderr
                        if name.startswith("github-bot/"):
                            self.assertIn(f"warning: could not open directory '{name}/': Permission denied",
                                          warning.splitlines())
                        else:
                            self.assertNotIn(f"'{name}/'", warning)
                if expected:
                    self.assert_failure(result, *expected)
                else:
                    self.assert_success(old)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (old.returncode, old.stdout, old.stderr))

    def test_permanent_check_links_tests(self):
        command = (self.python, "-BS", "-m", "unittest", "tests.test_check_links")
        candidate = run(self.clone, *command)
        self.assertEqual(candidate.returncode, 0, candidate)
        if os.geteuid() == 0:
            return

        checker = self.clone / SCRIPT
        candidate_source = checker.read_bytes()
        try:
            checker.write_text(self.old_checker, encoding="utf-8")
            old = run(self.clone, *command)
        finally:
            checker.write_bytes(candidate_source)
        self.assertEqual(old.returncode, 1, old)
        for name in (
            "test_reports_links_into_an_unsearchable_directory",
            "test_reports_an_unreadable_directory_with_untracked_markdown",
            "test_reports_a_markdown_file_under_an_unsearchable_directory",
        ):
            self.assertIn(f"FAIL: {name} (", old.stderr)
        self.assertIn("FAILED (failures=3)", old.stderr)


class Python312Scenarios(Python314Scenarios):
    python_command = PYTHON312
    version = "3.12"


@unittest.skipUnless(os.environ.get("DOCKER_LOCALE") == "1", "DOCKER_LOCALE=1 is unset")
class DebianLocaleScenario(CandidateTest):
    def test_directory_warning_under_german_locale(self):
        source_dir = self.base / "checkers"
        source_dir.mkdir()
        source = (self.clone / SCRIPT).read_text(encoding="utf-8")
        (source_dir / "check-links.py").write_text(source, encoding="utf-8")
        without_locale = source.replace(' env={**os.environ, "LC_ALL": "C"},', "")
        self.assertNotEqual(without_locale, source)
        (source_dir / "without-locale.py").write_text(without_locale, encoding="utf-8")

        result = run(
            REPO, "docker", "run", "--rm",
            "--mount", f"type=bind,source={source_dir.resolve()},target=/checkers,readonly",
            "debian:trixie", "bash", "-euc", DEBIAN_SCENARIO,
        )
        self.assertEqual(result.returncode, 0, result)


DEBIAN_SCENARIO = r"""
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends git locales python3
echo 'de_DE.UTF-8 UTF-8' >> /etc/locale.gen
locale-gen
useradd --create-home tester
runuser -u tester -- env LANG=de_DE.UTF-8 LC_ALL=de_DE.UTF-8 LANGUAGE=de bash -euc '
    repo=$(mktemp -d)
    cd "$repo"
    git init -q
    mkdir tools zz-noread
    trap "chmod 700 zz-noread" EXIT
    cp /checkers/*.py tools/
    printf "# Fixture\n" > README.md
    printf "[missing](missing.md)\n" > zz-noread/untracked.md
    chmod 300 zz-noread

    git ls-files --cached --others --exclude-standard "*.md" >listing 2>warning
    test "$(cat listing)" = "README.md"
    case "$(cat warning)" in
        "Warnung: konnte Verzeichnis "*) ;;
        *) cat warning >&2; exit 1 ;;
    esac
    python3 tools/without-locale.py >old-out 2>old-err
    test "$(cat old-out)" = "check-links: 1 files, all intra-repo links resolve"
    test ! -s old-err

    status=0
    python3 tools/check-links.py >out 2>err || status=$?
    test "$status" -eq 1
    test ! -s out
    printf "check-links: zz-noread/: cannot read: Permission denied\n" >expected
    diff -u expected err
'
"""
