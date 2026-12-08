"""GitHub issue 173: the texts an updating agent reads ask it to carry install.py's note lines into its report.

Runs install.py from a clone of the committed candidate (REVISION, default HEAD) and of the version the
branch started from (OLD_REVISION), with codex taken off PATH and OPENAI_API_KEY unset.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path.cwd()
REVISION = os.environ.get("REVISION", "HEAD")
OLD_REVISION = os.environ.get("OLD_REVISION", "f21c3cb")
SKILL = "skills/pdh-update/SKILL.md"
SKILL_LINKS = (".claude/skills/pdh-update/SKILL.md", ".agents/skills/pdh-update/SKILL.md")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def install_env():
    env = {key: value for key, value in os.environ.items() if key != "OPENAI_API_KEY"}
    env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep)
                                  if d and not os.access(os.path.join(d, "codex"), os.X_OK))
    return env


def report_sentence(text):
    found = re.findall(r"報告には[^。]*。", text)
    if len(found) != 1:
        raise AssertionError(f"expected one report sentence, found {found}")
    return found[0]


class InstallNotesReachTheReport(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.new = self.clone("new", REVISION)
        self.old = self.clone("old", OLD_REVISION)

    def clone(self, name, revision):
        commit = git(REPO, "rev-parse", "--verify", f"{revision}^{{commit}}").strip()
        path = self.base / name
        git(REPO, "clone", "-q", "--no-checkout", str(REPO), str(path))
        git(path, "checkout", "-q", "--detach", commit)
        return path

    def product(self, name):
        path = self.base / name
        (path / "scripts").mkdir(parents=True)
        git(path, "init", "-q", "-b", "main")
        (path / "product-brief.md").write_text("# Product Brief: demo\n", encoding="utf-8")
        suite = path / "scripts/test-all.sh"
        suite.write_text("#!/usr/bin/env bash\necho ok\n", encoding="utf-8")
        suite.chmod(0o755)
        self.commit(path, "init")
        return path

    def commit(self, path, message):
        git(path, "add", "-A")
        git(path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message)

    def install(self, release, product, *extra):
        result = subprocess.run([sys.executable, "-B", str(release / "install.py"), "--target", str(product), *extra],
                                capture_output=True, text=True, env=install_env())
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def assert_note(self, lines):
        notes = [line for line in lines if line.startswith("note\t")]
        self.assertTrue(any(line.startswith("note\tscripts/test-all.sh: ") for line in notes), lines[-5:])

    def assert_skill_asks_for_notes(self, product):
        shipped = (self.new / SKILL).read_bytes()
        for link in SKILL_LINKS:
            with self.subTest(link=link):
                self.assertEqual((product / link).read_bytes(), shipped)
        new_text, old_text = shipped.decode("utf-8"), (self.old / SKILL).read_text(encoding="utf-8")
        new_sentence, old_sentence = report_sentence(new_text), report_sentence(old_text)
        for item in ("配布元の版", "変わった入口", "未確認の利用場面", "`install.py` が出した `note` で始まる行",
                     "どの回の出力も対象", "行全体をそのまま", "同じ行は1回"):
            with self.subTest(item=item):
                self.assertIn(item, new_sentence)
        # The rest of the skill stays byte for byte as it was.
        self.assertEqual(new_text.replace(new_sentence, ""), old_text.replace(old_sentence, ""))
        return new_sentence

    def test_fresh_install_ships_the_skill_that_asks_for_note_lines(self):
        product = self.product("fresh")
        self.assert_note(self.install(self.new, product))
        print("\nreport sentence:", self.assert_skill_asks_for_notes(product))

    def test_update_from_the_previous_version_replaces_the_skill(self):
        product = self.product("updated")
        self.assert_note(self.install(self.old, product))
        self.commit(product, "PDH old")
        before = (product / SKILL_LINKS[0]).read_bytes()
        self.assertEqual(before, (self.old / SKILL).read_bytes())
        check = self.install(self.new, product, "--check")
        self.assertIn(f"update\tpdh/{SKILL}", check)
        self.assert_note(check)
        applied = self.install(self.new, product)
        self.assert_note(applied)
        self.assert_skill_asks_for_notes(product)
        self.commit(product, "PDH new")
        recheck = self.install(self.new, product, "--check")
        self.assertIn("PDH already up to date", recheck)
        self.assertFalse([line for line in recheck if line.split("\t")[0] in ("create", "update", "delete")])
        self.assert_note(recheck)

    def test_install_md_paragraph_right_after_the_commands(self):
        new = (self.new / "INSTALL.md").read_text(encoding="utf-8")
        old = (self.old / "INSTALL.md").read_text(encoding="utf-8")
        new_blocks, old_blocks = new.split("\n\n"), old.split("\n\n")
        commands = next(i for i, block in enumerate(new_blocks) if block.startswith("```bash\nproject="))
        self.assertTrue(new_blocks[commands].endswith("\n```"))
        paragraph = new_blocks[commands + 1]
        print("\nparagraph:", paragraph)
        for item in ("`install.py` が出す `note` で始まる行", "製品の人への案内", "agent が更新したとき",
                     "どの回で出た行も", "行全体をそのまま報告に写す"):
            with self.subTest(item=item):
                self.assertIn(item, paragraph)
        # Only this paragraph is new; every other block of INSTALL.md is unchanged.
        self.assertEqual(new_blocks[:commands + 1] + new_blocks[commands + 2:], old_blocks)

    def test_link_checker_passes(self):
        result = subprocess.run([sys.executable, "-B", "tools/check-links.py"], cwd=self.new,
                                capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stderr), (0, ""), result.stdout)


if __name__ == "__main__":
    unittest.main()
