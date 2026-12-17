"""Exercise the worker entry against stand-ins for the two CLIs. No real CLI is started."""

from contextlib import ExitStack, suppress
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


# This suite may itself be run inside a worker that `pdh.py worker` started: what it tests runs as the PM's.
os.environ.pop("PDH_WORKER", None)
ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "pdh/scripts"
TICKET = "tickets/261201-120000-sample"
SESSION = "11111111-1111-1111-1111-111111111111"
REQUEST = "一覧の並び順を直す。\n"
RECORD_MARK = "PDH_PRIVATE_RECORD_MARK"
INSPECT_CHECKOUT = r"""
if [ -n "${FAKE_TICKET:-}" ]; then
    find "$FAKE_TICKET" -type f > "$FAKE_DIR/ticket.files" || exit 1
    grep -r -F -- "$FAKE_RECORD_MARK" . > "$FAKE_DIR/ticket.matches"
    status=$?
    [ "$status" -le 1 ] || exit "$status"
fi
"""
CLAUDE = r"""#!/usr/bin/env bash
printf '%s\0' "$@" > "$FAKE_DIR/claude.argv"
printf '%s' "${PDH_WORKER:-}" > "$FAKE_DIR/claude.worker"
pwd > "$FAKE_DIR/claude.cwd"
git rev-parse HEAD > "$FAKE_DIR/claude.head" 2>/dev/null
printf '%s' "${CODEX_HOME:-}" > "$FAKE_DIR/claude.codex_home"
cat > "$FAKE_DIR/claude.stdin"
""" + INSPECT_CHECKOUT + r"""
case "${FAKE_MODE:-ok}" in
  write)
    # A reader that writes where it should not: into its checkout and into the user's settings.
    echo changed > request.md; echo new > scratch.txt
    printf '\n[hooks]\nstate = 1\n' >> "$FAKE_WATCHED"
    printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"書いた"}' ;;
  restore-record)
    printf '%s\n' "$FAKE_RECORD_MARK" > "$FAKE_TICKET/progress.md"
    printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"書いた"}' ;;
  unskip-restore)
    set -o pipefail
    git ls-files -z -- "$FAKE_TICKET" | git update-index --no-skip-worktree -z --stdin || exit 1
    git checkout -- "$FAKE_TICKET" || exit 1
    printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"復元した"}' ;;
  trust)
    printf '\n[projects."/elsewhere"]\ntrust_level = "trusted"\n' >> "$FAKE_WATCHED"
    printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"読んだ"}' ;;
  ok)
    printf '{"type":"system","subtype":"init","session_id":"%s"}\n' "${FAKE_SESSION:-22222222-2222-2222-2222-222222222222}"
    printf '%s\n' \
      '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"git status"}}]}}' \
      '{"type":"assistant","message":{"content":[{"type":"text","text":"読んだ結果を書く"}]}}' \
      '{"type":"result","subtype":"success","is_error":false,"result":"claude の結果"}' ;;
  empty) printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":""}' ;;
  fail) echo 'claude の認証に失敗した' >&2; exit 1 ;;
  sleep)
    printf '%s\n' '{"type":"assistant","message":{"content":[{"type":"text","text":"作業中の一言"}]}}'
    exec sleep 30 ;;
esac
"""
CODEX = r"""#!/usr/bin/env bash
n=$(( $(cat "$FAKE_DIR/codex.count" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$FAKE_DIR/codex.count"
printf '%s' "${PDH_WORKER:-}" > "$FAKE_DIR/codex.worker"
printf '%s\0' "$@" > "$FAKE_DIR/codex.argv.$n"
pwd > "$FAKE_DIR/codex.cwd"
git rev-parse HEAD > "$FAKE_DIR/codex.head" 2>/dev/null
cat > "$FAKE_DIR/codex.stdin.$n"
""" + INSPECT_CHECKOUT + r"""
out=""; previous=""
for arg in "$@"; do [ "$previous" = -o ] && out="$arg"; previous="$arg"; done
printf '%s\n' "session id: ${FAKE_SESSION:-11111111-1111-1111-1111-111111111111}" codex "調べている途中の行" >&2
case "${FAKE_MODE:-ok}" in
  ok) printf '%s\n' "${FAKE_RESULT:-codex の結果}" > "$out" ;;
  empty) ;;
  fail) echo 'ERROR: unexpected status 401 Unauthorized' >&2; exit 1 ;;
  capacity)
    if [ "$n" = 1 ]; then echo 'ERROR: Selected model is at capacity. Please try a different model.' >&2; exit 1; fi
    printf '再開後の結果\n' > "$out" ;;
  sleep) exec sleep 30 ;;
esac
"""


def signal_live_worker_group(group):
    try:
        os.killpg(group, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OverflowError):
        # macOS returns EPERM when only unreaped zombies remain.
        return False
    if sys.platform != "linux":
        return True

    # Linux can report a successful killpg even for a group consisting only of zombies.
    for process in Path("/proc").iterdir():
        if not process.name.isdecimal():
            continue
        try:
            stat = (process / "stat").read_bytes()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            # A process may have been reaped, or hidepid may hide another user's stat.
            continue
        # The command in parentheses can contain both spaces and closing parentheses.
        state, _, process_group, *_ = stat.rsplit(b")", 1)[1].split()
        if int(process_group) == group and state != b"Z":
            return True
    return False


