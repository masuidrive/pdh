"""1・3・4・6つ目の AC の文書: known-limits の token 数の行、SKILL.md の2つの文、USAGE.md の progress.md の項、github-bot/ の差分。

repo のルートで回す。DOCS_REVISION=<commit> を渡すと、文書をその commit のもので読む（直す前の版と比べるため）。
token 数そのものは本物の Claude Code で数える（count_tokens.py。通常の試験では回さない）。ここでは、行の文字数と見積もりが
その版の SKILL.md と合うことと、行に要るものが揃っていることを読む。
"""
import os
import re
import subprocess
import unittest

REVISION = os.environ.get("DOCS_REVISION")
AGREED = "27f4f2f4bc0b4045672cc5dc759e90f340fece10"  # progress.md の first-agreement の行の SHA
BUDGET = "時間の予算があれば開始時刻と人に戻す時点も控える。"


def read(path, revision=REVISION):
    if revision:
        return subprocess.run(["git", "show", f"{revision}:{path}"], capture_output=True, text=True, check=True).stdout
    with open(path, encoding="utf-8") as source:
        return source.read()


def section(text, heading):
    """The text under a `## ` heading, up to the next one."""
    start = text.index(f"\n## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end >= 0 else None]


def units(text):
    """Claude Code が数える長さ（UTF-16 の単位）。"""
    return len(text.encode("utf-16-le")) // 2


def number(value):
    return f"{value:,}"


class KnownLimitsTest(unittest.TestCase):
    """1つ目の AC。"""

    def setUp(self):
        self.limits = read("docs/known-limits.md")

    def token_rows(self, heading):
        return [line for line in section(self.limits, heading).splitlines()
                if line.startswith("- ") and "skills/pdh/SKILL.md" in line and "token" in line]

    def test_the_unchecked_token_count_is_gone(self):
        self.assertEqual(self.token_rows("確かめていないこと"), [])

    def test_one_accepted_row_has_the_counts_the_method_the_cut_and_the_version(self):
        rows = self.token_rows("受け入れた制約")
        self.assertEqual(len(rows), 1, rows)
        row = rows[0]
        fields = row.removeprefix("- ").split(" / ")
        self.assertEqual(len(fields), 6, fields)
        self.assertTrue(fields[5].startswith("見張り: "), fields[5])
        self.assertIn("skills/pdh/SKILL.md", fields[4])
        before, after = read("skills/pdh/SKILL.md", AGREED), read("skills/pdh/SKILL.md")
        happened = fields[0]
        # 初回合意の版と候補版の文字数と、Claude Code の見積もり（文字数を 4 で割って丸めた値）は、その版の SKILL.md と合う。
        for text in (before, after):
            self.assertIn(f"{number(units(text))} 文字", happened)
        self.assertIn(f"見積もりでは後の版が {number(round(units(after) / 4))}", happened)
        # 実際の tokenizer の token 数が2つ（前と後）。
        self.assertEqual(len(re.findall(r"\d,\d{3} token", happened)), 2, happened)
        # 数えた手段とモデル。
        for word in ("claude -p --output-format json", "usage", "claude-opus-5-5"):
            self.assertIn(word, happened)
        # 切り方と、確かめた版と、候補版が切られずに付け直されること。
        for word in ("UTF-16", "4 で割", "5,000", "20,000", "切った印", "2.1.334", "invoked_skills", "最後の文まで丸ごと付け直され"):
            self.assertIn(word, happened)


class SkillTest(unittest.TestCase):
    """3・4つ目の AC の SKILL.md。"""

    def setUp(self):
        self.skill = read("skills/pdh/SKILL.md")

    def test_the_time_budget_sentence_is_gone(self):
        self.assertNotIn(BUDGET, self.skill)
        self.assertNotIn("時間の予算", self.skill)

    def test_interruption_writes_only_the_last_scene_and_reads_the_rest(self):
        handover = section(self.skill, "質問と引き継ぎ")
        sentences = [s.strip() for s in re.split(r"(?<=。)", handover)]
        starts = [index for index, s in enumerate(sentences) if "中断" in s]
        self.assertEqual(len(starts), 1, [sentences[index] for index in starts])
        write, read_back = sentences[starts[0]], sentences[starts[0] + 1]
        self.assertEqual(write, "中断するときは最後に動いた場面だけを同じファイルに書く。")
        for item in ("基点", "残る条件", "一手", "依頼"):
            self.assertIn(item, read_back)
        for source in ("`first-agreement`", "`checklist.md` の `- [ ]`", "`pdh.py status`", "`pdh.py request show`"):
            self.assertIn(source, read_back)
        self.assertTrue(read_back.endswith("で読む。"), read_back)
        self.assertNotIn("中断するときは基点、最後に動いた場面、残る条件、再開時の一手を同じファイルに書く。", self.skill)


class UsageTest(unittest.TestCase):
    """4つ目の AC の USAGE.md。"""

    def test_progress_item_lists_the_last_scene_not_the_next_step(self):
        contents = section(read("USAGE.md"), "チケットの中身")
        items = [line for line in contents.splitlines() if line.startswith("- `progress.md` に")]
        self.assertEqual(len(items), 1, items)
        recorded = items[0].split("を記録する。", 1)[0]
        self.assertNotIn("中断時の次の一手", items[0])
        self.assertIn("中断時に最後に動いた場面", recorded)


class BotTest(unittest.TestCase):
    """6つ目の AC。"""

    def test_the_bot_is_not_changed(self):
        changed = subprocess.run(["git", "diff", "--name-only", AGREED, REVISION or "HEAD", "--", "github-bot"],
                                 capture_output=True, text=True, check=True).stdout
        self.assertEqual(changed, "")


if __name__ == "__main__":
    unittest.main()
