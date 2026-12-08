"""Run with gate-junit.sh <report> <absolute path to this file>."""
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import monotonic
import unittest

import test_pdh
from test_pdh import PRINT_SHELL, SHEBANG_LAUNCHES, SUITE_HEADER

ROOT = Path(__file__).resolve().parents[3]
BEFORE = "ff357ec"


def old_file(path):
    return subprocess.check_output(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT)


def helper_line(content, prefix):
    return next(line for line in content.splitlines(keepends=True) if line.startswith(prefix))


class Comparison(unittest.TestCase):
    def test_helper_line_is_byte_identical(self):
        for path, prefix in (("INSTALL.md", b'if [ "${_PDH_SUITE_BODY:-}'),
                             ("install.py", b"SUITE_HEADER = ")):
            self.assertEqual(helper_line((ROOT / path).read_bytes(), prefix), helper_line(old_file(path), prefix))
        documented = helper_line((ROOT / "INSTALL.md").read_bytes(), b'if [ "${_PDH_SUITE_BODY:-}')
        self.assertEqual(SUITE_HEADER.encode() + b"\n", documented)

    def test_manual_exit_and_output_match_previous_version(self):
        fixture = test_pdh.GateTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        environment = {**fixture.suite_launch_environment(), "PDH_SUITE_RERUN": "1"}
        installed = fixture.repo / "pdh/scripts/pdh.py"
        versions = (old_file("scripts/pdh.py"), (ROOT / "scripts/pdh.py").read_bytes())
        for result_body in ("exit 0\n", 'echo "before failure"; false || exit 23\necho unreachable\n'):
            for index, (shebang, command, script) in enumerate(SHEBANG_LAUNCHES):
                with self.subTest(shebang=shebang, command=command, script=script, body=result_body):
                    fixture.configure_launch_suite(shebang, PRINT_SHELL + result_body + f"# launch case {index}\n")
                    results = []
                    for source in versions:
                        installed.write_bytes(source)
                        fixture.commit("Install the PDH version under test")
                        launches = []
                        for launcher, path in ((command, script), ((), f"./{script}")):
                            # env -i can clear PDH_SUITE_RERUN. Compare fresh runs in both versions.
                            for saved in (fixture.repo / ".git/pdh-suite").glob("*.txt"):
                                saved.unlink()
                            result = fixture.run_launch_suite(launcher, path, environment)
                            launches.append((result.returncode, result.stdout, result.stderr))
                        results.append(launches)
                    self.assertEqual(*results)

    def test_terminal_exit_and_output_match_previous_version(self):
        """Skip only when os.openpty() cannot allocate a test terminal."""
        fixture = test_pdh.GateTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        environment = fixture.suite_terminal_environment()
        startup = fixture.repo / ".git/startup"
        startup.write_text("echo 'startup on stderr' >&2\n")
        installed = fixture.repo / "pdh/scripts/pdh.py"
        versions = (old_file("scripts/pdh.py"), (ROOT / "scripts/pdh.py").read_bytes())
        shebangs = ("#!/bin/bash", "#!/bin/bash -x", "#!/bin/bash -i", "#!/bin/bash -m", "#!/usr/bin/env bash")
        cases = [(body, shebang, startup_file)
                 for body in ("exit 0\n", 'echo "before failure"; false || exit 23\necho unreachable\n')
                 for shebang in shebangs for startup_file in (None, str(startup))]
        for index, (result_body, shebang, startup_file) in enumerate(cases):
            with self.subTest(shebang=shebang, body=result_body, bash_env=startup_file is not None):
                fixture.configure_launch_suite(shebang, PRINT_SHELL + result_body + f"# terminal case {index}\n")
                launch = dict(environment)
                if startup_file:
                    launch["BASH_ENV"] = startup_file
                results = []
                for source in versions:
                    installed.write_bytes(source)
                    fixture.commit("Install the PDH version under test")
                    for saved in (fixture.repo / ".git/pdh-suite").glob("*.txt"):
                        saved.unlink()
                    result = fixture.run_suite_on_terminal(["./scripts/test-all.sh"], launch)
                    # stdout is the caller's pipe; stderr holds everything written to the terminal.
                    results.append((result.returncode, result.stdout, result.stderr))
                self.assertEqual(*results)

    @unittest.skipUnless(sys.platform == "darwin", "timing budget is for macOS")
    def test_probe_overhead(self):
        fixture = test_pdh.GateTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.write("scripts/test-all.sh", "#!/usr/bin/env bash\n" + SUITE_HEADER + "\n:\n")
        (fixture.repo / "scripts/test-all.sh").chmod(0o755)
        fixture.commit("Install an empty suite with the helper")
        environment = {**os.environ, "PDH_SUITE_RERUN": "1"}
        installed = fixture.repo / "pdh/scripts/pdh.py"
        versions = (old_file("scripts/pdh.py"), (ROOT / "scripts/pdh.py").read_bytes())
        times = [[], []]
        for _ in range(10):
            for source, samples in zip(versions, times):
                installed.write_bytes(source)
                fixture.commit("Install the PDH version under test")
                start = monotonic()
                result = fixture.run_launch_suite(("bash",), "scripts/test-all.sh", environment)
                samples.append(monotonic() - start)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        before, after = map(median, times)
        print(f"ff357ec {before:.3f}s, candidate {after:.3f}s, difference {after - before:.3f}s")
        self.assertLessEqual(after - before, 0.5)
