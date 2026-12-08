"""チケットの試験（GitHub issue 178・179）。

PRODUCT（既定 HEAD）の製品（scripts/、checks/、skills/、integration/、tools/check-links.py）を、
HEAD の試験で確かめる。PRODUCT=5c2277b（初回合意の版）で回すと、直す前に落ちる試験が分かる。
作業の木はチケットの tmp/ticket-test/ の下に残す（Git の無視対象）。
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
TOP = Path(subprocess.check_output(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], text=True).strip())
TICKET = HERE.parent
PRODUCT = subprocess.check_output(["git", "-C", str(TOP), "rev-parse", os.environ.get("PRODUCT", "HEAD")],
                                  text=True).strip()
HEAD = subprocess.check_output(["git", "-C", str(TOP), "rev-parse", "HEAD"], text=True).strip()
OUT = TICKET / "tmp" / "ticket-test" / f"{PRODUCT[:7]}-{time.time_ns()}"
LINE = "- 制約を回避するには [手順](../INSTALL.md#stop-hook) を参照。"


def extract(revision, paths, destination):
    destination.mkdir(parents=True, exist_ok=True)
    archive = subprocess.run(["git", "-C", str(TOP), "archive", revision, *paths], check=True,
                             capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(destination)], input=archive, check=True)


def gate_root():
    """tools/test-shared-gate.sh と同じ置き方の製品を作る。"""
    root = OUT / "gate"
    if root.is_dir():
        return root
    extract(PRODUCT, ["integration"], OUT)
    shutil.copytree(OUT / "integration", root)
    extract(PRODUCT, ["scripts", "checks", "skills"], root / "pdh")
    extract(HEAD, ["tests/gate"], OUT)
    (root / "tests/gate").mkdir(parents=True)
    (root / "tickets").mkdir()
    (root / "scripts").mkdir()
    for test in (OUT / "tests/gate").glob("test_pdh*.py"):
        shutil.copy(test, root / "tests/gate" / test.name)
    (root / "current_ticket").symlink_to("current-ticket")
    (root / ".gitignore").write_text("/tmp/\n")
    (root / "tickets/.gitignore").write_text("*/tmp/\ndone/*/tmp/\n")
    return root


def run_gate_test(case, name):
    environment = {**os.environ, "GIT_AUTHOR_NAME": "PDH test", "GIT_COMMITTER_NAME": "PDH test",
                   "GIT_AUTHOR_EMAIL": "pdh@example.invalid", "GIT_COMMITTER_EMAIL": "pdh@example.invalid"}
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", name], cwd=gate_root() / "tests/gate",
                            env=environment, capture_output=True, text=True, timeout=900)
    case.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class GateScenarios(unittest.TestCase):
    def test_later_ticket_runs_suite_and_closes_after_unagreed_done(self):
        # AC1（と AC3・AC4 の requests.md の行）: 起票しただけのチケットと、中身のある progress.md と空の
        # scope.md のチケットを base で close --no-merge したあと、後のチケットの next が suite-1 を起こし、
        # closed-with-acceptance.sh が exit 0、close が通る。suite-pass を消すとそのチケットを挙げる（AC2）。
        run_gate_test(self, "test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close")

    def test_closed_check_reports_ac_only_and_agreement_only(self):
        # AC1・AC2: AC の行だけ・合意の行だけのチケットは挙げ、起票しただけのチケットは挙げない。
        run_gate_test(self, "test_pdh_ticket.TicketIntegrationTest.test_closed_check_requires_suite_for_ac_or_agreement")

    def test_approval_shows_relative_links_as_repo_paths(self):
        # AC3: 置き換える形・置き換えない形・別のディレクトリの known-limits の文書。
        run_gate_test(self, "test_pdh_status.ApprovalRequestTest."
                            "test_approval_displays_relative_known_limits_links_as_repo_paths")

    def test_approval_copies_lines_without_links_verbatim(self):
        # AC3: リンクの無い行はファイルにあるとおり（前からある試験）。
        run_gate_test(self, "test_pdh_status.ApprovalRequestTest."
                            "test_approval_appends_only_added_nonblank_known_limits_lines_verbatim")


class LinkScenarios(unittest.TestCase):
    """AC4: pdh の repo の clone で、依頼の記録の known-limits の節に置いた行を check-links が挙げない。"""

    @classmethod
    def setUpClass(cls):
        cls.clone = OUT / "repo"
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(TOP), str(cls.clone)], check=True)
        subprocess.run(["git", "-C", str(cls.clone), "checkout", "-q", HEAD], check=True)
        extract(PRODUCT, ["tools/check-links.py", "scripts"], cls.clone)
        converted = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys; sys.path.insert(0, 'scripts'); import pdh_status;"
             "f = getattr(pdh_status, 'approval_limit_line', None);"
             "print(f(sys.argv[1], 'docs/known-limits.md') if f else sys.argv[1])", LINE],
            cwd=cls.clone, check=True, capture_output=True, text=True).stdout.rstrip("\n")
        cls.converted = converted
        cls.probe = cls.clone / "tickets/zz-probe-limit-links"
        cls.probe.mkdir(parents=True)
        (cls.probe / "requests.md").write_text(
            "## Q1 open | human | 2026-12-09T00:00:00Z#approval | probe\n    本文\n    \n"
            f"    ## 合意のあとに known-limits に足した行\n    {converted}\n", encoding="utf-8")

    def check_links(self):
        return subprocess.run([sys.executable, "-B", "tools/check-links.py"], cwd=self.clone,
                              capture_output=True, text=True)

    def test_1_check_links_passes_after_request_open(self):
        self.assertEqual(self.converted, "- 制約を回避するには 手順（INSTALL.md#stop-hook） を参照。")
        result = self.check_links()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_2_check_links_passes_after_move_to_done(self):
        done = self.clone / "tickets/done"
        done.mkdir(exist_ok=True)
        if self.probe.is_dir():
            self.probe.rename(done / self.probe.name)
        result = self.check_links()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
