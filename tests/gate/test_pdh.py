import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


# This suite may itself be run inside a worker that `pdh.py worker` started: what it tests runs as the PM's.
os.environ.pop("PDH_WORKER", None)
ROOT = Path(__file__).resolve().parents[2]
TICKET_NAME = "261125-120000-fix-login"
WORK = f"work/{TICKET_NAME}"
TICKET = f"tickets/{TICKET_NAME}"
CRITERION = "利用者が結果を確認できる"
COMPARISON = ("上流は位置の代わりに範囲を返す", "元の意味を保つが位置を返せない", "範囲を返せるが値の意味が変わる")
COUNTEREXAMPLE = "- ok | {revision} | 一覧を再読込した | 結果が残った | 継続\n"
REVIEW = "\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n"


ANSWER = "Q1=1 この完了条件で進める"
CHECKED = "- [x] 結果を判別できる。\n  basis: 表示に対象の名前がある。\n"


class GateTest(unittest.TestCase):
    def setUp(self):
        self.ticket = WORK
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="pdh-test-", dir=temporary_root)
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "-q")
        self.git("config", "user.name", "PDH Test")
        self.git("config", "user.email", "pdh@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.write("product-brief.md", "# Brief\n")
        self.write(f"{WORK}/checklist.md", CHECKED)
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\nexit 0\n")
        self.write("scripts/pdh.py", '# Previous gate\nREAGREEMENT_FORMAT = ()\n')
        self.agreed = self.commit("Original agreement")
        (self.repo / "pdh/checks").mkdir(parents=True)
        (self.repo / "pdh/scripts").mkdir()
        (self.repo / "scripts/pdh.py").unlink()
        for script in ("pdh/scripts/pdh.py", "pdh/scripts/pdh_relabel.py", "pdh/scripts/check_ticket_name.py",
                       "pdh/checks/ticket-name.sh", "pdh/checks/check-headers.sh",
                       "pdh/checks/verify-checklist.sh"):
            shutil.copyfile(ROOT / script, self.repo / script)
        self.record_progress(f"当初の合意は {self.agreed}。\n")
        self.commit("Record original agreement")

    def git(self, *args):
        result = subprocess.run(
            ["git", *args], cwd=self.repo, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()

    def write(self, name, contents, *, confirm=True):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        # An agreement made with the current gate needs each AC confirmed in the same revision.
        if confirm and path.name == "scope.md":
            with (path.parent / "progress.md").open("a", encoding="utf-8") as progress:
                progress.write("- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
                for line in contents.splitlines():
                    if line.startswith("- "):
                        progress.write(f"- ac-check | {line[2:].strip()} | 一覧の画面と保存の処理 | 表示できる\n")

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def gate(self, command, *, success=True):
        result = subprocess.run(
            [sys.executable, "pdh/scripts/pdh.py", command, self.ticket, self.agreed],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        return result.stderr

    def run_suite(self):
        self.gate("test")
        return (self.repo / self.ticket / "suite-pass").read_text(encoding="utf-8").strip()

    def record_evidence(self, revision, counterexample="", review=None):
        section = f"\n## counterexample\n{counterexample}" if counterexample else ""
        if counterexample or review:
            section += REVIEW.format(revision=revision) if review is None else review
        self.write(
            f"{self.ticket}/evidence.md",
            f"- {CRITERION} | {revision} | 一覧に期待した結果が表示された\n{section}",
        )
        self.commit("Record evidence")

    def record_progress(self, contents):
        with (self.repo / WORK / "progress.md").open("a", encoding="utf-8") as progress:
            progress.write(contents)

    def record_agreement(self, answer=f" | {ANSWER}"):
        # An agreement made with the current gate carries what the human answered.
        with (self.repo / self.ticket / "progress.md").open("a", encoding="utf-8") as progress:
            progress.write(f"- first-agreement | {self.agreed}{answer}\n")
        self.commit("Record the original agreement")

    def agree(self, message):
        self.agreed = self.commit(message)
        self.record_agreement()

    def record_reagreement(self, revised, response, comparison=COMPARISON):
        with (self.repo / self.ticket / "progress.md").open("a", encoding="utf-8") as progress:
            fields = ("- re-agreement", self.agreed, revised, *comparison, response)
            progress.write(" | ".join(fields) + "\n")

    def move_ticket(self):
        self.ticket = TICKET
        (self.repo / "tickets").mkdir(exist_ok=True)
        self.git("mv", WORK, self.ticket)
        self.commit("Move ticket")

    def test_moved_ticket_reads_original_scope_and_checks_current_scope(self):
        self.move_ticket()
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")

        scope = f"{self.ticket}/scope.md"
        self.write(scope, "- Changed scope\n")
        self.git("add", scope)
        self.write(scope, f"- {CRITERION}\n")
        self.assertIn("differs from the agreement", self.gate("ready", success=False))

        self.git("checkout", "--", scope)
        self.commit("Change moved scope without approval")
        self.assertIn("no committed re-agreement", self.gate("test", success=False))

    def test_worker_record_is_not_a_product_change(self):
        self.move_ticket()
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.write(f"{self.ticket}/workers.json", '{"version": 1, "workers": []}\n')
        self.gate("ready")
        self.commit("Record the workers")
        self.gate("ready")
        self.write(f"{self.ticket}/workers.txt", "not a record\n")
        self.assertIn("uncommitted paths must be committed", self.gate("ready", success=False))

    def test_agreement_prefers_ticket_scope_when_both_paths_exist(self):
        self.ticket = TICKET
        scope = f"{self.ticket}/scope.md"
        self.write(scope, "- Scope agreed under tickets\n")
        self.agree("Agree while both paths exist")
        self.gate("test")
        self.write(scope, f"- {CRITERION}\n")
        self.commit("Replace approved scope with legacy scope")
        self.assertIn("no committed re-agreement", self.gate("test", success=False))

    def test_moved_ticket_reads_reagreement_committed_before_the_move(self):
        self.write(f"{WORK}/scope.md", "- Apply the revised scope\n")
        revised = self.commit("Revise legacy scope")
        self.record_reagreement(revised, "変更案を承認")
        self.commit("Record scope approval")
        self.move_ticket()
        self.gate("test")

    def test_ticket_tests_retain_suite_pass_but_require_fresh_evidence(self):
        self.move_ticket()
        harness = f"{self.ticket}/tests/check.py"
        self.write(harness, "# first version\n")
        self.commit("Add ticket harness")
        suite_revision = self.run_suite()
        self.record_evidence(suite_revision, COUNTEREXAMPLE.format(revision=suite_revision))
        self.gate("ready")

        self.write(harness, "# edited version\n")
        self.assertIn(harness, self.gate("ready", success=False))
        revision = self.commit("Edit ticket harness")
        self.assertIn(suite_revision, self.gate("ready", success=False))
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=suite_revision))
        self.assertIn(suite_revision, self.gate("ready", success=False))
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")

        untracked = f"{self.ticket}/tests/input.txt"
        self.write(untracked, "uncommitted test input\n")
        self.assertIn(untracked, self.gate("ready", success=False))
        (self.repo / untracked).unlink()

        self.write("web/tests/app.test.ts", "// edited application test\n")
        revision = self.commit("Edit application test")
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.assertIn("web/tests/app.test.ts", self.gate("ready", success=False))
        self.assertEqual((self.repo / self.ticket / "suite-pass").read_text().strip(), suite_revision)

    def test_worker_is_refused_the_full_suite_which_runs_once_at_the_end(self):
        self.move_ticket()
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\ntouch .git/suite-ran\n")
        self.commit("Mark the suite runs")
        result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "test", self.ticket, self.agreed],
                                cwd=self.repo, capture_output=True, text=True, check=False,
                                env={**os.environ, "PDH_WORKER": "implement-1"})
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("全体試験は最後の版で PDH が `pdh.py test` で1回回す", result.stderr)
        self.assertFalse((self.repo / ".git/suite-ran").exists())
        self.assertFalse((self.repo / self.ticket / "suite-pass").exists())
        self.run_suite()
        self.assertTrue((self.repo / ".git/suite-ran").exists())

    # A suite that counts its runs (also from a temporary checkout, where .git is a file) and prints what it read.
    COUNTING_SUITE = ("#!/usr/bin/env bash\necho run >> \"$(git rev-parse --git-common-dir)/suite-runs\"\n"
                      "echo \"app: $(cat src/app.txt 2>/dev/null)\"\necho \"pin: ${PIN:+$(cat \"$PIN\")}\"\n"
                      "echo 'Ran 3 tests in 0.1s'\necho 'SUMMARY: app: 3 checks, 0 failures'\n")

    def suite(self, *flags, agreed=True, env=None, success=True):
        command = [sys.executable, "pdh/scripts/pdh.py", "test", *flags, self.ticket] + ([self.agreed] if agreed else [])
        result = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, check=False,
                                env={**os.environ, **(env or {})})
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        return result.stdout

    def suite_runs(self):
        runs = self.repo / ".git/suite-runs"
        return len(runs.read_text().splitlines()) if runs.exists() else 0

    def stored_results(self):
        found = list((self.repo / ".git/pdh-suite").glob("*/*.txt")) + list((self.repo / self.ticket).glob("tmp/suite/*.txt"))
        return {path.read_text().split("\ncommit: ", 1)[1].split("\n", 1)[0]: path.read_text() for path in found}

    def test_suite_is_not_run_again_for_the_same_tree_and_environment(self):
        self.move_ticket()
        self.write("src/app.txt", "first\n")
        self.write("scripts/test-all.sh", self.COUNTING_SUITE)
        self.commit("Count the suite runs")
        output = self.suite()
        self.assertEqual(self.suite_runs(), 1)
        self.assertIn("Ran 3 tests", output)
        passed = (self.repo / self.ticket / "suite-pass").read_text().strip()
        self.commit("Record suite-pass")
        self.write(f"{self.ticket}/progress.md", "- note | 記録だけを足した\n")
        self.commit("Record a note")

        # The records changed, the product did not: the stored output comes back and the suite does not run.
        output = self.suite()
        self.assertEqual(self.suite_runs(), 1)
        self.assertIn("Ran 3 tests in 0.1s", output)
        self.assertIn("SUMMARY: app: 3 checks, 0 failures", output)
        self.assertIn("Suite not run again", output)
        self.assertEqual((self.repo / self.ticket / "suite-pass").read_text().strip(), passed)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(list(self.stored_results()), [passed])

    def test_suite_runs_again_when_the_tree_or_the_environment_differs(self):
        self.move_ticket()
        self.write("src/app.txt", "first\n")
        self.write("scripts/test-all.sh", self.COUNTING_SUITE)
        self.commit("Count the suite runs")
        self.suite()
        self.write("src/app.txt", "second\n")
        self.commit("Change the product")
        self.assertIn("app: second", self.suite())
        self.assertEqual(self.suite_runs(), 2)

        self.write(f"{self.ticket}/tests/probe.sh", "# ticket test\n")
        self.commit("Add a ticket test")
        self.suite()
        self.assertEqual(self.suite_runs(), 3)

        pin = self.repo / ".git/pinned-tool"
        pin.write_text("tool 1\n")
        self.write("scripts/test-env.sh", f"#!/usr/bin/env bash\necho PIN={pin}\n")
        self.commit("Pin the tool the suite uses")
        self.assertIn("pin: tool 1", self.suite())
        self.assertEqual(self.suite_runs(), 4)
        self.suite()
        self.assertEqual(self.suite_runs(), 4)
        pin.write_text("tool 2\n")  # same variable, another file content: another environment
        self.assertIn("pin: tool 2", self.suite())
        self.assertEqual(self.suite_runs(), 5)

        # A failed run is kept for reading, and run again.
        self.write("scripts/test-all.sh", self.COUNTING_SUITE + "exit 3\n")
        self.commit("Break the suite")
        self.suite(success=False)
        self.suite(success=False)
        self.assertEqual(self.suite_runs(), 7)
        self.assertFalse((self.repo / self.ticket / "suite-pass").exists())

    def test_suite_at_an_earlier_revision_runs_as_the_last_and_is_kept_the_same_way(self):
        self.move_ticket()
        self.write("src/app.txt", "before\n")
        self.write("scripts/test-all.sh", self.COUNTING_SUITE)
        before = self.commit("The revision to compare with")
        pin = self.repo / ".git/pinned-tool"
        pin.write_text("tool 1\n")
        self.write("src/app.txt", "after\n")
        self.write("scripts/test-env.sh", f"#!/usr/bin/env bash\necho PIN={pin}\n")
        after = self.commit("Change the product and pin the tool")

        self.assertIn("全体試験は最後の版で", subprocess.run(
            [sys.executable, "pdh/scripts/pdh.py", "test", "--at", before, self.ticket], cwd=self.repo,
            capture_output=True, text=True, env={**os.environ, "PDH_WORKER": "implement-1"}).stderr)
        self.assertEqual(self.suite_runs(), 0)

        # The earlier tree, with the environment of the current checkout (that revision has no test-env.sh).
        output = self.suite("--at", before, agreed=False)
        self.assertIn("app: before", output)
        self.assertIn("pin: tool 1", output)
        self.assertIn("Ran 3 tests", output)
        self.assertEqual(self.suite_runs(), 1)
        self.assertFalse((self.repo / self.ticket / "suite-pass").exists())
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)
        self.assertIn("app: after", self.suite())
        self.assertEqual(self.suite_runs(), 2)

        stored = self.stored_results()
        self.assertEqual(set(stored), {before, after})
        shape = {}
        for commit, text in stored.items():
            header, output = text.split("\noutput:\n", 1)
            self.assertIn("SUMMARY: app: 3 checks, 0 failures", output)
            fields = header.splitlines()
            shape[commit] = ([line.split(":", 1)[0] for line in fields],
                             [line for line in fields if line.startswith(("environment:", "env:", "platform:", "exit:"))])
        self.assertEqual(shape[before], shape[after])
        self.assertIn(f"env: PIN={pin} (sha256 ", stored[before])

        output = self.suite("--at", before, agreed=False)
        self.assertIn("Suite not run again", output)
        self.assertIn("app: before", output)
        self.assertEqual(self.suite_runs(), 2)

    def test_name_checker_checks_calendar_and_matches_exception_names_literally(self):
        self.write("tickets/ignore.md", "- m4-follow\n- issue-*\n")
        cases = {
            "tickets/240229-235959-fix-login": 0,
            "tickets/250229-235959-fix-login": 1,
            "tickets/261125-250000-fix-login": 1,
            "tickets/261125-120000-Fix_Login": 1,
            "tickets/m4-follow": 0,
            "tickets/m4-follow-copy": 1,
            "tickets/issue-12": 1,
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, "pdh/scripts/check_ticket_name.py", path],
                                        cwd=self.repo, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_bad_name_is_rejected_by_both_commands_before_the_suite_runs(self):
        self.ticket = "tickets/old-name"
        self.write(f"{self.ticket}/scope.md", f"- {CRITERION}\n")
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\ntouch suite-ran\n")
        self.agree("Start a ticket with an invalid name")
        for command in ("test", "ready"):
            with self.subTest(command=command):
                self.assertIn("old-name", self.gate(command, success=False))
        self.assertFalse((self.repo / "suite-ran").exists())
        self.assertFalse((self.repo / self.ticket / "suite-pass").exists())

    def test_name_exception_still_requires_fresh_passing_evidence(self):
        self.ticket = "tickets/old-name"
        self.write(f"{self.ticket}/scope.md", f"- {CRITERION}\n")
        self.write(f"{self.ticket}/checklist.md", CHECKED)
        self.agree("Start an irregularly named ticket")
        exception = "tickets/ignore.md"
        self.write(exception, "- old-name\n")
        self.assertIn("uncommitted paths", self.gate("test", success=False))
        self.commit("Record an exact naming exception")
        revision = self.run_suite()
        counterexample = COUNTEREXAMPLE.format(revision=revision)
        self.assertIn("evidence.md", self.gate("ready", success=False))
        self.write(f"{self.ticket}/evidence.md", f"## counterexample\n{counterexample}")
        self.assertIn("missing evidence", self.gate("ready", success=False))
        self.write(f"{self.ticket}/evidence.md", f"- Failed criterion | {revision} | failed\n")
        self.assertIn("unexpected or duplicate criterion", self.gate("ready", success=False))
        self.record_evidence(revision, counterexample.replace("- ok |", "- unverified |"))
        self.assertIn("unverified", self.gate("ready", success=False))
        self.record_evidence(revision, counterexample)
        self.gate("ready")
        self.write(exception, "- old-name\n- another-name\n")
        self.commit("Record an unrelated name exception")
        self.gate("ready")
        self.write(exception, "- another-name\n")
        self.assertIn("uncommitted paths", self.gate("ready", success=False))

    def test_added_check_runs_once_per_gate_even_for_a_name_exception(self):
        self.ticket = "tickets/custom"
        self.write(f"{self.ticket}/scope.md", f"- {CRITERION}\n")
        self.write(f"{self.ticket}/checklist.md", CHECKED)
        self.write("tickets/ignore.md", "- custom\n")
        check = "pdh/checks/verify-arguments.sh"
        header = '# check: 渡された引数を記録する。\n# why: 呼び出し規約を確認する。\n'
        self.write(check, header + 'printf "%s %s\\n" "$1" "$2" >> .git/check-runs\n')
        self.agree("Add a check alongside the ticket-name check")
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")
        runs = (self.repo / ".git/check-runs").read_text().splitlines()
        self.assertEqual(runs, [f"{self.ticket} {self.agreed}"] * 2)
        self.write(check, header + "exit 7\n")
        self.commit("Make the added check fail")
        for command in ("test", "ready"):
            self.assertIn(f"{check}: check failed (exit 7)", self.gate(command, success=False))

    def test_ready_checks_each_qualitative_decision_without_repeating_the_suite(self):
        self.move_ticket()
        path = f"{self.ticket}/checklist.md"
        pending = "## 表示\n\n- [ ] 見分けられるか\n"
        self.write(path, pending)
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.assertIn("checklist.md:3: 未チェック", self.gate("ready", success=False))
        for invalid in ("# 見出しだけ\n", "- [?] 表示\n", "- [x] 表示\n",
                        "- [-] 表示\n  basis:   \n", CHECKED + "- [ ] 残件\n"):
            with self.subTest(invalid=invalid):
                self.write(path, invalid)
                self.assertIn("checklist.md:", self.gate("ready", success=False))
        (self.repo / path).unlink()
        self.assertIn("checklist.md が必要", self.gate("ready", success=False))
        self.write(path, CHECKED + "- [-] 送信\n  basis: 今回は閲覧だけ。\n")
        self.assertIn("commit", self.gate("ready", success=False))
        self.commit("Record checklist decisions")
        self.gate("ready")

    def test_check_headers_reject_missing_empty_or_misplaced_explanations(self):
        path = "pdh/checks/check-headers.sh"
        script = (self.repo / path).read_text()
        shebang, rule, reason, body = script.split("\n", 3)
        for header in ([shebang, rule], [rule, "# why:   "], [reason, rule], [":", rule, reason]):
            with self.subTest(header=header):
                self.write(path, "\n".join([*header, body]))
                self.commit("Change the header check's own explanation")
                for command in ("test", "ready"):
                    self.assertIn(f"{path}: 冒頭", self.gate(command, success=False))

    def test_new_paths_outside_tickets_are_rejected_even_with_exception(self):
        self.write("tickets/ignore.md", f"- {TICKET_NAME}\n")
        for path in (f"other/{TICKET_NAME}", WORK):
            with self.subTest(path=path):
                self.ticket = path
                self.write(f"{path}/scope.md", "- New scope\n")
                self.agree("Start a ticket outside tickets after the naming policy")
                for command in ("test", "ready"):
                    self.assertIn(path, self.gate(command, success=False))

    def test_ready_requires_current_counterexample_with_a_passing_disposition(self):
        self.write("product.txt", "current product\n")
        self.commit("Change product")
        revision = self.run_suite()
        passed = COUNTEREXAMPLE.format(revision=revision)
        accepted = passed.replace("- ok |", "- accepted |").replace("継続", "impact: 履歴のみ / workaround: 再読込 / revisit: 再発時")
        rejected = {
            "old format": "",
            "duplicate": passed + passed,
            "stale version": passed.replace(revision, self.agreed),
            "empty operation": passed.replace("一覧を再読込した", " "),
            "empty observation": passed.replace("結果が残った", " "),
            "empty disposition": passed.removesuffix("継続\n") + "\n",
            "incomplete acceptance": accepted.replace(" / revisit: 再発時", ""),
            # The three parts are named: the former form without the names is not counted.
            "unnamed acceptance": accepted.replace("impact: ", "").replace("workaround: ", "").replace("revisit: ", ""),
            "acceptance named out of order": accepted.replace("impact:", "revisit:").replace("revisit: 再発時", "impact: 再発時"),
            "empty acceptance field": accepted.replace("再読込 /", " /"),
        }
        for status in ("needs-fix", "rescope", "unverified"):
            rejected[status] = passed.replace("- ok |", f"- {status} |")

        for name, record in rejected.items():
            with self.subTest(name=name):
                self.record_evidence(revision, record)
                self.gate("ready", success=False)

        for record in (passed, accepted):
            with self.subTest(record=record):
                self.record_evidence(revision, record)
                self.gate("ready")

    def test_reagreement_requires_basis_both_options_and_choice(self):
        self.write(f"{WORK}/scope.md", "- 利用者が結果の範囲を確認できる\n")
        revised = self.commit("Change the promised result")
        missing_fields = [((), "変更案を承認"), (COMPARISON, "")]
        for i in range(len(COMPARISON)):
            incomplete = list(COMPARISON)
            incomplete[i] = ""
            missing_fields.append((incomplete, "変更案を承認"))
        for comparison, choice in missing_fields:
            with self.subTest(comparison=comparison, choice=choice):
                self.write(f"{WORK}/progress.md", "")
                self.record_reagreement(revised, choice, comparison)
                self.commit("Record incomplete decision")
                self.gate("test", success=False)

    def test_agreement_requires_each_ac_confirmed_in_the_agreed_revision(self):
        self.ticket = TICKET
        second = "管理者が履歴を確認できる"
        scope = f"- {CRITERION}\n- {second}\n"
        confirmed = f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
        both = confirmed + f"- ac-check | {second} | 履歴の表 | 行がある\n"
        read = "- ac-read | 利用者と管理者が結果を見られる | 指摘なし | 直しなし\n"
        for label, progress, missing in (
            ("no record", read, CRITERION),
            ("one AC left out", read + confirmed, second),
            ("empty result", read + confirmed + f"- ac-check | {second} | 履歴の表 | \n", "expected ac-check"),
            ("no independent reading", both, "ac-read"),
            ("reading without a disposition", both + "- ac-read | 結果を見られる | 指摘なし | \n", "expected ac-read"),
        ):
            with self.subTest(label):
                self.write(f"{TICKET}/scope.md", scope, confirm=False)
                self.write(f"{TICKET}/checklist.md", CHECKED)
                self.write(f"{TICKET}/progress.md", progress)
                self.agreed = self.commit(f"Agree with {label}")
                self.assertIn(missing, self.gate("test", success=False))
                # A line written after the agreement was not checked before it.
                self.write(f"{TICKET}/progress.md", read + both)
                self.commit("Confirm after the agreement")
                self.assertIn("progress.md", self.gate("test", success=False))
        self.agreed = self.git("rev-parse", "HEAD")
        self.record_agreement()
        self.write("app.txt", "implemented\n")
        self.commit("Implement the change")
        revision = self.run_suite()
        evidence = "".join(f"- {item} | {revision} | 一覧に表示された\n" for item in (CRITERION, second))
        counterexample = "\n## counterexample\n" + COUNTEREXAMPLE.format(revision=revision)
        review = REVIEW.format(revision=revision)
        for label, text, message in (
            ("no review", counterexample, "## diff-review"),
            ("open finding", counterexample + review.replace("- ok |", "- needs-fix |"), "needs-fix"),
            ("review of an older product", counterexample + review.replace(revision, self.agreed), "validated files differ"),
        ):
            with self.subTest(label):
                self.write(f"{TICKET}/evidence.md", evidence + text)
                self.commit(f"Record evidence with {label}")
                self.assertIn(message, self.gate("ready", success=False))
        self.write(f"{TICKET}/evidence.md", evidence + counterexample + review)
        self.commit("Record the review of the candidate")
        self.gate("ready")

    def test_shell_callers_read_the_agreement_through_the_gates_own_reader(self):
        # close (pdh-ticket-ready.sh) and closed-with-acceptance.sh ask for the commit that the line names.
        self.write(f"{WORK}/progress.md", "作業の経緯。\n")
        other = "work/261125-120001-other"
        sha = "a" * 40
        self.write(f"{other}/progress.md", f"- first-agreement | {sha}\n")
        self.commit("Record progress without an agreement")

        def agreement(*works):
            result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "agreement", *works], cwd=self.repo,
                                    capture_output=True, text=True, check=False)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            return result.stdout

        self.assertEqual(agreement(WORK, other, "work/absent"), f"{other}\t{sha}\n")
        for record, expected in ((f"- first-agreement | {sha} | {ANSWER}\n", [sha]),
                                 (f"- first-agreement | {sha} | 選んだ案 | 補足\n", [sha]),
                                 (f"-  first-agreement  |  {sha}  |  {ANSWER}\n", [sha]),
                                 (f"- first-agreement | {sha} | {ANSWER}\n- first-agreement | {'b' * 40}\n", [sha, "b" * 40]),
                                 ("- first-agreement\n- first-agreement-note | x\nfirst-agreement | y\n", [])):
            with self.subTest(record=record):
                self.write(f"{WORK}/progress.md", record)
                self.commit("Record the agreement")
                self.assertEqual(agreement(WORK), "".join(f"{WORK}\t{name}\n" for name in expected))
        # An uncommitted line is not an agreement.
        self.write(f"{WORK}/progress.md", f"- first-agreement | {sha} | {ANSWER}\n")
        self.assertEqual(agreement(WORK), "")

    def test_first_agreement_requires_the_humans_answer(self):
        self.ticket = TICKET
        self.write(f"{TICKET}/scope.md", f"- {CRITERION}\n")
        self.write(f"{TICKET}/checklist.md", CHECKED)
        self.agreed = self.commit("Agree with the current gate")
        confirmed = (self.repo / TICKET / "progress.md").read_text(encoding="utf-8")
        line = f"- first-agreement | {self.agreed}"
        for label, record, message in (
            ("no record", "", "の行が無い"),
            ("record without the answer field", f"{line}\n", "人の明示回答が無い"),
            ("empty answer", f"{line} | \n", "人の明示回答が無い"),
            ("separator without an answer", f"{line} |\n", "人の明示回答が無い"),
            ("answer recorded for another commit", f"- first-agreement | {'0' * 40} | {ANSWER}\n", "の行が無い"),
            ("two records", f"{line} | {ANSWER}\n" * 2, "の行が複数ある"),
        ):
            with self.subTest(label):
                if record:
                    self.write(f"{TICKET}/progress.md", confirmed + record)
                    self.commit(f"Record the agreement with {label}")
                for command in ("test", "ready"):
                    error = self.gate(command, success=False)
                    self.assertTrue(error.startswith(f"pdh: {TICKET}/progress.md: first-agreement | {self.agreed} "), error)
                    self.assertIn(message, error)
                    self.assertIn("次にすること", error.splitlines()[0])
                self.assertFalse((self.repo / TICKET / "suite-pass").exists())
        # The answer may itself contain the field separator.
        self.write(f"{TICKET}/progress.md", confirmed + f"{line} | {ANSWER} | 範囲は一覧だけ\n")
        self.commit("Record what the human answered")
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")

    def test_agreement_before_the_answer_field_keeps_its_format(self):
        # The gate at the agreed commit is the one from just before the answer became a field.
        self.ticket = TICKET
        script = self.repo / "pdh/scripts/pdh.py"
        current = script.read_text(encoding="utf-8")
        previous = "".join(line for line in current.splitlines(keepends=True)
                           if not line.startswith("FIRST_AGREEMENT_FORMAT = "))
        self.assertNotEqual(previous, current)
        script.write_text(previous, encoding="utf-8")
        self.write(f"{TICKET}/scope.md", f"- {CRITERION}\n")
        self.write(f"{TICKET}/checklist.md", CHECKED)
        self.agreed = self.commit("Agree with the gate that had no answer field")
        self.record_agreement(answer="")
        script.write_text(current, encoding="utf-8")
        self.commit("Update PDH")
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")
        # An agreement made after the update is held to the new format.
        self.agreed = self.git("rev-parse", "HEAD")
        self.record_agreement(answer="")
        for command in ("test", "ready"):
            self.assertIn("人の明示回答が無い", self.gate(command, success=False))

    def test_ticket_started_with_previous_gate_reads_previous_approval(self):
        script = "pdh/scripts/pdh.py"
        checker = "pdh/scripts/check_ticket_name.py"
        entry = "pdh/checks/ticket-name.sh"
        (self.repo / entry).unlink()
        (self.repo / checker).unlink()
        legacy = "scripts/pdh.py"
        (self.repo / script).unlink()
        self.write(legacy, "# gate from before the re-agreement format change\n")
        self.agreed = self.commit("Start ticket with the previous gate")
        self.write("product-brief.md", "# Revised brief\n")
        revised = self.commit("Revise brief")
        self.record_reagreement(revised, "改訂を承認", ())
        self.commit("Record approval under the previous format")
        (self.repo / legacy).unlink()
        shutil.copyfile(ROOT / script, self.repo / script)
        shutil.copyfile(ROOT / checker, self.repo / checker)
        (self.repo / entry).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / entry, self.repo / entry)
        self.commit("Update PDH")
        self.gate("test")
        self.write("product-brief.md", "# Updated again\n")
        revised_again = self.commit("Change brief after updating PDH")
        self.record_reagreement(revised_again, "次の変更も承認", ())
        self.commit("Add an approval in the obsolete format")
        self.gate("test", success=False)

    def test_changed_brief_requires_committed_current_reagreement(self):
        self.write("product-brief.md", "# Revised brief\n")
        revised = self.commit("Revise brief")
        self.gate("test", success=False)

        self.record_reagreement(revised, "依頼者が Brief の変更を承認した")
        self.gate("test", success=False)
        self.commit("Record explicit approval")

        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")

        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n- 詳細を確認できる\n")
        self.commit("Revise scope after approval")
        self.gate("ready", success=False)
        self.gate("test", success=False)

    def test_return_to_original_brief_requires_another_reagreement(self):
        self.write("product-brief.md", "# Revised brief\n")
        revised = self.commit("Revise brief")
        self.record_reagreement(revised, "依頼者が Brief の変更を承認した")
        self.commit("Record explicit approval")
        self.gate("test")

        self.write("product-brief.md", "# Brief\n")
        restored = self.commit("Return to original brief")
        self.gate("test", success=False)

        self.record_reagreement(restored, "依頼者が元の Brief に戻すことを承認した")
        self.commit("Record explicit approval to restore brief")
        revision = self.run_suite()
        self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
        self.gate("ready")

    def relabel(self, *flags):
        return subprocess.run([sys.executable, "pdh/scripts/pdh.py", "relabel", *flags], cwd=self.repo,
                              capture_output=True, text=True, check=True).stdout

    def test_agreement_under_the_former_labels_is_read_through_the_table_after_relabel(self):
        # Agreed under a release without pdh_relabel.py, with the labels of that time; that commit cannot be rewritten.
        self.ticket = TICKET
        relabel = self.repo / "pdh/scripts/pdh_relabel.py"
        current = relabel.read_bytes()
        relabel.unlink()
        self.write(f"{TICKET}/scope.md", f"- {CRITERION}\n", confirm=False)
        self.write(f"{TICKET}/checklist.md", "- [x] 結果を判別できる。\n  根拠: 表示に対象の名前がある。\n")
        self.write(f"{TICKET}/progress.md", "- AC通読 | 利用者が結果を見られる | 指摘なし | 直しなし\n"
                                            f"- AC確認 | {CRITERION} | 一覧の画面 | 表示できる\n")
        self.agreed = self.commit("Agree under the former labels")
        with (self.repo / TICKET / "progress.md").open("a", encoding="utf-8") as progress:
            progress.write(f"- 初回合意 | {self.agreed} | {ANSWER}\n")
        self.commit("Record the agreement under the former labels")
        relabel.write_bytes(current)
        self.commit("Update PDH")
        # Until the records are rewritten the gate does not count them, and says what to run.
        stopped = self.gate("test", success=False)
        self.assertIn("first-agreement", stopped)
        self.assertIn("pdh.py relabel", stopped)
        listed = self.relabel()
        self.assertIn(f"update\t{TICKET}/progress.md", listed)
        self.assertIn(f"update\t{TICKET}/checklist.md", listed)
        self.assertEqual(self.relabel(), "pdh-relabel: 書き換える記録は無い\n")
        self.assertIn(f"- first-agreement | {self.agreed} | {ANSWER}",
                      (self.repo / TICKET / "progress.md").read_text(encoding="utf-8"))
        self.commit("Relabel the records")
        revision = self.run_suite()
        evidence = (f"- {CRITERION} | {revision} | 一覧に期待した結果が表示された\n\n## 反例確認\n"
                    f"- 許容 | {revision} | 一覧を再読込した | 結果が残った | 履歴のみ / 再読込 / 再発時\n"
                    f"\n## 差分レビュー\n- 問題なし | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
        self.write(f"{TICKET}/evidence.md", evidence)
        self.commit("Record evidence under the former labels")
        self.assertIn("pdh.py relabel", self.gate("ready", success=False))
        self.relabel()
        text = (self.repo / TICKET / "evidence.md").read_text(encoding="utf-8")
        self.assertIn("## counterexample\n- accepted | ", text)
        self.assertIn(" | impact: 履歴のみ / workaround: 再読込 / revisit: 再発時\n", text)
        self.assertIn("## diff-review\n- ok | ", text)
        self.commit("Relabel the evidence")
        self.gate("ready")

    def test_lines_written_with_the_former_labels_after_the_update_are_not_counted(self):
        # This agreement's tree has pdh_relabel.py: its records are read as written, the former labels not counted.
        self.ticket = TICKET
        self.write(f"{TICKET}/scope.md", f"- {CRITERION}\n", confirm=False)
        self.write(f"{TICKET}/checklist.md", CHECKED)
        self.write(f"{TICKET}/progress.md", "- AC通読 | 利用者が結果を見られる | 指摘なし | 直しなし\n"
                                            f"- AC確認 | {CRITERION} | 一覧の画面 | 表示できる\n")
        self.agreed = self.commit("Agree with the former labels after the update")
        self.record_agreement()
        stopped = self.gate("test", success=False)
        self.assertIn("has no ac-check line", stopped)
        self.assertIn("pdh.py relabel", stopped)
        # Rewriting them now does not help: the agreed commit is what is read.
        self.relabel()
        self.commit("Relabel after the agreement")
        self.assertIn("has no ac-check line", self.gate("test", success=False))

    def test_relabelled_legacy_reagreement_is_no_longer_told_from_the_obsolete_format(self):
        # A 4-field re-agreement is told by the gate at the commit that wrote the line (git blame). Rewriting the line
        # makes that the relabel commit, whose gate has the current format: known-limits keeps this.
        self.move_ticket()
        script, legacy = "pdh/scripts/pdh.py", "scripts/pdh.py"
        (self.repo / script).unlink()
        self.write(legacy, "# gate from before the re-agreement format change\n")
        self.agreed = self.commit("Start ticket with the previous gate")
        self.write("product-brief.md", "# Revised brief\n")
        revised = self.commit("Revise brief")
        with (self.repo / TICKET / "progress.md").open("a", encoding="utf-8") as progress:
            progress.write(f"- 再合意 | {self.agreed} | {revised} | 改訂を承認\n")
        self.commit("Record approval under the previous format")
        (self.repo / legacy).unlink()
        shutil.copyfile(ROOT / script, self.repo / script)
        self.commit("Update PDH")
        self.relabel()
        self.commit("Relabel the records")
        self.assertIn("expected re-agreement", self.gate("test", success=False))
