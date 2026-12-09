"""GitHub issue 183 の場面を、本物の `pdh.py status` と `ticket.sh` の worktree がある使い捨ての製品で確かめる。

製品はこの checkout の HEAD を `git archive` で写して作る。製品の `pdh/` は入れ替えの前の配布物なので、
直したあとの hook（この checkout の `scripts/pdh-stop-hook.py`）を製品の `pdh/scripts/` に別名で置き、
直す前の hook（製品の `pdh/scripts/pdh-stop-hook.py`）と同じ入力で比べる。
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
X = "261111-052237-recommended-models-lost-update"
OTHER = "261201-090000-other-work"
A = "261208-120000-closed-earlier"  # 閉じたチケット: 候補に無い
OUTSIDE = "/tmp/scratch/clone"  # 製品でもその worktree でもない。無くてよい


def run(*command, cwd, **kwargs):
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True, **kwargs)


def bash(command):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}}


def write(path):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {"file_path": path}}]}}


def codex(command, workdir):
    return {"type": "response_item", "payload": {"type": "function_call", "name": "exec_command",
                                                 "arguments": json.dumps({"cmd": command, "workdir": workdir})}}


class RealProductTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(cls.scratch.name))
        cls.product = base / "product"
        cls.product.mkdir()
        archive = subprocess.run(["git", "archive", "HEAD"], cwd=ROOT, check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x"], cwd=cls.product, input=archive, check=True)
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        cls.env = {**os.environ, **env}
        cls.env.pop("PDH_WORKER", None)
        cls.env.pop("PDH_STOP_HOOK", None)
        run("git", "init", "-q", "-b", "main", cwd=cls.product)
        run("git", "add", "-A", cwd=cls.product)
        run("git", "commit", "-qm", "product", cwd=cls.product, env=cls.env)
        for name in (X, OTHER):
            stamp, slug = name[:13], name[14:]
            run("./ticket.sh", "new", slug, "--created-at", stamp, cwd=cls.product, env=cls.env)
        run("git", "add", "tickets", cwd=cls.product)
        run("git", "commit", "-qm", "tickets", cwd=cls.product, env=cls.env)
        for name in (X, OTHER):
            run("./ticket.sh", "start", name, cwd=cls.product, env=cls.env)
        cls.worktree = base / "product.worktrees" / X
        assert cls.worktree.is_dir(), cls.worktree
        cls.old = cls.product / "pdh/scripts/pdh-stop-hook.py"
        cls.new = cls.product / "pdh/scripts/pdh-stop-hook-183.py"
        shutil.copyfile(ROOT / "scripts/pdh-stop-hook.py", cls.new)
        cls.temp = base / "temp"
        cls.temp.mkdir()
        cls.count = 0

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def stop(self, hook, *entries, cwd=None):
        """The hook's reason, or None when it prints nothing."""
        type(self).count += 1
        transcript = self.temp / f"t{self.count}.jsonl"
        transcript.write_text("".join(json.dumps(entry) + "\n" for entry in entries))
        event = {"session_id": f"s{self.count}", "transcript_path": str(transcript), "cwd": str(cwd or self.product),
                 "hook_event_name": "Stop", "stop_hook_active": False, "last_assistant_message": "終わりました。"}
        result = subprocess.run([sys.executable, str(hook)], input=json.dumps(event), capture_output=True, text=True,
                                cwd=self.product, env={**self.env, "TMPDIR": str(self.temp)})
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return json.loads(result.stdout)["reason"] if result.stdout.strip() else None

    def test_status_has_several_candidates(self):
        result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "status"], cwd=self.product, capture_output=True, text=True)
        self.assertEqual(result.returncode, 13, result.stdout)
        self.assertIn(f"candidate: tickets/{X} worktree=", result.stdout)

    def assert_examines_x(self, reason):
        self.assertIsNotNone(reason)
        self.assertIn(f"pdh-status: ticket={X} ", reason)
        self.assertIn("1/3", reason)

    def test_issue_reproduction_is_not_held(self):
        # C2: issue 183 の «再現» の2通りと、Codex の workdir の形。
        for entries in ((bash(f"cd {OUTSIDE} && python3 pdh/scripts/pdh.py status --ticket-dir tickets/{X}"),),
                        (bash(f"cd {OUTSIDE} && echo x >> tickets/{X}/progress.md && ./ticket.sh start {X}"),),
                        (codex(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{X}", OUTSIDE),)):
            with self.subTest(entries=entries):
                self.assert_examines_x(self.stop(self.old, *entries))  # 直す前は X を調べて止めた
                self.assertIsNone(self.stop(self.new, *entries))

    def test_closing_another_ticket_after_touching_x_outside_is_not_held(self):
        # C3: issue 183 の «何が起きたか» の、自分のチケットを閉じたあとの終了。
        entries = (bash(f"cd {OUTSIDE} && echo x >> tickets/{X}/progress.md && ./ticket.sh start {X}"),
                   bash(f"./ticket.sh start {A}"), bash(f"python3 pdh/scripts/pdh.py next --ticket-dir tickets/{A}"),
                   bash(f"cd {self.product.parent}/product.worktrees/{A} && ./ticket.sh close"))
        self.assert_examines_x(self.stop(self.old, *entries))
        self.assertIsNone(self.stop(self.new, *entries))

    def test_x_touched_inside_is_examined_as_before(self):
        # C4: 製品の checkout か worktree で触ったときは、今までどおり X を調べて止める。
        status = bash("python3 pdh/scripts/pdh.py status")
        for entries in ((bash(f"cd {self.worktree} && python3 pdh/scripts/pdh.py next"),),
                        (bash(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{X}"),),
                        (status, write(f"{self.product}/tickets/{X}/progress.md")),
                        (bash(f"cd {OUTSIDE} && ./ticket.sh start {X}"), bash(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{X}"))):
            with self.subTest(entries=entries):
                self.assert_examines_x(self.stop(self.old, *entries))
                self.assert_examines_x(self.stop(self.new, *entries))
        # 会話の cwd を /tmp の symlink の側で渡しても同じ（macOS では /tmp は /private/tmp）。
        if str(self.product).startswith("/private/"):
            other_side = Path(str(self.product)[len("/private"):])
            if other_side.is_dir():
                entries = (bash(f"cd {str(self.worktree)[len('/private'):]} && python3 pdh/scripts/pdh.py next"),)
                self.assert_examines_x(self.stop(self.new, *entries, cwd=other_side))

    def test_session_that_touched_nothing_inside_is_asked_once(self):
        # C5: 製品の中で status を実行し、触ったチケットが無い会話は、1回だけ「決められません」で止める。
        entries = (bash("python3 pdh/scripts/pdh.py status"), write(f"{OUTSIDE}/tickets/{X}/progress.md"))
        self.assertIn("決められません", self.stop(self.new, *entries) or "")
        self.assertIn(f"pdh-status: ticket={X} ", self.stop(self.old, *entries) or "")


if __name__ == "__main__":
    unittest.main()
