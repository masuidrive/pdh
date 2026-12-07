"""4つ目の AC: scripts/README.md の `ac-read` の行と docs/known-limits.md の行。

使い方（repo のルートで）: python3 tickets/<名前>/tests/junit.py <JUnit の出力先> tickets/<名前>/tests/test_docs.py
DOCS_REVISION=<commit> を渡すと、その commit の文書を読む（直す前の版で落ちることを見るため）。渡さなければ作業ツリーを読む。
"""
import os
from pathlib import Path
import subprocess
import unittest

# close のあとは tickets/done/ の下に移るので、階層ではなく Git で repo のルートを探す。
ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=Path(__file__).resolve().parent,
                           capture_output=True, text=True, check=True).stdout.strip())


def document(name):
    revision = os.environ.get("DOCS_REVISION")
    if revision:
        return subprocess.run(["git", "show", f"{revision}:{name}"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout
    return (ROOT / name).read_text(encoding="utf-8")


class DocsTest(unittest.TestCase):
    def test_readme_says_the_pm_chooses_the_scenes(self):
        [row] = [line for line in document("scripts/README.md").splitlines() if line.startswith("| `ac-read` の行 |")]
        self.assertNotIn("依頼者が合意時に選ぶ", row)
        for part in ("依頼を果たすのに要る場面だけを AC に入れ", "known-limits に書くか起票の候補",
                     "`ac-read` の行の処置の欄", "依頼者への問いにはしない"):
            self.assertIn(part, row)

    def test_known_limits_drop_the_old_row_and_state_what_is_not_checked(self):
        lines = document("docs/known-limits.md").splitlines()
        self.assertFalse([line for line in lines if "依頼者に選んでもらうよう `needs:` が書く" in line])
        accepted = lines[lines.index("## 受け入れた制約") + 1:lines.index("## 確かめていないこと")]
        rows = [line for line in accepted if line.startswith("- ") and "決まりで答えが1つに決まるもの" in line]
        self.assertEqual(len(rows), 1, rows)
        fields = rows[0][2:].split(" / ")
        self.assertEqual(len(fields), 6, fields)
        self.assertIn("PM が依頼者に聞いた問い", fields[0])
        self.assertIn("聞かずに選んだこと", fields[0])
        self.assertIn("調べない", fields[0])
        self.assertTrue(fields[5].startswith("見張り: "), fields[5])

    def test_no_other_place_says_the_requester_chooses_the_scenes(self):
        # tests/ の試験は、前の文が出ないことを確かめるために前の文を含むので除く。
        revision = os.environ.get("DOCS_REVISION")
        found = subprocess.run(["git", "grep", "-n", "-e", "依頼者に選んでもらう", "-e", "依頼者が合意時に選ぶ",
                                *([revision] if revision else []), "--", ":!tickets", ":!pdh", ":!tests"],
                               cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(found.stdout, "", found.stdout)


if __name__ == "__main__":
    unittest.main()