def stop_worker_group(group):
    deadline = time.monotonic() + 2
    # Stop the supervisor first. An in-flight fork can still join after the first killpg.
    with suppress(ProcessLookupError, PermissionError, OverflowError):
        os.kill(group, signal.SIGKILL)
    while signal_live_worker_group(group):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(f"worker process group {group} survived SIGKILL for 2 seconds")
        time.sleep(min(0.01, remaining))


def stop_unended_workers(root):
    """Stop every worker started under `root` that has not ended, whether or not a record names it.

    spawn-worker.sh writes pid.txt into each run directory before it returns, and rc.txt when the worker ends.
    """
    for directory, _, files in os.walk(root):
        run = Path(directory)
        if "pid.txt" not in files or (run / "rc.txt").exists():
            continue
        try:
            pid = int((run / "pid.txt").read_text().strip())
        except (OSError, ValueError):
            continue
        if pid <= 0:
            continue
        stop_worker_group(pid)


def count_forked_worker_survivors(root, stop, trials):
    """Count runs whose children write a marker after the attempted stop."""
    markers = []
    with ExitStack() as cleanup:
        for index in range(trials):
            run = root / str(index)
            run.mkdir()
            marker = run / "survived"
            markers.append(marker)
            process = subprocess.Popen(
                ["bash", "-c", 'while :; do (sleep 0.3; echo x >> "$1") & done', "bash", str(marker)],
                cwd=run, start_new_session=True, stderr=subprocess.DEVNULL,
            )
            cleanup.callback(process.wait, timeout=2)
            cleanup.callback(stop_worker_group, process.pid)
            (run / "pid.txt").write_text(str(process.pid), encoding="utf-8")
            time.sleep(0.05)
            stop(run)
        time.sleep(1)
        return sum(marker.exists() for marker in markers)


class StopUnendedWorkersTest(unittest.TestCase):
    def setUp(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="pdh-stop-workers-", dir=temporary_root)
        self.addCleanup(temporary.cleanup)
        self.run_dir = Path(temporary.name)

    def test_children_forked_while_stopping_do_not_survive(self):
        self.assertEqual(count_forked_worker_survivors(self.run_dir, stop_unended_workers, 20), 0)

    def test_zombie_only_group_returns_without_waiting(self):
        process = subprocess.Popen(["bash", "-c", "exit 0"], cwd=self.run_dir, start_new_session=True)
        self.addCleanup(process.wait, timeout=2)
        self.addCleanup(stop_worker_group, process.pid)
        (self.run_dir / "pid.txt").write_text(str(process.pid), encoding="utf-8")
        # Wait for exit without reaping the leader.
        os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT)
        start = time.monotonic()
        stop_unended_workers(self.run_dir)
        self.assertLess(time.monotonic() - start, 1)

    def test_group_that_does_not_die_raises_after_the_bound(self):
        group = 12345
        (self.run_dir / "pid.txt").write_text(str(group), encoding="utf-8")
        with mock.patch.object(os, "kill"), mock.patch(f"{__name__}.signal_live_worker_group", return_value=True):
            start = time.monotonic()
            with self.assertRaisesRegex(RuntimeError, rf"process group {group}\b"):
                stop_unended_workers(self.run_dir)
            elapsed = time.monotonic() - start
        self.assertGreaterEqual(elapsed, 2)
        self.assertLess(elapsed, 3)


