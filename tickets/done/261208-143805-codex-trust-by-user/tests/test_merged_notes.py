"""このチケットだけの試験: GitHub issue 168 を取り込んだ版で、導入・更新の出力に、issue 168 の1行目の note と、
このチケットの .codex/hooks.json の note が、それぞれの AC のとおりに両方出ることを確かめる。

- issue 168 の AC: Linux では本体の前で止まる scripts/test-all.sh の1行目の note は1つで、ヘルパーの note があるときはそのすぐ後に出る。
- このチケットの AC: .codex/hooks.json の create・update の行がある実行では、その note がちょうど1行。無い実行では0行。

標準出力の文字コードが UTF-8 の子と latin-1 の子の両方で回す。issue 168 の試験（製品の通常スイート）と同じ場面と道具を使う。
使い方（製品のルートで）: python3 -B tickets/261208-143805-codex-trust-by-user/tests/junit.py <JUnit の出力先> tickets/261208-143805-codex-trust-by-user/tests/test_merged_notes.py
"""
import shutil
import unittest

from tests import test_install_minimal as base

HELPER_NOTE = base.SUITE_NOTE + "結果を使い回すには shebang の次にこの1行を足す: " + base.SUITE_HEADER
CODEX_NOTE_PREFIX = "note\t.codex/hooks.json:"


class MergedNotesTest(base.InstallerTest):
    def test_linux_first_line_note_and_codex_hook_note_together(self):
        original = self.project
        for label, env in (("utf-8", {}), ("latin-1", {"PYTHONIOENCODING": "latin-1"})):
            for number, (first_line, kind) in enumerate(base.LINUX_SHEBANG_CASES):
                for helper in (False, True):
                    with self.subTest(stdout=label, first_line=first_line, kind=kind, helper=helper):
                        self.project = self.work / f"merged-{label}-{number}-{helper}"
                        shutil.copytree(original, self.project, symlinks=True)
                        base.write_suite(self.project, first_line, kind, helper=helper)
                        self.commit(self.project, "Set product suite shebang")
                        for phase, flags in (("plan", ("--check",)), ("apply", ()), ("current", ("--check",))):
                            with self.subTest(phase=phase):
                                result = self.install(*flags, env=env, encoding="utf-8")
                                lines = result.stdout.splitlines()
                                notes = [line for line in lines if line.startswith(base.SUITE_NOTE)]
                                linux_notes = [line for line in notes if line.startswith(base.LINUX_SHEBANG_NOTE)]
                                self.assertEqual(len(linux_notes), 1, result.stdout)
                                note, = linux_notes
                                self.assertEqual(notes, [note] if helper else [HELPER_NOTE, note], result.stdout)
                                if not helper:
                                    self.assertEqual(lines[lines.index(note) - 1], HELPER_NOTE, result.stdout)
                                hooks_changed = any(line in lines for line in
                                                    ("create\t.codex/hooks.json", "update\t.codex/hooks.json"))
                                self.assertEqual(hooks_changed, phase != "current", result.stdout)
                                codex_notes = [line for line in lines if line.startswith(CODEX_NOTE_PREFIX)]
                                self.assertEqual(codex_notes, [base.NOTE_CODEX_HOOK] if hooks_changed else [],
                                                 result.stdout)
                            if phase == "apply":
                                self.commit(self.project, "Install PDH")


def load_tests(loader, tests, pattern):
    # 取り込んだ InstallerTest の試験は製品の通常スイートで回すので、ここでは足した1件だけを回す。
    return unittest.TestSuite([MergedNotesTest("test_linux_first_line_note_and_codex_hook_note_together")])
