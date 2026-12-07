"""AC1: pdh の repo の版を使い捨ての clone にし、追跡している .md を index に載せる前に消して（名前を変えて）
`python3 tools/check-links.py` を打ち、同じ作業ツリーで消したことを index に載せたあと（元のパスだけを `git add`。
名前を変えた先は追跡していないまま）に打った結果と比べる。反例の読み手 review-1 の場面（別のディレクトリへの mv）も含む。

clone する版は環境変数 REVISION（既定は HEAD）。直す前の版（main 6375771）を渡すと、index に載せる前の回が
traceback で落ちる。clone はチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=True).stdout.strip())
REVISION = os.environ.get("REVISION", "HEAD")
TMP = HERE.parent / "tmp"
UNLINKED = "tickets/done/261207-143547-request-tag-action/requests.md"
SUMMARY = re.compile(r"^check-links: (\d+) files, all intra-repo links resolve\n$")


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


class RepoScenarioTest(unittest.TestCase):
    def clone(self):
        TMP.mkdir(exist_ok=True)
        base = Path(tempfile.mkdtemp(prefix="c1-", dir=TMP))
        clone = base / "repo"
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(REPO), str(clone)], check=True)
        git(clone, "checkout", "-q", git(REPO, "rev-parse", REVISION).strip())
        return base, clone

    def check_links(self, clone):
        result = subprocess.run([sys.executable, "-B", "tools/check-links.py"], cwd=clone,
                                capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr

    def unstaged_and_staged(self, moves):
        """Move each tracked .md (out of the clone, or to a new name), run before and after staging the removals."""
        base, clone = self.clone()
        baseline = self.check_links(clone)
        outside = base / "outside"
        outside.mkdir()
        for source, renamed in moves:
            os.rename(clone / source, clone / renamed if renamed else outside / Path(source).name)
        unstaged = self.check_links(clone)
        removed = [source for source, _ in moves]
        git(clone, "add", "-A", "--", *removed)
        self.assertEqual(git(clone, "diff", "--cached", "--name-status").split(), sum((["D", s] for s in removed), []))
        staged = self.check_links(clone)
        self.assertNotIn("Traceback", unstaged[2])
        self.assertEqual(unstaged, staged)
        return baseline, unstaged

    def test_unlinked_md_removed_before_staging(self):
        baseline, unstaged = self.unstaged_and_staged([(UNLINKED, None)])
        self.assertEqual(baseline[0], 0, baseline)
        self.assertEqual((unstaged[0], unstaged[2]), (0, ""))
        before, after = SUMMARY.match(baseline[1]), SUMMARY.match(unstaged[1])
        self.assertTrue(before and after, (baseline, unstaged))
        self.assertEqual(int(after.group(1)), int(before.group(1)) - 1)

    def assert_links_to_usage_reported(self, baseline, unstaged):
        self.assertEqual(baseline[0], 0, baseline)
        self.assertEqual((unstaged[0], unstaged[1]), (1, ""))
        lines = unstaged[2].splitlines()
        self.assertTrue(lines)
        for line in lines:
            self.assertRegex(line, r"^check-links: [^:]+:\d+: link target does not exist: (\.\./)*USAGE\.md(#.*)?$")

    def test_linked_md_removed_before_staging(self):
        self.assert_links_to_usage_reported(*self.unstaged_and_staged([("USAGE.md", None)]))

    def test_linked_md_renamed_before_staging(self):
        self.assert_links_to_usage_reported(*self.unstaged_and_staged([("USAGE.md", "USAGE-renamed.md")]))

    def test_linked_md_moved_to_another_directory_before_staging(self):
        # review-1: the moved file's own relative links break too, and it is still untracked on both runs.
        baseline, unstaged = self.unstaged_and_staged([("USAGE.md", "docs/USAGE.md")])
        self.assertEqual(baseline[0], 0, baseline)
        self.assertEqual((unstaged[0], unstaged[1]), (1, ""))
        lines = unstaged[2].splitlines()
        moved = [line for line in lines if line.startswith("check-links: docs/USAGE.md:")]
        self.assertTrue(moved)
        self.assert_links_to_usage_reported(baseline, (1, "", "".join(
            f"{line}\n" for line in lines if line not in moved)))


if __name__ == "__main__":
    unittest.main()
