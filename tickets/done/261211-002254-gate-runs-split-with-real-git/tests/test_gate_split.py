"""Run the issue 202 checks in disposable repositories."""

from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path.cwd()
AGREED = "3ed96fd31993acd44fb409e71ead65611e73bf10"
PASS = "test-all: all checks passed"
ENTRY = ["bash", "scripts/test-all.sh"]
GIT_VARS = ("GIT_EXEC_PATH", "GIT_TEMPLATE_DIR", "GIT_CONFIG_SYSTEM")
NEXT_STAGE = "next-stage"
REFERENCE_DISCOVERY = """
import unittest

def display(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            display(item)
        else:
            print(item.id())

display(unittest.TestLoader().discover("tests/gate", pattern="test_pdh*.py"))
"""
GIT_PROBE = """
import json, os, sys
from pathlib import Path

git = Path(sys.argv[1])
print(json.dumps([
    str(git),
    os.readlink(git) if git.is_symlink() else None,
    sorted(path.name for path in git.parent.iterdir()) if git.is_symlink() else [],
    [os.environ.get(name) for name in ("GIT_EXEC_PATH", "GIT_TEMPLATE_DIR", "GIT_CONFIG_SYSTEM")],
    os.environ["PATH"],
]))
"""


def run(command, cwd=ROOT, env=None, timeout=300):
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def gate_summary(processes, tests, skips):
    return f"shared gate: {processes} processes, {tests} tests, {skips} skipped"


class GateSplitTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pdh-issue-202-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.env = {name: value for name, value in os.environ.items()
                    if not name.startswith("GIT_") and name not in {
                        "PDH_TICKET_SH", "PDH_TEST_ETC_GITCONFIG", "PDH_GATE_TEST_VERBOSE",
                    }}
        self.env.update(HOME=str(self.base / "home"), XDG_CONFIG_HOME=str(self.base / "config"),
                        PDH_SUITE_RERUN="1")
        Path(self.env["HOME"]).mkdir()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        if Path("/usr/bin/git").is_file():
            # Select /usr/bin/git while keeping the invoking Python available.
            self.env["PATH"] = f"{self.bin}:/usr/bin:/bin:{self.env['PATH']}"
        else:
            self.env["PATH"] = f"{self.bin}:{self.env['PATH']}"
        (self.bin / "python3").symlink_to(sys.executable)
        self.assert_ok(run(["git", "init", "-q"], self.repo, self.env))
        for directory in ("scripts", "checks", "skills", "integration"):
            shutil.copytree(ROOT / directory, self.repo / directory)
        for name in ("install.py", "migration.py", "tools/test-all.sh",
                     "tools/test-shared-gate.sh", "tools/run-shared-gate.py", "tools/ticket-sh.sh"):
            self.write(name, (ROOT / name).read_text())
        (self.repo / "tests/gate").mkdir(parents=True)
        (self.repo / "tests/spawn-worker").mkdir()
        for name in ("tools/fast-checks.sh", "tools/check-github-bot.sh", "tools/test-bot-attachments.sh",
                     "tools/test-distributed-scripts.sh", "tests/spawn-worker/test-spawn-worker-resume.sh",
                     "tools/check-shell-syntax.sh"):
            self.write(name, ":\n")
        self.write("tools/check-links.py", "")
        self.write("tests/test_next_stage.py", f"""
            import unittest

            class NextStage(unittest.TestCase):
                def test_reached(self):
                    print("{NEXT_STAGE}")
        """)
        self.old_gate = self.git_show("tools/test-shared-gate.sh")

    def write(self, name, contents):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(contents))
        return path

    def fake(self, name, script):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + script + "\n")
        path.chmod(0o755)
        return path

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_stopped(self, result):
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn(PASS, result.stdout)
        self.assertNotIn(NEXT_STAGE, result.stdout)

    def git_show(self, name):
        result = run(["git", "show", f"{AGREED}:{name}"])
        self.assert_ok(result)
        return result.stdout

    def probe(self, body=""):
        self.write("git-probe.py", GIT_PROBE)
        self.write("tools/test-shared-gate.sh", """
            set -eu
            python3 -B git-probe.py "$(command -v git)"
        """ + textwrap.dedent(body))

    def xcode_git(self):
        if sys.platform != "darwin":
            return None
        location = run(["xcrun", "--find", "git"], env=self.env)
        real_git = Path(location.stdout.strip())
        if location.returncode == 0 and real_git.is_file() and os.access(real_git, os.X_OK):
            return real_git
        return None

    def test_ac1_real_git_matches_shim(self):
        real_git = self.xcode_git()
        if real_git is None or Path("/etc/gitconfig").exists():
            self.skipTest("requires macOS with /usr/bin/git from Xcode and no /etc/gitconfig")
        support = real_git.parents[1] / "share/git-core"
        self.assertTrue((support / "gitconfig").is_file())
        reference_dir = self.base / "reference"
        reference_dir.mkdir()
        actual_dir = self.repo / "actual"
        actual_dir.mkdir()
        operations = ("init -q", "symbolic-ref HEAD", "config --list --show-origin", "--exec-path")
        reference = [run(["/usr/bin/git", *args.split()], reference_dir, self.env) for args in operations]
        for result in reference:
            self.assert_ok(result)
        self.probe("""
            cd actual
            git init -q
            git symbolic-ref HEAD
            git config --list --show-origin
            git --exec-path
            for named_git in /usr/bin/git "$(readlink "$(command -v git)")"; do
                echo "named=$named_git"
                "$named_git" config --list --show-origin
            done
            echo link-removed
            PATH=${PATH#*:} git config --list --show-origin
        """)
        actual = run(ENTRY, self.repo, self.env)
        self.assert_ok(actual)
        self.assertNotIn("templates not found", actual.stderr)
        first, remainder = actual.stdout.split("\n", 1)
        git, link, entries, variables, path = json.loads(first)
        self.assertEqual(git, path.split(":")[0] + "/git")
        self.assertEqual(link, str(real_git))
        self.assertEqual(entries, ["git"])
        self.assertEqual(variables, [reference[-1].stdout.strip(), str(support / "templates"),
                                     str(support / "gitconfig")])
        expected = "".join(result.stdout for result in reference)
        self.assertTrue(remainder.startswith(expected), (remainder, expected))
        self.assertEqual(self.git_tree(actual_dir), self.git_tree(reference_dir))
        rows = reference[2].stdout.splitlines()
        duplicates = Counter(rows + [line for line in rows if str(support / "gitconfig") in line])
        self.assertNotEqual(Counter(rows), duplicates)
        after_probe = remainder[len(expected):]
        sections = re.split(r"(?m)^(?:named=.*|link-removed|next-stage)$\n", after_probe)
        self.assertEqual(len(sections), 5, after_probe)
        for section in sections[1:4]:
            self.assertEqual(Counter(section.splitlines()), duplicates)

    @staticmethod
    def git_tree(directory):
        return {str(path.relative_to(directory)): path.read_bytes() if path.is_file() else None
                for path in (directory / ".git").rglob("*")}

    def assert_git_fallback(self, actual, env, git="/usr/bin/git"):
        self.assert_ok(actual)
        found, _link, _entries, variables, path = json.loads(actual.stdout.splitlines()[0])
        self.assertEqual(found, str(git))
        self.assertEqual(variables, [env.get(name) for name in GIT_VARS])
        self.assertEqual(path.split(":")[1:], env["PATH"].split(":"))

    def test_ac1_fallbacks_keep_git_and_environment(self):
        if not Path("/usr/bin/git").is_file():
            self.skipTest("fall-through probes need /usr/bin/git")
        self.probe()
        real_git = self.xcode_git()
        present = self.base / "etc-gitconfig"
        present.touch()
        for reason, alternate_git, xcrun_override, config in (
            ("Linux", False, None, self.base / "missing"),
            ("PATH git", True, None, self.base / "missing"),
            ("xcrun failure", False, "exit 1", self.base / "missing"),
            ("xcrun missing binary", False, "echo /missing/git", self.base / "missing"),
            ("system config", False, None, present),
        ):
            with self.subTest(reason=reason):
                for name in ("git", "uname", "xcrun"):
                    (self.bin / name).unlink(missing_ok=True)
                if reason == "Linux" and sys.platform != "linux":
                    self.fake("uname", "echo Linux")
                elif reason != "Linux" and sys.platform != "darwin":
                    self.fake("uname", "echo Darwin")
                if xcrun_override is not None:
                    self.fake("xcrun", xcrun_override)
                elif real_git is None:
                    self.fake("xcrun", "echo /usr/bin/git")
                git = "/usr/bin/git"
                if alternate_git:
                    git = self.fake("git", 'exec /usr/bin/git "$@"')
                env = {**self.env, "PDH_TEST_ETC_GITCONFIG": str(config)}
                self.assert_git_fallback(run(ENTRY, self.repo, env), env, git)

    def set_template_config(self, config, template):
        config.parent.mkdir(parents=True, exist_ok=True)
        self.assert_ok(run(["/usr/bin/git", "config", "--file", str(config),
                            "init.templateDir", str(template)], self.repo, self.env))

    def test_ac1_existing_git_overrides_keep_git_and_environment(self):
        if not Path("/usr/bin/git").is_file():
            self.skipTest("fall-through probes need /usr/bin/git")
        self.probe()
        if self.xcode_git() is None:
            self.fake("xcrun", "echo /usr/bin/git")
        if sys.platform != "darwin":
            self.fake("uname", "echo Darwin")
        env = {**self.env, "PDH_TEST_ETC_GITCONFIG": str(self.base / "missing")}
        for name, value in (
            ("GIT_EXEC_PATH", "original-exec-path"),
            ("GIT_TEMPLATE_DIR", "original-template-dir"),
            ("GIT_TEMPLATE_DIR", ""),
            ("GIT_CONFIG_SYSTEM", "original-system-config"),
        ):
            with self.subTest(name=name, value=value):
                supplied = {**env, name: value}
                self.assert_git_fallback(run(ENTRY, self.repo, supplied), supplied)
        for config in (Path(self.env["HOME"]) / ".gitconfig",
                       Path(self.env["XDG_CONFIG_HOME"]) / "git/config"):
            with self.subTest(config=config.name):
                self.set_template_config(config, self.base / "templates")
                self.assert_git_fallback(run(ENTRY, self.repo, env), env)
                config.unlink()

    def test_ac1_real_git_init_preserves_user_template(self):
        if self.xcode_git() is None:
            self.skipTest("requires macOS with /usr/bin/git from Xcode")
        template = self.base / "templates"
        hook = template / "hooks/pre-commit"
        hook.parent.mkdir(parents=True)
        hook.write_text("#!/bin/sh\nexit 0\n")
        hook.chmod(0o755)
        self.set_template_config(Path(self.env["HOME"]) / ".gitconfig", template)
        reference_dir = self.base / "reference"
        reference_dir.mkdir()
        actual_dir = self.repo / "actual"
        actual_dir.mkdir()
        self.assert_ok(run(["/usr/bin/git", "init", "-q"], reference_dir, self.env))
        self.probe("""
            cd actual
            git init -q
        """)
        # Leave only the user's template as a reason to keep the shim.
        env = {**self.env, "PDH_TEST_ETC_GITCONFIG": str(self.base / "missing")}
        actual = run(ENTRY, self.repo, env)
        self.assert_ok(actual)
        self.assertTrue((reference_dir / ".git/hooks/pre-commit").is_file())
        self.assertTrue((actual_dir / ".git/hooks/pre-commit").is_file(),
                        "git init in the suite did not copy the user's hooks/pre-commit")
        self.assertEqual(self.git_tree(actual_dir), self.git_tree(reference_dir))
        self.assert_git_fallback(actual, env)

    def test_ac2_cli_calls_fail_suite_and_replay_log(self):
        for statement, names in (
            ('claude exec "two words"', ("claude",)),
            ('codex exec "two words"', ("codex",)),
            ('claude exec "two words" 2>/dev/null &\nwait "$!" || :\n'
             'codex exec "two words" 2>/dev/null || :', ("claude", "codex")),
        ):
            with self.subTest(statement=statement):
                self.write("tools/test-shared-gate.sh", 'set -e\ncommand -v claude > guard-path\n' + statement)
                actual = run(ENTRY, self.repo, self.env)
                self.assertNotEqual(actual.returncode, 0, actual)
                self.assertNotIn(PASS, actual.stdout)
                for name in names:
                    expected = rf"test-all: unexpected {name} invocation cwd={self.repo} args= exec two\ words"
                    count = 1 if len(names) == 2 else 2  # replay, plus immediate stderr if visible
                    self.assertEqual(actual.stderr.count(expected), count, actual.stderr)
                if len(names) == 2:
                    self.assertIn(NEXT_STAGE, actual.stdout)
                    self.assertLess(actual.stderr.index("unexpected claude"), actual.stderr.index("unexpected codex"))
                else:
                    self.assertNotIn(NEXT_STAGE, actual.stdout)
                guarded = Path((self.repo / "guard-path").read_text().strip())
                self.assertFalse(guarded.parent.parent.exists())

    def test_ac2_test_owned_cli_can_shadow_guards(self):
        for name in ("claude", "codex"):
            self.fake(name, f'echo "own {name}: $*"')
        self.write("tools/test-shared-gate.sh", """
            set -eu
            export PATH="$HOME/../bin:$PATH"
            claude example
            codex example
        """)
        actual = run(ENTRY, self.repo, self.env)
        self.assert_ok(actual)
        self.assertIn("own claude: example\nown codex: example", actual.stdout)
        self.assertIn(PASS, actual.stdout)
        self.assertNotIn("unexpected", actual.stderr)

    def test_ac3_real_gate_matches_old_discovery(self):
        difference = run(["git", "diff", AGREED, "--", "tests/gate"])
        self.assert_ok(difference)
        self.assertEqual(difference.stdout, "")
        for source in (ROOT / "tests/gate").glob("test_pdh*.py"):
            shutil.copy2(source, self.repo / "tests/gate" / source.name)
        self.write("reference-discovery.py", REFERENCE_DISCOVERY)
        staging, last = self.old_gate.strip().rsplit("\n", 1)
        self.assertEqual(last, "python3 -B -m unittest discover -s tests/gate -p 'test_pdh*.py'")
        self.write("tools/old-gate.sh", staging + '\npython3 -B -c "$(cat "$reference")"\n')
        expected = run(["bash", "tools/old-gate.sh"], self.repo,
                       {**self.env, "reference": str(self.repo / "reference-discovery.py")})
        self.assert_ok(expected)
        self.env["PDH_GATE_TEST_VERBOSE"] = "1"
        actual = run(ENTRY, self.repo, self.env)
        self.assert_ok(actual)
        processes = min(os.cpu_count() or 1, 8)
        runs = re.findall(r"^shared gate: process (\d+) ran (\S+)$", actual.stdout, re.M)
        self.assertEqual({int(process) for process, _ in runs}, set(range(1, processes + 1)))
        self.assertCountEqual([name for _, name in runs], expected.stdout.splitlines())
        self.assertIn(f"shared gate: {processes} processes, {len(runs)} tests, ", actual.stdout)
        print(next(line for line in actual.stdout.splitlines() if " processes, " in line))

    def test_ac4_failure_modes_stop_before_next_stage(self):
        self.write("tools/old-gate.sh", self.old_gate)
        for kind, source, diagnostic in (
            ("fail", "self.fail('injected assertion')", "injected assertion"),
            ("error", "raise RuntimeError('injected exception')", "injected exception"),
            ("import", "import pdh_nonexistent_gate_dependency", "pdh_nonexistent_gate_dependency"),
            ("signal", "os.kill(os.getpid(), signal.SIGKILL)", "signal 9"),
        ):
            with self.subTest(kind=kind):
                if kind != "import":
                    source = ("import os, signal, unittest\n"
                              "class Injected(unittest.TestCase):\n"
                              "    def test_injected(self):\n"
                              f"        {source}\n")
                self.write("tests/gate/test_pdh_injected.py", source)
                actual = run(ENTRY, self.repo, self.env)
                self.assert_stopped(actual)
                self.assertIn(diagnostic, actual.stderr)
                if kind != "signal":
                    reference = run(["bash", "tools/old-gate.sh"], self.repo, self.env)
                    self.assertNotEqual(reference.returncode, 0, reference)
                    for result in (actual, reference):
                        self.assertIn("test_pdh_injected", result.stderr)
                        self.assertIn("Traceback (most recent call last)", result.stderr)
                        self.assertIn(diagnostic, result.stderr)

    def test_ac4_success_counts_skips(self):
        self.write("tests/gate/test_pdh_injected.py", """
            import unittest

            class Injected(unittest.TestCase):
                def test_passes(self):
                    pass

                @unittest.skip("injected skip")
                def test_skips(self):
                    pass
        """)
        actual = run(ENTRY, self.repo, self.env)
        self.assert_ok(actual)
        self.assertIn(gate_summary(min(os.cpu_count() or 1, 8), 2, 1), actual.stdout.splitlines())
        self.assertIn(PASS, actual.stdout)


if __name__ == "__main__":
    unittest.main()
