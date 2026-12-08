"""Show what status and next say at the approval turn and at the agreement turn (GitHub issues 159 and 156).

Run with run-gate.sh. Prints the needs: lines of status and next.
"""
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())
from test_pdh_status import Fixture, WORK, CRITERION  # noqa: E402

LIMIT = "- 合意のあとに足した制約 / 影響 / 回避 / 再判断条件 / app.txt / 見張り: 試験なし"


class Repro(Fixture):
    def build_with_limit(self):
        """build("approval") with a known-limits line added after the agreement, before the observations."""
        self.write(f"{WORK}/ticket.md", "[完了条件](scope.md)\n")
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面と保存の処理 | 表示できる\n"
                   "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n作業の経緯。\n")
        self.agreed = self.commit("Agree on the scope")
        self.write(f"{WORK}/progress.md", f"- first-agreement | {self.agreed} | Q1=1 この AC で進める\n", append=True)
        self.commit("Record the agreement")
        (self.repo / "current-ticket").symlink_to(WORK)
        self.write("app.txt", "after\n")
        self.write("docs/known-limits.md", LIMIT + "\n", append=True)
        self.commit("Change the product and add a limit")
        self.candidate = self.git("rev-parse", "HEAD")
        self.evidence((), self.candidate)
        self.write(f"{WORK}/checklist.md", "- [x] 一覧を開き、結果の名前を照合する。\n  basis: 名前が一致した。\n")
        self.commit("Record the observations")
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite")

    def show(self, title, *commands):
        for command in commands:
            result = self.pdh(command)
            lines = result.stdout.splitlines()
            print(f"=== {title}: {command} (exit {result.returncode})")
            print(lines[0])
            for line in lines:
                if line.startswith(("needs:", "next:", "missing:")):
                    print("  " + line[:400])

    def test_approval_turn(self):
        self.build_with_limit()
        self.show("approval turn, known-limits line added after agreement", "status", "next")
        status = self.pdh("status").stdout
        print("mentions the added line:", LIMIT in status, "| mentions known-limits:", "known-limits" in status)

    def test_agreement_turn(self):
        self.build("agreement")
        self.show("agreement turn", "status", "next")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
