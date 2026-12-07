"""1つ目の AC の残りの時点: `ac-check` を書いて commit し、`ac-read` の読み手を起こす前の `status` の `needs:`。

製品の通常スイートは、`ac-check` が無いときと、読み手の結果を受け取ったあとを確かめている。この時点は同じ
`forms("ac-records")` を通るが、チケットの試験で一度だけ確かめる。gate-junit.sh から回す（試験の土台は候補の
tests/gate/test_pdh_status.py の Fixture。GATE_SCRIPTS_REVISION を渡すと、scripts はその版のもの）。
"""
from test_pdh_status import CRITERION, WORK, Fixture


class NeedsBeforeReaderTest(Fixture):
    def test_status_after_ac_check_before_the_reader_says_the_pm_chooses(self):
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面と保存の処理 | 表示できる\n")
        self.commit("Check the AC against the product")
        code, lines, output = self.status()
        self.assertIn("step=PDH-agree-scope waiting=agent", lines[0], output)
        self.assertIn("`ac-read` の読み手を起こす", output)
        self.assert_ac_read_needs(output)
