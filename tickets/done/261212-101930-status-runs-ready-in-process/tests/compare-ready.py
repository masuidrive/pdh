"""Compare readiness on the same disposable gate fixture with each version of scripts/."""

import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time
from xml.etree import ElementTree as ET

from test_pdh_git_calls import GitCallsTest
from test_pdh_status import AGENT, HUMAN, PRE_CLOSE_COMMAND, WORK


# Comparisons that matched, as JUnit testcases for pdh_coverage.py collect.
PASSED = []
COMMANDS = (("status",), ("next",), ("request", "open", "この版を閉じてよいですか。"))
# The Popen audit event sees direct Popen calls and the Popen called by subprocess.run.
TRACE_ARGV = """
import json, os, sys
def trace(event, args):
    if event == "subprocess.Popen":
        with open(os.environ["PDH_ARGV_TRACE"], "a", encoding="utf-8") as log:
            print(json.dumps(args[1]), file=log)
sys.addaudithook(trace)
sys.path.insert(0, "pdh/scripts")
import pdh
raise SystemExit(pdh.main())
"""
INJECT_EXCEPTION = """
    fault = os.environ.get("PDH_READY_FAULT")
    if fault == "multiline":
        sys.stderr.buffer.write(b"ready diagnostic\\n")
        raise GateError("first fault line\\n\\nlast fault line\\n")
    if fault == "keyerror":
        raise KeyError("x")
"""


class Comparison:
    def __init__(self, stage, fixture):
        self.stage = stage
        self.fixture = fixture
        self.code = fixture.repo / "pdh/scripts"
        # Keep HEAD, agreement, and the observed product identical across both runs.
        fixture.git("update-index", "--assume-unchanged", *fixture.git("ls-files", "pdh/scripts").splitlines())
        with (fixture.repo / ".git/info/exclude").open("a") as ignore:
            ignore.write("\n/pdh/scripts/\n")

    def install(self, version, *, inject=False):
        source = "before/scripts" if version == "before" else "pdh/scripts"
        shutil.rmtree(self.code)
        shutil.copytree(self.stage / source, self.code)
        if inject:
            script = self.code / "pdh.py"
            text = script.read_text()
            start = text.index("\n", text.index("\ndef check_evidence(") + 1)
            script.write_text(text[:start] + INJECT_EXCEPTION + text[start:])

    def compare(self, scene, commands, *, expected, code, fault="", capture_ready=False, request_mark="question"):
        head = self.fixture.git("rev-parse", "HEAD")
        log = self.stage / "argv.jsonl"
        for command in commands:
            results = []
            for version in ("before", "after"):
                self.install(version, inject=bool(fault))
                log.write_text("")
                prefix = (sys.executable, "-B", "-c", TRACE_ARGV) if capture_ready else (
                    sys.executable, "-B", "pdh/scripts/pdh.py")
                result = subprocess.run(
                    [*prefix, *command], cwd=self.fixture.repo, capture_output=True, text=True, timeout=30,
                    env={**os.environ, "PDH_ARGV_TRACE": str(log), "PDH_READY_FAULT": fault,
                         "PDH_CHECK_FAILURE": "1" if scene == "check-script failure" else ""})
                if command[0] == "request":
                    self.fixture.git("reset", "--hard", head)
                output = result.stdout + result.stderr
                expected_code = 0 if command[0] == "request" else code
                markers = (f"for={request_mark}",) if command[0] == "request" else expected
                assert result.returncode == expected_code, (scene, version, command, result.returncode, output)
                for marker in markers:
                    assert marker in output, (scene, version, command, marker, output)
                if scene == "relabel hint" and command[0] == "status":
                    assert "note: 前の版の印のまま書いた記録がある" in result.stdout, output
                if capture_ready:
                    invocations = [json.loads(line) for line in log.read_text().splitlines()]
                    ready = [argv for argv in invocations if len(argv) > 2
                             and any(Path(arg).name == "pdh.py" for arg in argv) and "ready" in argv]
                    assert len(ready) == (1 if version == "before" else 0), (scene, version, command, ready)
                    assert not result.stderr, (scene, version, command, result.stderr)
                    assert "check probe stdout" not in output and "check probe stderr" not in output, output
                    assert "Evidence and full suite recorded" not in output, output
                    assert "first fault line" not in output, output
                results.append((result.returncode, result.stdout, result.stderr))
            assert results[0] == results[1], (scene, command, *results)
            PASSED.append(("CompareReady", f"{scene} / {command[0] if command[0] != 'request' else 'request open'}"))
        names = ", ".join(" ".join(command[:2] if command[0] == "request" else command[:1]) for command in commands)
        print(f"{scene} / {names}: stdout, stderr, exit match", flush=True)

    def measure(self):
        counts = {name: [] for name in ("before", "after")}
        elapsed = {name: [] for name in counts}
        trace = self.stage / "git.trace"
        for _ in range(20):
            for version in counts:
                self.install(version)
                trace.write_text("")
                started = time.monotonic()
                result = self.fixture.pdh("status", env={"GIT_TRACE": str(trace)}, timeout=30)
                elapsed[version].append(time.monotonic() - started)
                assert result.returncode == AGENT, result
                assert "step=PDH-close-ticket waiting=agent" in result.stdout.splitlines()[0], result
                counts[version].append(trace.read_bytes().count(b"trace: built-in: git "))
        medians = {version: statistics.median(times) for version, times in elapsed.items()}
        for version, values in counts.items():
            assert len(set(values)) == 1 and values[0] > 0, (version, values)
            print(f"{version}: status wall median {medians[version]:.3f} s, git processes {values[0]} (20 runs)")
        assert medians["after"] < medians["before"], medians
        assert counts["after"][0] < counts["before"][0], counts
        PASSED.append(("CompareReady", "status speed and git processes"))


