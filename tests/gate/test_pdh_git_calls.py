"""Git process counts through the status and next entry points."""

import statistics
import sys
import tempfile
import time
from pathlib import Path

from test_pdh_status import AGENT, Fixture, PRE_CLOSE_COMMAND, WORK


class GitCallsTest(Fixture):
    def build_close_ticket(self, count=0):
        # Fixture.build does not install the close hook configuration.
        self.write(".ticket-config.yaml", PRE_CLOSE_COMMAND + "\n")
        if not count:
            self.build()
            return

        self.install_coverage_check()
        names = [f"case{i}" for i in range(count)]
        sources = [f"{WORK}/tests/runner.py", *(f"{WORK}/tests/helper{i}.py" for i in range(4))]
        cases = "".join(f'<testcase name="{name}"/>' for name in names)
        report = f"<testsuite>{cases}</testsuite>"
        self.write(sources[0], "import sys\nfrom pathlib import Path\n"
                   f"Path(sys.argv[1]).write_text({report!r})\n")
        for source in sources[1:]:
            self.write(source, "# helper\n")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\n" +
                   "".join(f"C1\t{name}\tauto\t{name}\n" for name in names))
        self.build("suite", "approval")
        source_args = [arg for source in sources for arg in ("--source", source)]
        self.coverage("collect", *source_args, "--", sys.executable, sources[0], "{junit}")
        self.coverage("bind")
        observed = self.commit("Record the coverage results")
        self.write(f"{WORK}/suite-pass", observed + "\n")
        passed = self.commit("Record the suite")
        self.write(f"{WORK}/progress.md", f"- approval | {passed} | Q2=1 閉じてよい\n", append=True)
        self.commit("Record the approval")

    def measure(self, command, repeat=1):
        times, counts = [], []
        with tempfile.TemporaryDirectory(dir=self.repo.parent) as scratch:
            trace = Path(scratch) / "git.trace"
            for _ in range(repeat):
                trace.write_text("")
                start = time.monotonic()
                result = self.pdh(command, env={"GIT_TRACE": str(trace)})
                times.append(time.monotonic() - start)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                self.assertIn("step=PDH-close-ticket ", result.stdout.splitlines()[0], output)
                counts.append(trace.read_bytes().count(b"trace: built-in: git "))
                self.assertGreater(counts[-1], 0)
        return counts, statistics.median(times)

    def test_status_and_next_git_calls_do_not_grow_with_coverage_tests(self):
        self.build_close_ticket(1)
        one = {command: self.measure(command)[0][0] for command in ("status", "next")}

        many_fixture = GitCallsTest()
        self.addCleanup(many_fixture.doCleanups)
        many_fixture.setUp()
        many_fixture.build_close_ticket(11)
        many = {command: many_fixture.measure(command)[0][0] for command in ("status", "next")}
        self.assertEqual(one, many)