def load_module():
    spec = importlib.util.spec_from_file_location("pdh_worker", SCRIPTS / "pdh_worker.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReportConfigTest(unittest.TestCase):
    def test_report_prompt_rejects_invalid_config_shapes(self):
        worker = load_module()
        cases = (
            ({"prompts": ["report"]}, "prompts に書けるのは report"),
            ({"prompts": {"other": ["text"]}}, "prompts に書けるのは report"),
            ({"prompts": {"report": "text"}}, "prompts.report"),
            ({"prompts": {"report": [1]}}, "prompts.report"),
            ({"prompts": {"report": [""]}}, "prompts.report"),
        )
        for config, message in cases:
            with self.subTest(config=config):
                with self.assertRaisesRegex(worker.WorkerError, message):
                    worker.report_prompt(config)

    def test_approval_reads_report_config_without_worker_validation(self):
        worker = load_module()
        with tempfile.TemporaryDirectory() as directory:
            worker.ROOT = Path(directory)
            for config in ({"workers": {"review": {"effort": "very high"}}}, {"_comment": "x"}, [], None):
                with self.subTest(config=config):
                    (worker.ROOT / worker.CONFIG).write_text(json.dumps(config), encoding="utf-8")
                    self.assertIsNone(worker.report_prompt(worker.read_config()))
                    with self.assertRaises(worker.WorkerError):
                        worker.load_config()


class WorkerTest(unittest.TestCase):
    def setUp(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="pdh-worker-", dir=temporary_root)
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve() / "product"
        self.fake = self.repo.parent / "fake"
        (self.repo / "pdh/scripts").mkdir(parents=True)
        (self.fake / "bin").mkdir(parents=True)
        for name in ("pdh.py", "pdh_branch.py", "pdh_relabel.py", "pdh_status.py", "pdh_worker.py", "spawn-worker.sh"):
            shutil.copyfile(SCRIPTS / name, self.repo / "pdh/scripts" / name)
        for name, body in (("claude", CLAUDE), ("codex", CODEX)):
            (self.fake / "bin" / name).write_text(body, encoding="utf-8")
            (self.fake / "bin" / name).chmod(0o755)
        self.git("init", "-q")
        self.git("config", "user.name", "PDH Test")
        self.git("config", "user.email", "pdh@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.write("request.md", REQUEST)
        # These tests start workers outside the flow of a ticket; the order of the flow has its own test.
        self.write(".pdh-config.json", '{"order_check": "warn"}\n')
        self.head = self.commit("Product")
        self.addCleanup(self.stop_workers)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True).stdout.strip()

    def write(self, name, contents):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def worker(self, *args, pm="claude", mode="ok", extra=None, code=0):
        # The PM's own engine is visible only through the variable its CLI exports.
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("CLAUDECODE", "CODEX_THREAD_ID", "PDH_PM_ENGINE")}
        environment.update(PATH=f"{self.fake / 'bin'}{os.pathsep}{environment['PATH']}", FAKE_DIR=str(self.fake),
                           FAKE_MODE=mode, PDH_CODEX_RESUME_MAX="4", PDH_CODEX_RESUME_DELAY_SECONDS="0")
        if pm:
            environment["CLAUDECODE" if pm == "claude" else "CODEX_THREAD_ID"] = "1"
        environment.update(extra or {})
        result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "worker", *args], cwd=self.repo,
                                capture_output=True, text=True, check=False, env=environment)
        if code is not None:
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def start(self, role="implement", **options):
        result = self.worker("start", role, "request.md", **options)
        return result.stdout.split("name=", 1)[1].split()[0]

    def record(self, name, path=".git/pdh-workers/workers.json"):
        workers = json.loads((self.repo / path).read_text(encoding="utf-8"))["workers"]
        return next(worker for worker in workers if worker["name"] == name)

    def observed(self, name):
        """What `pdh.py status` reads for this worker, asked in the product so that paths resolve there."""
        code = ("import json, sys; sys.path.insert(0, 'pdh/scripts'); import pdh_worker; "
                "print(pdh_worker.observed(json.loads(sys.argv[1])))")
        return subprocess.run([sys.executable, "-B", "-c", code, json.dumps(self.record(name))], cwd=self.repo,
                              capture_output=True, text=True, check=True).stdout.strip()

    def run_dir(self, name):
        for path in (".git/pdh-workers/workers.json", f"{TICKET}/workers.json"):
            if (self.repo / path).exists():
                for worker in json.loads((self.repo / path).read_text(encoding="utf-8"))["workers"]:
                    if worker["name"] == name:
                        return self.repo / worker["dir"]
        raise AssertionError(f"no record for {name}")

    def until(self, path, seconds=15):
        deadline = time.monotonic() + seconds
        while not path.exists():
            self.assertLess(time.monotonic(), deadline, f"{path} did not appear")
            time.sleep(0.05)

    def finish(self, name):
        self.until(self.run_dir(name) / "rc.txt")

    def stop_workers(self):
        # Workers run in the product and, started by spawn-worker.sh alone, beside it.
        stop_unended_workers(self.repo.parent)

    def argv(self, name):
        return (self.fake / name).read_bytes().decode().split("\0")[:-1]

    def ticket_with_records(self):
        for name in ("ticket.md", "progress.md", "evidence.md", "checklist.md", "requests.md", "suite-pass",
                     "extra/記録 with spaces.md"):
            self.write(f"{TICKET}/{name}", f"{RECORD_MARK}\n")
        self.write(f"{TICKET}/workers.json", json.dumps({"version": 1, "workers": [], "marker": RECORD_MARK}))
        self.write(f"{TICKET}/scope.md", "- 利用者が結果を確認できる\n")
        self.write(f"{TICKET}/tests/examples/sample.txt", "example\n")
        self.write("tickets/.gitignore", "*/tmp/\n")
        self.write("tickets/done/other/progress.md", "another ticket's record\n")
        os.symlink(TICKET, self.repo / "current-ticket")
        return self.commit("Start a ticket with records")

    def test_implementation_runs_on_the_engine_the_pm_does_not_use(self):
        for pm, role, engine in (("claude", "implement", "codex"), ("codex", "implement", "claude"),
                                 ("claude", "review", "claude"), ("codex", "review", "codex"),
                                 ("claude", "ac-read", "claude"), ("claude", "alternatives", "codex")):
            with self.subTest(pm=pm, role=role):
                shown = self.worker("start", role, "request.md", "--dry-run", pm=pm).stdout
                self.assertTrue(shown.startswith(f"DRY-RUN role={role} engine={engine} model=default "), shown)
                self.assertIn(f" pm_engine={pm} ", shown)
        efforts = {role: self.worker("start", role, "request.md", "--dry-run").stdout.split("effort=")[1].split()[0]
                   for role in ("implement", "review", "ac-read", "alternatives")}
        self.assertEqual(efforts, {"implement": "medium", "review": "high", "ac-read": "high", "alternatives": "medium"})
        self.assertFalse((self.repo / ".git/pdh-workers").exists())

    def test_product_configuration_changes_engine_model_and_effort_per_role(self):
        self.write(".pdh-config.json", json.dumps({"workers": {
            "implement": {"engine": "pm", "model": "opus", "effort": "high"},
            "review": {"engine": "codex", "model": "gpt-5.2-codex"}}}))
        shown = self.worker("start", "implement", "request.md", "--dry-run").stdout
        self.assertIn("engine=claude model=opus effort=high", shown)
        self.assertIn("--effort high --model opus", shown)
        # A role pinned to one engine starts without knowing the PM's engine.
        shown = self.worker("start", "review", "request.md", "--dry-run", pm=None).stdout
        self.assertIn("engine=codex model=gpt-5.2-codex effort=high pm_engine=- ", shown)
        self.assertIn("""-c 'model_reasoning_effort="high"' -m gpt-5.2-codex""", shown)
        self.assertIn("engine=codex", self.worker("start", "ac-read", "request.md", "--dry-run", pm="codex").stdout)

    def test_pm_engine_is_stated_before_it_is_read_from_the_environment(self):
        self.write(".pdh-config.json", json.dumps({"pm_engine": "codex"}))
        configured = self.worker("start", "implement", "request.md", "--dry-run", pm="claude").stdout
        self.assertIn("engine=claude", configured)
        self.assertIn("pm_engine_source=.pdh-config.json", configured)
        variable = self.worker("start", "implement", "request.md", "--dry-run", pm="claude",
                               extra={"PDH_PM_ENGINE": "claude"}).stdout
        self.assertIn("engine=codex", variable)
        argument = self.worker("start", "implement", "request.md", "--dry-run", "--pm-engine", "codex", pm="claude",
                               extra={"PDH_PM_ENGINE": "claude"}).stdout
        self.assertIn("engine=claude", argument)
        self.assertIn("pm_engine_source=--pm-engine", argument)

    def test_unknown_pm_engine_stops_with_the_reason_before_anything_starts(self):
        missing = self.worker("start", "implement", "request.md", pm=None, code=78)
        self.assertIn("PM の engine を決められない", missing.stderr)
        self.assertIn("どちらも無い", missing.stderr)
        self.assertIn("--pm-engine <claude|codex>", missing.stderr)
        both = self.worker("start", "implement", "request.md", extra={"CODEX_THREAD_ID": "1"}, code=78)
        self.assertIn("両方ある", both.stderr)
        self.assertEqual(missing.stdout + both.stdout, "")
        self.assertEqual(sorted(path.name for path in self.fake.iterdir()), ["bin"])
        self.assertFalse((self.repo / ".git/pdh-workers").exists())

    def test_codex_worker_is_started_detached_and_its_result_is_collected(self):
        """製品の CLAUDE.md・AGENTS.md の1行を読ませるため、Codex の起動場所と引数を確かめる。"""
        name = self.start("implement")
        self.assertEqual(name, "implement-1")
        self.finish(name)
        run = self.repo / ".git/pdh-workers/implement-1"
        self.assertEqual(self.argv("codex.argv.1"), [
            "exec", "--dangerously-bypass-approvals-and-sandbox", "-c", 'model_reasoning_effort="medium"',
            "-o", str(run / "result.md"), "-"])
        self.assertEqual((self.fake / "codex.cwd").read_text().strip(), str(self.repo))
        # The product's Stop hook reads this mark and lets the worker end.
        self.assertEqual((self.fake / "codex.worker").read_text(), name)
        prompt = (self.fake / "codex.stdin.1").read_text(encoding="utf-8")
        self.assertTrue(prompt.endswith("\n\n" + REQUEST), prompt)
        self.assertIn("pdh/skills/pdh/references/implementation.md", prompt)
        self.assertEqual(prompt, (run / "prompt.md").read_text(encoding="utf-8"))
        before = self.record(name)
        self.assertEqual((before["exit_code"], before["state"], before["ended_at"]), (None, "RUNNING", None))
        done = self.worker("wait", name, "--seconds", "0").stdout.splitlines()
        self.assertEqual(done[0], "DONE name=implement-1 rc=0 engine=codex result=.git/pdh-workers/implement-1/result.md")
        self.assertEqual(done[-2:], ["--- 出力の最後の 1 行 ---", "codex の結果"])
        self.assertEqual({key: value for key, value in self.record(name).items() if key not in ("started_at", "ended_at")}, {
            "name": "implement-1", "role": "implement", "engine": "codex", "model": None, "effort": "medium",
            "pm_engine": "claude", "commit": self.head, "request": "request.md",
            "request_sha256": hashlib.sha256(REQUEST.encode()).hexdigest(), "exit_code": 0, "state": "DONE",
            "dir": ".git/pdh-workers/implement-1", "pdh_release": None})
        self.assertRegex(self.record(name)["started_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertRegex(self.record(name)["ended_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_claude_implementer_starts_in_the_product_root_with_expected_arguments(self):
        """製品の CLAUDE.md・AGENTS.md の1行を読ませるため、Claude の起動場所と引数を確かめる。"""
        name = self.start("implement", pm="codex")
        self.finish(name)
        self.assertEqual((self.fake / "claude.cwd").read_text().strip(), str(self.repo))
        self.assertEqual(self.argv("claude.argv"), [
            "-p", "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions", "--effort", "medium"])

    def test_claude_worker_reads_stdin_and_returns_the_last_event_as_the_result(self):
        """製品の CLAUDE.md・AGENTS.md の1行を読ませるため、Claude の読み手の起動場所と引数を確かめる。"""
        name = self.start("review")
        self.finish(name)
        self.assertEqual(self.argv("claude.argv"), [
            "-p", "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions", "--effort", "high"])
        # A reader works in a checkout of the commit made for it, and its commands get a CODEX_HOME of their own.
        run = self.repo / ".git/pdh-workers/review-1"
        self.assertEqual((self.fake / "claude.cwd").read_text().strip(), str(run / ".tree"))
        self.assertEqual((self.fake / "claude.head").read_text().strip(), self.head)
        self.assertEqual((self.fake / "claude.codex_home").read_text(), str(run / "codex-home"))
        self.assertEqual(self.record(name)["tree"], ".git/pdh-workers/review-1/.tree")
        self.assertEqual((self.fake / "claude.worker").read_text(), name)
        prompt = (self.fake / "claude.stdin").read_text(encoding="utf-8")
        self.assertTrue(prompt.endswith("\n\n" + REQUEST), prompt)
        self.assertIn("会話を引き継いでいない読み手", prompt)
        done = self.worker("wait", name, "--seconds", "0").stdout.splitlines()
        self.assertEqual(done[0], "DONE name=review-1 rc=0 engine=claude result=.git/pdh-workers/review-1/result.md")
        self.assertEqual((self.repo / ".git/pdh-workers/review-1/result.md").read_text(encoding="utf-8"), "claude の結果\n")
        self.assertFalse(any(line.startswith("note: ") for line in done), done)
        # Its checkout is gone once it has ended.
        self.assertFalse((run / ".tree").exists())
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)
        self.assertEqual(self.start("review"), "review-2")

    def test_reader_checkout_keeps_scope_tests_and_git_history(self):
        """制約: 読み手は除いた記録を checkout の中から git show で読める。"""
        head = self.ticket_with_records()
        index = self.git("ls-files", "-v")
        config = self.git("config", "--local", "--list")
        extra = {"FAKE_TICKET": TICKET, "FAKE_RECORD_MARK": RECORD_MARK}
        kept = [f"{TICKET}/scope.md", f"{TICKET}/tests/examples/sample.txt"]
        for role in ("review", "ac-read", "alternatives"):
            for engine in ("claude", "codex"):
                with self.subTest(role=role, engine=engine):
                    name = self.start(role, pm=engine, extra=extra)
                    self.finish(name)
                    record = self.record(name, f"{TICKET}/workers.json")
                    tree = self.repo / record["tree"]

                    def checkout_git(*args):
                        return subprocess.run(["git", *args], cwd=tree, capture_output=True, check=True).stdout

                    files = (self.fake / "ticket.files").read_text(encoding="utf-8").splitlines()
                    self.assertEqual((self.fake / "ticket.matches").read_bytes(), b"")
                    self.assertCountEqual(files, kept)
                    for path in self.git("ls-tree", "-rz", "--name-only", head).split("\0"):
                        if not path or (path.startswith(f"{TICKET}/") and path not in kept):
                            continue
                        item = tree / path
                        contents = os.fsencode(os.readlink(item)) if item.is_symlink() else item.read_bytes()
                        self.assertEqual(contents, checkout_git("show", f"{head}:{path}"), path)
                    checkout_git("log", "-1")
                    checkout_git("diff", self.head, head)
                    self.assertEqual(checkout_git("show", f"{head}:{TICKET}/progress.md"), f"{RECORD_MARK}\n".encode())
                    done = self.worker("wait", name, "--seconds", "0").stdout
                    self.assertNotIn("読み手は、読むために作った checkout", done)
                    self.assertEqual(self.git("ls-files", "-v"), index)
                    self.assertEqual(self.git("config", "--local", "--list"), config)

    def test_reader_that_writes_into_its_checkout_or_the_users_settings_is_told(self):
        head = self.ticket_with_records()
        home = Path(tempfile.mkdtemp(dir=self.repo.parent))
        (home / "config.toml").write_text('model = "x"\n', encoding="utf-8")
        extra = {"CODEX_HOME": str(home), "FAKE_WATCHED": str(home / "config.toml")}
        # Codex adds a trusted project on its own: that alone is not told.
        name = self.start("review", mode="trust", extra=extra)
        self.finish(name)
        done = self.worker("wait", name, "--seconds", "0", extra=extra).stdout
        self.assertNotIn("note: ", done)
        name = self.start("review", mode="write", extra=extra)
        self.finish(name)
        done = self.worker("wait", name, "--seconds", "0", extra=extra).stdout
        self.assertIn(f"note: 読み手は、読むために作った checkout（{TICKET}/tmp/workers/{name}/.tree）を変えた: request.md、scratch.txt。", done)
        self.assertIn(f"note: 利用者の設定 {home / 'config.toml'} が、読み手を起こしたときから変わった", done)
        self.assertFalse((self.run_dir(name) / ".tree").exists())
        # The PM's checkout is not the reader's.
        self.assertEqual(self.git("status", "--porcelain"), f"M {TICKET}/workers.json")
        # 製品の CLAUDE.md・AGENTS.md の1行を読ませるため、Codex の読み手の起動場所と引数を確かめる。
        # A Codex reader keeps the user's CODEX_HOME to log in, and gives its commands their own; an implementer does not.
        name = self.start("review", pm="codex")
        self.finish(name)
        run = self.run_dir(name)
        self.assertEqual(self.argv("codex.argv.1"), [
            "exec", "--dangerously-bypass-approvals-and-sandbox", "-c", 'model_reasoning_effort="high"',
            "-c", f'shell_environment_policy.set.CODEX_HOME="{run / "codex-home"}"', "-o", str(run / "result.md"), "-"])
        self.assertEqual(((self.fake / "codex.cwd").read_text().strip(), (self.fake / "codex.head").read_text().strip()),
                         (str(run / ".tree"), head))
        self.worker("wait", name, "--seconds", "0")

        # Restoring the same bytes is a change to the reader's checkout.
        name = self.start("review", mode="restore-record", extra={"FAKE_TICKET": TICKET, "FAKE_RECORD_MARK": RECORD_MARK})
        self.finish(name)
        done = self.worker("wait", name, "--seconds", "0").stdout
        self.assertIn(f"checkout（{TICKET}/tmp/workers/{name}/.tree）を変えた: {TICKET}/progress.md。", done)

        name = self.start("review", mode="unskip-restore", extra={"FAKE_TICKET": TICKET, "FAKE_RECORD_MARK": RECORD_MARK})
        self.finish(name)
        tree = self.run_dir(name) / ".tree"
        self.assertEqual((tree / TICKET / "progress.md").read_text(encoding="utf-8"), f"{RECORD_MARK}\n")
        status = subprocess.run(["git", "status", "--porcelain"], cwd=tree, capture_output=True, text=True, check=True)
        self.assertEqual(status.stdout, "")
        done = self.worker("wait", name, "--seconds", "0").stdout
        self.assertIn(f"checkout（{TICKET}/tmp/workers/{name}/.tree）を変えた: ", done)
        self.assertIn(f"{TICKET}/progress.md", done)

    def test_wait_names_how_the_worker_ended_and_shows_its_last_lines(self):
        for role, mode, state, code, expected in (
                ("implement", "empty", "EMPTY", 4, "調べている途中の行"),
                ("review", "empty", "EMPTY", 4, None),
                ("implement", "fail", "FAILED", 1, "ERROR: unexpected status 401 Unauthorized"),
                ("review", "fail", "FAILED", 1, "claude の認証に失敗した")):
            with self.subTest(role=role, mode=mode):
                name = self.start(role, mode=mode)
                self.finish(name)
                shown = self.worker("wait", name, "--seconds", "0", code=code).stdout.splitlines()
                self.assertTrue(shown[0].startswith(f"{state} name={name} rc={0 if state == 'EMPTY' else 1} "), shown)
                if expected:
                    self.assertEqual(shown[-1], expected)
                self.assertEqual((self.record(name)["state"], self.record(name)["exit_code"]),
                                 (state, 0 if state == "EMPTY" else 1))

    def test_running_killed_and_lost_workers_are_told_apart(self):
        running = self.start("review", mode="sleep")
        self.until(self.run_dir(running) / "child-pid.txt")
        self.until(self.fake / "claude.stdin")
        time.sleep(0.2)
        shown = self.worker("wait", running, "--seconds", "0", code=75).stdout.splitlines()
        self.assertEqual(shown[0], "RUNNING name=review-1 engine=claude waited=0s")
        self.assertIn("worker wait review-1", shown[1])
        self.assertEqual(shown[-1], "作業中の一言")
        self.assertEqual(self.record(running)["exit_code"], None)
        self.assertEqual(self.observed(running), "RUNNING")
        os.kill(int((self.run_dir(running) / "pid.txt").read_text().strip()), signal.SIGTERM)
        self.finish(running)
        self.assertEqual(self.observed(running), "UNRECEIVED")
        shown = self.worker("wait", running, "--seconds", "0", code=3).stdout.splitlines()
        self.assertEqual(shown[0], "KILLED name=review-1 rc=143 engine=claude signal=15 diag=.git/pdh-workers/review-1/diag.txt")
        self.assertIn("signal=TERM", (self.run_dir(running) / "diag.txt").read_text())
        self.assertEqual((self.record(running)["state"], self.record(running)["exit_code"]), ("KILLED", 143))
        self.assertEqual(self.observed(running), "RECEIVED")

        lost = self.start("implement", mode="sleep")
        self.until(self.run_dir(lost) / "child-pid.txt")
        for file in ("pid.txt", "child-pid.txt"):
            os.kill(int((self.run_dir(lost) / file).read_text().strip()), signal.SIGKILL)
        deadline = time.monotonic() + 10
        while self.observed(lost) == "RUNNING":
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.1)
        self.assertEqual(self.observed(lost), "LOST")
        shown = self.worker("wait", lost, "--seconds", "0", code=5).stdout.splitlines()
        self.assertEqual(shown[0], "LOST name=implement-1 engine=codex dir=.git/pdh-workers/implement-1")
        # Once `wait` has told the PM, the loss is on record and `status` stops listing the worker.
        self.assertEqual((self.record(lost)["state"], self.record(lost)["exit_code"]), ("LOST", None))
        self.assertEqual(self.observed(lost), "RECEIVED")
        # A record that says nothing of the end, whose output is gone: `wait` could not settle it either.
        code = ("import json, sys; sys.path.insert(0, 'pdh/scripts'); import pdh_worker; "
                "print(pdh_worker.observed({**json.loads(sys.argv[1]), 'exit_code': None, 'dir': 'absent'}))")
        unknown = subprocess.run([sys.executable, "-B", "-c", code, json.dumps(self.record(running))], cwd=self.repo,
                                 capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(unknown, "UNKNOWN")

    def test_codex_at_capacity_is_resumed_in_the_same_session(self):
        name = self.start("implement", mode="capacity", extra={"PDH_CODEX_RESUME_DELAY_SECONDS": "3"})
        self.until(self.run_dir(name) / "resume.log")
        shown = self.worker("wait", name, "--seconds", "0", code=75).stdout.splitlines()
        self.assertTrue(shown[0].startswith("RESUMING name=implement-1 engine=codex resumes="), shown)
        self.finish(name)
        shown = self.worker("wait", name, "--seconds", "0").stdout.splitlines()
        self.assertEqual(shown[0], "DONE name=implement-1 rc=0 engine=codex resumes=1 result=.git/pdh-workers/implement-1/result.md")
        self.assertEqual(shown[-1], "再開後の結果")
        self.assertEqual(self.argv("codex.argv.2"), [
            "exec", "resume", SESSION, "--dangerously-bypass-approvals-and-sandbox", "-c", 'model_reasoning_effort="medium"',
            "-o", str(self.run_dir(name) / "result.md"), "-"])
        resumed = (self.fake / "codex.stdin.2").read_text(encoding="utf-8")
        self.assertTrue(resumed.endswith((self.fake / "codex.stdin.1").read_text(encoding="utf-8")))

    def test_spawn_goes_on_with_a_given_conversation(self):
        environment = {**os.environ, "PATH": f"{self.fake / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_DIR": str(self.fake),
                       "FAKE_MODE": "capacity", "PDH_CODEX_RESUME_MAX": "4", "PDH_CODEX_RESUME_DELAY_SECONDS": "0"}
        prompt = self.repo.parent / "prompt.md"
        prompt.write_text("続きを読む。\n", encoding="utf-8")

        def spawn(out, *command, resume="earlier-1"):
            subprocess.run(["bash", "pdh/scripts/spawn-worker.sh", "--resume", resume, "--stdin", str(prompt), str(out), "--",
                            *command], cwd=self.repo, env=environment, check=True, capture_output=True)
            self.until(out / "rc.txt")
            return (out / "rc.txt").read_text().strip()

        # Codex: the same arguments as a resume after a busy model; busy again, it is resumed again in that conversation.
        out = self.repo.parent / "codex-run"
        self.assertEqual(spawn(out, "codex", "exec", "--dangerously-bypass-approvals-and-sandbox", "-o", str(out / "result.md"), "-"), "0")
        self.assertEqual(self.argv("codex.argv.1"), ["exec", "resume", "earlier-1", "--dangerously-bypass-approvals-and-sandbox",
                                                     "-o", str(out / "result.md"), "-"])
        self.assertEqual(self.argv("codex.argv.2")[:3], ["exec", "resume", SESSION])
        self.assertEqual((self.fake / "codex.stdin.1").read_text(encoding="utf-8"), "続きを読む。\n")
        # Claude takes --resume.
        out = self.repo.parent / "claude-run"
        self.assertEqual(spawn(out, "claude", "-p", "--output-format", "stream-json", resume="earlier-2"), "0")
        self.assertEqual(self.argv("claude.argv"), ["--resume", "earlier-2", "-p", "--output-format", "stream-json"])
        # A command whose conversation cannot be resumed is not started afresh in its place.
        out = self.repo.parent / "review-run"
        self.assertEqual(spawn(out, "codex", "exec", "review", "-"), "64")
        self.assertIn("会話を再開できない", (out / "stderr.txt").read_text(encoding="utf-8"))
        self.assertEqual((self.fake / "codex.count").read_text().strip(), "2")

    def test_record_and_output_follow_the_active_ticket(self):
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: release\n")
        self.write(f"{TICKET}/ticket.md", "---\nstarted_at: 2026-12-01T00:00:00Z\nclosed_at: null\n---\n# Sample\n")
        self.write("tickets/.gitignore", "*/tmp/\n")
        os.symlink(TICKET, self.repo / "current-ticket")
        self.write(".gitignore", "/current-ticket\n")
        head = self.commit("Start a ticket")
        name = self.start("implement")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.finish(name)
        self.worker("wait", name, "--seconds", "0")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        record = self.record(name, f"{TICKET}/workers.json")
        self.assertEqual((record["dir"], record["commit"], record["exit_code"]),
                         (f"{TICKET}/tmp/workers/implement-1", head, 0))
        self.assertTrue((self.repo / record["dir"] / "result.md").is_file())
        self.assertEqual(self.git("status", "--porcelain"), f"?? {TICKET}/workers.json")
        self.assertFalse((self.repo / ".git/pdh-workers").exists())

        # Without the ignore rule the output would show up as untracked files and stop the gate.
        (self.repo / "tickets/.gitignore").unlink()
        other = self.start("review")
        self.finish(other)
        self.assertEqual(self.record(other, f"{TICKET}/workers.json")["dir"], ".git/pdh-workers/review-1")

    def test_implementation_is_not_started_before_the_human_agreed(self):
        (self.repo / ".pdh-config.json").unlink()
        self.commit("Refuse starts that are out of order, as by default")
        refused = self.worker("start", "implement", "request.md", code=77)
        self.assertIn("順序を外した起動なので起こさない", refused.stderr)
        self.assertIn("作業中のチケットを1つに決められない", refused.stderr)
        self.assertFalse((self.repo / ".git/pdh-workers").exists())
        # A reader has no precondition.
        self.finish(self.start("review"))
        self.write(f"{TICKET}/ticket.md", "# Sample\n")
        self.write(f"{TICKET}/scope.md", "- 利用者が結果を確認できる\n")
        self.write("tickets/.gitignore", "*/tmp/\n")
        os.symlink(TICKET, self.repo / "current-ticket")
        self.write(".gitignore", "/current-ticket\n")
        agreed = self.commit("Agree on the scope")
        for line, reason in (("", "人の返事つきの"), (f"- first-agreement | {agreed}\n", "人の返事つきの"),
                             (f"- first-agreement | {agreed} | \n", "人の返事つきの")):
            with self.subTest(line=line):
                self.write(f"{TICKET}/progress.md", line)
                self.commit("Record no answer")
                refused = self.worker("start", "implement", "request.md", code=77)
                self.assertIn(reason, refused.stderr)
                self.assertFalse((self.repo / TICKET / "workers.json").exists())
        # The product can choose to be told only.
        self.write(".pdh-config.json", '{"order_check": "warn"}\n')
        told = self.worker("start", "implement", "request.md")
        self.assertIn("note: 順序を外した起動", told.stderr)
        self.finish("implement-1")
        (self.repo / ".pdh-config.json").unlink()
        self.write(f"{TICKET}/progress.md", f"- first-agreement | {agreed} | Q1=1 この AC で進める\n")
        self.commit("Record the answer")
        self.assertEqual(self.start("implement"), "implement-2")
        self.write(".pdh-config.json", '{"order_check": "ask"}\n')
        self.assertIn("order_check は refuse / warn", self.worker("start", "review", "request.md", code=78).stderr)

    def test_second_worker_of_a_running_role_is_not_started(self):
        running = self.start("review", mode="sleep")
        self.until(self.run_dir(running) / "child-pid.txt")
        again = self.worker("start", "review", "request.md", code=75)
        self.assertIn("同じ役割（review）の worker review-1 が走っているので、もう1つは起こさない", again.stderr)
        self.assertIn("worker wait review-1", again.stderr)
        self.assertEqual(len(json.loads((self.repo / ".git/pdh-workers/workers.json").read_text())["workers"]), 1)
        # Another role is another piece of work.
        self.finish(self.start("ac-read"))
        os.kill(int((self.run_dir(running) / "pid.txt").read_text().strip()), signal.SIGTERM)
        self.finish(running)
        self.assertEqual(self.start("review"), "review-2")

    def test_requests_that_cannot_be_carried_out_stop_with_distinct_codes(self):
        self.assertIn("役割 'qa' は無い", self.worker("start", "qa", "request.md", code=78).stderr)
        self.assertIn("依頼ファイルを読めない", self.worker("start", "implement", "none.md", code=66).stderr)
        self.write("empty.md", "\n")
        self.assertIn("依頼ファイルが空", self.worker("start", "implement", "empty.md", code=66).stderr)
        self.assertIn("記録が無い", self.worker("wait", "implement-9", code=66).stderr)
        for config, reason in (("{", "JSON として読めない"), ('{"engines": {}}', "使えるキーは"),
                               ('{"workers": {"qa": {}}}', "workers に書ける役割は"),
                               ('{"workers": {"review": {"engine": "gemini"}}}', "workers.review.engine は"),
                               ('{"workers": {"review": {"effort": "very high"}}}', "空白を含まない文字列"),
                               ('{"pm_engine": "gemini"}', "pm_engine は")):
            with self.subTest(config=config):
                self.write(".pdh-config.json", config)
                self.assertIn(reason, self.worker("start", "review", "request.md", code=78).stderr)
        (self.repo / ".pdh-config.json").unlink()
        (self.fake / "bin/codex").unlink()
        absent = self.worker("start", "implement", "request.md", code=69,
                             extra={"PATH": f"{self.fake / 'bin'}{os.pathsep}/usr/bin{os.pathsep}/bin"})
        self.assertIn("codex の CLI が PATH に無い", absent.stderr)
        self.assertFalse((self.repo / ".git/pdh-workers").exists())

    def test_engine_decision_is_a_pure_function_of_role_configuration_and_environment(self):
        module = load_module()
        decide = module.decide
        self.assertEqual(decide("implement", {}, None, {"CLAUDECODE": "1"})["engine"], "codex")
        self.assertEqual(decide("implement", {}, None, {"CODEX_THREAD_ID": "t"})["engine"], "claude")
        self.assertEqual(decide("implement", {"workers": {"implement": {"engine": "pm"}}}, None, {"CLAUDECODE": "1"})["engine"], "claude")
        with self.assertRaises(module.WorkerError) as stopped:
            decide("implement", {}, None, {})
        self.assertEqual(stopped.exception.code, 78)
        self.assertEqual(set(module.STATES), {"DONE", "KILLED", "FAILED", "EMPTY", "RESUMING", "RUNNING", "LOST"})
        self.assertEqual((module.STATES["RUNNING"], module.STATES["RESUMING"], module.STATES["DONE"]), (75, 75, 0))


if __name__ == "__main__":
    unittest.main()
