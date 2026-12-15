import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import pdh_relabel  # noqa: E402

SHA = "a" * 40
# The records as the former releases wrote them, and as PDH reads them now.
FORMER = {
    "progress.md": (
        f"- AC確認 | 利用者が結果を確認できる | 一覧の画面 | 表示できる\n"
        f"- AC通読 | 利用者が結果を見られる | 指摘なし | 直しなし\n"
        f"- 初回合意 | {SHA} | Q1=1 進める\n"
        f"- 再合意 | {SHA} | {SHA} | 根拠 | 維持 | 変更 | Q2=1\n"
        "- 依頼 | Q1 | 開 | human | この条件で進めてよいか\n"
        "- 依頼 | Q1 | 閉 | Q1=1\n"
        "- 完了承認 | PR の Merge で受ける | Merge\n"
        "初回合意 のことを書いた地の文\n"
        "- 初回合意の経緯 | 地の文の行\n",
        f"- ac-check | 利用者が結果を確認できる | 一覧の画面 | 表示できる\n"
        f"- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n"
        f"- first-agreement | {SHA} | Q1=1 進める\n"
        f"- re-agreement | {SHA} | {SHA} | 根拠 | 維持 | 変更 | Q2=1\n"
        "- request | Q1 | open | human | この条件で進めてよいか\n"
        "- request | Q1 | closed | Q1=1\n"
        "- approval | PR の Merge で受ける | Merge\n"
        "初回合意 のことを書いた地の文\n"
        "- 初回合意の経緯 | 地の文の行\n"),
    "evidence.md": (
        f"- 条件 | {SHA} | （観察を書く: どの入口で何と比べ何を観測したか）\n\n"
        f"## 反例確認\n- 許容 | {SHA} | 再読込した | 残った | 履歴のみ / 再読込 / 再発時\n\n"
        f"## 差分レビュー\n- 要修正 | {SHA} | 全体 | 指摘あり | （処置を書く。許容なら「影響 / 回避 / 再判断条件」の3つ）\n\n"
        "## メモ\n- 問題なし | 節の外の行は変えない\n",
        f"- 条件 | {SHA} | TODO: 観察を書く: どの入口で何と比べ何を観測したか\n\n"
        f"## counterexample\n- accepted | {SHA} | 再読込した | 残った | impact: 履歴のみ / workaround: 再読込 / revisit: 再発時\n\n"
        f"## diff-review\n- needs-fix | {SHA} | 全体 | 指摘あり | TODO: 処置を書く。許容なら「影響 / 回避 / 再判断条件」の3つ\n\n"
        "## メモ\n- 問題なし | 節の外の行は変えない\n"),
    "requests.md": (
        "## Q1 開 | human | 2026-12-01T00:00:00Z#human-agreement | 件名\n    本文\n    ## Q9 開 | 字下げは本文\n\n"
        "## Q1 閉 | human | 2026-12-01T01:00:00Z@" + SHA + " | 件名\n    Q1=1\n",
        "## Q1 open | human | 2026-12-01T00:00:00Z#human-agreement | 件名\n    本文\n    ## Q9 開 | 字下げは本文\n\n"
        "## Q1 closed | human | 2026-12-01T01:00:00Z@" + SHA + " | 件名\n    Q1=1\n"),
    "checklist.md": ("- [x] 見る。\n  根拠: 見えた。\n", "- [x] 見る。\n  basis: 見えた。\n"),
}


class RelabelTest(unittest.TestCase):
    def test_each_record_is_rewritten_once(self):
        for name, (former, current) in FORMER.items():
            with self.subTest(name):
                convert = pdh_relabel.TICKET_FILES[name]
                self.assertEqual(convert(former), current)
                self.assertEqual(convert(current), current)

    def test_only_the_two_header_lines_of_a_check_change(self):
        script = "#!/usr/bin/env bash\n# 検査: 何か。\n# 理由: なぜ。\n# 検査: 本文の行\n"
        expected = "#!/usr/bin/env bash\n# check: 何か。\n# why: なぜ。\n# 検査: 本文の行\n"
        self.assertEqual(pdh_relabel.check_header(script), expected)
        self.assertEqual(pdh_relabel.check_header(expected), expected)

    def test_planned_lists_tickets_done_scopes_and_own_checks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = {
                "tickets/261201-000000-open/progress.md": FORMER["progress.md"][0],
                "tickets/261201-000000-open/scope.md": "## 独立検収\n- 条件\n",
                "tickets/done/261101-000000-closed/evidence.md": FORMER["evidence.md"][0],
                "tickets/done/261101-000000-closed/scope.md": "## 独立検収\n- 条件\n",
                "tickets/done/261101-000000-closed/requests.md": FORMER["requests.md"][1],
                "pdh/checks/product.sh": "#!/usr/bin/env bash\n# 検査: 製品の検査。\n# 理由: 製品の理由。\n",
                "pdh/checks/shipped.sh": "#!/usr/bin/env bash\n# 検査: 配布物。\n# 理由: 配布物。\n",
            }
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            planned = pdh_relabel.planned(root, skip={"pdh/checks/shipped.sh"})
            # The scope of a ticket at work is compared with its agreement and stays as it is.
            self.assertEqual(sorted(planned), ["pdh/checks/product.sh", "tickets/261201-000000-open/progress.md",
                                               "tickets/done/261101-000000-closed/evidence.md",
                                               "tickets/done/261101-000000-closed/scope.md"])
            self.assertEqual(planned["tickets/done/261101-000000-closed/scope.md"], "## independent-acceptance\n- 条件\n")
            for name, text in planned.items():
                (root / name).write_text(text, encoding="utf-8")
            self.assertEqual(pdh_relabel.planned(root, skip={"pdh/checks/shipped.sh"}), {})
            self.assertEqual(pdh_relabel.stale(root, "tickets/261201-000000-open"), [])


if __name__ == "__main__":
    unittest.main()
