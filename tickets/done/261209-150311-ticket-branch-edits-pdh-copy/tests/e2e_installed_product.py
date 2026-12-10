"""GitHub issue 195 の場面を、install.py で PDH を入れた使い捨ての製品と ./ticket.sh start の worktree で試す。

配布元（既定はこのファイルを含む checkout。環境変数 PDH_E2E_RELEASE で別の checkout を渡せる）の install.py で
製品に PDH を入れ、main で起票・合意し、start した枝で完了の承認の番まで記録をそろえる。そこから AC2 の4つの
書き換えを1つずつ commit し、記録を取り直してから ready・status・next を打つ。
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve()
RELEASE = Path(os.environ.get("PDH_E2E_RELEASE") or HERE.parents[3]).resolve()
CRITERION = "利用者が結果を確認できる"
CHECK = "pdh/checks/verify-checklist.sh"


def path_without_codex():
    return os.pathsep.join(d for d in os.environ["PATH"].split(os.pathsep)
                           if not os.access(os.path.join(d, "codex"), os.X_OK))


class InstalledProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="pdh-e2e-195-")
        cls.project = Path(cls.temporary.name).resolve() / "product"
        cls.project.mkdir()
        cls.env = {k: v for k, v in os.environ.items()
                   if k != "OPENAI_API_KEY" and not k.startswith(("PDH_", "_PDH_"))}
        cls.env.update(PATH=path_without_codex(), GIT_AUTHOR_NAME="PDH e2e", GIT_COMMITTER_NAME="PDH e2e",
                       GIT_AUTHOR_EMAIL="pdh@example.invalid", GIT_COMMITTER_EMAIL="pdh@example.invalid")
        run = cls.run_in
        run(cls.project, "git", "init", "-q", "-b", "main")
        run(cls.project, "git", "config", "commit.gpgsign", "false")
        (cls.project / "product-brief.md").write_text("# Brief\n\n- 使う人: 試験\n", encoding="utf-8")
        (cls.project / "app.txt").write_text("before\n", encoding="utf-8")
        suite = cls.project / "scripts/test-all.sh"
        suite.parent.mkdir()
        suite.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        suite.chmod(0o755)
        run(cls.project, "git", "add", "-A")
        run(cls.project, "git", "commit", "-qm", "product")
        run(cls.project, sys.executable, str(RELEASE / "install.py"), "--target", str(cls.project))
        run(cls.project, "git", "add", "-A")
        run(cls.project, "git", "commit", "-qm", "Install PDH")
        created = run(cls.project, "bash", "ticket.sh", "new", "e2e-195")
        cls.name = re.search(r"tickets/(\d{6}-\d{6}-e2e-195)", created).group(1)
        cls.work = f"tickets/{cls.name}"
        ticket = cls.project / cls.work
        (ticket / "scope.md").write_text(f"- {CRITERION}\n", encoding="utf-8")
        (ticket / "progress.md").write_text(
            f"- ac-check | {CRITERION} | app.txt | 表示できる\n"
            "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n", encoding="utf-8")
        run(cls.project, "git", "add", "-A")
        run(cls.project, "git", "commit", "-qm", "Agree on the scope")
        cls.agreed = run(cls.project, "git", "rev-parse", "HEAD").strip()
        with (ticket / "progress.md").open("a", encoding="utf-8") as progress:
            progress.write(f"- first-agreement | {cls.agreed} | Q1=1 この AC で進める\n")
        run(cls.project, "git", "add", "-A")
        run(cls.project, "git", "commit", "-qm", "Record the agreement")
        started = run(cls.project, "bash", "ticket.sh", "start", cls.name)
        cls.tree = Path(re.search(r"^WORKTREE:(.+)$", started, re.M).group(1))
        (cls.tree / "app.txt").write_text("after\n", encoding="utf-8")
        cls.commit("Change the product")
        cls.retake()
        cls.baseline = cls.head()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    @classmethod
    def run_in(cls, cwd, *args, check=True):
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=cls.env)
        if check and result.returncode:
            raise AssertionError(f"{args} failed ({result.returncode}): {result.stdout}{result.stderr}")
        return result if not check else result.stdout + result.stderr

    @classmethod
    def git(cls, *args):
        return cls.run_in(cls.tree, "git", *args)

    @classmethod
    def head(cls):
        return cls.git("rev-parse", "HEAD").strip()

    @classmethod
    def commit(cls, message):
        cls.git("add", "-A")
        cls.git("commit", "-qm", message)

    @classmethod
    def retake(cls):
        """Take every record again on the present version, as a PM would after a change."""
        ticket = cls.tree / cls.work
        candidate = cls.head()
        (ticket / "evidence.md").write_text(
            f"- {CRITERION} | {candidate} | 一覧に期待した結果が表示された\n\n"
            f"## counterexample\n- ok | {candidate} | 一覧を再読込した | 結果が残った | 継続\n\n"
            f"## diff-review\n- ok | {candidate} | 合意からの差分全体 | 指摘なし | 継続\n", encoding="utf-8")
        (ticket / "checklist.md").write_text("- [x] 一覧を開き、結果の名前を照合する。\n  basis: 名前が一致した。\n",
                                             encoding="utf-8")
        (ticket / "tests").mkdir(exist_ok=True)
        (ticket / "tests/coverage.tsv").write_text(f"ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\tlist-view\n",
                                                   encoding="utf-8")
        cls.commit("Record the observations")
        cls.run_in(cls.tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "observe", cls.work, "list-view",
                   "一覧を開いて結果の名前を照合した")
        cls.run_in(cls.tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "bind", cls.work)
        cls.commit("Bind the observation")
        (ticket / "suite-pass").write_text(cls.head() + "\n", encoding="utf-8")
        cls.commit("Record the suite")

    def pdh(self, *args):
        return self.run_in(self.tree, sys.executable, "-B", "pdh/scripts/pdh.py", *args, check=False)

    def status_line(self):
        result = self.pdh("status", "--ticket-dir", self.work)
        return result.stdout.splitlines()[0], result.stdout + result.stderr

    def setUp(self):
        self.git("reset", "-q", "--hard", self.baseline)

    def workers(self):
        path = self.tree / self.work / "workers.json"
        return path.read_text(encoding="utf-8") if path.exists() else None

    def test_baseline_reaches_the_approval_turn(self):
        ready = self.pdh("ready", self.work, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        line, output = self.status_line()
        self.assertIn("step=PDH-close-ticket", line, output)

    def assert_blocked(self, label, mutate, paths):
        mutate()
        self.commit(f"Ticket branch: {label}")
        self.retake()
        ready = self.pdh("ready", self.work, self.agreed)
        message = ready.stdout + ready.stderr
        with self.subTest(label=label, command="ready"):
            self.assertNotEqual(ready.returncode, 0, message)
            self.assertIn("チケットの枝で PDH が入れたパスが変わった", ready.stderr)
            for path in paths:
                self.assertIn(path, ready.stderr)
            self.assertIn("git merge main", ready.stderr)
        line, output = self.status_line()
        with self.subTest(label=label, command="status"):
            self.assertIn("waiting=agent", line, output)
            self.assertNotIn("PDH-close-ticket", line, output)
            self.assertIn("チケットの枝で PDH が入れたパスが変わった", output)
        before = self.workers()
        nxt = self.pdh("next", "--ticket-dir", self.work)
        with self.subTest(label=label, command="next"):
            self.assertIn("waiting=agent", nxt.stdout.splitlines()[0], nxt.stdout + nxt.stderr)
            self.assertIn("チケットの枝で PDH が入れたパスが変わった", nxt.stdout)
            self.assertEqual(self.workers(), before, nxt.stdout)

    def test_loosened_check(self):
        def mutate():
            path = self.tree / CHECK
            head = path.read_text(encoding="utf-8").splitlines()[:3]
            path.write_text("\n".join(head + ["exit 0"]) + "\n", encoding="utf-8")
        self.assert_blocked("loosen verify-checklist.sh", mutate, [CHECK])

    def test_deleted_check(self):
        lock = json.loads((self.tree / ".pdh-install.lock").read_text(encoding="utf-8"))
        self.assertIn(CHECK, lock["files"])
        self.assert_blocked("delete a listed check", lambda: (self.tree / CHECK).unlink(), [CHECK])

    def test_comment_in_status(self):
        def mutate():
            path = self.tree / "pdh/scripts/pdh_status.py"
            path.write_text(path.read_text(encoding="utf-8") + "# edited on the ticket branch\n", encoding="utf-8")
        self.assert_blocked("comment in pdh_status.py", mutate, ["pdh/scripts/pdh_status.py"])

    def test_lock_digest(self):
        def mutate():
            path = self.tree / ".pdh-install.lock"
            lock = json.loads(path.read_text(encoding="utf-8"))
            lock["files"][CHECK]["sha256"] = "0" * 64
            path.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self.assert_blocked("rewrite a digest in the lock", mutate, [".pdh-install.lock"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
