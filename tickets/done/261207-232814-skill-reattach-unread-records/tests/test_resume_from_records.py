"""5つ目の AC: 中断の記録が無いチケットで、再開に要るもの（基点・残る条件・次の一手・出した依頼）を status と request show が出す。

`bash gate-junit.sh <JUnit の出力先> <このファイル>` で回す。gate-junit.sh は、この版の scripts/ を写した一時ディレクトリで
tests/gate の Fixture（使い捨ての製品の repo）を使えるようにする。
"""
import re

from test_pdh_status import AGENT, HUMAN, NAME, WORK, Fixture

SUBJECT = "並び順の既定を決めてください。"


class ResumeFromRecordsTest(Fixture):
    def started_ticket_without_an_interruption_record(self):
        """start 済みで、初回合意と checklist.md の `- [ ]` の行があり、製品の差分と中断の記録が無いチケット。"""
        self.build("product", "evidence", "counterexample", "review", "checked", "suite", "approval")
        self.ticket(started='"2026-12-01T00:00:00Z"')
        self.commit("Start the ticket")
        progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
        for word in ("中断", "基点", "残る条件", "再開", "一手", "- request"):
            self.assertNotIn(word, progress)
        self.assertFalse((self.repo / WORK / "requests.md").exists())
        checklist = (self.repo / WORK / "checklist.md").read_text(encoding="utf-8")
        self.assertRegex(checklist, r"(?m)^- \[ \] \S")
        self.assertEqual(self.git("diff", "--name-only", self.agreed, "HEAD", "--", "app.txt"), "")
        return re.search(r"(?m)^- first-agreement \| ([0-9a-f]{40}) \| ", progress)[1]

    def test_status_and_request_show_give_what_resuming_needs(self):
        agreed = self.started_ticket_without_an_interruption_record()
        code, lines, output = self.status()
        self.assertEqual(code, AGENT, output)
        self.assertTrue(lines[0].startswith(f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=agent "), output)
        missing = [line for line in lines if line.startswith("missing: ")]
        self.assertEqual(len(missing), 1, output)
        # 基点: missing: の SHA は progress.md の first-agreement の行の SHA。
        self.assertIn(f"初回合意 {agreed} からの製品の差分", missing[0])
        following = [line for line in lines if line.startswith("next: ")]
        self.assertEqual(len(following), 1, output)
        self.assertIn("pdh.py next --request <依頼ファイル>", following[0])

        code, opened, text = self.request("open", SUBJECT)
        self.assertEqual(code, 0, text)
        number = re.match(rf"pdh-request: ticket={NAME} id=(Q\d+) state=open to=human$", opened[0])[1]
        requests = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        heading = re.search(rf"(?m)^## {number} open \| human \| [^|]+ \| (.+)$", requests)
        self.assertEqual(heading[1], SUBJECT)

        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        self.assertTrue(lines[0].startswith(f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=human "), output)
        missing = [line for line in lines if line.startswith("missing: ")]
        self.assertEqual(len(missing), 1, output)
        self.assertIn(f"{number} {SUBJECT}", missing[0])

        result = self.pdh("request", "show")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        shown = result.stdout.splitlines()
        self.assertEqual(shown[0], f"pdh-request: ticket={NAME} open=1")
        self.assertIn(f"{number} | open | human | {SUBJECT}", shown)


if __name__ == "__main__":
    import unittest
    unittest.main()
