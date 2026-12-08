"""1・2つ目の AC を、利用者と同じ入口（この checkout の install.py）で入れた製品で見る。

製品の設定とほかの hook を入れて commit した使い捨ての製品に導入し、`.claude/settings.json` と `.codex/hooks.json` を読む。
登録された command を、製品の checkout の `tickets/` と、その製品の linked worktree（`./ticket.sh start` が作るのと同じ
`git worktree add`）の `tickets/` で動かす。codex は PATH から外し、`OPENAI_API_KEY` は渡さない。repo のルートで回す。
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RELEASE = Path.cwd().resolve()
SCRIPT = "pdh/scripts/pdh-compact-hook.sh"
OWN = {
    "model": "sonnet",
    "hooks": {
        "Stop": [{"hooks": [{"type": "command", "command": "bash scripts/notify.sh"}]}],
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "bash scripts/guard.sh"}]}],
    },
}


def environment(**extra):
    keep = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d and not os.path.exists(os.path.join(d, "codex"))]
    env = {key: value for key, value in os.environ.items()
           if key not in ("OPENAI_API_KEY", "PDH_WORKER", "PDH_STOP_HOOK")}
    return {**env, "PATH": os.pathsep.join(keep), **extra}


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


class InstalledHookTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.product = Path(self.scratch.name).resolve() / "product"
        self.product.mkdir()
        git(self.product, "init", "-q", "--initial-branch=main")
        git(self.product, "config", "user.name", "Fixture")
        git(self.product, "config", "user.email", "fixture@example.test")
        header = (RELEASE / "scripts/test-all.sh").read_text(encoding="utf-8").splitlines()[1]
        files = {
            "product-brief.md": "# product\n",
            "tickets/README.md": "tickets\n",
            "scripts/test-all.sh": "#!/usr/bin/env bash\n" + header.replace("../scripts", "../pdh/scripts") + "\nexit 0\n",
            ".claude/settings.json": json.dumps(OWN, indent=2) + "\n",
        }
        for name, text in files.items():
            (self.product / name).parent.mkdir(parents=True, exist_ok=True)
            (self.product / name).write_text(text, encoding="utf-8")
        (self.product / "scripts/test-all.sh").chmod(0o755)
        self.commit("product")

    def commit(self, message):
        git(self.product, "add", "-A")
        git(self.product, "commit", "-q", "-m", message)

    def install(self, *flags):
        return subprocess.run([sys.executable, str(RELEASE / "install.py"), "--target", str(self.product), *flags],
                              cwd=self.product, capture_output=True, text=True, env=environment())

    def run_hook(self, command, cwd, **extra):
        return subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True, env=environment(**extra),
                              input=json.dumps({"hook_event_name": "SessionStart", "source": "compact"}))

    def test_installed_product_and_its_worktree_get_the_notice(self):
        first = self.install()
        self.assertEqual(first.returncode, 0, first.stderr)
        settings = json.loads((self.product / ".claude/settings.json").read_text(encoding="utf-8"))
        # 製品の設定とほかの hook は残る。
        self.assertEqual(settings["model"], "sonnet")
        self.assertEqual(settings["hooks"]["Stop"][0], OWN["hooks"]["Stop"][0])
        self.assertEqual(settings["hooks"]["PreToolUse"], OWN["hooks"]["PreToolUse"])
        groups = settings["hooks"]["SessionStart"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["matcher"], "compact")
        (handler,) = groups[0]["hooks"]
        self.assertIn(SCRIPT, handler["command"])
        codex = json.loads((self.product / ".codex/hooks.json").read_text(encoding="utf-8"))
        self.assertNotIn("SessionStart", codex["hooks"])
        self.commit("install PDH")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        again = self.install()
        self.assertEqual(again.stdout, "PDH already up to date\n", again.stderr)
        self.assertEqual(len(json.loads((self.product / ".claude/settings.json").read_text())["hooks"]["SessionStart"]), 1)

        command = handler["command"]
        notice = self.run_hook(command, self.product / "tickets")
        self.assertEqual((notice.returncode, notice.stderr), (0, ""))
        for part in ("付け直されないことがある", "PDH のチケットを進めていて", "pdh/skills/pdh/SKILL.md",
                     "python3 pdh/scripts/pdh.py status"):
            self.assertIn(part, notice.stdout)
        worktree = self.product.parent / "product.worktrees" / "ticket"
        git(self.product, "worktree", "add", "-q", "-b", "features/ticket", str(worktree))
        for extra in ({}, {"PDH_STOP_HOOK": "off"}):
            with self.subTest(where="worktree", **extra):
                result = self.run_hook(command, worktree / "tickets", **extra)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, notice.stdout, ""))
        for cwd in (self.product / "tickets", worktree / "tickets"):
            with self.subTest(where=cwd.parent.name, worker=True):
                result = self.run_hook(command, cwd, PDH_WORKER="ac-read-1")
                self.assertEqual((result.returncode, result.stdout), (0, ""))
        # PDH を入れていない git の repo では何も出さない。
        bare = self.product.parent / "bare"
        bare.mkdir()
        git(bare, "init", "-q")
        result = self.run_hook(command, bare)
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        # 反例の読み手 review-1 の場面: 製品の checkout の git submodule の中でも、製品のルートの hook を使う。
        (bare / "src").mkdir()
        (bare / "src/a.txt").write_text("a\n", encoding="utf-8")
        git(bare, "add", "-A")
        git(bare, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "commit", "-q", "-m", "lib")
        git(self.product, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(bare), "vendor/lib")
        self.commit("submodule")
        for where in ("vendor/lib", "vendor/lib/src"):
            with self.subTest(where=where):
                result = self.run_hook(command, self.product / where)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, notice.stdout, ""))


if __name__ == "__main__":
    unittest.main()
