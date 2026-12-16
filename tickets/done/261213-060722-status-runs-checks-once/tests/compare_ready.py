"""Compare scripts and checks on identical commits in a disposable gate fixture."""

from collections import Counter
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import shutil
import statistics
import subprocess
import sys
import time
import unittest

import test_pdh_git_calls
from test_pdh_status import AGENT, HUMAN, ROOT, WORK, held_validation_lock


COMMANDS = (("status",), ("next",), ("request", "open", "この版を閉じてよいですか。"))
VERSIONS = ("before", "after")
CLOSE = "step=PDH-close-ticket waiting=agent"
UNCHECKED = "- [ ] 一覧を開き、結果の名前を照合する。\n"
PROBE = "pdh/checks/probe-ready.sh"
PROBE_SCRIPT = """# check: ready の標準出力・標準エラー・終了コードを比較する
# why: 検査が止まったときの利用者への応答を保つ
echo 'check probe stdout'
echo 'check probe stderr' >&2
exit 6
"""
NOTIFY_LOCK_WAIT = """
import fcntl, os
flock = fcntl.flock
def notify_wait(fd, operation):
    if operation == fcntl.LOCK_EX and os.path.samestat(os.fstat(fd), os.stat(os.environ["PDH_LOCK_DIR"])):
        os.write(int(os.environ["PDH_LOCK_NOTIFY"]), b"1")
    return flock(fd, operation)
fcntl.flock = notify_wait
"""


