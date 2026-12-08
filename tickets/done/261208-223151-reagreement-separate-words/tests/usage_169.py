"""AC2: the distributed USAGE.md (put at pdh/USAGE.md in the shared-gate layout) asks a re-agreement question to separate
the requester's words from the PM's interpretation, in step 2 of the section on revising the AC during implementation."""
from pathlib import Path
import re
import unittest

SENTENCE = ("再合意の問いでは、依頼者がすでに言葉で決めた向き（依頼の原文、issue の本文に書いた直し方、前の問いの答え）を写した部分と、"
            "PM が解釈して足した部分を見出しを分けて示し、依頼者の言葉には出典（どの文書か、どの問いの答えか）を添える。")


class UsageReagreement(unittest.TestCase):
    def test_step_2_separates_requester_words_from_pm_interpretation(self):
        usage = (Path.cwd() / "pdh/USAGE.md").read_text(encoding="utf-8")
        section = usage.split("\n## 実装中にACを見直すとき\n", 1)[1].split("\n## ", 1)[0]
        step2 = re.search(r"^2\. .*?(?=^3\. )", section, re.S | re.M).group(0)
        self.assertIn(SENTENCE, step2)


if __name__ == "__main__":
    unittest.main()
