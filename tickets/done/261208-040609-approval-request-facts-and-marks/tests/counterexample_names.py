"""Counterexample of review-1: a file with a non-ASCII name changed after the suite passed.

Run with tests/run-gate.sh: bash tests/run-gate.sh <pdh checkout> tests/counterexample_names.py
Prints the line of the changed files in status's needs and in the request, and fails when the name is escaped.
"""
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())
from test_pdh_status import Fixture, WORK  # noqa: E402

DOC = "docs/設計.md"


class Names(Fixture):
    def test_changed_file_with_a_japanese_name(self):
        self.write(DOC, "# 設計\n")
        self.write("pdh/scripts/pdh-prose.txt", (self.repo / "pdh/scripts/pdh-prose.txt").read_text() + DOC + "\n")
        self.commit("Add a Japanese-named document")
        self.build("approval")
        self.write(DOC, "- 足した行\n", append=True)
        self.commit("Change the document after the suite")
        status = self.pdh("status").stdout
        print(status.splitlines()[0])
        line = next(line for line in status.splitlines() if "変わったファイル" in line)
        print("status:", line)
        _, lines, output = self.request("open", "この版を閉じてよいですか。")
        body = next(line for line in lines if "変わったファイル" in line)
        print("request:", body)
        self.assertIn(f"`{DOC}`", line)
        self.assertIn(f"`{DOC}`", body)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
