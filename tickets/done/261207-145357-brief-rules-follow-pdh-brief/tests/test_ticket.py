"""GitHub #136 のチケット試験。候補の commit（環境変数 CANDIDATE。既定は HEAD）を、利用者の入口で確かめる。

- AC1: 配布元のルートの skills/pdh/references/brief.md の2文が依頼者の選んだ文になり、ほかは変わらない。
- 見張り: tools/test-shared-gate.sh と同じ写し方で回す SkillTest が、候補で通り、brief.md だけ古い文に戻すと落ちる。
- AC2: 候補を新しく入れた製品と、660cf4c から入れ替えた製品で、pdh/・.claude・.agents から新しい2文だけが読める。
install.py は codex を PATH から外し、OPENAI_API_KEY を外して動かす。使い捨ての場所はチケットの tmp/ の下に作る。
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TICKET = HERE.parent
REPO = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"],
                           check=True, capture_output=True, text=True).stdout.strip())
AGREEMENT = "3018a1699edbd6fed2f97c47640dc6607b06346e"
BEFORE = "660cf4c"  # この版の PDH を入れてから入れ替える（初回合意のときの main）
GUIDE = "skills/pdh/references/brief.md"
OLD = ["- Brief を作るときは許せない失敗・許せる費用・外部制約と、製品の判断が変わる具体例も書く。",
       "- 許せる失敗は、起きてよい頻度と1回の損失を数字で書く。"]
NEW = ["- Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。",
       "- 許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く。"]
OLD_WORDS = ("許せる費用", "数字で書く")


def git(*args, cwd=REPO):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


CANDIDATE = git("rev-parse", os.environ.get("CANDIDATE", "HEAD")).strip()


def install_env():
    path = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d and not os.access(os.path.join(d, "codex"), os.X_OK)]
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    env["PATH"] = os.pathsep.join(path)
    return env


class TicketTest(unittest.TestCase):
    def setUp(self):
        scratch = TICKET / "tmp" / "ticket-test"
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=scratch))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def release(self, commit, name):
        path = self.tmp / name
        git("clone", "-q", "--no-checkout", str(REPO), str(path), cwd=self.tmp)
        git("checkout", "-q", commit, cwd=path)
        return path

    def product(self, name):
        path = self.tmp / name
        path.mkdir()
        for args in (["init", "-q"], ["config", "user.email", "t@example.invalid"], ["config", "user.name", "t"]):
            git(*args, cwd=path)
        (path / "product-brief.md").write_text("# My product\n", encoding="utf-8")
        git("add", ".", cwd=path)
        git("commit", "-qm", "init", cwd=path)
        return path

    def install(self, release, product, *extra):
        result = subprocess.run(["python3", str(release / "install.py"), "--target", str(product), *extra],
                                capture_output=True, text=True, env=install_env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def commit_all(self, product, message):
        git("add", "-A", cwd=product)
        git("commit", "-qm", message, cwd=product)

    def assert_reads(self, product, release, lines):
        expected = (release / GUIDE).read_bytes()
        for directory in ("pdh", ".claude", ".agents"):
            with self.subTest(directory=directory):
                path = product / directory / GUIDE
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.splitlines()[8:10], lines)
                self.assertEqual(path.read_bytes(), expected)
                if lines == NEW:
                    for word in OLD_WORDS:
                        self.assertNotIn(word, text)

    # AC1
    def test_ac1_rules_have_the_chosen_sentences_and_nothing_else_changes(self):
        before = git("show", f"{AGREEMENT}:{GUIDE}").splitlines()
        after = git("show", f"{CANDIDATE}:{GUIDE}").splitlines()
        self.assertEqual(before[8:10], OLD)
        self.assertEqual(after[8:10], NEW)
        self.assertEqual(before[:8] + before[10:], after[:8] + after[10:])
        for word in OLD_WORDS:
            self.assertNotIn(word, "\n".join(after))
        changed = [name for name in git("diff", "--name-only", AGREEMENT, CANDIDATE).splitlines()
                   if not name.startswith("tickets/")]
        self.assertEqual(sorted(changed), [GUIDE, "tests/gate/test_pdh_status.py"])
        diff = [line for line in git("diff", "-U0", AGREEMENT, CANDIDATE, "--", GUIDE).splitlines()
                if line[:1] in "+-" and not line.startswith(("+++", "---"))]
        self.assertEqual(diff, ["-" + OLD[0], "-" + OLD[1], "+" + NEW[0], "+" + NEW[1]])

    # 見張り: tools/test-shared-gate.sh と同じ写し方で SkillTest を回す
    def gate_root(self, release, old_sentences):
        root = self.tmp / ("gate-old" if old_sentences else "gate-new")
        shutil.copytree(release / "integration", root)
        shutil.copy(release / "integration/ticket.sh", root / "ticket.sh")
        (root / "pdh").mkdir()
        for name in ("scripts", "checks", "skills"):
            shutil.copytree(release / name, root / "pdh" / name)
        (root / "tests/gate").mkdir(parents=True)
        for test in (release / "tests/gate").glob("test_pdh*.py"):
            shutil.copy(test, root / "tests/gate" / test.name)
        if old_sentences:
            guide = root / "pdh" / GUIDE
            text = guide.read_text(encoding="utf-8")
            guide.write_text(text.replace(NEW[0], OLD[0]).replace(NEW[1], OLD[1]), encoding="utf-8")
        return root

    def run_skill_test(self, root):
        return subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests/gate",
                               "-p", "test_pdh_status.py", "-k", "test_skill_points_to_brief_rules"],
                              cwd=root, capture_output=True, text=True)

    def test_skill_test_passes_on_the_candidate_and_fails_with_the_old_sentences(self):
        release = self.release(CANDIDATE, "gate-release")
        new = self.run_skill_test(self.gate_root(release, False))
        self.assertEqual(new.returncode, 0, new.stdout + new.stderr)
        self.assertIn("Ran 1 test", new.stderr)
        old = self.run_skill_test(self.gate_root(release, True))
        self.assertNotEqual(old.returncode, 0, old.stdout + old.stderr)
        self.assertIn("Ran 1 test", old.stderr)

    # AC2
    def test_ac2_fresh_install_reads_only_the_new_sentences(self):
        release = self.release(CANDIDATE, "release")
        product = self.product("fresh")
        self.install(release, product)
        self.assert_reads(product, release, NEW)
        self.commit_all(product, "install")
        self.assertEqual(self.install(release, product, "--check"), "PDH already up to date\n")

    def test_ac2_update_from_the_agreed_main_reads_only_the_new_sentences(self):
        former = self.release(BEFORE, "former")
        product = self.product("update")
        self.install(former, product)
        self.assert_reads(product, former, OLD)
        self.commit_all(product, "install the former PDH")
        release = self.release(CANDIDATE, "release")
        self.assertIn(f"update\tpdh/{GUIDE}\n", self.install(release, product, "--check"))
        self.install(release, product)
        self.assert_reads(product, release, NEW)
        self.commit_all(product, "update PDH")
        self.assertEqual(self.install(release, product, "--check"), "PDH already up to date\n")


if __name__ == "__main__":
    unittest.main()