def behavior(stage, fixture):
    # Put both scripts before the agreement so ready sees real committed check scripts.
    fixture.write("pdh/checks/probe-ready.sh", """# check: 比較用の標準出力と標準エラー
# why: ready の呼び出し方で出力が変わらないことを確かめる
echo 'check probe stdout'
echo 'check probe stderr' >&2
if [ "$PDH_CHECK_FAILURE" = 1 ]; then exit 6; fi
""")
    shutil.copyfile(stage / "pdh/checks/closed-with-acceptance.sh",
                    fixture.repo / "pdh/checks/closed-with-acceptance.sh")
    fixture.write(".ticket-config.yaml", PRE_CLOSE_COMMAND + "\n")
    fixture.build("approval")
    comparison = Comparison(stage, fixture)
    direct_ready = [("ready", WORK, fixture.agreed)]
    compare = comparison.compare
    compare("ready passes", COMMANDS, code=HUMAN, expected=("step=PDH-close-ticket",),
            capture_ready=True, request_mark="approval")
    compare("ready passes", direct_ready, code=0,
            expected=("Evidence and full suite recorded", "check probe stdout", "check probe stderr"))
    compare("check-script failure", COMMANDS, code=AGENT,
            expected=("step=PDH-check-readiness", "check failed (exit 6)"), capture_ready=True)
    compare("check-script failure", direct_ready, code=1,
            expected=("check failed (exit 6)", "check probe stdout", "check probe stderr"))

    dirty = fixture.repo / "uncommitted.txt"
    dirty.touch()
    compare("GateError in ready", COMMANDS, code=AGENT,
            expected=("step=PDH-check-readiness", "uncommitted paths must be committed before validation"),
            capture_ready=True)
    dirty.unlink()
    compare("multiline GateError", COMMANDS, code=AGENT,
            expected=("ready が通る記録（last fault line）",), fault="multiline", capture_ready=True)
    compare("KeyError in ready", COMMANDS, code=AGENT,
            expected=("ready が通る記録（KeyError: 'x'）",), fault="keyerror", capture_ready=True)
    colored_exception(comparison, fixture)

    fixture.write(f"{WORK}/progress.md", f"- 初回合意 | {fixture.agreed} | 旧版の印\n", append=True)
    fixture.commit("Keep a former label beside the valid record")
    compare("relabel hint", COMMANDS, code=AGENT, expected=("ready が通る記録（last fault line）",),
            fault="multiline", capture_ready=True)

    closed = "tickets/done/261201-000001-closed"
    fixture.ticket(closed, started='"2026-12-01T00:00:00Z"', closed='"2026-12-01T00:00:00Z"')
    fixture.write(f"{closed}/scope.md", "- 閉じたチケットの条件\n")
    fixture.write(f"{closed}/progress.md", f"- first-agreement | {fixture.agreed} | Q1=1 この AC で進める\n")
    changed = fixture.commit("Close a ticket without its suite record")
    fixture.evidence((), changed)
    observed = fixture.commit("Record observations after the other ticket closed")
    fixture.write(f"{WORK}/suite-pass", observed + "\n")
    fixture.commit("Record the suite on the new fixture state")
    compare("closed-ticket check skipped", COMMANDS, code=HUMAN, expected=("step=PDH-close-ticket",),
            capture_ready=True, request_mark="approval")
    compare("closed-ticket check runs", direct_ready, code=1, expected=(closed, "closed-with-acceptance.sh"))


