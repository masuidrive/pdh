"""Verify the legacy approval and update paths using local Git repositories."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RELEASE = Path(subprocess.check_output(
    ["git", "rev-parse", "--show-toplevel"], cwd=Path(__file__).resolve().parent, text=True,
).strip())
FORMER = "16041fa363a83c6c12d9efd951bd63b454cc4be4"  # 初回合意が指す配布元の版
REFERENCES = r"github-bot|coding-bot|coding_bot|github_bot|pdh-hooks|pr-merge|ROBOT[.]md"
REMOVED = (
    "github-bot/",
    "tools/check-github-bot.sh",
    "tools/smoke-github-bot.sh",
    "tools/test-bot-attachments.sh",
    "tests/scripts/coding_bot_",
    "tests/scripts/pdh_hooks_",
)


def run(cwd, *args, expected=0):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if result.returncode != expected:
        raise AssertionError(f"{args}: expected exit {expected}, got {result.returncode}\n"
                             f"{result.stdout}{result.stderr}")
    return result.stdout


def snapshot(project, *paths):
    files = run(project, "git", "ls-files", "-z", "--", *paths).split("\0")[:-1]
    return {name: hashlib.sha256((project / name).read_bytes()).hexdigest() for name in files}


class RemovalTest(unittest.TestCase):
    def test_old_names_appear_only_in_the_migration_section(self):
        matches = run(RELEASE, "git", "grep", "-n", "-i", "-E", REFERENCES, "--",
                      ".", ":!tickets", ":!pdh", ":!.pdh-install.lock")
        install = (RELEASE / "INSTALL.md").read_text().splitlines()
        start = install.index("## 既知の移行手順")
        end = next(i for i in range(start + 1, len(install)) if install[i].startswith("## "))
        for match in matches.splitlines():
            with self.subTest(match=match):
                file, line, _ = match.split(":", 2)
                self.assertEqual(file, "INSTALL.md")
                self.assertTrue(start + 1 < int(line) <= end, match)
        for directory, prefix in ((".", "github-bot"), ("tools", "check-github-bot.sh"),
                                  ("tools", "smoke-github-bot.sh"), ("tools", "test-bot-attachments.sh"),
                                  ("tests/scripts", "coding_bot_*"), ("tests/scripts", "pdh_hooks_*")):
            self.assertEqual(list((RELEASE / directory).glob(prefix)), [])

    def approval(self, gate, installed, *, former):
        # Reuse the gate fixture to reach the approval turn without any engine or real suite.
        fixture = gate.Fixture()
        try:
            with patch.object(gate, "ROOT", installed):
                fixture.setUp()
                fixture.build("approval")
            guidance = run(fixture.repo, sys.executable, "-B", "pdh/scripts/pdh.py", "next", expected=10)
            self.assertIn("step=PDH-close-ticket", guidance.splitlines()[0])
            if former:
                self.assertIn("GitHub の bot の `pr-merge` の PR の本文", guidance)
            else:
                self.assertIn("request open", guidance)
                self.assertNotIn("GitHub の bot", guidance)
                self.assertNotIn("pr-merge", guidance)

            progress = f"{gate.WORK}/progress.md"
            approved = fixture.git("rev-parse", "HEAD")
            fixture.write(progress, f"- approval | {approved} | この版を承認する\n"
                          "- approval | pr-merge | 旧版の記録\n", append=True)
            fixture.commit("Record the latest approval")
            code, lines, output = fixture.status()
            self.assertEqual(code, 0, output)
            self.assertIn("step=PDH-close-ticket waiting=agent", lines[0])
            if former:
                self.assertIn("note: 完了承認は `pr-merge` と記録されている", output)
                self.assertIn("next: ./ticket.sh close", lines)
            else:
                self.assertIn("完全な commit SHA であること（今の値: pr-merge）", output)
                self.assertIn("人が承認した版の完全な commit SHA を書いて commit", output)
                self.assertNotIn("note: 完了承認は", output)
                self.assertNotIn("next: ./ticket.sh close", lines)

            fixture.write(progress, f"- approval | {approved} | この版を承認する\n", append=True)
            fixture.commit("Use the approved revision")
            code, lines, output = fixture.status()
            self.assertEqual(code, 0, output)
            self.assertIn("next: ./ticket.sh close", lines, output)

            fixture.write(progress, "- 完了承認 | PR の Merge で受ける | 旧版の記録\n", append=True)
            run(fixture.repo, sys.executable, "-B", "pdh/scripts/pdh.py", "relabel")
            value = "pr-merge" if former else "PR の Merge で受ける"
            self.assertEqual((fixture.repo / progress).read_text().splitlines()[-1],
                             f"- approval | {value} | 旧版の記録")
        finally:
            fixture.doCleanups()

    def test_install_update_removes_only_the_distributed_copies(self):
        with tempfile.TemporaryDirectory(prefix="pdh-removal-") as temporary:
            work = Path(temporary)
            old, product = work / "former", work / "product"
            # Import the reusable fixture in the same layout as test-shared-gate.sh.
            layout = work / "gate"
            sources = layout / "tests/gate"
            shutil.copytree(RELEASE / "tests/gate", sources)
            (layout / "pdh").symlink_to(RELEASE, target_is_directory=True)
            with patch.object(sys, "path", [str(sources), *sys.path]):
                import test_pdh_status as gate

            run(work, "git", "clone", "-q", "--shared", "--no-checkout", str(RELEASE), str(old))
            run(old, "git", "checkout", "-q", "--detach", FORMER)
            product.mkdir()
            run(product, "git", "init", "-q", "-b", "main")
            run(product, "git", "config", "user.name", "PDH Test")
            run(product, "git", "config", "user.email", "pdh@example.invalid")
            run(product, "git", "config", "commit.gpgsign", "false")
            run(product, "git", "commit", "-qm", "Create a product", "--allow-empty")
            run(work, sys.executable, "-B", str(old / "install.py"), "--target", str(product))

            retired = []
            tracked = run(old, "git", "ls-files", "-z").split("\0")[:-1]
            for path in REMOVED:
                copies = [f"pdh/{name}" for name in tracked if name.startswith(path)]
                self.assertTrue(copies, path)
                retired.extend(copies)
            for name in retired:
                self.assertTrue((product / name).is_file(), name)
            self.approval(gate, product, former=True)

            guard = product / ".github/coding-bot/runner.sh"
            guard.parent.mkdir(parents=True)
            guard.write_text("# A product-owned runner\n")
            workflow = product / ".github/workflows/coding-bot.yml"
            workflow.parent.mkdir(parents=True)
            workflow.write_text("name: Product workflow\n")
            config = product / ".ticket-config.yaml"
            with config.open("ab") as stream:
                stream.write(b"\ngithub_bot:\n  close: pr-merge\n")
            (product / "product-brief.md").write_text("# Product Brief\n\n製品の目的。\n")
            run(product, "./ticket.sh", "new", "keep-working", "--created-at", "261212-120000")
            run(product, "git", "add", ".")
            run(product, "git", "commit", "-qm", "Install the former release and set up the product")
            run(product, "./ticket.sh", "start", "261212-120000-keep-working", "--no-worktree", "--no-post-start")
            ticket = "tickets/261212-120000-keep-working"
            (product / ticket / "progress.md").write_text("- approval | pr-merge | 旧版の記録\n")
            run(product, "git", "add", ".")
            run(product, "git", "commit", "-qm", "Keep product files and an in-progress ticket")
            preserved = (".github", ".ticket-config.yaml", "product-brief.md", ticket)
            before = snapshot(product, *preserved)
            for name in (guard, workflow, config, product / "product-brief.md", product / ticket / "progress.md"):
                self.assertIn(name.relative_to(product).as_posix(), before)

            install = (sys.executable, "-B", str(RELEASE / "install.py"), "--target", str(product))
            run(work, *install)
            for name in retired:
                self.assertFalse(os.path.lexists(product / name), name)
            self.assertEqual(snapshot(product, *preserved), before)
            run(product, "git", "add", ".")
            run(product, "git", "commit", "-qm", "Update PDH")
            self.assertEqual(run(work, *install, "--check"), "PDH already up to date\n")
            self.approval(gate, product, former=False)
            self.assertFalse((product / "pdh/github-bot").exists(),
                             "Update left the former distribution directory behind")