class CompareReady(unittest.TestCase):
    def fixture(self, *, probe=False):
        fixture = test_pdh_git_calls.GitCallsTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        if probe:
            fixture.write(PROBE, PROBE_SCRIPT)
            fixture.commit("Install a failing readiness check before agreement")
        fixture.build_close_ticket(1)
        paths = fixture.git("ls-files", "pdh/scripts", "pdh/checks").splitlines()
        fixture.git("update-index", "--assume-unchanged", *paths)
        with (fixture.repo / ".git/info/exclude").open("a") as ignore:
            ignore.write("\n/pdh/scripts/\n/pdh/checks/\n")
        return fixture

    def install(self, fixture, version, *, probe=False):
        for directory in ("scripts", "checks"):
            target = fixture.repo / "pdh" / directory
            shutil.rmtree(target)
            source = ROOT / ("before" if version == "before" else "pdh") / directory
            shutil.copytree(source, target)
        if probe:
            fixture.write(PROBE, PROBE_SCRIPT)

    def run_command(self, fixture, command, *, checks=None):
        prefix = ("pdh/scripts/pdh.py",)
        env = os.environ.copy()
        if checks is not None:
            checks.write_text("")
            env["PDH_CHECK_TRACE"] = str(checks)
            prefix = ("-c", test_pdh_git_calls.TRACE_CHECKS)
        head = fixture.git("rev-parse", "HEAD") if command[0] == "request" else None
        try:
            return subprocess.run([sys.executable, "-B", *prefix, *command], cwd=fixture.repo,
                                  capture_output=True, timeout=30, env=env)
        finally:
            if head is not None:
                fixture.git("reset", "--hard", head)

    def test_check_invocations(self):
        fixture = self.fixture()
        trace = fixture.repo.parent / "check-argv.jsonl"
        direct_ready = ("ready", WORK, fixture.agreed)
        for version in VERSIONS:
            self.install(fixture, version)
            for command in (*COMMANDS, direct_ready):
                with self.subTest(version=version, command=command[0]):
                    result = self.run_command(fixture, command, checks=trace)
                    counts = Counter(Path(json.loads(line)[1]).name for line in trace.read_text().splitlines())
                    if command == direct_ready:
                        self.assertEqual(result.returncode, 0, result)
                        self.assertEqual(counts, Counter({"check-headers.sh": 1, "ticket-name.sh": 1,
                                                          "verify-checklist.sh": 1, "verify-coverage.sh": 1}))
                    else:
                        self.assertEqual(result.returncode, 0 if command[0] == "request" else AGENT, result)
                        expected = 2 if version == "before" else 1
                        for name in ("verify-checklist.sh", "verify-coverage.sh"):
                            self.assertEqual(counts[name], expected, counts)

    def compare(self, fixture, scene, turn_code, turn_marker, ready_marker=None, *, probe=False):
        direct_ready = ("ready", WORK, fixture.agreed)
        for command in (*COMMANDS, direct_ready):
            with self.subTest(scene=scene, command=command[0]):
                results = []
                for version in VERSIONS:
                    self.install(fixture, version, probe=probe)
                    result = self.run_command(fixture, command)
                    label = (scene, version, command)
                    if command == direct_ready:
                        if ready_marker is None:
                            self.assertEqual(result.returncode, 0, label)
                            self.assertIn(b"Evidence and full suite recorded", result.stdout, label)
                        else:
                            self.assertEqual(result.returncode, 1, label)
                            self.assertIn(ready_marker.encode(), result.stderr, label)
                            if probe:
                                self.assertIn(b"check probe stdout", result.stdout, label)
                                self.assertIn(b"check probe stderr", result.stderr, label)
                    elif command[0] == "request":
                        mark = b"approval" if turn_code == HUMAN else b"question"
                        self.assertEqual(result.returncode, 0, label)
                        self.assertIn(b"state=open to=human for=" + mark, result.stdout, label)
                    else:
                        self.assertEqual(result.returncode, turn_code, label)
                        if turn_marker.startswith("step="):
                            first_line = result.stdout.splitlines()[0].split()
                            for field in turn_marker.encode().split():
                                self.assertIn(field, first_line, label)
                        else:
                            self.assertIn(turn_marker.encode(), result.stdout, label)
                        if scene == "stale coverage":
                            self.assertIn(b"validated files differ", result.stdout, label)
                    results.append((result.returncode, result.stdout, result.stderr))
                self.assertEqual(*results)

    def test_cli_behavior(self):
        fixture = self.fixture()
        approved = fixture.git("rev-parse", "HEAD")
        self.compare(fixture, "approved close turn", AGENT, CLOSE)

        fixture.git("reset", "--hard", "HEAD^")
        self.compare(fixture, "approval turn", HUMAN, "step=PDH-close-ticket waiting=human")

        fixture.git("reset", "--hard", approved)
        fixture.write(f"{WORK}/checklist.md", UNCHECKED)
        fixture.commit("Leave a checklist item open")
        self.compare(fixture, "unchecked checklist", AGENT, "verify-checklist.sh が通る記録",
                     "verify-checklist.sh: check failed")

        fixture.git("reset", "--hard", approved)
        fixture.write("app.txt", "changed after collecting the coverage result\n")
        changed = fixture.commit("Change the observed product")
        fixture.evidence((), changed)
        fixture.commit("Update the observations while retaining the old coverage result")
        self.compare(fixture, "stale coverage", AGENT, "verify-coverage.sh が通る記録",
                     "verify-coverage.sh: check failed")

        fixture = self.fixture(probe=True)
        failure = f"{PROBE}: check failed (exit 6)"
        self.compare(fixture, "check script failure", AGENT, f"ready が通る記録（{failure}",
                     failure, probe=True)

    def run_while_waiting_for_ready(self, fixture, command, change):
        directory = fixture.repo / WORK
        read_fd, write_fd = os.pipe()
        env = {**os.environ, "PDH_LOCK_DIR": WORK, "PDH_LOCK_NOTIFY": str(write_fd)}
        script = NOTIFY_LOCK_WAIT + test_pdh_git_calls.TRACE_CHECKS
        trace = fixture.repo.parent / "check-argv.jsonl"
        trace.write_text("")
        env["PDH_CHECK_TRACE"] = str(trace)
        with os.fdopen(read_fd, "rb") as waiting, os.fdopen(write_fd, "wb") as notify, ExitStack() as cleanup:
            with held_validation_lock(directory):
                child = cleanup.enter_context(subprocess.Popen(
                    [sys.executable, "-B", "-c", script, command], cwd=fixture.repo,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, pass_fds=(write_fd,)))
                cleanup.callback(child.kill)
                notify.close()
                readable, _, _ = select.select([waiting], [], [], 30)
                self.assertTrue(readable and waiting.read(1) == b"1", "no blocking ticket lock attempt")
                calls = [json.loads(line)[1] for line in trace.read_text().splitlines()]
                self.assertEqual(calls, ["pdh/checks/verify-checklist.sh", "pdh/checks/verify-coverage.sh"])
                change()
            stdout, stderr = child.communicate(timeout=30)
        return child.returncode, stdout, stderr

    def assert_ready_check_failed(self, result, script, version):
        code, stdout, _ = result
        output = stdout.decode()
        self.assertEqual(code, AGENT, version)
        self.assertIn("step=PDH-check-readiness", output.splitlines()[0], version)
        self.assertIn(f"ready が通る記録（pdh/checks/{script}: check failed (exit 1)）", output)

    def test_checklist_commit_while_waiting_for_ready(self):
        fixture = self.fixture()
        approved = fixture.git("rev-parse", "HEAD")
        changed = None

        def commit_checklist():
            nonlocal changed
            if changed is None:
                fixture.write(f"{WORK}/checklist.md", UNCHECKED)
                changed = fixture.commit("Leave a checklist item open while ready waits")
            else:
                fixture.git("cherry-pick", "--ff", changed)

        for command in ("status", "next"):
            with self.subTest(command=command):
                results = []
                for version in VERSIONS:
                    fixture.git("reset", "--hard", approved)
                    self.install(fixture, version)
                    result = self.run_while_waiting_for_ready(fixture, command, commit_checklist)
                    results.append(result)
                    self.assert_ready_check_failed(result, "verify-checklist.sh", version)
                self.assertEqual(*results)

    def test_uncommitted_records_while_waiting_for_ready(self):
        fixture = self.fixture()
        approved = fixture.git("rev-parse", "HEAD")
        changes = (("checklist.md", UNCHECKED, "verify-checklist.sh"),
                   ("coverage-results.json", "[]\n", "verify-coverage.sh"))
        for name, contents, script in changes:
            for command in ("status", "next"):
                with self.subTest(record=name, command=command):
                    results = []
                    for version in VERSIONS:
                        fixture.git("reset", "--hard", approved)
                        self.install(fixture, version)
                        result = self.run_while_waiting_for_ready(
                            fixture, command, lambda: fixture.write(f"{WORK}/{name}", contents))
                        self.assertEqual(fixture.git("rev-parse", "HEAD"), approved)
                        self.assert_ready_check_failed(result, script, version)
                        results.append(result)
                    self.assertEqual(*results)

    def test_status_performance(self):
        fixture = self.fixture()
        counts = {name: [] for name in VERSIONS}
        elapsed = {name: [] for name in VERSIONS}
        trace = fixture.repo.parent / "git.trace"
        for _ in range(20):
            for version in VERSIONS:
                self.install(fixture, version)
                trace.write_text("")
                started = time.monotonic()
                result = fixture.pdh("status", env={"GIT_TRACE": str(trace)}, timeout=30)
                elapsed[version].append(time.monotonic() - started)
                self.assertEqual(result.returncode, AGENT, result)
                self.assertIn(CLOSE, result.stdout.splitlines()[0], result)
                counts[version].append(trace.read_bytes().count(b"trace: built-in: git "))
        medians = {version: statistics.median(times) for version, times in elapsed.items()}
        for version, values in counts.items():
            self.assertEqual(len(set(values)), 1, values)
            self.assertGreater(values[0], 0)
            print(f"{version}: status wall median {medians[version]:.3f} s, git processes {values[0]} (20 runs)",
                  flush=True)
        self.assertLess(medians["after"], medians["before"])
        self.assertLess(counts["after"][0], counts["before"][0])