def colored_exception(comparison, fixture):
    """The revised third AC: with color forced, the reason of an uncaught exception has no color codes."""
    for command in (("status",), ("next",)):
        lines = {}
        for version in ("before", "after"):
            comparison.install(version, inject=True)
            result = subprocess.run([sys.executable, "-B", "pdh/scripts/pdh.py", *command], cwd=fixture.repo,
                                    capture_output=True, text=True, timeout=30,
                                    env={**os.environ, "PDH_READY_FAULT": "keyerror", "FORCE_COLOR": "3"})
            assert result.returncode == AGENT, (version, command, result.stdout + result.stderr)
            [missing] = [line for line in result.stdout.splitlines() if line.startswith("missing: ")]
            lines[version] = missing
        assert lines["after"] == "missing: ready が通る記録（KeyError: 'x'）", lines
        # Python 3.13 and later color the traceback that the former child wrote.
        if sys.version_info >= (3, 13):
            assert "\x1b[" in lines["before"], lines
        PASSED.append(("CompareReady", f"uncaught exception with FORCE_COLOR / {command[0]}"))
        print(f"uncaught exception with FORCE_COLOR / {command[0]}: before {lines['before']!r}, after {lines['after']!r}",
              flush=True)


def performance(stage, fixture):
    fixture.build_close_ticket(1)
    comparison = Comparison(stage, fixture)
    comparison.compare("approved close turn", COMMANDS, code=AGENT, expected=("step=PDH-close-ticket",),
                       capture_ready=True)
    comparison.measure()


def write_junit(path, failure=None):
    suite = ET.Element("testsuite", name="compare-ready")
    for classname, name in PASSED:
        ET.SubElement(suite, "testcase", classname=classname, name=name)
    if failure is not None:
        case = ET.SubElement(suite, "testcase", classname="CompareReady", name="first mismatch")
        ET.SubElement(case, "failure", message=repr(failure)[:2000])
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


def main():
    stage = Path(sys.argv[1]).resolve()
    junit = sys.argv[sys.argv.index("--junit") + 1] if "--junit" in sys.argv else None
    try:
        for check in (behavior, performance):
            fixture = GitCallsTest()
            try:
                fixture.setUp()
                check(stage, fixture)
            finally:
                fixture.doCleanups()
    except BaseException as error:
        if junit:
            write_junit(junit, error)
        raise
    if junit:
        write_junit(junit)


if __name__ == "__main__":
    main()
