"""Run the shared gate in separate processes inside the staged test tree."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


TEST_DIR = "tests/gate"
PATTERN = "test_pdh*.py"


def test_names(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from test_names(test)
        else:
            yield test.id()


class GateResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.names = []
        self.current_test = None

    def startTest(self, test):
        # unittest calls stopTest even when it abandons the test's cleanups.
        self.current_test = test
        super().startTest(test)
        self.names.append(test.id())


def run_tests(report, names):
    # Load the helper from the runner's source tree, even for a minimal staged gate.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / TEST_DIR))
    from test_pdh_cleanup import Terminated, defer_cleanup_signals, handle_sigterm
    sys.path[0] = str(Path(TEST_DIR).resolve())
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    result = None

    def make_result(*args, **kwargs):
        nonlocal result
        result = GateResult(*args, **kwargs)
        return result

    with handle_sigterm(), patch.object(
        unittest.TestCase, "doCleanups", defer_cleanup_signals(unittest.TestCase.doCleanups)
    ):
        try:
            unittest.TextTestRunner(verbosity=2, resultclass=make_result).run(suite)
        except KeyboardInterrupt as interrupt:
            if result is not None and result.current_test is not None:
                result.current_test.doCleanups()
            return 143 if isinstance(interrupt, Terminated) else 130
    if not result.wasSuccessful():
        return 1
    Path(report).write_text(json.dumps([result.names, len(result.skipped)]))
    return 0


def run_shard(index, names):
    report = Path(f".gate-report-{index}.json")
    command = [sys.executable, "-B", __file__, str(report), *names]
    # Use a file so a child killed by a signal cannot leave us waiting for a
    # pipe held open by one of the subprocesses it started during a test.
    with tempfile.TemporaryFile() as output:
        status = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT).returncode
        output.seek(0)
        log = output.read().decode(errors="replace")
    if status:
        reason = f"signal {-status}" if status < 0 else f"exit {status}"
        print(f"shared gate: process {index} failed ({reason})\n{log}", file=sys.stderr, end="")
        return None
    if not report.is_file():
        print(f"shared gate: process {index} exited without a result\n{log}", file=sys.stderr, end="")
        return None
    ran, skipped = json.loads(report.read_text())
    if ran != names:
        print(f"shared gate: process {index} ran unexpected tests\n{log}", file=sys.stderr, end="")
        return None
    if os.environ.get("PDH_GATE_TEST_VERBOSE") == "1":
        for name in ran:
            print(f"shared gate: process {index} ran {name}")
    return len(ran), skipped


def run_gate():
    terminating = False

    def remember_term(signum, frame):
        nonlocal terminating
        terminating = True

    # The shards receive the same group signal. Keep waiting for them so the
    # shell can leave the staged test tree in place until their cleanup ends.
    signal.signal(signal.SIGTERM, remember_term)
    loader = unittest.TestLoader()
    names = list(test_names(loader.discover(TEST_DIR, pattern=PATTERN)))
    if loader.errors:
        # Discovery has the original traceback. Loading _FailedTest by name
        # in another process would lose the reason its module failed to import.
        print("\n".join(loader.errors), file=sys.stderr)
        return 1
    if not names:
        print("shared gate: no tests discovered", file=sys.stderr)
        return 1
    processes = min(os.cpu_count() or 1, 8)

    def run_if_active(index, names):
        if not terminating:
            return run_shard(index, names)

    with ThreadPoolExecutor(max_workers=processes) as pool:
        results = list(pool.map(run_if_active, range(1, processes + 1),
                                (names[offset::processes] for offset in range(processes))))
    if terminating:
        return 143
    if None in results:
        return 1
    ran = sum(count for count, _ in results)
    skipped = sum(count for _, count in results)
    print(f"shared gate: {processes} processes, {ran} tests, {skipped} skipped")
    return 0


if __name__ == "__main__":
    # Match the import path of the previous python -m unittest entry point.
    sys.path[0] = os.getcwd()
    try:
        sys.exit(run_tests(sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else run_gate())
    except KeyboardInterrupt:
        # The executor has waited for its shards to finish their cleanups.
        sys.exit(130)
