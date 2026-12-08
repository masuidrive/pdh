"""4〜6つ目の AC: known-limits の要約の行、INSTALL.md の表と要約のあとの hook の節、github-bot/ の差分。

repo のルートで回す。DOCS_REVISION=<commit> を渡すと、文書をその commit のもので読む（直す前の版と比べるため）。
"""
import os
import re
import subprocess
import unittest

REVISION = os.environ.get("DOCS_REVISION")
AGREED = "76832ade60d45518d9b383007df893942e1f5c51"  # progress.md の first-agreement の行の SHA
SCRIPT = "pdh/scripts/pdh-compact-hook.sh"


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


def defined_tests():
    """Test method names defined anywhere under tests/ in the working tree."""
    found = subprocess.run(["git", "grep", "-h", "-o", "-E", r"def test_[A-Za-z0-9_]+", "--", "tests"],
                           capture_output=True, text=True, check=True).stdout
    return {line[len("def "):] for line in found.splitlines()}


class KnownLimitsTest(unittest.TestCase):
    def row(self):
        accepted = section(read("docs/known-limits.md"), "受け入れた制約")
        rows = [line for line in accepted.splitlines()
                if line.startswith("- Claude Code は、会話を要約（compaction）したあとにスキルを付け直すとき")]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_the_row_has_the_total_cap_the_scene_the_hook_and_codex(self):
        row = self.row()
        fields = row.split(" / ")
        self.assertEqual(len(fields), 6, "何が起きるか / 影響 / 回避 / 再判断条件 / 対象 / 見張り")
        happens, effect, workaround, _, target, watch = fields
        # 合計の上限: 25,000、新しく呼んだ順に足し、超えたスキルは付け直さない。
        self.assertIn("25,000", happens)
        self.assertIn("新しく呼んだ順", happens)
        self.assertRegex(happens, r"超えたスキルは付け直さない")
        # 確かめた版と場面: 2.1.334、PDH のスキルのあとに 20,000 文字を超えるスキルを5つ、PDH のスキルが付け直されない。
        self.assertIn("2.1.334", happens)
        self.assertRegex(happens, r"PDH のスキルのあとに 20,000 文字を超えるスキルを5つ呼ぶと")
        self.assertRegex(happens, r"PDH のスキルが付け直されなかった")
        # 回避: hook が要約のあとに2つ目の AC の文を出す。
        self.assertIn(SCRIPT, workaround)
        self.assertIn("pdh/skills/pdh/SKILL.md", workaround)
        self.assertIn("python3 pdh/scripts/pdh.py status", workaround)
        # Codex CLI にはこの hook を入れないので、要約のあとの案内は出ない。
        self.assertRegex(effect, r"Codex CLI にはこの hook を入れない.*要約のあとの案内は出ない")
        self.assertIn("scripts/pdh-compact-hook.sh", target)
        # 見張り: 1つ目と2つ目の AC を確かめる試験の名前。名前は実際にある試験の名前。
        named = set(re.findall(r"`(test_[A-Za-z0-9_]+)`", watch))
        for name in ("test_hooks_are_added_once_beside_the_projects_own_settings",
                     "test_registered_compact_command_notifies_only_in_product_checkouts_outside_workers"):
            self.assertIn(name, named)
        self.assertLessEqual(named, defined_tests())


class InstallTest(unittest.TestCase):
    def test_table_names_the_compact_hook_for_claude_only(self):
        layout = section(read("INSTALL.md"), "導入後の配置")
        claude = [line for line in layout.splitlines() if line.startswith("| `.claude/settings.json`")]
        codex = [line for line in layout.splitlines() if line.startswith("| `.codex/hooks.json`")]
        self.assertEqual(len(claude), 1)
        self.assertIn("(#要約のあとの-hook)", claude[0])
        self.assertIn("(#stop-hook)", claude[0])
        self.assertEqual(len(codex), 1)
        self.assertNotIn("要約", codex[0])

    def test_section_beside_the_stop_hook_says_what_is_added_how_it_runs_and_how_to_take_it_out(self):
        text = read("INSTALL.md")
        headings = re.findall(r"^## (.+)$", text, re.M)
        self.assertEqual(headings[headings.index("Stop hook") + 1], "要約のあとの hook")
        body = section(text, "要約のあとの hook")
        # 1つ目の AC の項目。
        self.assertIn("`.claude/settings.json` の `hooks.SessionStart`", body)
        self.assertIn("`matcher` が `compact`", body)
        self.assertIn(SCRIPT, body)
        # 2つ目の AC の動き: 文と、何も出さない2つの場合。
        notice = subprocess.run(["sh", "scripts/pdh-compact-hook.sh"], capture_output=True, text=True, check=True,
                                env={key: value for key, value in os.environ.items() if key != "PDH_WORKER"}).stdout
        self.assertIn(notice.strip(), body)
        self.assertIn("`PDH_WORKER`", body)
        self.assertRegex(body, r"`pdh/scripts/pdh-compact-hook.sh` が無い")
        # 外し方: 消しても次の更新でまた足される。止めたままにするには `: ` を足す。
        self.assertRegex(body, r"消した項目は次の更新でまた足される")
        self.assertRegex(body, r"項目を残して `command` の先頭に `: ` を足す")


class BotTest(unittest.TestCase):
    def test_the_bot_is_not_changed(self):
        changed = subprocess.run(["git", "diff", "--name-only", AGREED, "HEAD", "--", "github-bot"],
                                 capture_output=True, text=True, check=True).stdout
        self.assertEqual(changed, "")


if __name__ == "__main__":
    unittest.main()
