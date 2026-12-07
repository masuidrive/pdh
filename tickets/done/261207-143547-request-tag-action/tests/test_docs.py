"""9つ目の AC: 4つの文書の、依頼のコマンドとタグの書き方。repo のルートで回す。

DOCS_REVISION=<commit> を渡すと、文書をその commit のもので読む（直す前の版と比べるため）。
SKILL.md の文字数の上限は製品の試験（tests/gate/test_pdh_status.py の SkillTest）が数える。
"""
import os
import re
import subprocess
import unittest

REVISION = os.environ.get("DOCS_REVISION")
COMMANDS = ("request open", "request update", "request close", "request cancel")


def read(path):
    if REVISION:
        return subprocess.run(["git", "show", f"{REVISION}:{path}"], capture_output=True, text=True, check=True).stdout
    with open(path, encoding="utf-8") as source:
        return source.read()


def section(path, heading):
    """The text under a `## ` heading, up to the next one."""
    text = read(path)
    start = text.index(f"\n## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:end if end >= 0 else None]


class DocsTest(unittest.TestCase):
    def test_skill_names_the_four_commands_and_shows_the_one_tag(self):
        text = section("skills/pdh/SKILL.md", "質問と引き継ぎ")
        for command in COMMANDS:
            self.assertIn(f"pdh.py {command}", text)
        example = re.search(r"```xml\n(.*?)```", text, re.S)[1]
        self.assertIn('<request id="Q3" action="open">\nQ3. ', example)
        self.assertIn('<request id="Q3" action="close">\nQ3=1 ', example)
        self.assertEqual(example.count("</request>"), 2)
        self.assertNotIn("<request-close", text)
        self.assertNotRegex(text, r'<request id="Q3">')

    def test_readme_install_and_usage_write_the_same_form(self):
        readme = section("scripts/README.md", "人への依頼と返事を残す")
        for command in COMMANDS:
            self.assertIn(f"pdh.py {command}", readme)
        self.assertIn('<request id="Q5" action="…">', readme)
        for mark in ("updated", "cancelled", "error=reask", "error=closed", "error=no-request"):
            self.assertIn(mark, readme)
        self.assertNotIn("`<request-close", readme)
        hook = section("INSTALL.md", "Stop hook")
        for form in ('action="open"', 'action="update"', 'action="close"', 'action="cancel"', "`updated`", "`cancelled`"):
            self.assertIn(form, hook)
        usage = next(line for line in read("USAGE.md").splitlines() if line.startswith("- `progress.md` に"))
        self.assertIn("`pdh.py request open`／`update`／`close`／`cancel`", usage)
        for form in ("`updated`", "`cancelled`", '<request id="Q5" action="…">'):
            self.assertIn(form, usage)

    def test_the_bot_is_not_changed(self):
        changed = subprocess.run(["git", "diff", "--name-only", "ddb9c8a9d855b811f2f1244dde42668a5d7fde44",
                                  REVISION or "HEAD", "--", "github-bot"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(changed, "")


if __name__ == "__main__":
    unittest.main()
