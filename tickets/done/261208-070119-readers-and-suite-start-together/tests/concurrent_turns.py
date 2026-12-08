"""Print what `pdh.py next` starts after the evidence, and what it does with a suite that ends after a commit of records.

Usage: python3 concurrent_turns.py <pdh source tree>

The source tree is set up the way tools/test-shared-gate.sh sets it up (scripts, checks and skills under pdh/),
and the gate tests' NextTest builds a ticket whose CLIs are stand-ins. Nothing is written to the source tree.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE = r'''
import json
import time
import unittest

from test_pdh_status import NextTest, WORK, COUNT_SUITE


def first(output):
    return output.splitlines()[0] if output else ""


class Probe(NextTest):
    def kinds(self):
        return [(worker["name"], worker.get("kind")) for worker in self.workers()]

    def suites(self):
        return [(worker["name"], worker["state"], worker["commit"][:12])
                for worker in self.workers(".git/pdh-workers/workers.json")]

    def show(self, title, result):
        code, lines, _ = result
        print(f"--- {title}: exit {code}")
        for line in lines:
            if line.startswith(("pdh-next:", "did:", "missing:")) or (line.startswith("needs:") and "worker wait" in line):
                print(f"    {line}")

    def test_what_next_starts_after_the_evidence(self):
        print("=== 証拠のあと、next が起こすもの（反例・差分の読み手と全体試験）")
        self.write(f"{WORK}/tests/sample.txt", "A ticket test\n")
        self.build("counterexample", "review", "suite", "approval")
        self.show("証拠のあとの next", self.next(mode="sleep"))
        print(f"    ticket の worker: {self.kinds()} / 全体試験の worker: {self.suites()}")
        self.show("反例の読み手が走っているあいだの next", self.next(mode="sleep"))
        request = self.repo / WORK / "tmp" / "request.md"
        request.parent.mkdir(parents=True, exist_ok=True)
        request.write_text("差分の読み手として読む。\n", encoding="utf-8")
        started = self.pdh("worker", "start", "review", str(request), env=self.environment("sleep"))
        print(f"--- 反例の読み手が走っているあいだの worker start review: exit {started.returncode}")
        print("    " + (started.stderr.strip().splitlines() or [""])[-1])
        self.stop_workers()

    def test_suite_after_a_commit_of_records(self):
        print("=== 全体試験が走っているあいだに記録だけを commit したとき")
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\n" + COUNT_SUITE
                   + "until [ -f .git/suite-continue ]; do sleep 0.1; done\n")
        self.commit("Configure a suite that waits")
        self.build("suite", "approval")
        self.show("suite-pass の番の next", self.next())
        runs = self.repo / ".git" / "suite-runs"
        deadline = time.monotonic() + 15
        while not runs.is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.write(f"{WORK}/progress.md", "全体試験を待つあいだに書いた経緯。\n", append=True)
        head = self.commit("Record a note while the suite runs")
        print(f"    記録だけの commit: {head[:12]}（製品は変えていない）")
        self.write(".git/suite-continue", "")
        self.ended("suite-1", ".git/pdh-workers/workers.json")
        self.pdh("worker", "wait", "suite-1", "--seconds", "5", env=self.environment())
        self.show("全体試験が終わったあとの next", self.next())
        print(f"    suite-pass がある: {(self.repo / WORK / 'suite-pass').exists()} / 全体試験の worker: {self.suites()}")
        self.show("もう一度 next", self.next())
        print(f"    全体試験の worker: {self.suites()} / 全体試験を回した回数: "
              f"{len(runs.read_text().splitlines())}")
        self.stop_workers()


if __name__ == "__main__":
    unittest.main(verbosity=0)
'''


def main(source):
    source = Path(source).resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        shutil.copytree(source / "integration", root, dirs_exist_ok=True)
        ticket_sh = subprocess.run(["bash", "tools/ticket-sh.sh"], cwd=source, capture_output=True, text=True,
                                   check=True).stdout.strip()
        shutil.copy(source / ticket_sh if not Path(ticket_sh).is_absolute() else ticket_sh, root / "ticket.sh")
        for name in ("scripts", "checks", "skills"):
            shutil.copytree(source / name, root / "pdh" / name, ignore=shutil.ignore_patterns("__pycache__"))
        gate = root / "tests" / "gate"
        gate.mkdir(parents=True)
        for test in (source / "tests" / "gate").glob("test_pdh*.py"):
            shutil.copy(test, gate)
        (gate / "probe_concurrent.py").write_text(PROBE, encoding="utf-8")
        (root / ".gitignore").write_text("/tmp/\n", encoding="utf-8")
        (root / "tickets").mkdir(exist_ok=True)
        (root / "tickets" / ".gitignore").write_text("*/tmp/\ndone/*/tmp/\n", encoding="utf-8")
        # A file, not a pipe: the detached workers the probe starts may keep a pipe open after the probe ends.
        log = root / "probe.log"
        with log.open("w", encoding="utf-8") as output:
            # Name the probe's own tests: Probe inherits the gate tests of NextTest.
            names = [f"probe_concurrent.Probe.{name}" for name in ("test_what_next_starts_after_the_evidence",
                                                                     "test_suite_after_a_commit_of_records")]
            result = subprocess.run([sys.executable, "-u", "-B", "-m", "unittest", *names], cwd=gate,
                                    stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False)
        sys.stdout.write(log.read_text(encoding="utf-8"))
        return result.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
