"""Exercise ticket.sh close while another ticket has a worker record."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"],
                                   cwd=Path(__file__).resolve().parent, text=True).strip())
BASELINE = "b1ac9c86"
TICKET = "261125-120000-pdh-close"
WORK = Path("tickets") / TICKET
OTHER = "261125-120001-pdh-reader"
OTHER_WORK = Path("tickets") / OTHER
RECORD = OTHER_WORK / "workers.json"
CRITERION = "利用者が結果を確認できる"


class ParallelClose(TestCase):
    def run_command(self, cwd, *args, success=True, env=None):
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0 if success else 1, output)
        return output

    def write(self, cwd, path, contents):
        file = cwd / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(contents, encoding="utf-8")

    def commit(self, cwd, message):
        self.run_command(cwd, "git", "add", ".")
        self.run_command(cwd, "git", "commit", "-qm", message)
        return self.run_command(cwd, "git", "rev-parse", "HEAD").strip()

    def make_base(self, temporary, baseline):
        base = Path(temporary) / "base"
        base.mkdir()
        self.run_command(base, "git", "init", "-qb", "main")
        self.run_command(base, "git", "config", "user.name", "PDH Test")
        self.run_command(base, "git", "config", "user.email", "pdh@example.invalid")
        self.run_command(base, "git", "config", "commit.gpgsign", "false")
        self.write(base, "product-brief.md", "# Brief\n")
        self.write(base, "scripts/test-all.sh", "#!/usr/bin/env bash\nexit 0\n")
        self.run_command(base, sys.executable, "-B", str(ROOT / "install.py"), "--target", str(base))
        if baseline:
            for script in (base / "pdh/scripts").iterdir():
                if script.is_file():
                    source = subprocess.check_output(
                        ["git", "show", f"{BASELINE}:scripts/{script.name}"], cwd=ROOT
                    )
                    script.write_bytes(source)
        self.assertIn("worktree_mode: true", (base / ".ticket-config.yaml").read_text(encoding="utf-8"))
        self.commit(base, "Install PDH in a disposable product")
        return base

    def check_record(self, base, previous, state, baseline):
        status = self.run_command(base, "git", "status", "--porcelain").strip()
        head = self.run_command(base, "git", "rev-parse", "HEAD").strip()
        if baseline:
            self.assertEqual(status, f"?? {RECORD}")
            self.assertEqual(head, previous)
        else:
            self.assertEqual(status, "")
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD^").strip(), previous)
            self.assertEqual(self.run_command(base, "git", "diff", "--name-only", "HEAD^", "HEAD").strip(), str(RECORD))
            subject = self.run_command(base, "git", "log", "-1", "--format=%s").strip()
            self.assertTrue(subject.startswith(f"[{OTHER}] "), subject)
            self.assertIn("ac-read-1", subject)
        workers = json.loads((base / RECORD).read_text(encoding="utf-8"))["workers"]
        self.assertEqual([(worker["name"], worker["state"]) for worker in workers], [("ac-read-1", state)])
        return head, workers[0]

    def prepare_ticket_a(self, base, pdh):
        self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
        self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
        progress = (f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                    "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
        self.write(base, WORK / "progress.md", progress)
        agreed = self.commit(base, "Agree on ticket A's scope")
        progress += f"- first-agreement | {agreed} | Q1=1 この AC で進める\n"
        self.write(base, WORK / "progress.md", progress)
        self.commit(base, "Record the agreement")
        self.run_command(base, "./ticket.sh", "start", TICKET)
        worktrees = self.run_command(base, "git", "worktree", "list", "--porcelain").splitlines()
        _, tree = [Path(line.removeprefix("worktree ")) for line in worktrees if line.startswith("worktree ")]

        self.write(tree, "app.txt", "結果が表示された\n")
        revision = self.commit(tree, "Implement ticket A")
        coverage = (sys.executable, "-B", "pdh/scripts/pdh_coverage.py")
        self.run_command(tree, *coverage, "observe", str(WORK), "一覧の表示", "結果が表示された")
        self.write(tree, WORK / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
        self.commit(tree, "Map the observation")
        self.run_command(tree, *coverage, "bind", str(WORK))
        self.write(tree, WORK / "checklist.md", "- [x] 結果を確認する。\n  basis: 結果が表示された。\n")
        self.write(tree, WORK / "evidence.md", f"- {CRITERION} | {revision} | 結果が表示された\n"
                   f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                   f"\n## diff-review\n- ok | {revision} | 差分全体 | 指摘なし | 継続\n")
        tested = self.commit(tree, "Record observations")
        self.write(tree, WORK / "suite-pass", tested + "\n")
        candidate = self.commit(tree, "Record the fixture suite result")
        self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q2=1 閉じてよい\n")
        self.commit(tree, "Approve ticket A")
        self.run_command(tree, *pdh, "ready", str(WORK), agreed)
        return tree

    def verify(self, temporary, baseline):
        base = self.make_base(temporary, baseline)
        pdh = (sys.executable, "-B", "pdh/scripts/pdh.py")
        tree = self.prepare_ticket_a(base, pdh)
        self.run_command(base, "./ticket.sh", "new", "pdh-reader", "--created-at", "261125-120001")
        self.write(base, OTHER_WORK / "scope.md", f"- {CRITERION}\n")
        self.write(base, OTHER_WORK / "progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n")
        checked = self.commit(base, "Check ticket B's AC before start")
        self.assertEqual(self.run_command(base, "git", "status", "--porcelain"), "")

        fake = Path(temporary) / "bin/claude"
        self.write(fake.parent, fake.name, """#!/bin/bash
cat >/dev/null
for ((i = 0; i < 200; i++)); do
    if [[ -f "$PDH_CLOSE_TEST_RELEASE" ]]; then
        printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"確認した"}'
        exit 0
    fi
    sleep 0.05
done
exit 1
""")
        fake.chmod(0o755)
        release = fake.parent / "release"
        env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "PDH_WORKER": "",
               "PDH_NEXT_EARLY_SECONDS": "0", "PDH_CLOSE_TEST_RELEASE": str(release)}
        try:
            started = subprocess.run([*pdh, "next", "--ticket-dir", str(OTHER_WORK), "--pm-engine", "claude"],
                                     cwd=base, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(started.returncode, 11, started.stdout + started.stderr)
            self.assertIn("did=started-worker waiting=worker", started.stdout.splitlines()[0])
            launch, worker = self.check_record(base, checked, "RUNNING", baseline)
            self.assertFalse((base / worker["dir"] / "rc.txt").exists())
        finally:
            release.touch()
        waited = self.run_command(base, *pdh, "worker", "wait", "ac-read-1", "--ticket-dir", str(OTHER_WORK),
                                  "--seconds", "15", env=env)
        self.assertTrue(waited.startswith("DONE name=ac-read-1 "), waited)
        self.check_record(base, launch, "DONE", baseline)

        closed = self.run_command(tree, "./ticket.sh", "close", success=not baseline)
        if baseline:
            self.assertIn("Main repo has uncommitted changes", closed)
            print(f"{BASELINE}: workers.json stayed untracked and ticket A close exited 1")
        else:
            self.assertTrue((base / "tickets/done" / TICKET / "ticket.md").is_file())
            self.assertEqual(self.run_command(base, "git", "status", "--porcelain"), "")
            print("Current scripts: both worker records were committed separately and ticket A close exited 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help=f"use the scripts from {BASELINE}")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="pdh-parallel-close-") as temporary:
        ParallelClose().verify(temporary, args.baseline)
