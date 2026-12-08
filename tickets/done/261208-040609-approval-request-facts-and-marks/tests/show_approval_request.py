"""Print and check what the PM and the requester see at the approval turn and at the agreement turn.

Run with tests/run-gate.sh: bash tests/run-gate.sh <pdh checkout> tests/show_approval_request.py
Prints status's needs and the request that open returns, then checks them:
- at the approval turn, the first line ends with for=approval, the request body ends with the known-limits section
  (with the line added after the agreement) followed by the machine section, and status shows the same lines;
- at the agreement turn, status and next ask to separate the requester's words from the PM's interpretation.
Fails with the scripts before this ticket's change.
"""
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repro_159_156  # noqa: E402
from test_pdh_status import NAME  # noqa: E402

LIMITS = "## 合意のあとに known-limits に足した行"
FACTS = "## 機械で確かめたこと"
SEPARATE = "needs: 合意の依頼では、依頼者がすでに言葉で決めた向き"


class Show(repro_159_156.Repro):
    def test_approval_turn(self):
        self.build_with_limit()
        status = self.pdh("status").stdout.splitlines()
        print("=== status")
        print(status[0])
        for line in status:
            if line.startswith("needs:") and "報告を書く前" not in line:
                print(line)
        code, lines, output = self.request("open", "この版を閉じてよいですか。\n\n{Q}=1 閉じてよい / {Q}=2 差し戻す")
        print("=== request open")
        print(output)
        self.assertEqual(code, 0, output)
        self.assertEqual(lines[0], f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=approval")
        body = lines[lines.index('<request id="Q1" action="open">') + 1:lines.index("</request>")]
        self.assertIn(LIMITS, body)
        self.assertIn(FACTS, body)
        sections = body[body.index(LIMITS):]
        self.assertLess(sections.index(repro_159_156.LIMIT), sections.index(FACTS))
        self.assertEqual(len(sections) - sections.index(FACTS), 6, sections)
        needs = "\n".join(status) + "\n"
        self.assertIn("\n".join(f"needs: {line}" for line in sections) + "\n", needs)

    def test_agreement_turn(self):
        self.build("agreement")
        for command in ("status", "next"):
            output = self.pdh(command).stdout
            print(f"=== {command}")
            print(output)
            self.assertTrue(any(line.startswith(SEPARATE) for line in output.splitlines()), output)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
