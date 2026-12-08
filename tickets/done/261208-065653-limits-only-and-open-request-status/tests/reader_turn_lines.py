"""Print what `pdh.py status` and `pdh.py next` tell the PM at the readers' steps, with and without an open request.

Usage: python3 reader_turn_lines.py <pdh source tree>

The source tree is set up the way tools/test-shared-gate.sh sets it up (scripts, checks and skills under pdh/),
and the gate tests' Fixture builds a ticket with one record left out at a time. Nothing is written to the
source tree.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE = r'''
import unittest

from test_pdh_status import Fixture


def shown(title, result, keep=None):
    lines = result.stdout.splitlines()
    print(f"--- {title}: exit {result.returncode}")
    for line in lines:
        if line.startswith("goal: ") or line.startswith("note: "):
            continue
        if keep is None or keep(line):
            print(f"    {line}")


class Probe(Fixture):
    def test_known_limits_lines(self):
        print("=== GitHub issue 158: AC に入れない場面と、直さない指摘の行き先")
        for title, omit, prefix in (("ac-read の行を書く番（合意の前）", ("ac-reading", "agreement"), "needs: `- ac-read | "),
                                    ("diff-review の行を書く番", ("review",), "needs: (1)・(2)")):
            self.setUp()
            self.build(*omit)
            for command in ("status", "next"):
                shown(f"{title} の {command}", self.pdh(command), lambda line: line.startswith(prefix)
                      or line.startswith("pdh-"))

    def test_open_request_lines(self):
        print("=== GitHub issue 160: 人宛ての依頼が開いているあいだの status")
        for title, omit in (("diff-review の行を書く番", ("review",)), ("counterexample の行を書く番", ("counterexample",))):
            self.setUp()
            self.build(*omit)
            shown(f"{title}、依頼を開く前の status", self.pdh("status"))
            self.request("open", "表示順を選んでください。")
            shown(f"{title}、依頼 Q1 を開いたあとの status", self.pdh("status"))
            shown(f"{title}、依頼 Q1 を開いたあとの next", self.pdh("next"))

    def test_ready_stops_while_a_request_is_open(self):
        print("=== GitHub issue 160 のコメント: 依頼が開いているあいだに ready が止まる")
        self.build("approval")
        self.write("extra.txt", "not committed\n")
        shown("ready が止まる版、依頼を開く前の status", self.pdh("status"))
        self.request("open", "表示順を選んでください。")
        shown("同じ版、依頼 Q1 を開いたあとの status", self.pdh("status"))
        shown("同じ版、依頼 Q1 を開いたあとの next", self.pdh("next"))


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
        (gate / "probe_reader_turns.py").write_text(PROBE, encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", "probe_reader_turns.py"], cwd=gate, capture_output=True, text=True)
        sys.stdout.write(result.stdout)
        if result.returncode:
            sys.stderr.write(result.stderr)
        return result.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
