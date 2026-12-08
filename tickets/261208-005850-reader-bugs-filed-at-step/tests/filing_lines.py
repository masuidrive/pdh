"""Print what `pdh.py status` tells the PM about filing bugs, at each step where a reader's findings are handled.

Usage: python3 filing_lines.py <pdh source tree>

The source tree is set up the way tools/test-shared-gate.sh sets it up (scripts, checks and skills under pdh/),
and the gate tests' Fixture builds a ticket with one record left out at a time. For each step the lines of the
output that speak of filing (起票) or of issue numbers are printed, so the text before and after a change can be
compared. Nothing is written to the source tree.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE = r'''
import json
import unittest

from test_pdh_status import Fixture

STEPS = (
    ("ac-read の行を書く番（合意の前）", ("ac-check", "agreement"), None),
    ("初回合意を聞く番", ("agreement",), None),
    ("diff-review の行を書く番", ("review",), None),
    ("counterexample の行を書く番", ("counterexample",), None),
    ("完了承認を聞く番", ("approval",), None),
    ("完了承認を聞く番（prompts.report で置き換えた製品）", ("approval",), ["達成したことを書く。"]),
)


class Probe(Fixture):
    def test_print(self):
        for title, omit, report in STEPS:
            self.setUp()
            if report is not None:
                self.write(".pdh-config.json", json.dumps({"prompts": {"report": report}}, ensure_ascii=False))
                self.commit("Configure the report prompt")
            self.build(*omit)
            result = self.pdh("status")
            lines = result.stdout.splitlines()
            print(f"=== {title}: {lines[0]}")
            shown = [line for line in lines if "起票" in line or "issue の番号" in line]
            for line in shown or ["（起票と issue の番号に触れる行は無い）"]:
                print(line)
            if omit in (("ac-check", "agreement"), ("agreement",), ("approval",)):
                nxt = self.pdh("next").stdout.splitlines()
                print(f"--- next: {nxt[0]}")
                for line in [line for line in nxt if "起票" in line or "issue の番号" in line] or ["（無い）"]:
                    print(line)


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
        (gate / "probe_filing.py").write_text(PROBE, encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", "probe_filing.py"], cwd=gate, capture_output=True, text=True)
        sys.stdout.write(result.stdout)
        if result.returncode:
            sys.stderr.write(result.stderr)
        return result.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
