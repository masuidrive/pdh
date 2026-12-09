"""このチケットだけの試験: Brief・PRINCIPLES・pdh-file-issue のスキル・known-limits の文を、合意した AC の文と比べる。

使い方: python3 junit.py <JUnit の出力先> <このファイルのパス>（リポジトリのルートで回す）
比べる元の版: Brief は起票の commit の親 8e70a8c、ほかは start の commit a9c96b0。
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
TICKET = ROOT / "tickets/261208-202152-file-issue-revisit-timing"
SKILL = "skills/pdh-file-issue/SKILL.md"


def old(revision, path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{revision}:{path}"],
                          capture_output=True, text=True, check=True).stdout.splitlines()


def new(path):
    return (ROOT / path).read_text(encoding="utf-8").splitlines()


def changed(before, after):
    return [index for index, (a, b) in enumerate(zip(before, after)) if a != b]


class TicketText(unittest.TestCase):
    def test_brief_cost_line_gets_the_two_sentences(self):
        before, after = old("8e70a8c", "product-brief.md"), new("product-brief.md")
        self.assertEqual(len(before), len(after))
        lines = changed(before, after)
        self.assertEqual(len(lines), 1)
        filed = "見つかったバグは、いつ見つかったものでも、放っておかずに起票する。"
        added = ("ただし、まれにしか起きず1回の損失が小さいバグは、起票の代わりに、再判断条件を付けて known-limits に書き、"
                 "頼んだ人に受け入れを求めてよい。製品の Brief の許せない失敗に触れるバグは、まれでも起票する。")
        self.assertTrue(before[lines[0]].startswith("- 費用: "))
        self.assertEqual(after[lines[0]], before[lines[0]].replace(filed, filed + added))

    def test_principle_four_gets_the_same_exception(self):
        before, after = old("a9c96b0", "PRINCIPLES.md"), new("PRINCIPLES.md")
        self.assertEqual(len(before), len(after))
        lines = changed(before, after)
        self.assertEqual(len(lines), 1)
        self.assertTrue(before[lines[0]].startswith("4. "))
        last = "前からあったバグは問題だけを書いて起票し、直す順番は人が決める。"
        replaced = ("前からあったバグは問題だけを書いて起票し（まれにしか起きず1回の損失が小さいものは、起票の代わりに、"
                    "再判断条件を付けて known-limits に書き、人に受け入れを求めてよい）、直す順番は人が決める。")
        self.assertTrue(before[lines[0]].endswith(last))
        self.assertEqual(after[lines[0]], before[lines[0]][:-len(last)] + replaced)

    def test_skill_says_which_bugs_go_to_known_limits_and_how(self):
        text = (ROOT / SKILL).read_text(encoding="utf-8")
        for phrase in (
                # AC3
                "`pdh/scripts/pdh-prose.txt` が挙げる文書のうち、名前に known-limits を含むもの",
                "チケットの作業中に見つけたバグが「まれ」と「1回の損失が小さい」をどちらも満たすときは、起票の代わりに製品の known-limits に1行書いてよい",
                "製品の手順どおりの使い方では起きず、手順に無い操作、今の手順では作られない前のバージョンの記録、"
                "ふつうは無い入力かファイルの形のどれかでだけ起きるか、短い間に別の操作が重なったときだけ起きる",
                "製品の Brief の許せない失敗に触れず、データを失わず、やり直しか数分の手間で戻せる",
                "チケットの作業中に見つけたバグでなければ、2つを満たしても起票する",
                # AC4
                "製品の known-limits が無ければ作る",
                "`- 何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り: 試験名か「試験なし」`",
                "再判断条件は必ず書く。回数を数えず、1回の発生か報告で条件に当たるかが分かる形にする",
                "見張りにはすでにある試験の名前か「試験なし」を書く。見張りのために試験は足さない",
                "行は初回合意のあとに、そのチケットの変更として書く",
                "合意の前に見つけたバグは、合意の依頼に行の文面を載せてから",
                "依頼者は完了の承認の依頼に並ぶその行を見て、受け入れるかを決める。受け入れられなかった行は消して起票する",
                # AC5
                "製品の known-limits の行も探す",
                "起票先に同じバグが無く、known-limits に同じバグの行があれば、今回の発生がその行の再判断条件に当たるかを確かめる。"
                "当たれば行を消さずに起票し、本文の「頻度」にその行を挙げる。当たらなければ何も書かない",
                # AC6
                "どの起票の本文も、次の4つの見出しで書く",
                "- **いつ見直すか**",
                "時期が来たかをあとから判断できる形にする",
                "「すぐ」「#N が閉じたら」（チケットへの起票では #N の代わりにチケットの名前）「同じことがもう一度起きたら」「この入口を変えるときに」",
                # AC7
                "発生を足すときは、同じ起票の「いつ見直すか」を読み、時期が来たかを足す1行に書く",
                "GitHub issue のコメント（チケットでは「頻度」の節の行）に見直す時期が書かれていれば、そのうちいちばん新しいものを読む。"
                "無ければ本文の「いつ見直すか」を読む。どこにも無ければ、足す1行にいつ見直すかも書く"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_skill_keeps_the_opening_and_the_three_headings(self):
        after = new(SKILL)
        kept = [line for line in old("a9c96b0", SKILL)
                if line.startswith(("直す順番は", "- **起きること**", "- **頻度**", "- **1回の損失**"))]
        self.assertEqual(len(kept), 4)
        for line in kept:
            with self.subTest(line=line[:20]):
                self.assertIn(line, after)

    def test_scripts_readme_ac_read_row(self):
        self.assertIn("に従ってこの番で起票するか known-limits に書く。", (ROOT / "scripts/README.md").read_text(encoding="utf-8"))

    def test_known_limits_gets_the_two_lines_away_from_the_end(self):
        ticket = (TICKET / "ticket.md").read_text(encoding="utf-8")
        section = ticket.split("## AC のほかにすること")[1].split("## 範囲の外")[0]
        wanted = ["- " + line.strip()[2:] for line in section.splitlines() if line.startswith("  - ")]
        self.assertEqual(len(wanted), 2)
        lines = new("docs/known-limits.md")
        accepted_end = lines.index("## 確かめていないこと")
        for line in wanted:
            with self.subTest(line=line[:30]):
                self.assertIn(line, lines)
                self.assertLess(lines.index(line), accepted_end - 3)
                self.assertNotIn("](", line)


if __name__ == "__main__":
    unittest.main()
