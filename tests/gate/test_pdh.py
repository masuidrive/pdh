import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


# This suite may itself be run inside a worker that `pdh.py worker` started: what it tests runs as the PM's.
os.environ.pop("PDH_WORKER", None)
ROOT = Path(__file__).resolve().parents[2]
TICKET_NAME = "261125-120000-fix-login"
WORK = f"work/{TICKET_NAME}"
TICKET = f"tickets/{TICKET_NAME}"
CRITERION = "利用者が結果を確認できる"
ALTERNATIVES = "- alternatives | 表示の条件 | 同じ原因の記録なし | 今の AC、作らない案\n"
COMPARISON = ("上流は位置の代わりに範囲を返す", "元の意味を保つが位置を返せない", "範囲を返せるが値の意味が変わる")
COUNTEREXAMPLE = "- ok | {revision} | 一覧を再読込した | 結果が残った | 継続\n"
REVIEW = "\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n"
ACCEPTED_ACTION = "impact: 履歴のみ / workaround: 再読込 / revisit: 再発時"
ACCEPTED_TODO_PREAMBLE = "TODO: 処置を書く。accepted なら "
ACCEPTED_PREAMBLES = ("そのまま受け入れる。", "受け入れる / ", "revisit: x / ", ACCEPTED_TODO_PREAMBLE)
ACCEPTED_PREAMBLE_REASON = "`impact:` が処置の欄の先頭に無い"
ACCEPTED_PREAMBLE_FIX = "前置きの文を除き、欄の先頭から `impact: … / workaround: … / revisit: …` と書く"
ACCEPTED_FORMAT_ERROR = "accepted requires impact: … / workaround: … / revisit: …"
ACCEPTED_WRITTEN_MARKERS = "impact: 履歴のみ… / workaround: ... / revisit: 再発時"
ACCEPTED_PLACEHOLDER_FIX = "`…` を影響・回避・見直す条件の文に書き換える"
ACCEPTED_TEMPLATE_ACTION = "impact: … / workaround: … / revisit: …"
ACCEPTED_ALL_FIELDS = "`impact:`・`workaround:`・`revisit:`"
REVIEW_SHAPE_ERRORS = {
    "counterexample": "expected 判定 | SHA | 操作 | 観察結果 | 処置",
    "diff-review": "expected 判定 | SHA | 読んだ範囲 | 指摘 | 処置",
}
ACCEPTED_PLACEHOLDER_CASES = (
    ("", ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, False),
    ("", "impact: 履歴のみ / workaround: … / revisit: 再発時", "`workaround:`", False),
    ("", "impact:   ……   / workaround: 再読込 / revisit: …", "`impact:`・`revisit:`", False),
    ("受け入れる。", ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, False),
    ("受け入れる / ", "impact: 履歴のみ / workaround: … / revisit: 再発時", "`workaround:`", False),
    (ACCEPTED_TODO_PREAMBLE, ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, False),
    ("", ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, True),
    ("受け入れる。", ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, True),
    (ACCEPTED_TODO_PREAMBLE, ACCEPTED_TEMPLATE_ACTION, ACCEPTED_ALL_FIELDS, True),
)


SUITE_HEADER = (ROOT / "pdh/scripts/test-all.sh").read_text().splitlines()[1].replace("../scripts", "../pdh/scripts")
COUNT_SUITE = 'printf "run\\n" >> "$(git rev-parse --git-path suite-runs)"\n'
SHEBANG_CASES = (
    (("-o", "errexit"), 'echo "test A: fail"; false\n', 'echo "test A: fail"\n', "test A: fail\n"),
    (("-eu",), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 'value=ok\n: "$value"\n', ""),
    (("-e", "-o", "pipefail"), "false | true\n", "true | true\n", ""),
)
PRINT_SHELL = """printf '%s\\n' "${BASH:-}" "$-" "$(if [ -n "${BASH:-}" ]; then set +o; shopt -p; fi)"
"""

RUN_ON_SUITE_TTY = """
import errno
import os
import sys
import termios

stdout = os.dup(1)
pid, master = os.forkpty()
if pid == 0:
    os.dup2(stdout, 1)
    os.close(stdout)
    # Preserve stderr bytes by disabling the PTY's newline conversion.
    attributes = termios.tcgetattr(2)
    attributes[1] &= ~termios.OPOST
    termios.tcsetattr(2, termios.TCSANOW, attributes)
    os.execvp(sys.argv[1], sys.argv[1:])
os.close(stdout)
try:
    while True:
        try:
            chunk = os.read(master, 65536)
        except OSError as error:
            if error.errno != errno.EIO:
                raise
            break
        if not chunk:
            break
        sys.stderr.buffer.write(chunk)
finally:
    os.close(master)
    _, status = os.waitpid(pid, 0)
sys.exit(os.waitstatus_to_exitcode(status))
"""


def install_alternate_bash(path):
    # Preserve a different $BASH across exec, even where macOS refuses to run a copy of /bin/bash.
    path.write_text('#!/bin/bash\nexec -a "$0" /bin/bash "$@"\n')
    path.chmod(0o755)


