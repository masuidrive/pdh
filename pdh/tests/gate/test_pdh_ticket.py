import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_pdh import ALTERNATIVES, COUNT_SUITE, SUITE_HEADER
from test_pdh_worker import CLAUDE, stop_unended_workers


ROOT = Path(__file__).resolve().parents[2]
TICKET = "261125-120000-pdh-close"
WORK = Path("tickets") / TICKET
CRITERION = "利用者が結果を確認できる"


class TicketIntegrationTest(unittest.TestCase):
    def run_command(self, cwd, *args, success=True, env=None):
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False, env=env)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0 if success else 1, output)
        return output

    def write(self, cwd, path, text):
        target = cwd / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def commit(self, cwd, message):
        self.run_command(cwd, "git", "add", ".")
        self.run_command(cwd, "git", "commit", "-qm", message)
        return self.run_command(cwd, "git", "rev-parse", "HEAD").strip()

    def status(self, cwd, command="status"):
        result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", command], cwd=cwd, capture_output=True,
                                text=True, check=False)
        return result.returncode, result.stdout

    def make_base(self, temporary):
        base = Path(temporary) / "base"
        base.mkdir()
        config = (ROOT / ".ticket-config.yaml").read_text(encoding="utf-8")
        base_branch = re.search(r'^default_branch: "([^"]+)"$', config, re.M)[1]
        self.run_command(base, "git", "init", "-qb", base_branch)
        self.run_command(base, "git", "config", "user.name", "PDH Test")
        self.run_command(base, "git", "config", "user.email", "pdh@example.invalid")
        self.run_command(base, "git", "config", "commit.gpgsign", "false")
        for name in ("ticket.sh", ".gitignore", "tickets/.gitignore", "pdh/scripts/pdh.py", "pdh/scripts/pdh_branch.py",
                     "pdh/scripts/pdh_relabel.py",
                     "pdh/scripts/pdh_status.py", "pdh/scripts/pdh_worker.py", "pdh/scripts/pdh_next.py", "pdh/scripts/pdh_request.py", "pdh/scripts/spawn-worker.sh",
                     "pdh/scripts/pdh-ticket-ready.sh", "pdh/scripts/pdh_coverage.py",
                     "pdh/scripts/pdh-prose.txt", "pdh/scripts/report-prompt.txt",
                     "pdh/scripts/check_ticket_name.py", "pdh/scripts/test-ticket-local.sh"):
            target = base / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        shutil.copytree(ROOT / "pdh/checks", base / "pdh/checks")
        # The product's own preparation shares the line with the status PDH shows after start.
        prepared = config.replace('post_start_command: "', 'post_start_command: "echo run >> .post-start; ')
        self.assertNotEqual(prepared, config)
        self.write(base, ".ticket-config.yaml", prepared)
        (base / "current_ticket").symlink_to((ROOT / "current_ticket").readlink())
        self.write(base, ".git/info/exclude", ".post-start\n")
        self.write(base, "product-brief.md", "# Brief\n")
        with (base / ".gitignore").open("a", encoding="utf-8") as ignore:
            ignore.write("/current-ticket\n/current-ticket.md\n/current-note.md\n")
        self.write(base, "scripts/test-all.sh", "#!/usr/bin/env bash\n" + SUITE_HEADER + "\n" + COUNT_SUITE)
        self.commit(base, "Set up isolated PDH")
        return base

    def start_with_copies(self, temporary, config, *options, files=(".env.local",)):
        base = self.make_base(temporary)
        with (base / ".ticket-config.yaml").open("a", encoding="utf-8") as output:
            output.write(config)
        self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
        self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
        agreed = self.commit(base, "File the ticket and configure copied files")
        for name in files:
            (base / name).touch()
        self.run_command(base, "./ticket.sh", "start", TICKET, *options)
        worktree = next(path.parent for path in Path(temporary).rglob(".post-start"))
        return base, worktree, agreed

    def test_ac_reader_output_survives_ticket_start(self):
        name = "ac-read-1"
        wait = ("worker", "wait", name, "--seconds", "15")
        for first_wait in ("ticket worktree", "base checkout", "before start"):
            with self.subTest(first_wait=first_wait), tempfile.TemporaryDirectory() as temporary:
                base = self.make_base(Path(temporary).resolve())
                self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
                self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
                self.write(base, WORK / "progress.md", f"- ac-check | {CRITERION} | 画面 | 表示できる\n" + ALTERNATIVES)
                self.commit(base, "Check the AC")
                fake = base.parent / "fake"
                release = fake / "release-reader"
                hold = 'while [ ! -f "$FAKE_DIR/release-reader" ]; do sleep 0.05; done\n'
                self.write(fake, "claude", CLAUDE.replace("\n", "\n" + hold, 1))
                (fake / "claude").chmod(0o755)
                env = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}", "FAKE_DIR": str(fake),
                       "FAKE_MODE": "ok", "FAKE_TICKET": "", "PDH_WORKER": "", "PDH_NEXT_EARLY_SECONDS": "0"}

                def pdh(cwd, code, *args):
                    result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", *args], cwd=cwd,
                                            env=env, text=True, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                    return result.stdout.splitlines()

                def check_result(cwd, path):
                    self.assertEqual((cwd / path).read_text(encoding="utf-8").strip(), "claude の結果")

                try:
                    launch = pdh(base, 11, "next", "--ticket-dir", str(WORK), "--pm-engine", "claude")
                    self.assertIn("did=started-worker", launch[0])
                    base_wait = (*wait, "--ticket-dir", str(WORK))
                    run = WORK / "tmp/workers" / name
                    self.assertFalse((base / run / "rc.txt").exists())
                    if first_wait == "before start":
                        release.touch()
                        self.assertTrue(pdh(base, 0, *base_wait)[0].startswith(f"DONE name={name} "))
                    started = self.run_command(base, "./ticket.sh", "start", TICKET, env=env)
                    worktree = next(path.parent for path in base.parent.rglob(".post-start"))
                    self.assertFalse((worktree / run).exists())
                    if first_wait != "before start":
                        status, = [line for line in started.splitlines() if line.startswith("pdh-status:")]
                        self.assertTrue(status.endswith(f"waiting=worker next=python3 pdh/scripts/pdh.py worker wait {name}"),
                                        started)
                        self.assertNotIn("は出力のディレクトリが無く", started)
                        release.touch()
                        waits = [(worktree, wait), (base, base_wait)]
                        if first_wait == "base checkout":
                            waits.reverse()
                    else:
                        waits = [(worktree, wait)]
                    for cwd, args in waits:
                        first = pdh(cwd, 0, *args)[0]
                        self.assertTrue(first.startswith(f"DONE name={name} "), first)
                        check_result(cwd, first.split(" result=", 1)[1])
                        reader, = json.loads((worktree / WORK / "workers.json").read_text(encoding="utf-8"))["workers"]
                        self.assertEqual((reader["name"], reader["state"], reader["exit_code"]), (name, "DONE", 0))
                        self.assertTrue(reader["ended_at"])
                    for command in ("status", "next"):
                        first, *lines = pdh(worktree, 0, command)
                        if command == "next":
                            self.assertIn("next=write-record", first)
                            self.assertNotIn("did=started-worker", first)
                        results = [line.split("結果は ", 1)[1].split("。", 1)[0]
                                   for line in lines if "結果は " in line and "result.md" in line]
                        self.assertTrue(results, "\n".join(lines))
                        for result in set(results):
                            check_result(worktree, result)
                    self.assertNotIn(str(run / ".tree"), self.run_command(base, "git", "worktree", "list", "--porcelain"))
                finally:
                    stop_unended_workers(base)
                    for marker in base.parent.rglob(".post-start"):
                        stop_unended_workers(marker.parent)

    def test_status_identifies_the_same_paths_that_ticket_start_copies(self):
        forms = (
            ("worktree_copy_files:\n- .env.local\n", {".env.local"}),
            ("worktree_copy_files:\n  - .env.local\n", {".env.local"}),
            ("worktree_copy_files:\n    - .env.local\n", {".env.local"}),
            ("worktree_copy_files: [.env.local, other.local]\n", {".env.local", "other.local"}),
            ("worktree_copy_files: [/.env.local]\n", {".env.local"}),
            ("worktree_copy_files:\n  - /.env.local\n", {".env.local"}),
            ("worktree_copy_files :\n  - .env.local\n", {".env.local"}),
            ('worktree_copy_files:\n  - ".env.local"\n', set()),
            ("worktree_copy_files:\n  - '.env.local'\n", set()),
            ("worktree_copy_files:\n  - .env.local # comment\n", set()),
        )
        files = {".env.local", "other.local"}
        for config, expected in forms:
            with self.subTest(config=config), tempfile.TemporaryDirectory() as temporary:
                base, worktree, _ = self.start_with_copies(temporary, config, files=files)
                copied = {name for name in files if (worktree / name).is_file()}
                self.assertEqual(copied, expected)
                for root in (base, worktree):
                    for command in ("status", "next"):
                        code, output = self.status(root, command)
                        identified = {name for name in files if f"'{name}'" in output and "Git に無視させる" in output}
                        self.assertEqual(identified, copied, output)
                        if copied:
                            self.assertEqual(code, 0, output)
                            self.assertIn("waiting=agent", output.splitlines()[0])
                if len(copied) == 2:
                    (worktree / "current-ticket").unlink()
                    for command in ("status", "next"):
                        code, output = self.status(worktree, command)
                        self.assertEqual(code, 0, output)
                        self.assertIn("waiting=agent", output.splitlines()[0])
                        self.assertIn("Git に無視させる", output)
                        for name in copied:
                            self.assertIn(name, output)

    def test_constraint_product_rules_with_front_matter_is_listed_as_a_ticket(self):
        """制約: 1行目が --- の依頼者の決まりはチケットの一覧に出る。"""
        with tempfile.TemporaryDirectory() as temporary:
            base = self.make_base(temporary)
            rules = "tickets/product-rules.md"
            self.write(base, rules, "---\ntitle: 依頼者の決まり\n---\n\n# 依頼者の決まり\n")
            self.commit(base, "Add product rules with front matter")
            output = self.run_command(base, "./ticket.sh", "list")
            self.assertIn(rules, output)

            self.write(base, rules, "# 依頼者の決まり\n")
            self.commit(base, "Start product rules with a heading")
            output = self.run_command(base, "./ticket.sh", "list")
            self.assertNotIn(rules, output)

    def test_constraint_copy_file_argument_is_not_in_the_configured_list(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, worktree, agreed = self.start_with_copies(temporary, "", "--copy-file", ".env.local")
            self.assertTrue((worktree / ".env.local").is_file())
            output = self.run_command(worktree, sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed,
                                      success=False)
            self.assertIn("uncommitted paths must be committed before validation: '.env.local'", output)

    def test_constraint_copy_removed_from_feature_config_is_not_identified(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, worktree, agreed = self.start_with_copies(temporary, "worktree_copy_files: [.env.local]\n")
            self.assertTrue((worktree / ".env.local").is_file())
            path = worktree / ".ticket-config.yaml"
            path.write_text(path.read_text(encoding="utf-8").replace("worktree_copy_files: [.env.local]\n", ""),
                            encoding="utf-8")
            self.run_command(worktree, "git", "add", "--", ".ticket-config.yaml")
            self.run_command(worktree, "git", "commit", "-qm", "Remove copy from feature config")
            output = self.run_command(worktree, sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed,
                                      success=False)
            self.assertIn("uncommitted paths must be committed before validation: '.env.local'", output)

    def start_close_candidate(self, temporary):
        base = self.make_base(temporary)
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=base, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.write(base, "docs/known-limits.md", "Known limits\n")
        self.write(base, "app.txt", "one\ntwo\nthree\n")
        self.commit(base, "Set up the file both tickets edit")
        self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
        self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
        progress = (f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                    "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
        self.write(base, WORK / "progress.md", progress)
        agreed = self.commit(base, "Agree on the scope")
        progress += f"- first-agreement | {agreed} | Q1=1 この AC で進める\n"
        self.write(base, WORK / "progress.md", progress)
        self.commit(base, "Record the agreement")
        self.write(base, "other.txt", "a ticket closed before start\n")
        self.commit(base, "Squash another ticket before start")
        self.run_command(base, "./ticket.sh", "start", TICKET)
        tree = next(path.parent for path in Path(temporary).rglob(".post-start"))
        self.write(tree, WORK / "checklist.md", "- [ ] 結果を確認する。\n")
        self.commit(tree, "Plan the observations")
        for command in ("status", "next"):
            with self.subTest(command=command, state="before implementation"):
                code, output = self.status(tree, command)
                self.assertEqual(code, 0, output)
                self.assertIn("step=PDH-implement-change", output.splitlines()[0])
        self.write(tree, "app.txt", "one\nthis ticket\nthree\n")
        revision = self.commit(tree, "Change the second line")
        return base, tree, agreed, progress, revision

    def record_close_candidate(self, tree, revision):
        self.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(WORK),
                         "一覧の表示", "結果が表示された")
        self.write(tree, WORK / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
        if self.run_command(tree, "git", "status", "--porcelain"):
            self.commit(tree, "Map the observation")
        self.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(WORK))
        self.write(tree, WORK / "checklist.md", "- [x] 結果を確認する。\n  basis: 結果が表示された。\n")
        self.write(tree, WORK / "evidence.md", f"- {CRITERION} | {revision} | 結果が表示された\n"
                   f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                   f"\n## diff-review\n- ok | {revision} | 差分全体 | 指摘なし | 継続\n")
        tested = self.commit(tree, "Record observations")
        self.write(tree, WORK / "suite-pass", tested + "\n")
        return self.commit(tree, "Record the suite result")

    def test_conflicting_base_blocks_readiness_and_close_without_writing_objects_from_status(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-", dir=temporary_root) as temporary:
            base, tree, agreed, progress, revision = self.start_close_candidate(temporary)
            candidate = self.record_close_candidate(tree, revision)
            ready = (sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed)

            other_ticket = "tickets/261125-120001-other-ticket/ticket.md"
            self.write(base, other_ticket, "Another ticket\n")
            self.commit(base, "File another ticket")
            self.assertIn("Evidence and full suite recorded", self.run_command(tree, *ready))
            self.run_command(base, "git", "rm", "--", other_ticket)
            self.commit(base, "Remove the other ticket to isolate the prose case")
            self.write(base, "docs/known-limits.md", "An added limit\n")
            self.commit(base, "Update the known limits")
            self.assertIn("Evidence and full suite recorded", self.run_command(tree, *ready))

            self.write(base, "docs/known-limits.md", "Another added limit\n")
            self.write(base, "other.txt", "another ticket\n")
            advanced = self.commit(base, "Squash a change to a different file")

            approval_request = Path(temporary) / "approval.md"
            self.write(approval_request.parent, approval_request.name,
                       "この候補版を閉じてよいですか。\n{Q}=1 閉じてよい\n")
            opened = self.run_command(tree, sys.executable, "pdh/scripts/pdh.py", "request", "open",
                                      "--file", str(approval_request))
            # Drop the request commit in this disposable worktree before testing the other commands.
            self.run_command(tree, "git", "reset", "--hard", candidate)
            self.assertIn("state=open to=human for=question", opened.splitlines()[0], opened)
            self.assertNotIn("## 合意のあとに known-limits に足した行", opened)
            self.assertNotIn("## 機械で確かめたこと", opened)

            base_status = self.run_command(base, "git", "status", "--porcelain")
            objects = base / ".git/objects"
            counts = self.run_command(base, "git", "count-objects", "-v")
            files = set(objects.rglob("*"))
            result = subprocess.run(ready, cwd=tree, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            last = result.stderr.splitlines()[-1]
            self.assertTrue(last.startswith("pdh: "), last)
            for expected in ("other.txt", "git merge main", "worktree", "commit", "pdh.py status", "証拠と全体試験"):
                self.assertIn(expected, last)
            self.assertNotIn("docs/known-limits.md", last)
            for command in ("status", "next"):
                with self.subTest(command=command, state="nonconflicting base advance"):
                    code, output = self.status(tree, command)
                    self.assertEqual(code, 0, output)
                    self.assertIn("step=PDH-check-readiness", output.splitlines()[0])
                    self.assertIn("waiting=agent", output.splitlines()[0])
                    missing = next(line for line in output.splitlines() if line.startswith("missing:"))
                    self.assertIn(last.removeprefix("pdh: "), missing)
                if command == "status":
                    self.assertEqual(self.run_command(base, "git", "count-objects", "-v"), counts)
                    self.assertEqual(set(objects.rglob("*")), files)
            output = self.run_command(tree, "./ticket.sh", "close", success=False)
            self.assertIn("pre_close_command failed", output)
            self.assertIn(last, output)
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD").strip(), advanced)
            self.assertEqual(self.run_command(base, "git", "status", "--porcelain"), base_status)

            self.write(base, "app.txt", "one\nanother ticket\nthree\n")
            base_tip = self.commit(base, "Squash a change to the same line")
            base_status = self.run_command(base, "git", "status", "--porcelain")
            objects = base / ".git/objects"
            counts = self.run_command(base, "git", "count-objects", "-v")
            files = set(objects.rglob("*"))
            for approved in (False, True):
                if approved:
                    self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q2=1 閉じてよい\n")
                    self.commit(tree, "Record approval")
                with self.subTest(approved=approved, command="status"):
                    code, output = self.status(tree)
                    self.assertEqual(code, 0, output)
                    self.assertIn("step=PDH-check-readiness waiting=agent", output.splitlines()[0])
                    missing = next(line for line in output.splitlines() if line.startswith("missing:"))
                    self.assertIn("app.txt", missing)
                    self.assertIn("git merge main", missing)
                if not approved:
                    self.assertEqual(self.run_command(base, "git", "count-objects", "-v"), counts)
                    self.assertEqual(set(objects.rglob("*")), files)
                with self.subTest(approved=approved, command="next"):
                    code, output = self.status(tree, "next")
                    self.assertEqual(code, 0, output)
                    self.assertIn("step=PDH-check-readiness", output.splitlines()[0])
                    self.assertIn("waiting=agent", output.splitlines()[0])
                    missing = next(line for line in output.splitlines() if line.startswith("missing:"))
                    self.assertIn("app.txt", missing)
                    self.assertIn("git merge main", missing)
            with self.subTest(command="close"):
                output = self.run_command(tree, "./ticket.sh", "close", success=False)
                self.assertIn("pre_close_command failed", output)
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD").strip(), base_tip)
            self.assertEqual(self.run_command(base, "git", "status", "--porcelain"), base_status)
            for stale in (False, True):
                if stale:
                    self.write(tree, "app.txt", "one\nthis ticket with a small fix\nthree\n")
                    self.commit(tree, "Fix the same line after recording the observations")
                with self.subTest(command="ready", stale=stale):
                    rejected = subprocess.run(ready, cwd=tree, capture_output=True, text=True, check=False)
                    self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
                    last = rejected.stderr.splitlines()[-1]
                    self.assertTrue(last.startswith("pdh: ベースのブランチとぶつかるファイル"), last)
                    self.assertNotIn("other.txt", last)
                    for expected in ("app.txt", "git merge main", "worktree", "commit", "pdh.py status", "証拠と全体試験"):
                        self.assertIn(expected, last)

    def test_close_squashes_the_tested_files_after_merging_the_advanced_base_and_refreshing_records(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-", dir=temporary_root) as temporary:
            base, tree, agreed, progress, revision = self.start_close_candidate(temporary)
            candidate = self.record_close_candidate(tree, revision)
            self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q2=1 閉じてよい\n")
            self.commit(tree, "Record approval before the base advances")
            self.write(base, "other.txt", "another ticket\n")
            self.commit(base, "Squash a change to a different file")
            ready = (sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed)
            self.assertIn("other.txt", self.run_command(tree, *ready, success=False))

            self.run_command(tree, "git", "merge", "--no-edit", "main")
            merged = self.run_command(tree, "git", "rev-parse", "HEAD").strip()
            code, output = self.status(tree)
            self.assertEqual(code, 0, output)
            self.assertIn("step=PDH-verify-behavior", output.splitlines()[0])
            missing = next(line for line in output.splitlines() if line.startswith("missing:"))
            self.assertIn("other.txt", missing)
            output = self.run_command(tree, "./ticket.sh", "close", success=False)
            self.assertIn("pre_close_command failed", output)

            self.record_close_candidate(tree, merged)
            tested = (tree / WORK / "suite-pass").read_text().strip()
            code, output = self.status(tree)
            self.assertEqual(code, 0, output)
            self.assertTrue(output.splitlines()[0].endswith(
                "step=PDH-close-ticket waiting=agent next=./ticket.sh close"), output)
            self.assertIn(f"- approval | {candidate} | Q2=1 閉じてよい", (tree / WORK / "progress.md").read_text())

            self.assertIn("Evidence and full suite recorded", self.run_command(tree, *ready))
            self.run_command(tree, "./ticket.sh", "close")
            self.assertTrue((base / "tickets/done" / TICKET / "ticket.md").is_file())
            self.assertEqual(self.run_command(base, "git", "diff", "--name-only", tested, "HEAD",
                                              "--", ".", ":(exclude)tickets/", ":(exclude)docs/known-limits.md"), "")

    def test_close_rejects_unwritten_evidence_before_moving_or_merging_the_ticket(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        for observation, counterexample, line, reason in (
                ("TODO: 観察を書く: どの入口で何と比べ何を観測したか", "再読込", 1, "観察の欄が雛形のまま"),
                ("`deferred:` 課金 API 約0.5 USD", "再読込", 1, "replace deferred: with current evidence"),
                ("結果が表示された", "TODO: 操作を書く", 4, "欄が雛形のまま")):
            with self.subTest(observation=observation, counterexample=counterexample), tempfile.TemporaryDirectory(
                    prefix="pdh-ticket-", dir=temporary_root) as temporary:
                base = self.make_base(temporary)
                self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
                self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
                progress = (f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                            "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
                self.write(base, WORK / "progress.md", progress)
                agreed = self.commit(base, "Agree on the scope")
                progress += f"- first-agreement | {agreed} | Q1=1 この AC で進める\n"
                self.write(base, WORK / "progress.md", progress)
                self.commit(base, "Record the agreement")
                self.run_command(base, "./ticket.sh", "start", TICKET)
                tree = next(path.parent for path in Path(temporary).rglob(".post-start"))
                self.write(tree, "app.txt", "The product shows a result.\n")
                revision = self.commit(tree, "Implement a result")
                self.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(WORK),
                                 "一覧の表示", "結果が表示された")
                self.write(tree, WORK / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
                self.commit(tree, "Map the observation")
                self.run_command(tree, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(WORK))
                self.write(tree, WORK / "checklist.md", "- [x] 結果を確認する。\n  basis: 結果が表示された。\n")
                self.write(tree, WORK / "evidence.md", f"- {CRITERION} | {revision} | {observation}\n"
                           f"\n## counterexample\n- ok | {revision} | {counterexample} | 結果が残った | 継続\n"
                           f"\n## diff-review\n- ok | {revision} | 差分全体 | 指摘なし | 継続\n")
                tested = self.commit(tree, "Record observations")
                self.write(tree, WORK / "suite-pass", tested + "\n")
                candidate = self.commit(tree, "Record the suite result")
                self.write(tree, WORK / "progress.md", progress + f"- approval | {candidate} | Q2=1 閉じてよい\n")
                self.commit(tree, "Record approval")
                base_tip = self.run_command(base, "git", "rev-parse", "HEAD")

                result = subprocess.run(["./ticket.sh", "close"], cwd=tree, capture_output=True, text=True)
                with self.subTest(check="close output"):
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn("pre_close_command failed", result.stderr)
                    self.assertIn(f"{WORK}/evidence.md:{line}:", result.stderr)
                    self.assertIn(reason, result.stderr)
                with self.subTest(check="ticket and base"):
                    self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD"), base_tip)
                    self.assertFalse((base / "tickets/done" / TICKET).exists())
                    self.assertTrue((tree / WORK / "ticket.md").is_file())

    def test_ticket_worktree_restore_and_normal_close(self):
        """制約: 全体試験なしで閉じたチケットは後のチケットで知らせ続ける。"""
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-", dir=temporary_root) as temporary:
            base = self.make_base(temporary)
            self.write(base, "INSTALL.md", "# Stop hook\n")
            self.write(base, "pdh/scripts/pdh-prose.txt", "docs/known-limits.md\n")
            self.commit(base, "Set up the known-limits document and its link target")
            gate_version = self.run_command(base, "git", "rev-parse", "HEAD").strip()
            notices = []
            for slug, timestamp in (("filed-only", "261125-100000"), ("investigated", "261125-110000"),
                                    ("ac-only", "261125-111000"), ("agreement-only", "261125-112000")):
                name = f"{timestamp}-{slug}"
                self.run_command(base, "./ticket.sh", "new", slug, "--created-at", timestamp)
                ticket = Path("tickets") / name
                if slug == "investigated":
                    self.write(base, ticket / "scope.md", "")
                    self.write(base, ticket / "progress.md", "調べた結果を記録した。\n")
                if slug == "ac-only":
                    self.write(base, ticket / "scope.md", f"- {CRITERION}\n")
                if slug == "agreement-only":
                    self.write(base, ticket / "progress.md", f"- first-agreement | {gate_version} | Q1=1 合意\n")
                if slug in ("ac-only", "agreement-only"):
                    notices.append(f"tickets/done/{name}: 全体試験の記録（suite-pass）なしで閉じられました。"
                                   "今のチケットでは直さず、別のチケットを起票してください。")
                self.commit(base, f"Create {slug} ticket")
                self.run_command(base, "./ticket.sh", "close", "--no-merge", name)
                self.assertTrue((base / "tickets/done" / name / "ticket.md").is_file())
            self.run_command(base, "./ticket.sh", "new", "pdh-close",
                             "--created-at", "261125-120000")
            self.assertIn("[完了条件](scope.md)", (base / WORK / "ticket.md").read_text())
            table = WORK / "tests/coverage.tsv"
            header = "ac\tscenario\tkind\ttest\n"
            self.assertEqual((base / table).read_text(), header)
            self.assertIn("利用場面の試験計画", (base / WORK / "checklist.md").read_text())
            scope = base / WORK / "scope.md"
            self.assertEqual(scope.read_text(), "\n")
            self.commit(base, "Create ticket")
            # A ticket that was only filed is nothing the conversation has to carry on with.
            self.assertEqual(self.status(base)[0], 12)
            self.write(base, WORK / "scope.md", f"- {CRITERION}\n")
            self.write(base, WORK / "progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                       "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
            agreed = self.commit(base, "Record agreed scope")

            self.write(base, WORK / "progress.md", f"- first-agreement | {agreed} | Q1=1 この完了条件で進める\n")
            self.commit(base, "Record original agreement SHA")
            code, shown = self.status(base)
            self.assertEqual(code, 0, shown)
            self.assertIn(f"pdh-status: ticket={TICKET} step=PDH-plan-tests waiting=agent next=", shown)
            self.assertIn(f"next: ./ticket.sh start {TICKET} ", shown)
            self.assertIn(f"reason=needs-start next=./ticket.sh start {TICKET}\n", self.status(base, "next")[1])

            # The mode that asked the API for a judgment is gone; nothing is run for it.
            self.assertIn("Use ticket.sh close.", self.run_command(
                base, "bash", "pdh/scripts/pdh-ticket-ready.sh", "decision", success=False))
            self.assertTrue((base / WORK / "ticket.md").is_file())

            started = self.run_command(base, "./ticket.sh", "start", TICKET)
            self.assertIn("Running post_start_command", started)
            worktree = next(path.parent for path in Path(temporary).rglob(".post-start"))
            restarted = self.run_command(base, "./ticket.sh", "start", TICKET)
            self.assertNotIn("Running post_start_command", restarted)
            self.assertEqual((worktree / ".post-start").read_text(), "run\n")
            self.assertFalse((base / "current_ticket").exists())
            self.assertEqual(self.run_command(worktree, "git", "branch", "--show-current").strip(),
                             f"features/{TICKET}")
            # The original checkout has no link; the started ticket is examined in the worktree ticket.sh made.
            inside, outside = self.status(worktree), self.status(base)
            self.assertEqual((inside[0], outside[0]), (0, 0), inside[1] + outside[1])
            self.assertIn(f"pdh-status: ticket={TICKET} step=PDH-plan-tests waiting=agent next=write-record\nmissing: checklist.md", inside[1])
            self.assertTrue(outside[1].startswith(inside[1]), outside[1])
            self.assertIn(f"worktree {worktree.resolve()} で status を実行した", outside[1])

            self.assertTrue((worktree / "current_ticket").is_dir())
            for link in ("current-ticket", "current-ticket.md"):
                (worktree / link).unlink()
            self.assertFalse((worktree / "current_ticket").exists())
            self.run_command(worktree, "./ticket.sh", "restore")
            self.assertTrue((worktree / "current_ticket").is_dir())
            probe = WORK / "tests/test-ticket-local.sh"
            self.write(worktree, probe, '#!/usr/bin/env bash\nprintf "%s\\n" "$1"\n')
            (worktree / probe).chmod(0o755)
            self.assertEqual(
                self.run_command(worktree, "./current_ticket/tests/test-ticket-local.sh", "direct"),
                "direct\n",
            )
            self.assertEqual(
                self.run_command(worktree, "./pdh/scripts/test-ticket-local.sh", "--", "active"),
                "active\n",
            )

            self.write(worktree, WORK / "checklist.md", "- [ ] 確認する。\n")
            self.write(worktree, "app.txt", "The product shows a result.\n")
            self.write(worktree, "docs/known-limits.md", "- 制約を回避するには [手順](../INSTALL.md#stop-hook) を参照。\n")
            revision = self.commit(worktree, "Implement a result and add a repeatable ticket test")
            self.run_command(worktree, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(WORK),
                             "一覧の表示", "一覧に結果の名前が表示された")
            self.write(worktree, table, header + "C1\t一覧を開く\tmanual\t一覧の表示\n")
            self.commit(worktree, "Map the observed result to the agreement")
            self.run_command(worktree, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(WORK))
            self.write(worktree, WORK / "evidence.md",
                       f"- {CRITERION} | {revision} | 専用試験で結果が表示された\n"
                       f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                       f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
            feature_before = self.commit(worktree, "Record observations")
            base_before = self.run_command(base, "git", "rev-parse", "HEAD")
            rejected = self.run_command(worktree, "./ticket.sh", "close", success=False)
            with self.subTest(close_with_unchecked_checklist=True):
                self.assertIn(f"{WORK}/checklist.md:1", rejected)
            self.assertEqual(self.run_command(worktree, "git", "rev-parse", "HEAD").strip(),
                             feature_before)
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD"), base_before)

            self.write(worktree, WORK / "checklist.md", "- [x] 確認する。\n  basis: 結果を再読込した。\n")
            self.write(worktree, WORK / "progress.md",
                       f"- first-agreement | {agreed} | Q1=1 この完了条件で進める\n- テスト用の完了承認 | {revision}\n")
            tested = self.commit(worktree, "Record the checklist")
            environment = {**os.environ, "PDH_WORKER": ""}
            next_command = [sys.executable, "pdh/scripts/pdh.py", "next"]
            started = subprocess.run(next_command, cwd=worktree, env=environment,
                                     capture_output=True, text=True)
            self.assertEqual(started.returncode, 11, started.stdout + started.stderr)
            self.assertIn("waiting=worker next=python3 pdh/scripts/pdh.py worker wait suite-1", started.stdout)
            for notice in notices:
                self.assertIn(f"needs: {notice}", started.stdout.splitlines())
            self.assertNotIn("reopen", started.stdout + started.stderr)
            self.run_command(worktree, sys.executable, "pdh/scripts/pdh.py", "worker", "wait", "suite-1",
                             "--seconds", "10", env=environment)
            output = self.run_command(worktree, *next_command, env=environment)
            self.assertIn(f"git add {WORK}/suite-pass", output)
            self.assertEqual((worktree / WORK / "suite-pass").read_text().strip(), tested)
            # With the worker's result received, ask next to use the cached result for the same HEAD.
            (worktree / WORK / "suite-pass").rename(Path(temporary) / "first-suite-pass")
            cached = self.run_command(worktree, *next_command, env=environment)
            self.assertIn("全体試験の記録を使用した", cached)
            self.assertEqual((worktree / WORK / "suite-pass").read_text().strip(), tested)
            for notice in notices:
                self.assertIn(f"needs: {notice}", cached.splitlines())
            self.assertNotIn("reopen", cached)
            suite_runs = Path(self.run_command(worktree, "git", "rev-parse", "--path-format=absolute",
                                               "--git-path", "suite-runs").strip())
            self.assertEqual(suite_runs.read_text().splitlines(), ["run"])
            self.run_command(worktree, "git", "add", str(WORK / "suite-pass"))
            self.run_command(worktree, "git", "commit", "-qm", "Record suite-pass")
            misleading_env = dict(os.environ, TICKET_NAME="wrong-ticket", TICKET_DIR="wrong-directory",
                                  TICKET_FILE="wrong-file", TICKET_BRANCH="wrong-branch")
            for place in (worktree, base):
                code, shown = self.status(place)
                self.assertEqual(code, 10, shown)
                self.assertIn(f"pdh-status: ticket={TICKET} step=PDH-close-ticket waiting=human next=ask-human\n", shown)
            request = (sys.executable, "pdh/scripts/pdh.py", "request")
            opened = self.run_command(worktree, *request, "open", "この版を閉じてよいですか。")
            self.assertIn("id=Q1 state=open to=human for=approval", opened)
            request_record = WORK / "requests.md"
            expected_limit = "    - 制約を回避するには 手順（INSTALL.md#stop-hook） を参照。"
            with self.subTest(request_location="open"):
                self.assertIn(expected_limit, (worktree / request_record).read_text().splitlines())
            self.run_command(worktree, *request, "close", "Q1", "Q1=1 閉じてよい")
            approval = self.run_command(worktree, "git", "rev-parse", "HEAD").strip()
            with (worktree / WORK / "progress.md").open("a", encoding="utf-8") as progress:
                progress.write(f"- approval | {approval} | Q1=1 閉じてよい\n")
            self.commit(worktree, "Record simulated human approval")
            with (worktree / WORK / "ticket.md").open("a", encoding="utf-8") as ticket:
                ticket.write("\n一覧と再読込の結果を確認した。\n")
            self.commit(worktree, "Summarize the results after approval")
            closed = self.run_command(worktree, "./ticket.sh", "close", env=misleading_env)
            self.assertIn("Evidence and full suite recorded", closed)
            for notice in notices:
                self.assertIn(notice, closed.splitlines())
            self.assertNotIn("reopen", closed)
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD^"), base_before)
            with self.subTest(request_location="done"):
                saved = base / "tickets/done" / TICKET / "requests.md"
                self.assertIn(expected_limit, saved.read_text().splitlines())
            self.assertEqual(self.run_command(base, "git", "status", "--porcelain"), "")
            reused = self.run_command(base, "bash", "scripts/test-all.sh").splitlines()
            self.assertEqual(len(reused), 1, reused)
            self.assertIn(tested, reused[-1])
            self.assertIn(".git/pdh-suite/", reused[-1])
            self.assertEqual(suite_runs.read_text().splitlines(), ["run"])
            self.assertFalse((base / ".git/suite-runs").exists())
            self.assertFalse((base / "tickets/done" / TICKET / "decision.json").exists())
            self.assertEqual(self.status(base)[0], 12)
            self.assertEqual(
                self.run_command(base, "./pdh/scripts/test-ticket-local.sh", TICKET, "--", "archived"),
                "archived\n",
            )
            done = Path("tickets/done") / TICKET
            self.assertIn("一覧と再読込の結果を確認した。", (base / done / "ticket.md").read_text(encoding="utf-8"))
            command = ["bash", "pdh/checks/closed-with-acceptance.sh"]
            reported = subprocess.run(command, cwd=base, capture_output=True, text=True, check=False)
            self.assertEqual((reported.returncode, reported.stderr.splitlines()), (42, notices))
            self.run_command(base, "git", "rm", "-q", str(done / "suite-pass"))
            self.commit(base, "Lose the record of the suite")
            reported = subprocess.run(command, cwd=base, capture_output=True, text=True, check=False)
            self.assertEqual(reported.returncode, 42, reported.stderr)
            self.assertIn(f"{done}: 全体試験の記録（suite-pass）なしで閉じられました", reported.stderr)
            self.assertNotIn("decision.json", reported.stderr)

    def test_closed_check_requires_suite_for_ac_or_agreement(self):
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-") as temporary:
            base = self.make_base(temporary)
            agreed = self.run_command(base, "git", "rev-parse", "HEAD").strip()
            expected = []
            for slug in ("ac-only", "agreement-only", "filed-only"):
                timestamp = "261125-120000"
                name = f"{timestamp}-{slug}"
                work = Path("tickets") / name
                self.run_command(base, "./ticket.sh", "new", slug, "--created-at", timestamp)
                if slug == "ac-only":
                    self.write(base, work / "scope.md", f"- {CRITERION}\n")
                if slug == "agreement-only":
                    self.write(base, work / "progress.md", f"- first-agreement | {agreed} | Q1=1 合意\n")
                if slug != "filed-only":
                    expected.append(f"tickets/done/{name}")
                self.commit(base, f"Create {slug} ticket")
                self.run_command(base, "./ticket.sh", "close", "--no-merge", name)
            reported = subprocess.run(["bash", "pdh/checks/closed-with-acceptance.sh"], cwd=base,
                                      capture_output=True, text=True, check=False)
            self.assertEqual((reported.returncode, reported.stdout), (42, ""), reported.stderr)
            self.assertEqual([line.split(": ", 1)[0] for line in reported.stderr.splitlines()],
                             expected, reported.stderr)
            self.assertNotIn("reopen", reported.stderr)
            for ticket in expected:
                self.assertIn(f"{ticket}: 全体試験の記録（suite-pass）なしで閉じられました", reported.stderr)
                self.assertFalse((base / ticket / "suite-pass").exists())

    def test_branch_worktree_ticket_and_close_without_merge(self):
        # Create and close a ticket on a separate branch without moving the base branch.
        name = "261125-120000-issue-7"
        work = Path("tickets") / name
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-", dir=temporary_root) as temporary:
            base = self.make_base(temporary)
            base_before = self.run_command(base, "git", "rev-parse", "HEAD")
            checkout = Path(temporary) / "checkout"
            self.run_command(base, "git", "worktree", "add", "-qb", "agent/issue-7", str(checkout))
            self.run_command(checkout, "bash", "pdh/checks/ticket-name.sh", str(work))
            self.run_command(checkout, "./ticket.sh", "new", "issue-7", "--created-at", "261125-120000",
                             "--branch", "agent/issue-7")
            self.write(checkout, work / "scope.md", f"- {CRITERION}\n")
            self.write(checkout, work / "progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                       "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
            agreed = self.commit(checkout, "Propose the scope")
            self.write(checkout, work / "progress.md", f"- first-agreement | {agreed} | Q1=1 この完了条件で進める\n")
            self.commit(checkout, "Record original agreement SHA")
            self.run_command(checkout, "./ticket.sh", "start", name)
            worktrees = self.run_command(base, "git", "worktree", "list", "--porcelain")
            self.assertEqual(worktrees.count("worktree "), 2, worktrees)
            self.assertEqual(self.run_command(checkout, "git", "branch", "--show-current").strip(), "agent/issue-7")
            self.assertTrue((checkout / "current_ticket").is_dir())

            revision = self.run_command(checkout, "git", "rev-parse", "HEAD").strip()
            self.run_command(checkout, "bash", "scripts/test-all.sh")
            self.write(checkout, work / "suite-pass", revision + "\n")
            self.run_command(checkout, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(work),
                             "一覧の表示", "一覧に結果の名前が表示された")
            self.write(checkout, work / "tests/coverage.tsv",
                       "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
            self.commit(checkout, "Map the observed result to the agreement")
            self.run_command(checkout, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(work))
            self.write(checkout, work / "evidence.md",
                       f"- {CRITERION} | {revision} | 専用試験で結果が表示された\n"
                       f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                       f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
            self.write(checkout, work / "checklist.md", "- [x] 確認する。\n  basis: 結果を再読込した。\n")
            self.commit(checkout, "Record observations")

            self.run_command(checkout, sys.executable, "pdh/scripts/pdh.py", "ready", str(work), agreed)
            self.write(checkout, work / "progress.md",
                       f"- first-agreement | {agreed} | Q1=1 この完了条件で進める\n- approval | {revision} | テスト用\n")
            self.commit(checkout, "Record approval of the tested revision")
            closed = self.run_command(checkout, "./ticket.sh", "close", "--no-merge", "--no-push", name)
            self.assertIn("Evidence and full suite recorded", closed)
            self.assertTrue((checkout / "tickets/done" / name / "suite-pass").is_file())
            self.assertFalse((checkout / work).exists())
            self.assertEqual(self.run_command(base, "git", "rev-parse", "HEAD"), base_before)

    def test_ticket_stopped_before_the_removed_acceptance_closes_after_the_update(self):
        # Agreed while PDH still asked an API for a judgment, and worked on up to that point:
        # after the update that removes the judgment, ready and close go through without a decision.json.
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pdh-ticket-", dir=temporary_root) as temporary:
            base = self.make_base(temporary)
            for former in ("pdh_judge_api.py", "pdh_decision.py"):
                self.write(base, Path("pdh/scripts") / former, "# the former judge\n")
            self.commit(base, "PDH as it was installed before the update")
            self.run_command(base, "./ticket.sh", "new", "pdh-close", "--created-at", "261125-120000")
            self.write(base, WORK / "scope.md", f"## independent-acceptance\n- {CRITERION}\n")
            self.write(base, WORK / "progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                       "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
            agreed = self.commit(base, "Record agreed scope")
            self.write(base, WORK / "progress.md", f"- first-agreement | {agreed} | Q1=1 この完了条件で進める\n")
            self.commit(base, "Record original agreement SHA")
            self.run_command(base, "./ticket.sh", "start", TICKET)
            worktree = next(path.parent for path in Path(temporary).rglob(".post-start"))

            def record():
                revision = self.run_command(worktree, "git", "rev-parse", "HEAD").strip()
                self.run_command(worktree, "bash", "scripts/test-all.sh")
                self.write(worktree, WORK / "suite-pass", revision + "\n")
                self.run_command(worktree, sys.executable, "pdh/scripts/pdh_coverage.py", "observe", str(WORK),
                                 "一覧の表示", "一覧に結果の名前が表示された")
                self.run_command(worktree, sys.executable, "pdh/scripts/pdh_coverage.py", "bind", str(WORK))
                self.write(worktree, WORK / "evidence.md",
                           f"- {CRITERION} | {revision} | 一覧に結果が表示された\n"
                           f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
                           f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
                self.commit(worktree, "Record observations")

            self.write(worktree, WORK / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
            self.write(worktree, WORK / "checklist.md", "- [x] 確認する。\n  basis: 結果を再読込した。\n")
            self.write(worktree, "app.txt", "after\n")
            self.commit(worktree, "Change the product")
            record()
            # The same update must come from the base branch, even when it only removes the former judge.
            former = ("pdh/scripts/pdh_judge_api.py", "pdh/scripts/pdh_decision.py")
            self.run_command(worktree, "git", "rm", "-q", *former)
            self.commit(worktree, "Update PDH in the ticket branch")
            rejected = self.run_command(worktree, "./ticket.sh", "close", success=False)
            self.assertIn("pre_close_command failed", rejected)
            self.assertIn("チケットの枝で PDH が入れたパスが変わった", rejected)
            for path in former:
                self.assertIn(path, rejected)
            self.assertIn("git merge main", rejected)
            self.run_command(worktree, "git", "checkout", "main", "--", *former)
            self.commit(worktree, "Restore the installed files")
            self.run_command(base, "git", "rm", "-q", *former)
            self.commit(base, "Update PDH on the base branch")
            self.run_command(worktree, "git", "merge", "--no-edit", "main")
            record()
            ready = self.run_command(worktree, sys.executable, "pdh/scripts/pdh.py", "ready", str(WORK), agreed)
            self.assertIn("Evidence and full suite recorded", ready)
            code, shown = self.status(worktree)
            self.assertEqual(code, 10, shown)
            self.assertIn(f"pdh-status: ticket={TICKET} step=PDH-close-ticket waiting=human next=ask-human\n", shown)
            closed = self.run_command(worktree, "./ticket.sh", "close")
            self.assertIn("Evidence and full suite recorded", closed)
            done = base / "tickets/done" / TICKET
            self.assertTrue((done / "suite-pass").is_file())
            self.assertFalse((done / "decision.json").exists())
            self.run_command(base, "bash", "pdh/checks/closed-with-acceptance.sh")