SHEBANG_LAUNCHES = (
    *((f"#!/bin/bash {option}", ("/bin/bash",), "scripts/test-all.sh")
       for option in ("-E", "-T", "-C", "-f", "-O extglob", "-l", "--posix", "+B", "-v", "-o emacs", "-m", "-e -u")),
    ("#!/usr/bin/env -S LC_ALL=C bash -eu", ("bash", "-e"), "scripts/test-all.sh"),
    ("#!/usr/bin/env -S LC_ALL=C bash -eu", ("bash", "-eu"), "scripts/test-all.sh"),
    ("#!/usr/bin/env -S -i bash -eu", ("bash", "-eu"), "scripts/test-all.sh"),
    ("#!/bin/bash", ("bash",), "scripts/test-all.sh"),
    ("#!/bin/sh", ("bash",), "scripts/test-all.sh"),
    ("#!/bin/sh", ("sh",), "scripts/test-all.sh"),
    ("#!/usr/bin/env bash", ("bash", "-e"), "scripts/test-all.sh"),
    ("#!/usr/bin/env bash", ("bash",), "scripts/test-all.sh"),
    ("#!/usr/bin/env bash", ("bash",), "test-all.sh"),
)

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
        self.git("init", "-qb", "main")
        self.git("config", "user.name", "PDH Test")
        self.git("config", "user.email", "pdh@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.write("product-brief.md", "# Brief\n")
        self.write(".ticket-config.yaml", 'default_branch: main\npre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"\n')
        self.write(f"{WORK}/checklist.md", CHECKED)
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\nexit 0\n")
        self.write("scripts/pdh.py", '# Previous gate\nREAGREEMENT_FORMAT = ()\n')
        self.agreed = self.commit("Original agreement")
        (self.repo / "pdh/checks").mkdir(parents=True)
        (self.repo / "pdh/scripts").mkdir()
        (self.repo / "scripts/pdh.py").unlink()
        for script in ("pdh/scripts/pdh.py", "pdh/scripts/pdh_branch.py",
                       "pdh/scripts/pdh_relabel.py", "pdh/scripts/check_ticket_name.py",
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
                progress.write(ALTERNATIVES)
                progress.write("- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
                for line in contents.splitlines():
                    if line.startswith("- "):
                        progress.write(f"- ac-check | {line[2:].strip()} | 一覧の画面と保存の処理 | 表示できる\n")

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def gate(self, command, *, success=True):
        if command == "test":
            # Exercise the test-phase checks directly for preconditions shared with ready.
            entry = ["-B", "-c", """
import sys
sys.path.insert(0, "pdh/scripts")
import pdh
try:
    with pdh.ticket_validation("test", *sys.argv[1:]):
        pass
except (pdh.GateError, OSError) as error:
    hint = pdh.relabel_hint(sys.argv[1])
    if hint:
        print(f"pdh: {hint}", file=sys.stderr)
    print(f"pdh: {error}", file=sys.stderr)
    sys.exit(1)
"""]
        else:
            entry = ["pdh/scripts/pdh.py", command]
        result = subprocess.run([sys.executable, *entry, self.ticket, self.agreed],
                                cwd=self.repo, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        return result.stderr

    def run_suite(self):
        self.gate("test")
        head = self.git("rev-parse", "HEAD")
        self.write(f"{self.ticket}/suite-pass", head + "\n")
        return head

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

    def test_constraint_the_previous_suite_command_is_a_usage_error(self):
        """制約: 旧コマンドを呼ぶと使い方の誤りで終わる。"""
        for args in ([self.ticket, self.agreed], ["--at", "HEAD", self.ticket]):
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "test", *args],
                                        cwd=self.repo, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("usage:", result.stderr)
                self.assertFalse((self.repo / self.ticket / "suite-pass").exists())

    def configure_suite(self, body='echo "suite ran"\n'):
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\n" + SUITE_HEADER + "\n" + COUNT_SUITE + body)
        return self.commit("Configure the suite")

    def suite(self, *args, cwd=None, status=0, **env):
        result = subprocess.run(["bash", "scripts/test-all.sh", *args], cwd=cwd or self.repo,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                env={**os.environ, **env}, timeout=10)
        self.assertEqual(result.returncode, status, result.stdout)
        return result.stdout.splitlines()

    def suite_runs(self, cwd=None):
        path = subprocess.check_output(["git", "rev-parse", "--git-path", "suite-runs"],
                                       cwd=cwd or self.repo, text=True).strip()
        runs = (cwd or self.repo) / path
        return len(runs.read_text().splitlines()) if runs.is_file() else 0

    def assert_reused(self, output, commit):
        self.assertEqual(len(output), 1, output)
        self.assertIn(commit, output[0])
        self.assertIn("pdh-suite/", output[0])

    def test_suite_is_not_run_again_for_the_same_tree_and_environment(self):
        head = self.configure_suite()
        self.assertEqual(self.suite(), ["suite ran"])
        self.assert_reused(self.suite(), head)
        self.assertEqual(self.suite_runs(), 1)
        self.assertEqual(self.suite(PDH_SUITE_RERUN="1"), ["suite ran"])

        self.write(f"{TICKET}/tests/probe.sh", "# ticket test\n")
        self.commit("Add a ticket test")
        self.assert_reused(self.suite(), head)
        self.assertEqual(self.suite_runs(), 2)

        self.write("app.txt", "product change\n")
        self.commit("Change the product")
        self.assertEqual(self.suite(), ["suite ran"])
        self.assertEqual(self.suite_runs(), 3)

        pin = self.repo / ".git/tool"
        pin.write_text("one")
        self.write("scripts/test-env.sh", f'printf "PIN=%s\\nMODE=%s\\n" "{pin}" "$MODE"\n')
        self.configure_suite('printf "%s: " "$MODE"; cat "$PIN"; echo\n')
        self.assertEqual(self.suite(MODE="a"), ["a: one"])
        self.assertEqual(self.suite(MODE="b"), ["b: one"])
        pin.write_text("two")
        self.assertEqual(self.suite(MODE="b"), ["b: two"])
        self.assertEqual(self.suite_runs(), 6)

    def test_suite_records_a_pass_when_only_ticket_files_are_committed_during_the_run(self):
        self.write("app.txt", "before\n")
        self.configure_suite(
            'touch .git/suite-started\n'
            'while [ ! -f .git/suite-release ]; do sleep 0.05; done\n'
            'echo "suite ran"\n'
        )
        started = self.repo / ".git/suite-started"
        release = self.repo / ".git/suite-release"
        records = self.repo / ".git/pdh-suite"
        for path, commit_change in (("app.txt", False), ("app.txt", True), ("tickets/t1/progress.md", True)):
            with self.subTest(path=path, commit=commit_change):
                head = self.git("rev-parse", "HEAD")
                previous_records = set(records.glob("*.txt"))
                started.unlink(missing_ok=True)
                release.unlink(missing_ok=True)
                with subprocess.Popen(["bash", "scripts/test-all.sh"], cwd=self.repo,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
                    try:
                        deadline = time.monotonic() + 10
                        while not started.exists() and process.poll() is None and time.monotonic() < deadline:
                            time.sleep(0.05)
                        self.assertTrue(started.exists(), "The suite body did not start")
                        self.write(path, "changed during the suite\n")
                        if commit_change:
                            self.commit(f"Change {path} during the suite")
                        if path.startswith("tickets/"):
                            self.write("tickets/t1/workers.json", "{}\n")
                    finally:
                        release.touch()
                        output, errors = process.communicate(timeout=10)
                self.assertEqual(output.splitlines(), ["suite ran"])
                if path.startswith("tickets/"):
                    self.assertEqual(process.returncode, 0, errors)
                    self.assert_reused(self.suite(), head)
                else:
                    if not commit_change:
                        self.git("restore", path)
                    with self.subTest(check="exit"):
                        self.assertNotEqual(process.returncode, 0, errors)
                    with self.subTest(check="diagnostic"):
                        self.assertIn("試験のあいだに tickets/ の外が変わった", errors)
                        self.assertIn(path, errors)
                    with self.subTest(check="cache"):
                        self.assertEqual(set(records.glob("*.txt")), previous_records)
                    # Keep the two product cases on separate cache keys, even if they regress.
                    self.write(path, "next baseline\n")
                    self.commit("Set up the next suite run")
        self.assertEqual(self.suite_runs(), 3)

    def test_suite_reports_files_changed_by_the_body(self):
        self.write("app.txt", "before\n")
        self.configure_suite('printf "body stderr" >&2\nprintf "changed\\n" > "$SUITE_PATH"\nexit "$SUITE_EXIT"\n')
        for path, exit_code in (("app.txt", 0), ("generated.txt", 0), ("app.txt", 3)):
            with self.subTest(path=path, exit_code=exit_code):
                result = subprocess.run(["bash", "scripts/test-all.sh"], cwd=self.repo, capture_output=True,
                                        text=True, timeout=10,
                                        env={**os.environ, "SUITE_PATH": path, "SUITE_EXIT": str(exit_code),
                                             "PDH_SUITE_RERUN": "1"})
                if path == "app.txt":
                    self.git("restore", path)
                else:
                    (self.repo / path).unlink()
                with self.subTest(check="exit"):
                    if exit_code:
                        self.assertEqual(result.returncode, exit_code, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, result.stderr)
                with self.subTest(check="diagnostic"):
                    self.assertIn("試験のあいだに tickets/ の外が変わった", result.stderr)
                    self.assertIn(path, result.stderr)
                with self.subTest(check="cache"):
                    self.assertEqual(list((self.repo / ".git/pdh-suite").glob("*.txt")), [])

    def test_suite_reports_a_file_changed_while_waiting_for_its_lock(self):
        self.write("app.txt", "before\n")
        self.configure_suite()
        self.assertEqual(self.suite(), ["suite ran"])
        records = self.repo / ".git/pdh-suite"
        record, = records.glob("*.txt")
        saved_result = record.read_bytes()
        waiting = self.repo / ".git/suite-waiting"
        self.write(".git/sitecustomize.py", """import fcntl
from pathlib import Path

flock = fcntl.flock

def notify_contention(fd, operation):
    try:
        return flock(fd, operation | fcntl.LOCK_NB)
    except BlockingIOError:
        Path(".git/suite-waiting").touch()
        return flock(fd, operation)

fcntl.flock = notify_contention
""")
        environment = {**os.environ, "PYTHONPATH": str(self.repo / ".git"), "PDH_SUITE_RERUN": "0"}
        with record.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with subprocess.Popen(["bash", "scripts/test-all.sh"], cwd=self.repo, env=environment,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
                try:
                    deadline = time.monotonic() + 10
                    while not waiting.exists() and process.poll() is None and time.monotonic() < deadline:
                        time.sleep(0.05)
                    self.assertTrue(waiting.exists(), "The suite did not wait for the lock")
                    self.write("app.txt", "changed during the lock wait\n")
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
                    output, errors = process.communicate(timeout=10)
        self.assertEqual(output, "suite ran\n")
        self.assertNotEqual(process.returncode, 0, errors)
        self.assertRegex(errors, r"(?m)^suite-tree-changed: .*app\.txt")
        self.assertEqual([result.read_bytes() for result in records.glob("*.txt")], [saved_result])

    def test_suite_with_arguments_only_reuses_a_full_pass(self):
        head = self.configure_suite('printf "suite ran: %s\\n" "$*"\n')
        self.assertEqual(self.suite("quick"), ["suite ran: quick"])
        self.assertEqual(list((self.repo / ".git/pdh-suite").glob("*.txt")), [])
        self.assertEqual(self.suite(), ["suite ran: "])
        self.assert_reused(self.suite("quick"), head)
        self.assertEqual(self.suite_runs(), 2)

    def test_suite_with_arguments_reports_a_file_changed_by_the_body(self):
        self.write("app.txt", "before\n")
        self.configure_suite('printf "%s\\n" "$1" > app.txt\nexit "$SUITE_EXIT"\n')
        for exit_code in (0, 3):
            with self.subTest(exit_code=exit_code):
                result = subprocess.run(["bash", "scripts/test-all.sh", "quick"], cwd=self.repo,
                                        capture_output=True, text=True, timeout=10,
                                        env={**os.environ, "SUITE_EXIT": str(exit_code)})
                self.assertEqual((self.repo / "app.txt").read_text(), "quick\n")
                self.git("restore", "app.txt")
                with self.subTest(check="exit"):
                    if exit_code:
                        self.assertEqual(result.returncode, exit_code, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, result.stderr)
                self.assertRegex(result.stderr, r"(?m)^suite-tree-changed: .*app\.txt")
                self.assertEqual(list((self.repo / ".git/pdh-suite").glob("*.txt")), [])

    def test_suite_does_not_record_success_with_missing_shebang_options(self):
        script = self.repo / "scripts/test-all.sh"
        script.chmod(0o644)
        records = self.repo / ".git/pdh-suite"
        errexit = (("-e",), 'echo "test A: fail"; false\n', "", "test A: fail\n")
        nounset = (("-o", "nounset"), SHEBANG_CASES[1][1], "", "")
        cases = (errexit, *SHEBANG_CASES, nounset)
        manual_commands = (("sh",), ("bash",), ("bash", "-e"), ("bash", "-e"), ("bash",))
        for (options, failing, _, prefix), command in zip(cases, manual_commands):
            with self.subTest(options=options, command=command):
                script.write_text(f"#!/bin/bash {' '.join(options)}\n" + SUITE_HEADER + "\n" +
                                  COUNT_SUITE + failing + 'echo "test B: ok"\n')
                self.commit("Use shebang options to stop after a failure")
                runs = self.suite_runs()
                manual = subprocess.run([*command, "scripts/test-all.sh"], cwd=self.repo,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual((manual.returncode, manual.stdout, manual.stderr),
                                 (0, prefix + "test B: ok\n", ""))
                matching = subprocess.run(["bash", *options, "scripts/test-all.sh"], cwd=self.repo,
                                          capture_output=True, text=True, timeout=10)
                self.assertEqual((matching.returncode, matching.stdout), (1, prefix), matching.stderr)
                self.assertEqual(self.suite_runs(), runs + 2)
                self.assertEqual(list(records.glob("*.txt")), [])

    def test_suite_records_and_reuses_success_with_all_shebang_options(self):
        script = self.repo / "scripts/test-all.sh"
        script.chmod(0o644)
        records = self.repo / ".git/pdh-suite"
        errexit = (("-e",), "", "", "")
        # Options the helper does not check, some of which Bash leaves out of $- and set +o even when
        # they are given (histexpand in bash 3.2, monitor without a terminal).
        unseen = [((*options,), "", "", "") for options in (["-H"], ["-m"], ["-o", "histexpand"], ["-o", "monitor"])]
        for options, _, passing, prefix in (errexit, *unseen, *SHEBANG_CASES):
            script.write_text(f"#!/bin/bash {' '.join(options)}\n" + SUITE_HEADER + "\n" +
                              COUNT_SUITE + passing + 'echo "test B: ok"\n')
            head = self.commit("Use shebang options in a passing suite")
            with self.subTest(options=options):
                runs = self.suite_runs()
                result = subprocess.run(["bash", *options, "scripts/test-all.sh"], cwd=self.repo,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual((result.returncode, result.stdout), (0, prefix + "test B: ok\n"), result.stderr)
                if not {"-m", "monitor"} & set(options):  # bash 5 can warn that there is no job control
                    self.assertEqual(result.stderr, "")
                self.assertEqual(len(list(records.glob("*.txt"))), 1)
                self.assert_reused(self.suite(), head)
                self.assertEqual(self.suite_runs(), runs + 1)
                next(records.glob("*.txt")).unlink()

    def test_suite_fallback_preserves_recording_without_the_checked_options(self):
        for shebang in ("#!/usr/bin/env bash", "#!/bin/bash -O extglob", "#!/bin/bash -l",
                        "#!/bin/sh -", "#!/bin/zsh -e", "#!/bin/bash -v", "#!/bin/bash -o emacs",
                        "# no shebang"):
            (self.repo / "scripts/test-all.sh").chmod(0o755 if shebang == "# no shebang" else 0o644)
            for errexit in (False, True):
                for fails in (False, True):
                    with self.subTest(shebang=shebang, errexit=errexit, fails=fails):
                        self.write("scripts/test-all.sh", shebang + "\n" + SUITE_HEADER + "\n" +
                                   ("false\n" if fails else "") + 'echo "suite ran"\n')
                        self.commit("Configure a suite without the options the helper checks")
                        options = ["-e"] if errexit else []
                        result = subprocess.run(["bash", *options, "scripts/test-all.sh"], cwd=self.repo,
                                                capture_output=True, text=True, timeout=10)
                        stopped = fails and errexit
                        self.assertEqual((result.returncode, result.stdout, result.stderr),
                                         (1, "", "") if stopped else (0, "suite ran\n", ""))
                        saved = list((self.repo / ".git/pdh-suite").glob("*.txt"))
                        records_success = not stopped and (errexit or shebang != "#!/bin/zsh -e")
                        self.assertEqual(len(saved), int(records_success))
                        for path in saved:
                            path.unlink()

    def suite_launch_environment(self):
        bindir = self.repo / ".git/suite-bin"
        bindir.mkdir(exist_ok=True)
        install_alternate_bash(bindir / "bash")
        return {**os.environ, "PATH": str(bindir) + os.pathsep + os.environ["PATH"], "LC_ALL": "POSIX"}

    def configure_launch_suite(self, shebang, body=PRINT_SHELL, *, mode=0o755):
        self.write("scripts/test-all.sh", shebang + "\n" + SUITE_HEADER + "\n" + COUNT_SUITE + body)
        (self.repo / "scripts/test-all.sh").chmod(mode)
        return self.commit("Configure a suite to compare launch settings")

    def run_launch_suite(self, command, script, environment):
        cwd = self.repo if "/" in script.removeprefix("./") else self.repo / "scripts"
        return subprocess.run([*command, script], cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=20)

    def suite_terminal_environment(self):
        try:
            master, slave = os.openpty()
        except OSError as error:
            self.skipTest(f"os.openpty failed: {error}")
        os.close(master)
        os.close(slave)
        environment = {**os.environ, "HOME": str(self.repo / ".git"), "TERM": "dumb"}
        environment.pop("BASH_ENV", None)
        environment.pop("PDH_SUITE_RERUN", None)
        return environment

    def run_suite_on_terminal(self, command, environment):
        return subprocess.run([sys.executable, "-S", "-c", RUN_ON_SUITE_TTY, *command],
                              cwd=self.repo, env=environment, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=20)

    def test_suite_records_and_reuses_direct_passes_on_a_terminal(self):
        """Skip only when os.openpty() cannot allocate a test terminal."""
        environment = self.suite_terminal_environment()
        records = self.repo / ".git/pdh-suite"
        for option in ("-i", "-m", ""):
            with self.subTest(option=option):
                head = self.configure_launch_suite(f"#!/bin/bash {option}".rstrip(), 'echo "suite ran"\n')
                runs = self.suite_runs()
                first = self.run_suite_on_terminal(["./scripts/test-all.sh"], environment)
                self.assertEqual((first.returncode, first.stdout), (0, "suite ran\n"), first.stderr)
                saved = list(records.glob("*.txt"))
                self.assertEqual(len(saved), 1)
                second = self.run_suite_on_terminal(["./scripts/test-all.sh"], environment)
                self.assertEqual(second.returncode, 0, second.stderr)
                self.assert_reused(second.stdout.splitlines(), head)
                self.assertEqual(self.suite_runs(), runs + 1)
                saved[0].unlink()

    def test_suite_records_a_manual_terminal_pass_only_if_settings_match(self):
        """Skip only when os.openpty() cannot allocate a test terminal."""
        environment = self.suite_terminal_environment()
        shebang = "#!/bin/bash -m"
        self.configure_launch_suite(shebang, 'echo "suite ran"\n')
        oracle = self.repo / ".git/launch-settings.sh"
        oracle.write_text(shebang + "\n" + PRINT_SHELL)
        oracle.chmod(0o755)
        launches = [self.run_suite_on_terminal([*launcher, str(oracle)], environment)
                    for launcher in ((), ("/bin/bash",))]
        for result in launches:
            self.assertEqual(result.returncode, 0, result.stderr)
        direct, manual = (result.stdout.split("\n", 1) for result in launches)
        matches = (os.path.realpath(direct[0]), direct[1]) == (os.path.realpath(manual[0]), manual[1])

        result = self.run_suite_on_terminal(["/bin/bash", "scripts/test-all.sh"], environment)
        self.assertEqual((result.returncode, result.stdout), (0, "suite ran\n"), result.stderr)
        self.assertEqual(len(list((self.repo / ".git/pdh-suite").glob("*.txt"))), int(matches))
        self.assertEqual(self.suite_runs(), 1)

    def test_suite_probe_discards_terminal_output(self):
        """Skip only when os.openpty() cannot allocate a test terminal."""
        environment = self.suite_terminal_environment()
        self.configure_launch_suite("#!/bin/bash -x", 'echo "suite ran"\n')
        startup = self.repo / ".git/startup"
        startups = self.repo / ".git/outer-startups"
        startup.write_text("""echo 'startup on stderr' >&2
if [ -z "${_PDH_SUITE_BODY:-}" ]; then
    echo startup >> .git/outer-startups
    if [ "$(wc -l < .git/outer-startups)" -eq 2 ]; then
        awk 'BEGIN { for (i = 0; i < 16384; i++) print "probe only" }' >&2
    fi
fi
""")
        environment["BASH_ENV"] = str(startup)
        script = ["./scripts/test-all.sh"]
        # A dirty tree takes the same body path without attempting to record.
        dirty = self.repo / "dirty"
        dirty.touch()
        reference = self.run_suite_on_terminal(script, environment)
        dirty.unlink()
        startups.unlink()
        clean = self.run_suite_on_terminal(script, environment)
        self.assertEqual((reference.returncode, reference.stdout), (0, "suite ran\n"), reference.stderr)
        self.assertEqual((clean.returncode, clean.stdout, clean.stderr),
                         (reference.returncode, reference.stdout, reference.stderr))
        self.assertIn("+ echo 'suite ran'", clean.stderr)
        self.assertEqual(clean.stderr.splitlines().count("startup on stderr"), 2)
        self.assertEqual(len(list((self.repo / ".git/pdh-suite").glob("*.txt"))), 1)

    def test_constraint_suite_probe_timeout_leaves_no_record(self):
        """制約: 比較用の起動が時間切れになると記録しない。os.openpty() が失敗した場合は端末ありの確認だけ飛ばす。"""
        installed = self.repo / "pdh/scripts/pdh.py"
        source = installed.read_text()
        shortened = source.replace("SUITE_PROBE_TIMEOUT = 10", "SUITE_PROBE_TIMEOUT = 0.8")
        if shortened == source:
            # The comparison revision 7bb947d uses a literal timeout.
            shortened = source.replace("timeout=10, check=False", "timeout=0.8, check=False")
        installed.write_text(shortened)
        self.configure_launch_suite("#!/bin/bash", 'echo "suite ran"\n')
        startup = self.repo / ".git/startup"
        startup.write_text("""if [ -z "${_PDH_SUITE_BODY:-}" ]; then
    echo startup >> .git/outer-startups
    if [ "$(wc -l < .git/outer-startups)" -eq 2 ]; then
        if [ -t 2 ]; then
            python3 -c 'import os, signal; signal.alarm(4)
while True:
    os.write(2, b"probe only\\n" * 1024)'
        else
            sleep 3
        fi
    fi
fi
""")
        script = "./scripts/test-all.sh"
        startups = self.repo / ".git/outer-startups"
        records = self.repo / ".git/pdh-suite"
        for terminal in (False, True):
            with self.subTest(terminal=terminal):
                environment = self.suite_terminal_environment() if terminal else os.environ.copy()
                environment["BASH_ENV"] = str(startup)
                startups.unlink(missing_ok=True)
                for saved in records.glob("*.txt"):
                    saved.unlink()
                runs = self.suite_runs()
                if terminal:
                    result = self.run_suite_on_terminal([script], environment)
                else:
                    result = self.run_launch_suite((), script, environment)
                self.assertEqual((result.returncode, result.stdout), (0, "suite ran\n"), result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(list(records.glob("*.txt")), [])
                self.assertEqual(startups.read_text().splitlines(), ["startup"] * 2)
                self.assertEqual(self.suite_runs(), runs + 1)

    def test_constraint_suite_does_not_record_when_the_probe_cannot_open_a_terminal(self):
        """制約: 比較用の擬似端末を作れない端末実行は記録しない。試験側の os.openpty() が失敗した場合だけ飛ばす。"""
        environment = self.suite_terminal_environment()
        self.configure_launch_suite("#!/bin/bash", 'echo "suite ran"\n')
        self.write(".git/sitecustomize.py", """import os
from pathlib import Path

def unavailable():
    Path(".git/openpty-attempted").touch()
    raise OSError("no pseudo-terminal available")

os.openpty = unavailable
""")
        environment["PYTHONPATH"] = str(self.repo / ".git")
        startup = self.repo / ".git/startup"
        startup.write_text('echo startup >> .git/probe-startups\n')
        environment["BASH_ENV"] = str(startup)
        startups = self.repo / ".git/probe-startups"
        attempt = self.repo / ".git/openpty-attempted"
        records = self.repo / ".git/pdh-suite"
        script = "./scripts/test-all.sh"
        nonterminal = self.run_launch_suite((), script, environment)
        self.assertEqual((nonterminal.returncode, nonterminal.stdout), (0, "suite ran\n"), nonterminal.stderr)
        self.assertFalse(attempt.exists())
        saved = list(records.glob("*.txt"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(self.suite_runs(), 1)
        saved[0].unlink()

        for shebang, command in (("#!/bin/bash", [script]), ("#!/bin/bash -m", ["/bin/bash", "scripts/test-all.sh"])):
            with self.subTest(shebang=shebang, command=command):
                if shebang == "#!/bin/bash -m":
                    self.configure_launch_suite(shebang, 'echo "suite ran"\n')
                attempt.unlink(missing_ok=True)
                startups.unlink()
                runs = self.suite_runs()
                terminal = self.run_suite_on_terminal(command, environment)
                self.assertEqual((terminal.returncode, terminal.stdout, terminal.stderr), (0, "suite ran\n", ""))
                self.assertTrue(attempt.exists())
                self.assertEqual(self.suite_runs(), runs + 1)
                saved = list(records.glob("*.txt"))
                for path in saved:
                    path.unlink()
                self.assertEqual(saved, [])
                self.assertEqual(startups.read_text().splitlines(), ["startup"] * 2)

    def test_suite_records_only_matching_launch_settings(self):
        environment = self.suite_launch_environment()
        records = self.repo / ".git/pdh-suite"
        oracle = self.repo / ".git/launch-settings.sh"

        def settings(result):
            shell, flags, options = result.stdout.split("\n", 2)
            return os.path.realpath(shell) if shell else "", flags, options

        for number, (shebang, command, script) in enumerate(SHEBANG_LAUNCHES):
            with self.subTest(shebang=shebang, command=command, script=script):
                self.configure_launch_suite(shebang, PRINT_SHELL + f"# launch case {number}\n")
                runs = self.suite_runs()
                direct = self.run_launch_suite((), f"./{script}", environment)
                saved = list(records.glob("*.txt"))
                for path in saved:
                    path.unlink()
                self.assertEqual(self.suite_runs(), runs + int(direct.returncode == 0), direct.stderr)
                self.assertEqual(len(saved), int(direct.returncode == 0))

                runs = self.suite_runs()
                manual = self.run_launch_suite(command, script, environment)
                saved = list(records.glob("*.txt"))
                for path in saved:
                    path.unlink()
                self.assertEqual(manual.returncode, 0, manual.stderr)
                self.assertEqual(self.suite_runs(), runs + 1)
                # Bash can omit startup flags when the helper reconstructs the body command.
                # Observe the shell before that reconstruction with the same shebang and cwd.
                oracle.write_text(shebang + "\n" + PRINT_SHELL)
                oracle.chmod(0o755)
                cwd = self.repo if "/" in script else self.repo / "scripts"
                launches = [subprocess.run([*launcher, oracle], cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                           capture_output=True, text=True, timeout=10)
                            for launcher in ((), command)]
                first, second = launches
                self.assertEqual(second.returncode, 0, second.stderr)
                matches = first.returncode == 0 and settings(first) == settings(second)
                self.assertEqual(len(saved), int(matches))

    def test_constraint_suite_keeps_a_pass_with_different_shebang_environment(self):
        """制約: 3つの値が同じなら、環境変数が違っても成功を記録する。"""
        environment = self.suite_launch_environment()
        head = self.configure_launch_suite("#!/usr/bin/env -S LC_ALL=C bash -eu", 'printf "%s\\n" "$LC_ALL"\n')
        direct = self.run_launch_suite((), "./scripts/test-all.sh", environment)
        self.assertEqual((direct.returncode, direct.stdout), (0, "C\n"), direct.stderr)
        next((self.repo / ".git/pdh-suite").glob("*.txt")).unlink()
        manual = self.run_launch_suite(("bash", "-eu"), "scripts/test-all.sh", environment)
        self.assertEqual((manual.returncode, manual.stdout), (0, "POSIX\n"), manual.stderr)
        reused = self.run_launch_suite((), "./scripts/test-all.sh", environment)
        self.assert_reused(reused.stdout.splitlines(), head)
        self.assertEqual(self.suite_runs(), 2)

    def test_constraint_suite_probe_reads_bash_env_only_on_a_cache_miss(self):
        """制約: 記録可否を調べる起動でも BASH_ENV が読まれる。"""
        head = self.configure_launch_suite("#!/usr/bin/env bash")
        startup = self.repo / ".git/startup"
        startup.write_text('echo startup >> "$(git rev-parse --git-path suite-startups)"\n')
        environment = {**os.environ, "BASH_ENV": str(startup)}
        command = "scripts/test-all.sh"
        first = self.run_launch_suite((), f"./{command}", environment)
        self.assertEqual(first.returncode, 0, first.stderr)
        launches = self.repo / ".git/suite-startups"
        self.assertEqual(launches.read_text().splitlines(), ["startup"] * 3)
        for shell, path in ((("bash",), command), (("bash", "-e"), command), ((), f"./{command}")):
            result = self.run_launch_suite(shell, path, environment)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_reused(result.stdout.splitlines(), head)
        self.assertEqual(launches.read_text().splitlines(), ["startup"] * 6)
        self.assertEqual(self.suite_runs(), 1)

    def test_constraint_suite_does_not_record_when_startup_changes_bash_path(self):
        """制約: 起動ファイルが PATH を変え、比較用の起動で別の Bash が選ばれると記録しない。"""
        head = self.configure_launch_suite("#!/usr/bin/env bash", 'echo "suite ran"\n')
        bindir = self.repo / ".git/suite-bin"
        bindir.mkdir()
        install_alternate_bash(bindir / "bash")
        startup = self.repo / ".git/startup"
        startup.write_text('export PATH="$PWD/.git/suite-bin:$PATH"\n')
        environment = {**os.environ, "PATH": f"/bin{os.pathsep}{os.environ['PATH']}"}
        environment.pop("BASH_ENV", None)
        environment.pop("PDH_SUITE_RERUN", None)
        script = "./scripts/test-all.sh"
        records = self.repo / ".git/pdh-suite"

        changed_path = {**environment, "BASH_ENV": str(startup)}
        runs = [self.run_launch_suite((), script, changed_path) for _ in range(2)]
        for result in runs:
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(records.glob("*.txt")), [])
        self.assertEqual([result.stdout for result in runs], ["suite ran\n"] * 2)
        self.assertEqual(self.suite_runs(), 2)

        fixed_path = {**environment, "PATH": f"{bindir}{os.pathsep}{environment['PATH']}"}
        first = self.run_launch_suite((), script, fixed_path)
        self.assertEqual((first.returncode, first.stdout), (0, "suite ran\n"), first.stderr)
        self.assertEqual(len(list(records.glob("*.txt"))), 1)
        second = self.run_launch_suite((), script, fixed_path)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assert_reused(second.stdout.splitlines(), head)
        self.assertEqual(self.suite_runs(), 3)

    def test_suite_reuses_a_pass_from_a_non_executable_script_run_with_dash(self):
        script = self.repo / "scripts/test-all.sh"
        script.write_text("#!/bin/sh\n" + SUITE_HEADER + "\n" + COUNT_SUITE + 'echo "suite ran"\nexit 0\n')
        script.chmod(0o644)
        head = self.commit("Use dash to run the suite without execute permission")
        command = ["dash", "scripts/test-all.sh"]
        first = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, timeout=10)
        self.assertEqual((first.returncode, first.stdout, first.stderr), (0, "suite ran\n", ""))
        second = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, timeout=10)
        self.assertEqual((second.returncode, second.stderr), (0, ""))
        self.assert_reused(second.stdout.splitlines(), head)
        self.assertEqual(self.suite_runs(), 1)

    def test_suite_preserves_dash_errexit_and_leaves_no_record(self):
        script = self.repo / "scripts/test-all.sh"
        body = COUNT_SUITE + 'echo "test A: fail"; false\necho "test B: ok"\n'
        script.write_text("#!/bin/sh\n" + SUITE_HEADER + "\n" + body)
        script.chmod(0o644)
        self.commit("Run the suite with dash errexit")
        for _ in range(2):
            result = subprocess.run(["dash", "-e", "scripts/test-all.sh"], cwd=self.repo,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, "test A: fail\n", ""))
            self.assertEqual(list((self.repo / ".git/pdh-suite").glob("*.txt")), [])
        self.assertEqual(self.suite_runs(), 2)

    @unittest.skipUnless(shutil.which("zsh"), "requires zsh")
    def test_constraint_a_zsh_only_suite_body_fails_under_sh(self):
        """制約: Bash 以外で起動した全体試験の本体は sh で動く。"""
        script = self.repo / "scripts/test-all.sh"
        body = 'value=pass\nprintf "%s\\n" "${(U)value}"\n'
        script.write_text("#!/bin/zsh\n" + body)
        script.chmod(0o755)
        self.commit("Write a suite using zsh parameter expansion")
        command = ["zsh", "-eh", "scripts/test-all.sh"]
        original = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, timeout=10)
        self.assertEqual((original.returncode, original.stdout), (0, "PASS\n"))

        script.write_text("#!/bin/zsh\n" + SUITE_HEADER + "\n" + body)
        self.commit("Add the suite helper to the zsh script")
        result = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bad substitution", result.stderr.lower())
        self.assertEqual(list((self.repo / ".git/pdh-suite").glob("*.txt")), [])

    def test_failed_suite_keeps_its_status_and_leaves_no_record(self):
        for body, rc in (("set -e\nfalse\necho unreachable\n", 1), ("false\necho reached\nexit 3\n", 3)):
            with self.subTest(rc=rc):
                self.configure_suite(body)
                runs = self.suite_runs()
                for _ in range(2):
                    self.assertEqual(self.suite(status=rc), ["reached"] if rc == 3 else [])
                self.assertEqual(self.suite_runs(), runs + 2)
                self.assertFalse(list((self.repo / ".git/pdh-suite").glob("*.txt")))

    def test_dirty_product_neither_uses_nor_writes_a_record(self):
        head = self.configure_suite('if [ -n "${SUITE_EXIT:-}" ]; then touch generated.txt; exit "$SUITE_EXIT"; fi\n'
                                    'echo "suite ran"\n')
        for path, rc in (("product-brief.md", 0), ("untracked.txt", 3)):
            with self.subTest(path=path, rc=rc):
                tracked = (self.repo / path).exists()
                previous = (self.repo / path).read_text() if tracked else None
                self.write(path, "dirty\n")
                self.assertEqual(self.suite(status=rc, SUITE_EXIT=str(rc)), [])
                (self.repo / "generated.txt").unlink()
                self.assertFalse(list((self.repo / ".git/pdh-suite").glob("*.txt")))
                self.write(path, previous) if tracked else (self.repo / path).unlink()
        self.assertEqual(self.suite(), ["suite ran"])
        for path in ("product-brief.md", "untracked.txt"):
            with self.subTest(cached=path):
                self.write(path, "dirty again\n")
                self.assertEqual(self.suite(), ["suite ran"])
                self.git("restore", path) if path == "product-brief.md" else (self.repo / path).unlink()
        self.write(f"{TICKET}/untracked.txt", "ticket only\n")
        self.assert_reused(self.suite(), head)
        self.assertEqual(self.suite_runs(), 5)

    def test_worktrees_share_passes_unless_their_environment_differs(self):
        head = self.configure_suite()
        other = self.repo / ".git/checkout"
        self.git("worktree", "add", "--detach", str(other), head)
        self.assertEqual(self.suite(cwd=other), ["suite ran"])
        self.assert_reused(self.suite(), head)
        self.assertEqual(self.suite_runs(), 0)
        self.assertEqual(self.suite_runs(other), 1)
        record = next((self.repo / ".git/pdh-suite").glob("*.txt"))
        self.assert_reused(self.suite(cwd=other), head)
        self.assertIn(str(record), self.suite(cwd=other)[0])

        head = self.configure_suite('echo "reverse"\n')
        self.git("-C", str(other), "checkout", "--detach", head)
        self.assertEqual(self.suite(), ["reverse"])
        self.assert_reused(self.suite(cwd=other), head)
        self.assertEqual(self.suite_runs(other), 1)

        self.write("scripts/test-env.sh", 'printf "CHECKOUT=%s\\n" "$PWD"\n')
        head = self.commit("Key each checkout by its path")
        self.git("-C", str(other), "checkout", "--detach", head)
        self.assertEqual(self.suite(), ["reverse"])
        self.assertEqual(self.suite(cwd=other), ["reverse"])
        self.assertEqual(self.suite_runs(other), 2)

    def test_release_suite_entry_records_the_result_of_the_body(self):
        shutil.copyfile(ROOT / "pdh/scripts/test-all.sh", self.repo / "scripts/test-all.sh")
        for name in ("pdh.py", "pdh_branch.py"):
            shutil.copyfile(ROOT / "pdh/scripts" / name, self.repo / "scripts" / name)
        self.write("tools/test-all.sh", COUNT_SUITE)
        head = self.commit("Use the release's suite entry")
        self.assertEqual(self.suite(), [])
        self.assert_reused(self.suite(), head)
        self.assertEqual(self.suite_runs(), 1)

    def test_constraint_a_direct_test_runner_does_not_supply_a_suite_record(self):
        """制約: 別の入口での成功は全体試験の記録にならない。"""
        self.configure_suite()
        self.write("scripts/check.sh", COUNT_SUITE)
        self.commit("Provide the direct test runner")
        subprocess.run(["bash", "scripts/check.sh"], cwd=self.repo, check=True)
        self.assertEqual(self.suite(), ["suite ran"])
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
        # The notice exit code belongs only to the closed-ticket check.
        self.write(check, header + "exit 42\n")
        self.commit("Make the added check fail")
        for command in ("test", "ready"):
            self.assertIn(f"{check}: check failed (exit 42)", self.gate(command, success=False))

    def test_closed_ticket_check_failure_still_stops_validation(self):
        check = "pdh/checks/closed-with-acceptance.sh"
        self.write(check, "# check: 終了値1を返す。\n# why: 検査そのものの失敗を再現する。\nexit 1\n")
        self.agree("Simulate the closed-ticket check failing")
        for command in ("test", "ready"):
            with self.subTest(command=command):
                self.assertIn(f"{check}: check failed (exit 1)", self.gate(command, success=False))

    def test_verify_checklist_without_arguments(self):
        env = os.environ.copy()
        env.pop("PDH_PHASE", None)
        command = ["bash", "pdh/checks/verify-checklist.sh"]
        with self.subTest(phase="default"):
            result = subprocess.run(command, cwd=self.repo, env=env, capture_output=True, text=True)
            self.assertEqual(
                (result.returncode, result.stdout, result.stderr),
                (2, "", "Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR\n"),
            )
        with self.subTest(phase="test"):
            result = subprocess.run(command, cwd=self.repo, env=dict(env, PDH_PHASE="test"),
                                    capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_verify_coverage_with_too_few_arguments(self):
        env = os.environ.copy()
        env.pop("PDH_PHASE", None)
        script = "pdh/checks/verify-coverage.sh"
        shutil.copyfile(ROOT / script, self.repo / script)
        command = ["bash", script]
        for args in ([], [self.ticket]):
            with self.subTest(args=args):
                result = subprocess.run(command + args, cwd=self.repo, env=env,
                                        capture_output=True, text=True)
                self.assertEqual(
                    (result.returncode, result.stdout, result.stderr),
                    (2, "", "Usage: bash pdh/checks/verify-coverage.sh TICKET_DIR AGREED\n"),
                )
        for args in ([], [self.ticket], [self.ticket, self.agreed]):
            with self.subTest(args=args, phase="test"):
                result = subprocess.run(command + args, cwd=self.repo, env=dict(env, PDH_PHASE="test"),
                                        capture_output=True, text=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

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

    def test_ready_refuses_uncommitted_copies_before_recommending_a_commit(self):
        self.write(".ticket-config.yaml", 'default_branch: main\npre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"\nworktree_copy_files: [.env.local]\n')
        self.commit("Configure copied files")
        (self.repo / ".env.local").touch()
        self.write("other.txt", "uncommitted product change\n")
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    self.git("add", ".env.local")
                output = self.gate("ready", success=False)
                for text in (".env.local", "commit しない", ".gitignore", "Git に無視させる"):
                    self.assertIn(text, output)
                for line in output.splitlines():
                    if "uncommitted paths must be committed before validation" in line:
                        self.assertNotIn(".env.local", line)
                if staged:
                    self.assertIn("index から外す", output)

    def test_ready_reports_the_copy_addition_in_branch_history_only(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", 'default_branch: main\npre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"\nworktree_copy_files: [.env.local]\n')
        self.commit("Configure copied files")
        self.move_ticket()
        self.git("switch", "-qc", "feature")
        (self.repo / ".env.local").touch()
        added = self.commit("Add empty copied file")
        for removed in (False, True):
            with self.subTest(removed=removed):
                if removed:
                    self.git("rm", ".env.local")
                    self.git("commit", "-qm", "Remove copied file")
                # Set ordinary ready records against the same HEAD to isolate the history check.
                revision = self.git("rev-parse", "HEAD")
                self.write(f"{self.ticket}/suite-pass", revision + "\n")
                self.record_evidence(revision, COUNTEREXAMPLE.format(revision=revision))
                output = self.gate("ready", success=False)
                for text in (".env.local", added, "close しない", "履歴から除く", "秘密を取り替える", "人に知らせる"):
                    self.assertIn(text, output)
        self.git("switch", "-q", "main")
        self.git("merge", "--ff-only", "feature")
        self.gate("ready")

    def test_ready_refuses_copy_added_by_a_merge_commit(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", 'default_branch: main\npre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"\nworktree_copy_files: [.env.local]\n')
        self.commit("Configure copied files")
        self.move_ticket()
        self.git("switch", "-qc", "side")
        self.git("commit", "--allow-empty", "-qm", "Start another line of work")
        self.git("switch", "-qc", "feature", "main")
        self.git("merge", "--no-ff", "--no-commit", "side")
        (self.repo / ".env.local").touch()
        added = self.commit("Add empty copied file in the merge")
        self.assertIn(f"'.env.local' ({added})", self.gate("ready", success=False))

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
        accepted = passed.replace("- ok |", "- accepted |").replace("継続", ACCEPTED_ACTION)
        rejected = {
            "old format": "",
            "duplicate": passed + passed,
            "stale version": passed.replace(revision, self.agreed),
            "empty operation": passed.replace("一覧を再読込した", " "),
            "empty observation": passed.replace("結果が残った", " "),
            "empty disposition": passed.removesuffix("継続\n") + "\n",
        }
        for status in ("needs-fix", "rescope", "unverified"):
            rejected[status] = passed.replace("- ok |", f"- {status} |")

        for name, record in rejected.items():
            with self.subTest(name=name):
                self.record_evidence(revision, record)
                self.gate("ready", success=False)

        malformed = {
            "incomplete acceptance": accepted.replace(" / revisit: 再発時", ""),
            "incomplete acceptance with a placeholder": accepted.replace(" / revisit: 再発時", "").replace("再読込", "…"),
            "unnamed acceptance": accepted.replace("impact: ", "").replace("workaround: ", "").replace("revisit: ", ""),
            "acceptance named out of order": accepted.replace("impact:", "revisit:").replace("revisit: 再発時", "impact: 再発時"),
            "empty acceptance field": accepted.replace("再読込 /", " /"),
            "malformed first impact": accepted.replace("impact:", "前置き impact: / impact:", 1),
        }
        for name, record in malformed.items():
            with self.subTest(name=name):
                self.record_evidence(revision, record)
                error = self.gate("ready", success=False).splitlines()[-1]
                self.assertIn(ACCEPTED_FORMAT_ERROR, error)
                self.assertNotIn(ACCEPTED_PREAMBLE_REASON, error)
                self.assertNotIn(ACCEPTED_PREAMBLE_FIX, error)

        self.record_evidence(revision, accepted.replace("結果が残った", ""))
        error = self.gate("ready", success=False).splitlines()[-1]
        self.assertEqual(error.split(": ", 2)[-1], REVIEW_SHAPE_ERRORS["counterexample"])

        for record in (passed, accepted, accepted.replace(ACCEPTED_ACTION, ACCEPTED_WRITTEN_MARKERS)):
            with self.subTest(record=record):
                self.record_evidence(revision, record)
                self.gate("ready")

    def test_ready_explains_how_to_remove_an_accepted_disposition_preamble(self):
        self.write("product.txt", "current product\n")
        self.commit("Change product")
        revision = self.run_suite()
        passed = COUNTEREXAMPLE.format(revision=revision)
        review = REVIEW.format(revision=revision)
        for preamble in ACCEPTED_PREAMBLES:
            for section in ("counterexample", "diff-review"):
                with self.subTest(section=section, preamble=preamble):
                    if section == "counterexample":
                        record = passed.replace("- ok |", "- accepted |").replace("継続", preamble + ACCEPTED_ACTION)
                        self.record_evidence(revision, record)
                    else:
                        record = review.replace("- ok |", "- accepted |").replace("継続", preamble + ACCEPTED_ACTION)
                        self.record_evidence(revision, passed, review=record)
                    error = self.gate("ready", success=False).splitlines()[-1]
                    self.assertIn(ACCEPTED_PREAMBLE_REASON, error)
                    self.assertIn(ACCEPTED_PREAMBLE_FIX, error)

    def test_ready_rejects_accepted_disposition_placeholders(self):
        self.write("product.txt", "current product\n")
        self.commit("Change product")
        revision = self.run_suite()
        passed = COUNTEREXAMPLE.format(revision=revision)
        review = REVIEW.format(revision=revision)
        for section, line in (("counterexample", 4), ("diff-review", 7)):
            for preamble, action, fields, empty_observation in ACCEPTED_PLACEHOLDER_CASES:
                with self.subTest(section=section, preamble=preamble, action=action, empty_observation=empty_observation):
                    if section == "counterexample":
                        record = passed.replace("- ok |", "- accepted |").replace("継続", preamble + action)
                        if empty_observation:
                            record = record.replace(" | 結果が残った | ", " |  | ")
                        self.record_evidence(revision, record)
                    else:
                        record = review.replace("- ok |", "- accepted |").replace("継続", preamble + action)
                        if empty_observation:
                            record = record.replace(" | 指摘なし | ", " |  | ")
                        self.record_evidence(revision, passed, review=record)
                    result = subprocess.run(
                        [sys.executable, "pdh/scripts/pdh.py", "ready", self.ticket, self.agreed],
                        cwd=self.repo, capture_output=True, text=True, check=False,
                    )
                    error = result.stderr.strip().rsplit("\n", 1)[-1]
                    self.assertIn(ACCEPTED_PLACEHOLDER_FIX, error)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(f"{self.ticket}/evidence.md:{line}:", error)
                    if empty_observation:
                        self.assertIn(f"{REVIEW_SHAPE_ERRORS[section]}。", error)
                    separator = "。" if preamble or empty_observation else ": "
                    self.assertIn(f"{separator}{fields} の値が雛形の `…` のまま。", error)
                    if preamble:
                        self.assertIn(ACCEPTED_PREAMBLE_REASON, error)
                        self.assertIn(ACCEPTED_PREAMBLE_FIX, error)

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
            ("no independent reading", both + ALTERNATIVES, "ac-read"),
            ("reading without a disposition", both + ALTERNATIVES + "- ac-read | 結果を見られる | 指摘なし | \n", "expected ac-read"),
        ):
            with self.subTest(label):
                self.write(f"{TICKET}/scope.md", scope, confirm=False)
                self.write(f"{TICKET}/checklist.md", CHECKED)
                self.write(f"{TICKET}/progress.md", progress)
                self.agreed = self.commit(f"Agree with {label}")
                self.assertIn(missing, self.gate("test", success=False))
                # A line written after the agreement was not checked before it.
                self.write(f"{TICKET}/progress.md", read + both + ALTERNATIVES)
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
                    action = error.splitlines()[0].split("次にすること: ", 1)[1]
                    with self.subTest(command=command):
                        with self.subTest(requirement="処置と起票した issue の番号"):
                            self.assertIn("AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む", action)
                        self.assertNotIn("起票の候補", action)
                    if command == "ready" and label == "record without the answer field":
                        for item in ("誰が何をできるようになるか", "AC の全文", "今回やらないこと",
                                     "確かめられなかった前提", "PM が決まりで選んだこと", "`progress.md`",
                                     "`ac-read` の行の処置の欄", "選んだことを書いた行"):
                            self.assertIn(item, action)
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
                                            f"- AC確認 | {CRITERION} | 一覧の画面 | 表示できる\n" + ALTERNATIVES)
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
