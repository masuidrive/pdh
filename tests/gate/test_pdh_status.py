"""Remove one record at a time from a ticket and see which step and whose turn status reports."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import signal
import tempfile
from threading import Barrier, Timer
import time
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch
from pathlib import Path

from test_pdh import (ALTERNATIVES, ACCEPTED_ACTION, ACCEPTED_FORMAT_ERROR, ACCEPTED_PLACEHOLDER_CASES, ACCEPTED_PLACEHOLDER_FIX,
                      ACCEPTED_PREAMBLE_FIX, ACCEPTED_PREAMBLE_REASON, ACCEPTED_PREAMBLES, ACCEPTED_TODO_PREAMBLE,
                      ACCEPTED_WRITTEN_MARKERS, COUNT_SUITE, PRINT_SHELL, REVIEW_SHAPE_ERRORS, SUITE_HEADER,
                      install_alternate_bash)
from test_pdh_cleanup import defer_cleanup_signals, handle_sigterm
from test_pdh_worker import CLAUDE, CODEX, SESSION, stop_unended_workers

SIGNAL_SUITE = r"""ulimit -c 0
sh -c 'kill -INT $$'
int_rc=$?
sh -c 'kill -QUIT $$'
quit_rc=$?
printf 'int=%s quit=%s\n' "$int_rc" "$quit_rc"
"""

CLAUDE_SESSION = "22222222-2222-2222-2222-222222222222"  # what the stand-in for claude prints


ROOT = Path(__file__).resolve().parents[2]
NAME = "261201-000000-status"
WORK = f"tickets/{NAME}"
REPORT_PROMPT = "pdh/scripts/report-prompt.txt"
CRITERION = "利用者が結果を確認できる"
PRE_CLOSE_COMMAND = 'pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"'
CLOSE_BYPASSES_READY = "./ticket.sh close が PDH の検査を通りません"
DEFERRED_COST = "課金 API 約0.5 USD"
BRIEF_GUIDE = "pdh/skills/pdh/references/brief.md"
BRIEF_BEFORE = "# Brief\n\n元の説明\n共通の説明\n---\n"
BRIEF_AFTER = "# Brief\n\n新しい説明\n共通の説明\nQ1 追加の説明\n"
BRIEF_DIFF = ["-元の説明", "+新しい説明", "----", "+Q1 追加の説明"]
AGREEMENT_GUIDANCE = (
    "needs: 合意の依頼では、依頼の原文や issue の本文に書かれた直し方は、出典を添えた案の1つとして示す。"
    "前の問いで依頼者が選んだ答えは、問いの番号を添えて決まった向きとして示す。"
    "依頼者の言葉と PM が解釈して足した部分は見出しを分ける"
)
REAGREEMENT_PREFIX = "needs: 再合意の依頼では、"
REAGREEMENT_GUIDANCE = AGREEMENT_GUIDANCE.replace("needs: 合意の依頼では、", REAGREEMENT_PREFIX, 1)
COMPARISON_BASE_NEED = (
    "needs: AC で比べる起点は、作業中にベースのブランチを取り込んでも、ほかのチケットが閉じてベースのブランチが進んでも変わらない形で書く。"
    "変わるファイルは、ベースのブランチとの分かれ目から数える（`git diff <ベースのブランチ>...HEAD`。ベースのブランチが main なら `git diff main...HEAD`）。"
    "初回合意の版やベースのブランチとの差分（`git diff <版> HEAD`）で数えると、取り込んだ変更や、まだ取り込んでいないベースのブランチの変更まで入る。"
    "直す前の版は、ベースのブランチの名前ではなく完全SHA で書き、試すときはその版のファイルを組にして使う（1つのファイルだけを差し替えると、取り込んだほかのファイルと合わないことがある）"
)
REQUEST_OPEN = "python3 pdh/scripts/pdh.py request open --file <質問のファイル>"
RESCOPE_GUIDANCE = (
    "`rescope` は、元の AC を保つ案と変える案を選んでもらう依頼を "
    f"{REQUEST_OPEN} で開き、返された `<request>` を会話に出す"
    "（その依頼をすでに開いたか、返事を python3 pdh/scripts/pdh.py request close で残してあるなら、開かない）。"
    "変更を選ぶ返事なら PDH-agree-scope に戻る"
)
AGENT, HUMAN, WORKER, NO_TICKET, SEVERAL, FAILED = 0, 10, 11, 12, 13, 2
# A reply that asks the human: the Stop hook lets it end on the human's turn.
ASKED = '<request id="Q1" action="open">\nQ1. 進めてよいですか。\n</request>'
# What `./ticket.sh new` writes: ticket.sh sets started_at on start and closed_at on close.
TICKET = """---
priority: 2
description: ""
created_at: "2026-12-01T00:00:00Z"
started_at: {started}  # Do not modify manually
closed_at: {closed}   # Do not modify manually
canceled_at: {canceled} # Do not modify manually
---

[完了条件](scope.md)
"""

class SkillTest(unittest.TestCase):
    def test_skill_points_to_brief_rules_and_the_reagreement_instructions(self):
        skill = (ROOT / "pdh/skills/pdh/SKILL.md").read_text(encoding="utf-8")
        guide = ROOT / BRIEF_GUIDE
        rules = guide.read_text(encoding="utf-8")
        agree = skill.split("## PDH-agree-scope", 1)[1].split("\n## ", 1)[0]
        work = next(line for line in agree.splitlines() if line.startswith("**作業**"))
        self.assertIn("](references/brief.md)", work)
        for sentence in ("Brief を作るときは許せない失敗・許せる失敗・費用・外部制約も書く。",
                         "許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く。", "実装手順は開発文書に置く。"):
            self.assertIn(sentence, rules)
            self.assertNotIn(sentence, agree)
        skill_anchors = re.findall(r"\]\(../../USAGE\.md#([^)]*)\)", agree)
        [(usage, anchor)] = re.findall(r"\]\(([^)#]*USAGE\.md)#([^)]*)\)", rules)
        self.assertEqual((guide.parent / usage).resolve(), ROOT / "pdh/USAGE.md")
        self.assertEqual(anchor, "実装中にacを見直すとき")
        self.assertIn(anchor, skill_anchors)

    def test_skill_explains_deferred_evidence(self):
        skill = (ROOT / "pdh/skills/pdh/SKILL.md").read_text(encoding="utf-8")
        section = skill.split("## PDH-verify-behavior", 1)[1].split("\n## ", 1)[0]
        for phrase in ("取り直すたび", "費用", "人の時間", "`deferred:` の後", "PDH-check-readiness", "今の版", "完了承認"):
            self.assertIn(phrase, section)

    def test_skill_describes_parallel_readers_and_suite(self):
        skill = (ROOT / "pdh/skills/pdh/SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(skill), 8915)
        self.assertNotIn("<report", skill)
        self.assertNotIn("report:", skill)
        self.assertIn("`next` の `goal:` の問いを確かめる", skill)
        for join in ("agree --> plan --> build --> verify", "verify --> review & diff & ready",
                     "review & diff --> ready", "ready -->|達成したこと・証拠・対象版を提示| human"):
            self.assertIn(join, skill)
        for edge in ("diff -->|指摘を直す| build", "build -->|約束を変える必要がある| agree",
                     "verify -->|実装がACに違反| build", "review -->|反例で違反を確認| build"):
            self.assertIn(edge, skill)
        self.assertIn("PDH-review-counterexample<br/>AC の試験が見逃す違反を試す", skill)
        self.assertIn("PDH-review-change<br/>差分のコードを AC に照らす", skill)
        sections = dict(re.findall(r"^## (PDH-[^\n]+)\n(.*?)(?=^## |\Z)", skill, re.M | re.S))
        self.assertEqual(list(sections), ["PDH-agree-scope", "PDH-plan-tests", "PDH-implement-change",
                                          "PDH-verify-behavior", "PDH-review-counterexample", "PDH-review-change",
                                          "PDH-check-readiness", "PDH-close-ticket"])
        for name, section in sections.items():
            self.assertIn("**目的**", section)
            if name == "PDH-close-ticket":
                self.assertIn("**成果物と終了条件**", section)
            else:
                self.assertIn("**成果物**", section)
                self.assertIn("**次へ**", section)
        agree = sections["PDH-agree-scope"]
        self.assertIn("前提にしている画面・API・データ・外部仕様が実際にそのとおりかを実物で確かめ", agree)
        self.assertIn("会話を引き継がない読み手に Brief と AC の全文だけを読ませる", agree)
        verify = sections["PDH-verify-behavior"]
        self.assertNotIn("直した差分を `PDH-review-change` で読ませる", verify)
        self.assertIn("証拠と検査が通れば `next` が必要な読み手と全体試験を同時に起こし", verify)
        counterexample = sections["PDH-review-counterexample"]
        self.assertIn("AC の試験は通るのに AC を満たしていない場面が無いかを、利用者と同じ入口で確かめる", counterexample)
        self.assertIn("3つの結果がそろってから直しと AC を変える問いをまとめる", counterexample)
        review = sections["PDH-review-change"]
        self.assertIn("AC どおりにコードが書けているかを確かめ、試験が通っても残る誤りを見つける", review)
        self.assertIn("会話を引き継がない読み手に差分全体を読ませる", review)
        self.assertIn("修正差分を自動で2回まで", review)
        readiness = sections["PDH-check-readiness"]
        self.assertIn("読み手と同時か全体試験の番で起動", readiness)
        self.assertIn("起動時の SHA", readiness)
        self.assertIn("3つの結果を受け取り `ready` が通れば", readiness)
        readme = (ROOT / "pdh/scripts/README.md").read_text(encoding="utf-8")
        next_section = readme.split("## 今のステップを進める", 1)[1].split("\n## ", 1)[0]
        for rule in ("必要な読み手と全体試験を同じ回に起こし",
                     "待っている間は `--request` でも新しい worker を起こしません",
                     "直すことと AC を変える問いをまとめる", "成功時は起動時の完全な SHA を書く"):
            self.assertIn(rule, next_section)
        close = sections["PDH-close-ticket"]
        self.assertIn("PM が `next` の `needs:` にある記録を読み", close)
        self.assertIn("プロンプトに沿って完了承認の依頼", close)

    def test_skill_records_choices_when_the_rules_determine_the_answer(self):
        skill = (ROOT / "pdh/skills/pdh/SKILL.md").read_text(encoding="utf-8")
        questions = skill.split("## 質問と引き継ぎ", 1)[1].split("\n## ", 1)[0]
        item = next(line for line in questions.splitlines() if line.startswith("- 聞く必要があるか。"))
        self.assertNotIn("決めたことと根拠を伝える", item)
        for requirement in ("依頼", "Brief", "PDH 原則", "`AGENTS.md`", "記録（前の返事を含む）",
                            "今の振る舞い", "調べれば分かる事実",
                            "AC の扱いが変わる選択と前の返事をもとにした選択だけ、"
                            "選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書く",
                            "答えが1つに決まるなら、聞かずに選ぶ",
                            "聞くのは、それでも答えが1つに決まらないときと、本人しか知らない値や事情だけ"):
            self.assertIn(requirement, item)


class Fixture(unittest.TestCase):
    doCleanups = defer_cleanup_signals(unittest.TestCase.doCleanups)

    def run(self, result=None):
        with handle_sigterm():
            try:
                return super().run(result)
            except KeyboardInterrupt:
                # unittest bypasses addCleanup callbacks when a test is interrupted.
                self.doCleanups()
                raise

    def setUp(self):
        temporary_root = ROOT / "tmp"
        temporary_root.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="pdh-status-", dir=temporary_root)
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        self.git("init", "-q")
        self.git("config", "user.name", "PDH Test")
        self.git("config", "user.email", "pdh@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        for name in ("pdh/scripts/pdh.py", "pdh/scripts/pdh_branch.py",
                     "pdh/scripts/pdh_relabel.py", "pdh/scripts/pdh_status.py", "pdh/scripts/pdh_worker.py",
                     "pdh/scripts/pdh_next.py", "pdh/scripts/pdh_request.py", "pdh/scripts/spawn-worker.sh", "pdh/scripts/pdh-stop-hook.py",
                     "pdh/scripts/pdh-prose.txt", REPORT_PROMPT,
                     "pdh/scripts/check_ticket_name.py", "pdh/checks/ticket-name.sh",
                     "pdh/checks/check-headers.sh", "pdh/checks/verify-checklist.sh"):
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        # The installer puts the ticket links into the product's .gitignore.
        self.write(".gitignore", "/current-ticket\n")
        self.write("tickets/.gitignore", "*/tmp/\n")
        self.write("product-brief.md", "# Brief\n")
        self.write("docs/known-limits.md", "# 現在の制約\n")
        self.write("scripts/test-all.sh", '#!/usr/bin/env bash\nexit "${PDH_FIXTURE_SUITE:-0}"\n')
        self.write("app.txt", "before\n")
        self.commit("Install PDH")

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True)
        return result.stdout.strip()

    def write(self, name, contents, *, append=False):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a" if append else "w", encoding="utf-8") as output:
            output.write(contents)

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def pdh(self, *args, cwd=None, env=None, timeout=None):
        return subprocess.run([sys.executable, "pdh/scripts/pdh.py", *args], cwd=cwd or self.repo, capture_output=True,
                              text=True, check=False, timeout=timeout, env={**os.environ, **(env or {})})

    def pdh_with_short_lock_wait(self, wait, *args, env=None):
        script = ("import sys; sys.path.insert(0, 'pdh/scripts'); import pdh; "
                  f"pdh.VALIDATION_LOCK_WAIT = {wait!r}; raise SystemExit(pdh.main())")
        return subprocess.run([sys.executable, "-B", "-c", script, *args], cwd=self.repo, capture_output=True,
                              text=True, env={**os.environ, **(env or {})})

    def assert_lock_timeout(self, result, elapsed, wait, *, ready=False):
        output = result.stdout + result.stderr
        with self.subTest(check="waited", elapsed=elapsed):
            self.assertGreaterEqual(elapsed, wait, output)
            self.assertLess(elapsed, wait + 30, output)
        message = f"チケットのディレクトリの lock が {wait} 秒以内に空かなかった"
        if ready:
            self.assertEqual(result.returncode, 1, output)
            self.assertIn(message, result.stderr.splitlines()[-1])
        else:
            self.assertEqual(result.returncode, FAILED, output)
            self.assertTrue(result.stdout.splitlines()[0].endswith(" error=busy"), output)
            self.assertIn(f"detail: {message}", result.stdout)

    def evidence(self, omit, revision, observation="一覧に期待した結果が表示された", *, extra=""):
        text = ("" if "evidence" in omit else f"- {CRITERION} | {revision} | {observation}\n") + extra
        if "counterexample" not in omit:
            text += f"\n## counterexample\n- ok | {revision} | 一覧を再読込した | 結果が残った | 継続\n"
        if "review" not in omit:
            verdict = "needs-fix" if "review-verdict" in omit else "ok"
            text += f"\n## diff-review\n- {verdict} | {revision} | 合意からの差分全体 | 指摘なし | 継続\n"
        self.write(f"{WORK}/evidence.md", text)

    def ticket(self, work=WORK, started="null", closed="null", canceled="null"):
        self.write(f"{work}/ticket.md", TICKET.format(started=started, closed=closed, canceled=canceled))

    def file_for_brief_agreement(self):
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n" + ALTERNATIVES)
        return self.commit("File the ticket and record the AC check")

    def record_brief_ac_read(self):
        self.write(f"{WORK}/progress.md", "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n", append=True)
        return self.commit("Record the reading")

    def install_coverage_check(self):
        for name in ("pdh/scripts/pdh_coverage.py", "pdh/checks/verify-coverage.sh"):
            shutil.copyfile(ROOT / name, self.repo / name)
        self.commit("Install the coverage check")

    def coverage(self, *args, ok=True, stdout=False):
        result = subprocess.run([sys.executable, "-B", "pdh/scripts/pdh_coverage.py", args[0], WORK, *args[1:]],
                                cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stdout + result.stderr)
        return result.stdout if stdout else result.stderr

    def build(self, *omit, link=True, plain=False, extra_criterion=None):
        """Record everything a closed ticket has, except what is named in omit."""
        if link or plain:
            self.write(f"{WORK}/ticket.md", "[完了条件](scope.md)\n")
        else:
            self.ticket()
        scope = "" if "scope" in omit else f"- {CRITERION}\n"
        if extra_criterion:
            scope += f"- {extra_criterion}\n"
        self.write(f"{WORK}/scope.md", scope)
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        progress = "" if "ac-check" in omit else f"- ac-check | {CRITERION} | 一覧の画面と保存の処理 | 表示できる\n"
        if extra_criterion:
            progress += f"- ac-check | {extra_criterion} | API の仕様 | 結果を取得できる\n"
        if "alternatives" not in omit:
            progress += ALTERNATIVES
        if "ac-reading" not in omit:
            progress += "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n"
        self.write(f"{WORK}/progress.md", progress + "作業の経緯。\n")
        self.agreed = self.commit("Agree on the scope")
        if "agreement" not in omit:
            answer = "" if "answer" in omit else " | Q1=1 この AC で進める"
            self.write(f"{WORK}/progress.md", f"- first-agreement | {self.agreed}{answer}\n", append=True)
            self.commit("Record the agreement")
        if link:
            (self.repo / "current-ticket").symlink_to(WORK)
        if "product" not in omit:
            self.write("app.txt", "after\n")
            self.commit("Change the product")
        self.candidate = self.git("rev-parse", "HEAD")
        self.evidence(omit, self.candidate)
        if "checklist" not in omit:
            box = " " if "checked" in omit else "x"
            self.write(f"{WORK}/checklist.md", f"- [{box}] 一覧を開き、結果の名前を照合する。\n  basis: 名前が一致した。\n")
        self.commit("Record the observations")
        if "suite" not in omit:
            self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
            self.commit("Record the suite")
        if "approval" not in omit:
            approved = self.candidate if "approved-version" in omit else self.git("rev-parse", "HEAD")
            self.write(f"{WORK}/progress.md", f"- approval | {approved} | Q2=1 閉じてよい\n", append=True)
            self.commit("Record the approval")

    def assert_no_record_summary(self, output):
        for old in ("経過（", "記録にあるもの: ", "差し戻し: 修正の差分を読ませた回数"):
            self.assertNotIn(old, output)

    def assert_goal(self, output):
        lines = output.splitlines()
        self.assertTrue(lines[0].startswith("pdh-next: "), output)
        goal = [line.removeprefix("goal: ") for line in lines[1:] if line.startswith("goal: ")]
        brief = (self.repo / "product-brief.md").read_text(encoding="utf-8")
        scope = self.repo / WORK / "scope.md"
        criteria = [line for line in scope.read_text(encoding="utf-8").splitlines() if line.startswith("- ")]
        self.assertEqual(goal, ["## Product Brief（product-brief.md）", "", *brief.splitlines(), "",
                                f"## 今回の完了条件（AC。{WORK}/scope.md）", "", *criteria,
                                "このステップでしたことは、Brief と AC のどの行に向かっていたか。"
                                "どの行にも向かっていないものは、消すか、known-limits か別のチケットの候補に回す"], output)
        self.assertFalse(any(line.startswith("report:") for line in lines), output)
        self.assertFalse((self.repo / WORK / "tmp/pdh-reports.json").exists())
        self.assert_no_record_summary(output)

    def status(self, *args):
        result = self.pdh("status", *args)
        return result.returncode, result.stdout.splitlines(), result.stdout + result.stderr

    def assert_filing_needs(self, lines):
        filing = [line for line in lines if line.startswith("needs: ") and "起票" in line]
        self.assertTrue(filing, lines)
        for line in filing:
            self.assertIn("pdh/skills/pdh-file-issue/SKILL.md", line)
            with self.subTest(requirement="progress.md に番号を記録"):
                self.assertRegex(line, r"起票した issue の番号（[^）]+）を `progress\.md` に書[くき]")
            if line.startswith("needs: (1)・(2)"):
                with self.subTest(requirement="この番で起票"):
                    self.assertIn("今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票", line)
                with self.subTest(requirement="この番で起票するか known-limits に書く"):
                    self.assertIn("今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書き", line)
                with self.subTest(requirement="制約は known-limits"):
                    self.assertIn("バグではないが今の版で思いどおりに動かない場面（制約）は known-limits に書く", line)
                with self.subTest(requirement="正しく動く場面は記録しない"):
                    self.assertIn("今の版で正しく動く場面は、起票も known-limits への記入もしない", line)
                with self.subTest(requirement="制約に限らない旧案内を廃止"):
                    self.assertNotIn("ほかは known-limits に書く", line)
                with self.subTest(requirement="候補扱いを廃止"):
                    self.assertNotIn("起票の候補", line)
            if line.startswith("needs: 今回の変更が起こした退行は直す。"):
                with self.subTest(requirement="範囲外の欠陥は起票するか known-limits に書く"):
                    self.assertIn("範囲外の欠陥は `pdh/skills/pdh-file-issue/SKILL.md` に従って1件ずつ起票するか known-limits に書き", line)

    def expect(self, step, waiting, code, missing, *args):
        returncode, lines, output = self.status(*args)
        self.assertTrue(lines[0].startswith(f"pdh-status: ticket={NAME} step={step} waiting={waiting} next="), output)
        self.assertNotIn("next=none", lines[0])
        self.assertEqual(lines[0].endswith(" next=ask-human"), waiting == "human", output)
        self.assertEqual(returncode, code, output)
        self.assertTrue(lines[1].startswith("missing: "), output)
        self.assertTrue(lines[2].startswith("next: "), output)
        self.assertIn(missing, lines[1], output)
        return output

    def request(self, *args, text=None, cwd=None, env=None):
        """Run `pdh.py request`; `text` goes in on standard input."""
        result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "request", *args], cwd=cwd or self.repo, input=text,
                                capture_output=True, text=True, check=False,
                                env={**os.environ, **(env or {})})
        return result.returncode, result.stdout.splitlines(), result.stdout + result.stderr

    def asked(self, mark="question"):
        """Record the question that ASKED puts into a reply."""
        code, lines, output = self.request("open", "進めてよいですか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for={mark}"), output)

    def stop(self, *, tmpdir=None, **event):
        """Run the Stop hook as an engine does at the end of a reply, against the real status."""
        if tmpdir is None:
            scratch = tempfile.TemporaryDirectory(dir=self.repo.parent)
            self.addCleanup(scratch.cleanup)
            tmpdir = scratch.name
        event = {"session_id": "session-a", "cwd": str(self.repo), "hook_event_name": "Stop",
                 "stop_hook_active": False, "last_assistant_message": "状況は次のとおりです。", **event}
        # Match script execution while letting the real status finish on slow Git.
        script = """\
from pathlib import Path
import runpy
import subprocess
import sys

hook_path = Path(sys.argv[1]).resolve()
sys.argv = [str(hook_path)]
sys.path[0] = str(hook_path.parent)

communicate = subprocess.Popen.communicate

def communicate_without_status_timeout(process, input=None, timeout=None):
    args = process.args
    # The hook can ask for status using another worktree's copy of pdh.py.
    if (isinstance(args, (list, tuple)) and len(args) >= 3
            and args[0] == sys.executable and args[2] == "status" and Path(args[1]).name == "pdh.py"):
        timeout = None
    return communicate(process, input, timeout)

subprocess.Popen.communicate = communicate_without_status_timeout
runpy.run_path(str(hook_path), run_name="__main__")
"""
        hook = self.repo / "pdh/scripts/pdh-stop-hook.py"
        result = subprocess.run([sys.executable, "-c", script, str(hook)], cwd=self.repo, input=json.dumps(event),
                                capture_output=True, text=True, check=False,
                                env={**{key: value for key, value in os.environ.items()
                                        if key != "PDH_WORKER"},
                                     "TMPDIR": str(tmpdir)})
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        if not result.stdout:
            return None
        decision = json.loads(result.stdout)
        self.assertEqual(decision["decision"], "block")
        return decision["reason"]

    def assert_ac_read_needs(self, output):
        needs = [line for line in output.splitlines() if line.startswith("needs: ")]
        for old in ("依頼者に選んでもらう", "読み手の答えに合わせて AC を足さない"):
            self.assertFalse(any(old in line for line in needs), needs)
        [reading] = [line for line in needs if line.startswith("needs: `- ac-read | ")]
        for requirement in ("Brief にあって AC が扱っていないと読み手が挙げた場面",
                            "依頼を果たすのに要る場面だけを AC に入れ",
                            "ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書く",
                            "バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く",
                            "今の版で正しく動く場面なら、起票も known-limits への記入もしない",
                            "この3つのどれにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、"
                            "チケットに起票したならチケットの名前）を `ac-read` の行の処置の欄に書く",
                            "`alternatives` の行の根本の原因と同じ原因から起きている場面は、"
                            "起票か known-limits への記入に加えて合意の問いの広い案に入れる",
                            "同じ原因でない場面は依頼者への問いにはしない",
                            "読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる"):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, reading)
        self.assertNotIn("起票の候補", reading)
        self.assertNotIn("バグでなければ known-limits に書く", reading)


class RecordedApprovalBaseMergeTest(Fixture):
    def start_ticket(self, *, config=True, coverage=False):
        self.git("branch", "-M", "main")
        if config:
            self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
            self.commit("Use main as the close target")
        if coverage:
            self.install_coverage_check()
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "feature")
        self.build()
        self.approval_line, = [line for line in self.git("show", f"HEAD:{WORK}/progress.md").splitlines()
                               if line.startswith("- approval | ")]
        self.approved = self.approval_line.split(" | ")[1]

    def advance_main(self, path="other.txt", contents="from another ticket\n"):
        self.git("checkout", "-q", "main")
        if contents is None:
            self.git("rm", "--", path)
        else:
            self.write(path, contents)
        self.commit("Close another ticket on main")
        self.git("checkout", "-q", "feature")

    def refresh_evidence(self):
        self.evidence((), self.git("rev-parse", "HEAD"))
        self.commit("Observe the merged product")

    def refresh_suite(self):
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite after merging")

    def expect_next_close_turn(self, code, turn):
        result = self.pdh("next")
        output = result.stdout + result.stderr
        prefix = f"pdh-next: ticket={NAME} step=PDH-close-ticket did=none "
        self.assertEqual(result.stdout.splitlines()[0], prefix + turn, output)
        self.assertEqual(result.returncode, code, output)

    def expect_new_approval(self, reason):
        output = self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")
        self.assertIn(f"missing: 今の版への完了の承認（記録は別の版への承認: {reason}）", output)
        self.expect_next_close_turn(HUMAN, "waiting=human reason=needs-human next=ask-human")

    def test_ticket_only_base_merge_requires_fresh_observations_and_coverage(self):
        self.start_ticket(coverage=True)
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        self.commit("Map the observation")
        self.coverage("observe", "list", "取り込み前に一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Record coverage before merging")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")

        self.advance_main("tickets/261202-000000-other/ticket.md")
        self.git("merge", "--no-edit", "main")
        merged = self.git("rev-parse", "HEAD")
        self.refresh_suite()

        def expect_verify(missing):
            self.expect("PDH-verify-behavior", "agent", AGENT, missing)
            result = self.pdh("next")
            self.assertIn("step=PDH-verify-behavior", result.stdout.splitlines()[0], result.stdout + result.stderr)
            self.assertIn(missing, result.stdout)

        expect_verify("今の版で観察した AC ごとの証拠")
        evidence = self.repo / WORK / "evidence.md"
        first, rest = evidence.read_text(encoding="utf-8").split("\n", 1)
        self.write(f"{WORK}/evidence.md", first.replace(self.candidate, merged) + "\n" + rest)
        self.commit("Refresh only the AC observations")
        expect_verify("verify-coverage.sh が通る記録（coverage:")

        self.coverage("observe", "list", "取り込み後に一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Record coverage after merging")
        self.expect("PDH-review-counterexample", "agent", AGENT, "取り込んだベースの版")
        self.refresh_evidence()
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.expect_next_close_turn(AGENT, "waiting=agent reason=nothing-missing next=./ticket.sh close")

    def test_rebase_requires_new_approval_when_the_agreement_stays_on_main(self):
        self.start_ticket()
        self.git("branch", "-f", "main", self.agreed)
        self.advance_main()
        self.git("rebase", "main")
        self.refresh_evidence()
        self.refresh_suite()
        head = self.git("rev-parse", "HEAD")
        self.expect_new_approval(f"{self.approved} is not an ancestor of {head}")

    def test_approval_survives_two_base_merges_after_refreshing_records(self):
        self.start_ticket()
        for number in (1, 2):
            with self.subTest(merge=number):
                self.advance_main(f"other-{number}.txt")
                self.git("merge", "--no-edit", "main")
                if number == 1:
                    self.expect("PDH-verify-behavior", "agent", AGENT, "今の版で観察した AC ごとの証拠")
                    result = self.pdh("next")
                    self.assertIn("step=PDH-verify-behavior", result.stdout.splitlines()[0], result.stdout + result.stderr)

                    merged = self.git("rev-parse", "HEAD")
                    previous = self.git("show", f"HEAD:{WORK}/evidence.md")
                    _, heading, reviews = previous.partition("\n## counterexample\n")
                    self.evidence(("counterexample", "review"), merged)
                    self.write(f"{WORK}/evidence.md", heading + reviews + "\n", append=True)
                    self.commit("Refresh only the AC observations")
                    self.expect("PDH-review-counterexample", "agent", AGENT, "今の版を覆い")
                else:
                    self.write("docs/known-limits.md", "- 取り込み後に追記した制約\n", append=True)
                    self.commit("Note a known limit after merging")
                self.refresh_evidence()
                if number == 1:
                    self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
                self.refresh_suite()

                code, lines, output = self.status()
                self.assertEqual(lines[0], f"pdh-status: ticket={NAME} step=PDH-close-ticket waiting=agent next=./ticket.sh close", output)
                self.assertEqual(code, AGENT, output)
                self.expect_next_close_turn(AGENT, "waiting=agent reason=nothing-missing next=./ticket.sh close")
                progress = self.repo / WORK / "progress.md"
                approvals = [line for line in progress.read_text(encoding="utf-8").splitlines()
                             if line.startswith("- approval | ")]
                self.assertEqual(approvals, [self.approval_line])

    def test_approval_does_not_cover_resolving_a_base_conflict_to_the_ticket_side(self):
        self.start_ticket()
        self.advance_main("app.txt", None)
        merge = subprocess.run(["git", "merge", "--no-edit", "main"], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(merge.returncode, 1, merge.stdout + merge.stderr)
        self.assertEqual(self.git("diff", "--name-only", "--diff-filter=U"), "app.txt")
        self.git("checkout", "--ours", "--", "app.txt")
        self.commit("Keep the ticket's file after the modify/delete conflict")
        self.refresh_evidence()
        self.refresh_suite()
        self.expect_new_approval(f"validated files differ since {self.approved}: 'app.txt'")

    def test_approval_does_not_cover_a_product_edit_amended_into_the_merge(self):
        self.start_ticket()
        self.advance_main()
        self.git("merge", "--no-edit", "main")
        self.write("app.txt", "edited in the merge commit\n")
        self.git("add", "app.txt")
        self.git("commit", "--amend", "--no-edit", "-q")
        self.refresh_evidence()
        self.refresh_suite()
        self.expect_new_approval(f"validated files differ since {self.approved}: 'app.txt'")

    def test_approval_does_not_cover_a_brief_change_from_base(self):
        self.start_ticket()
        self.advance_main("product-brief.md", "# Brief\n\nNew base policy\n")
        self.git("merge", "--no-edit", "main")
        self.refresh_evidence()
        self.refresh_suite()
        self.expect_new_approval("product-brief.md の内容が承認した版と異なる")

    def test_constraint_approval_without_ticket_config(self):
        """制約: 設定が無いときは、ベースの変更を承認の照合から除かない。"""
        self.start_ticket(config=False)
        self.advance_main()
        self.git("merge", "--no-edit", "main")
        self.refresh_evidence()
        self.refresh_suite()
        self.expect_new_approval(f"validated files differ since {self.approved}: 'other.txt'")

    def test_constraint_approval_without_a_current_local_base(self):
        """制約: 手元のベースが無いか古いままなら、origin の変更で承認を取り直す。"""
        self.start_ticket()
        self.advance_main()
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("branch", "-f", "main", "main^")
        self.git("merge", "--no-edit", "origin/main")
        self.refresh_evidence()
        self.refresh_suite()
        reason = f"validated files differ since {self.approved}: 'other.txt'"
        with self.subTest(local_base="stale"):
            self.expect_new_approval(reason)
        self.git("branch", "-m", "main", "parked-main")
        with self.subTest(local_base="missing"):
            self.expect_new_approval(reason)


class StatusTest(Fixture):
    def refresh_close_records(self, revision, *, extra=""):
        self.evidence((), revision, extra=extra)
        observations = self.commit("Refresh the evidence, counterexample and diff review")
        self.write(f"{WORK}/suite-pass", observations + "\n")
        self.commit("Record the suite for the updated configuration")

    def test_ready_requires_a_single_top_level_pdh_pre_close_command(self):
        self.build("approval")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        invalid = 'pre_close_command: "true"\n'
        for name, yaml_config, yml_config, rejected in (
            ("missing key", "default_branch: main\n", None, ".ticket-config.yaml"),
            ("true", invalid, None, ".ticket-config.yaml"),
            ("ignored exit code", 'pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh || true"\n',
             None, ".ticket-config.yaml"),
            ("inline comment", PRE_CLOSE_COMMAND + " # keep ready\n", None, ".ticket-config.yaml"),
            ("nested first", "github_bot:\n  " + invalid + PRE_CLOSE_COMMAND + "\n", None, ".ticket-config.yaml"),
            ("nested only", "github_bot:\n  " + PRE_CLOSE_COMMAND + "\n", None, ".ticket-config.yaml"),
            ("duplicate", (PRE_CLOSE_COMMAND + "\n") * 2, None, ".ticket-config.yaml"),
            ("double quoted", PRE_CLOSE_COMMAND + "\n", None, None),
            ("single quoted", PRE_CLOSE_COMMAND.replace('"', "'") + "\n", None, None),
            ("unquoted", PRE_CLOSE_COMMAND.replace('"', "") + "\n", None, None),
            ("trailing space and CRLF", PRE_CLOSE_COMMAND + " \t\r\n", None, None),
            ("valid yml fallback", None, PRE_CLOSE_COMMAND + "\n", None),
            ("invalid yml fallback", None, invalid, ".ticket-config.yml"),
            ("yaml takes precedence", PRE_CLOSE_COMMAND + "\n", invalid, None),
            ("invalid yaml takes precedence", invalid, PRE_CLOSE_COMMAND + "\n", ".ticket-config.yaml"),
        ):
            with self.subTest(config=name):
                for path, contents in ((".ticket-config.yaml", yaml_config), (".ticket-config.yml", yml_config)):
                    if contents is None:
                        (self.repo / path).unlink(missing_ok=True)
                    else:
                        self.write(path, contents)
                self.refresh_close_records(self.commit(f"Configure {name}"))
                ready = self.pdh("ready", WORK, self.agreed)
                self.assertEqual(ready.returncode, 1 if rejected else 0, ready.stdout + ready.stderr)
                if rejected:
                    reason = ready.stderr.splitlines()[-1]
                    self.assertTrue(reason.startswith(f"pdh: {rejected}:"), reason)
                    for phrase in (CLOSE_BYPASSES_READY, PRE_CLOSE_COMMAND, "commit"):
                        self.assertIn(phrase, reason)

    def test_changed_pre_close_command_blocks_status_and_next_before_approval(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Configure the PDH close hook")
        self.git("checkout", "-qb", "feature")
        self.build("approval")
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        for command_line in (
            "",
            'pre_close_command: "true"\n',
            'pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh || true"\n',
        ):
            with self.subTest(pre_close_command=command_line):
                self.write(".ticket-config.yaml", "default_branch: main\n" + command_line)
                self.refresh_close_records(self.commit("Change the pre-close command"))
                for command in ("status", "next"):
                    with self.subTest(command=command):
                        result = self.pdh(command)
                        output = result.stdout + result.stderr
                        self.assertEqual(result.returncode, AGENT, output)
                        lines = result.stdout.splitlines()
                        self.assertRegex(lines[0], r"step=PDH-check-readiness .*waiting=agent")
                        missing, = [line for line in lines if line.startswith("missing: ")]
                        self.assertIn(".ticket-config.yaml", missing)
                        self.assertIn(CLOSE_BYPASSES_READY, missing)

    def test_invalid_pre_close_command_is_reported_before_deferred_evidence(self):
        costly = "利用者が API の応答を確認できる"
        self.git("branch", "-M", "main")
        self.git("checkout", "-qb", "feature")
        self.build("approval", extra_criterion=costly)
        for command_line in (
            None,
            PRE_CLOSE_COMMAND + "\n",
            "",
            'pre_close_command: "true"\n',
            'pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh || true"\n',
        ):
            with self.subTest(pre_close_command=command_line):
                revision = self.candidate
                if command_line is not None:
                    self.write(".ticket-config.yaml", "default_branch: main\n" + command_line)
                    revision = self.commit("Change the pre-close command")
                self.refresh_close_records(revision, extra=f"- {costly} | {revision} | deferred: {DEFERRED_COST}\n")
                for command in ("status", "next"):
                    with self.subTest(command=command):
                        result = self.pdh(command)
                        output = result.stdout + result.stderr
                        self.assertEqual(result.returncode, AGENT, output)
                        lines = result.stdout.splitlines()
                        self.assertRegex(lines[0], r"step=PDH-check-readiness .*waiting=agent")
                        missing, = [line for line in lines if line.startswith("missing: ")]
                        if command_line in (None, PRE_CLOSE_COMMAND + "\n"):
                            self.assertIn("後回しにした AC の証拠", missing)
                            self.assertIn(DEFERRED_COST, missing)
                        else:
                            for phrase in (".ticket-config.yaml", CLOSE_BYPASSES_READY, PRE_CLOSE_COMMAND, "戻して commit"):
                                self.assertIn(phrase, missing)


    def test_all_records_present_leaves_the_close_to_the_agent(self):
        self.build()
        output = self.expect("PDH-close-ticket", "agent", AGENT, "なし（調べた記録に欠けは無い。")
        self.assertIn("next: ./ticket.sh close", output)
        self.assertNotIn("すべてある", output)
        self.assertIn("人が承認した証明にはならない", output)
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stderr)
        result = self.pdh("next")
        self.assertEqual(result.returncode, AGENT, result.stdout + result.stderr)
        self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-close-ticket (?:.* )?waiting=agent")

    def test_ready_rejects_evidence_placeholders_at_their_line(self):
        self.build()
        path = f"{WORK}/evidence.md"
        evidence = (self.repo / path).read_text(encoding="utf-8")
        counterexample_fields = "一覧を再読込した | 結果が残った | 継続"
        counterexample = f"- ok | {self.candidate} | {counterexample_fields}"
        written_fields = f"一覧を再読込した | 結果が残った | {ACCEPTED_TODO_PREAMBLE}"
        for original, placeholder, line, step, reason in (
                ("一覧に期待した結果が表示された", "TODO: 観察を書く: どの入口で何と比べ何を観測したか",
                 1, "PDH-verify-behavior", "観察の欄が雛形のまま"),
                ("結果が残った", "TODO: 観察結果を書く", 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample_fields, "一覧を再読込した |  | TODO: 処置を書く",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample_fields, "`ls | wc -l` を打った | 件数を確認した | TODO: 処置を書く",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample, f"- TODO: 判定を書く | {self.candidate} | {written_fields}{ACCEPTED_ACTION}",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample, f"- accepted | {self.candidate} | {written_fields}impact: 履歴のみ",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample, f"- accepted | {self.candidate} | 一覧を再読込した | TODO: 観察結果を書く | "
                 "impact: … / workaround: … / revisit: …",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                (counterexample, f"- accepted | {self.candidate} | 一覧を再読込した | TODO: 観察結果を書く | "
                 f"{ACCEPTED_TODO_PREAMBLE}impact: … / workaround: … / revisit: …",
                 4, "PDH-review-counterexample", "欄が雛形のまま"),
                ("合意からの差分全体", "TODO: 読んだ範囲を書く", 7, "PDH-review-change", "欄が雛形のまま")):
            with self.subTest(line=line, placeholder=placeholder):
                self.write(path, evidence.replace(original, placeholder))
                self.commit("Leave a field unfilled")
                with self.subTest(command="ready"):
                    result = self.pdh("ready", WORK, self.agreed)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    last = result.stderr.splitlines()[-1]
                    self.assertIn(f"{path}:{line}:", last)
                    self.assertIn(reason, last)
                with self.subTest(command="status"):
                    self.expect(step, "agent", AGENT, reason)

    def test_constraint_evidence_marker_matching(self):
        """制約: 証拠の文にある deferred: も止め、バッククォートで囲んだ TODO: は通す。"""
        self.build()
        for observation in ("`deferred:` " + DEFERRED_COST, "一覧に deferred: と表示された"):
            self.evidence((), self.candidate, observation)
            self.commit("Record an observation containing deferred")
            with self.subTest(observation=observation, command="ready"):
                result = self.pdh("ready", WORK, self.agreed)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                last = result.stderr.splitlines()[-1]
                for expected in (f"{WORK}/evidence.md:1:", "replace deferred: with current evidence"):
                    self.assertIn(expected, last)
            for command in ("status", "next"):
                with self.subTest(observation=observation, command=command):
                    result = self.pdh(command)
                    output = result.stdout + result.stderr
                    self.assertEqual(result.returncode, AGENT, output)
                    self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-verify-behavior (?:.* )?waiting=agent")
                    missing = next(line for line in result.stdout.splitlines() if line.startswith("missing: "))
                    for expected in (CRITERION, "`deferred:` が欄の先頭に無い", "欄の先頭に囲まずに",
                                     "`deferred:` の文字列を除く"):
                        self.assertIn(expected, missing)
        self.evidence((), self.candidate, "`TODO:` と表示された")
        self.commit("Record the displayed TODO text")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        result = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_committed_ticket_summary_keeps_the_recorded_step(self):
        for omit, step, waiting, code, missing in (
                (("suite", "approval"), "PDH-check-readiness", "agent", AGENT, "suite-pass が無い"),
                (("approval",), "PDH-close-ticket", "human", HUMAN, "完了の承認の記録"),
                ((), "PDH-close-ticket", "agent", AGENT, "なし")):
            with self.subTest(omit=omit):
                self.setUp()
                self.build(*omit)
                self.expect(step, waiting, code, missing)
                self.write(f"{WORK}/ticket.md", "\n一覧と再読込の結果を確認した。\n", append=True)
                self.commit("Summarize the result")
                self.expect(step, waiting, code, missing)

    def test_next_keeps_the_approval_after_a_ticket_summary(self):
        self.build("approval")
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        approved = self.git("rev-parse", "HEAD")
        self.write(f"{WORK}/ticket.md", "\n一覧と再読込の結果を確認した。\n", append=True)
        self.write(f"{WORK}/progress.md", f"- approval | {approved} | Q2=1 閉じてよい\n", append=True)
        self.commit("Record the approval with the result summary")
        for summary in ("", "\n試験結果を追記した。\n"):
            if summary:
                self.write(f"{WORK}/ticket.md", summary, append=True)
                self.commit("Add test details after approval")
            with self.subTest(after_approval=bool(summary)):
                result = self.pdh("next")
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                first = output.splitlines()[0]
                self.assertIn("step=PDH-close-ticket ", first)
                self.assertIn(" waiting=agent ", first)
                self.assertTrue(first.endswith("next=./ticket.sh close"), output)

    def test_ticket_summary_with_a_product_change_still_requires_new_records(self):
        self.build()
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.write(f"{WORK}/ticket.md", "\n結果をまとめた。\n", append=True)
        dirty = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(dirty.returncode, 1, dirty.stdout + dirty.stderr)
        self.assertIn(f"uncommitted paths must be committed before validation: '{WORK}/ticket.md'", dirty.stderr)
        self.write("app.txt", "changed after the observations\n")
        self.commit("Summarize the result and change the product")
        status = self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
        for output in (next(line for line in status.splitlines() if line.startswith("missing:")), ready.stderr):
            self.assertRegex(output, r"validated files differ since [0-9a-f]+: 'app\.txt'")

    def test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval(self):
        """制約: チケットの付随ファイルだけが変わる版では証拠を取り直さない。"""
        self.install_coverage_check()
        self.build()
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        self.commit("Map the list observation")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Record coverage")
        base = self.git("rev-parse", "HEAD")
        for path in (f"{WORK}/demo/record.ts", "tickets/261130-000000-other/progress.md",
                     "tickets/done/261130-000000-old/evidence.md", "tickets/ignore.md"):
            with self.subTest(path=path):
                self.git("reset", "--hard", base)
                self.write(path, "# Ticket notes\n")
                revision = self.commit("Add ticket metadata")
                if path == "tickets/ignore.md":
                    self.expect("PDH-close-ticket", "agent", AGENT, "なし")
                else:
                    with self.subTest(record="suite-pass"):
                        status = self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
                        ready = self.pdh("ready", WORK, self.agreed)
                        self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
                        for output in (status, ready.stderr):
                            self.assertIn("validated files differ since", output)
                            self.assertIn(repr(path), output)
                    self.write(f"{WORK}/suite-pass", revision + "\n")
                    self.commit("Record the suite on the new version")
                    status = self.expect("PDH-close-ticket", "human", HUMAN, "記録は別の版への承認")
                    self.assertIn(repr(path), status)
                ready = self.pdh("ready", WORK, self.agreed)
                self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

    def test_evidence_still_depends_on_existing_ticket_tests_and_product(self):
        probe = f"{WORK}/tests/probe.sh"
        self.write(probe, "# Original probe\n")
        self.commit("Create a probe before observing the product")
        self.build()
        base = self.git("rev-parse", "HEAD")
        for path in (probe, "app.txt", "docs/known-limits.md"):
            with self.subTest(path=path):
                self.git("reset", "--hard", base)
                self.write(path, "# Change\n", append=True)
                self.commit("Change a file after observing the product")
                ready = self.pdh("ready", WORK, self.agreed)
                if path == "docs/known-limits.md":
                    self.expect("PDH-close-ticket", "agent", AGENT, "なし")
                    self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
                else:
                    status = self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
                    self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
                    self.assertIn(repr(path), status)
                    self.assertIn(repr(path), ready.stderr)

    def test_deferred_evidence_requires_a_cost_and_nonempty_revision(self):
        self.install_coverage_check()
        self.build("checked", "counterexample")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\n")
        self.commit("Add the empty coverage table")
        for observation, revision in (("deferred:", self.candidate), ("deferred:   ", self.candidate),
                                      (f"deferred: {DEFERRED_COST}", "")):
            with self.subTest(observation=observation, revision=revision):
                self.evidence(("counterexample",), revision, observation)
                self.commit("Write an incomplete evidence line")
                status = self.expect("PDH-verify-behavior", "agent", AGENT, "AC ごとの証拠")
                self.assertTrue(any(line.startswith("needs: ") and all(
                    text in line for text in ("取り直すたび", "費用", "人の時間", "`deferred:` の後",
                                              "PDH-check-readiness", "今の版", "完了承認"))
                    for line in status.splitlines()), status)
        for revision, cost in ((self.agreed, DEFERRED_COST), ("placeholder", "文字列比較だけ")):
            with self.subTest(revision=revision, cost=cost):
                self.evidence(("counterexample",), revision, f"deferred: {cost}")
                self.commit("Record the cost of gathering evidence")
                self.expect("PDH-review-counterexample", "agent", AGENT, "## counterexample")

    def expect_coverage_step(self, step, reason):
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                self.assertRegex(result.stdout.splitlines()[0], rf"step={step} .*waiting=agent", output)
                missing, = [line for line in result.stdout.splitlines() if line.startswith("missing: ")]
                self.assertIn(reason, missing)

    def test_deferred_coverage_only_allows_omitting_the_deferred_mapping(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        deferred = f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n"
        matrix = f"{WORK}/tests/coverage.tsv"
        results = f"{WORK}/coverage-results.json"
        self.write(matrix, "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        self.commit("Map the ordinary criterion")
        self.coverage("observe", "list", "一覧に結果が表示された")
        # Leave the deferral uncommitted to exercise the working-tree input to bind.
        self.evidence((), self.candidate, extra=deferred)

        def bind_without_suite_result():
            output = self.coverage("bind", stdout=True)
            self.assertRegex(output, r"^C2: .*PDH-check-readiness.*確かめ.*記録.*bind.*やり直す[^\n]*\n$")
            rows = json.loads((self.repo / results).read_text())["rows"]
            self.assertEqual([row["test"] for row in rows], ["list"])

        with self.subTest(case="unmapped"):
            with self.subTest(command="bind"):
                bind_without_suite_result()
            self.commit("Record the ordinary result and defer the suite")
            self.expect_coverage_step("PDH-check-readiness", "後回しにした AC の証拠")

        with self.subTest(case="pending"):
            self.write(matrix, "C2\t応答\tmanual\tsuite-run\n", append=True)
            self.commit("Map the deferred suite without an observation")
            with self.subTest(command="bind"):
                bind_without_suite_result()
            self.expect_coverage_step("PDH-check-readiness", "後回しにした AC の証拠")

        self.evidence((), self.candidate, extra=f"- {costly} | {self.candidate} | API の結果が表示された\n")
        self.coverage("observe", "suite-run", "API の結果が表示された")
        self.coverage("bind")
        self.commit("Record the suite result and evidence")
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        old_suite = next(row for row in json.loads((self.repo / results).read_text())["rows"]
                         if row["test"] == "suite-run")

        self.write("app.txt", "fixed\n")
        fixed = self.commit("Fix the product")
        self.refresh_close_records(fixed, extra=deferred)
        self.coverage("observe", "list", "一覧に結果が表示された")
        with self.subTest(case="stale"):
            with self.subTest(command="bind"):
                bind_without_suite_result()
            self.commit("Refresh the list observation")
            self.expect_coverage_step("PDH-check-readiness", "後回しにした AC の証拠")

        records = json.loads((self.repo / results).read_text())
        records["rows"].append(old_suite)
        self.write(results, json.dumps(records) + "\n")
        self.commit("Restore the old suite result")
        self.expect_coverage_step("PDH-verify-behavior", "validated files differ")

    def test_deferred_coverage_still_requires_ordinary_mappings_and_results(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        self.evidence((), self.candidate, extra=f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n")
        matrix = f"{WORK}/tests/coverage.tsv"
        self.write(matrix, "ac\tscenario\tkind\ttest\n")
        self.commit("Defer C2 without any mappings")
        with self.subTest(case="mapping"):
            self.expect_coverage_step("PDH-verify-behavior", "missing scenarios for C1")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
        self.assertIn("missing scenarios for C1, C2", ready.stderr)

        self.write(matrix, "C1\t一覧\tmanual\tshared\nC2\t応答\tmanual\tshared\n", append=True)
        self.write(f"{WORK}/coverage-results.json", '{"rows": []}\n')
        self.commit("Map both criteria to a shared test without its result")
        with self.subTest(case="result"):
            self.expect_coverage_step("PDH-verify-behavior", "missing or unexpected tests ['shared']")

    def test_deferred_coverage_bind_reports_ordinary_gaps_and_saves_other_results(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        self.evidence((), self.candidate, extra=f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n")
        matrix = f"{WORK}/tests/coverage.tsv"
        self.write(matrix, "ac\tscenario\tkind\ttest\nC2\t応答\tmanual\tapi\n")
        self.commit("Map only C2")
        self.coverage("observe", "api", "API の結果が表示された")
        error = self.coverage("bind", ok=False)
        self.assertTrue(error.rstrip().endswith("missing scenarios for C1"), error)

        self.write(matrix, "C1\t一覧\tmanual\tlist\nC1\t詳細\tmanual\tshared\n"
                           "C2\t詳細\tmanual\tshared\n", append=True)
        self.commit("Map C1 including a shared test")
        self.coverage("observe", "list", "一覧に結果が表示された")
        error = self.coverage("bind", ok=False)
        self.assertEqual(error, "coverage: shared: no passing execution or matching observation\n")
        rows = json.loads((self.repo / WORK / "coverage-results.json").read_text())["rows"]
        self.assertIn("list", [row["test"] for row in rows])

    def test_deferred_coverage_bind_keeps_current_deferred_result(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n"
                   "C2\t応答\tmanual\tapi\n")
        self.evidence((), self.candidate, extra=f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n")
        revision = self.commit("Map both criteria while C2 is deferred")
        self.coverage("observe", "list", "一覧に結果が表示された")
        observation = "API の結果が表示された"
        self.coverage("observe", "api", observation)
        output = self.coverage("bind", stdout=True)
        with self.subTest(check="saved"):
            rows = json.loads((self.repo / WORK / "coverage-results.json").read_text())["rows"]
            self.assertEqual([row for row in rows if row["test"] == "api"], [
                dict(test="api", mode="manual", sha=revision, observation=observation,
                     mapping=[["C2", "応答", "manual", "api"]]),
            ])
        with self.subTest(check="guidance"):
            self.assertRegex(output, r"^C2: .*PDH-check-readiness.*bind.*やり直す[^\n]*\n$",
                             "bind did not report deferred C2")

    def test_deferred_coverage_bind_omits_result_with_changed_external_source(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        self.evidence((), self.candidate, extra=f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n"
                   "C2\t応答\tauto\tcostly\n")
        source = "tickets/261201-000001-other/tests/helper.py"
        self.write(source, """from pathlib import Path
import sys

Path(sys.argv[1]).write_text('<testsuite><testcase name="costly"/></testsuite>')
""")
        self.commit("Map the deferred test to a runner from another ticket")
        self.coverage("collect", "--source", source, "--", sys.executable, source, "{junit}")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.coverage("bind")
        results = self.repo / WORK / "coverage-results.json"
        self.assertEqual([row["test"] for row in json.loads(results.read_text())["rows"]], ["costly", "list"])
        self.commit("Record both current results")

        self.write(source, "\n# Updated in the other ticket.\n", append=True)
        revision = self.commit("Change the source after collecting the deferred result")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.coverage("bind")
        with self.subTest(check="saved"):
            self.assertEqual([row["test"] for row in json.loads(results.read_text())["rows"]], ["list"],
                             "bind retained a stale deferred result")
        self.write(f"{WORK}/suite-pass", revision + "\n")
        self.commit("Record the current coverage and suite")
        self.expect_coverage_step("PDH-check-readiness", "後回しにした AC の証拠")

    def test_deferred_coverage_bind_omits_invalid_and_wrong_kind_results(self):
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("approval", extra_criterion=costly)
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n"
                   "C2\t失敗した実行\tauto\tinvalid\nC2\t観察の種別違い\tauto\twrong-kind\n")
        runner = f"{WORK}/tests/runner.py"
        self.write(runner, """from pathlib import Path
import sys

case = '<testcase name="invalid"><failure/></testcase>'
Path(sys.argv[1]).write_text('<testsuite>' + case + '</testsuite>')
sys.exit(1)
""")
        self.commit("Map the test cases and add a failing runner")
        self.assertIn("invalid: expected one executed, passing JUnit testcase",
                      self.coverage("collect", "--source", runner, "--", sys.executable, runner, "{junit}", ok=False))
        self.coverage("observe", "wrong-kind", "手動で結果を見た")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.evidence((), self.candidate, extra=f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n")
        output = self.coverage("bind", stdout=True)
        self.assertRegex(output, r"^C2: .*PDH-check-readiness.*確かめ.*記録.*bind.*やり直す[^\n]*\n$")
        rows = json.loads((self.repo / WORK / "coverage-results.json").read_text())["rows"]
        self.assertEqual([row["test"] for row in rows], ["list"])

        self.write(f"{WORK}/tests/coverage.tsv", "C1\t詳細\tmanual\tmissing\n", append=True)
        self.commit("Require a second ordinary result")
        self.assertEqual(self.coverage("bind", ok=False),
                         "coverage: missing: no passing execution or matching observation\n")

    def test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks(self):
        self.install_coverage_check()
        self.build("approval")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        revision = self.commit("Map list observation")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.assertEqual(self.coverage("bind", stdout=True), "")
        self.commit("Record coverage with no deferral")
        for command in ("status", "next", "ready"):
            with self.subTest(command=command, deferred=False):
                if command == "ready":
                    result = self.pdh(command, WORK, self.agreed)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                else:
                    result = self.pdh(command)
                    self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
                    self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-close-ticket .*waiting=human")
        self.evidence((), revision, f"deferred: {DEFERRED_COST}")
        self.commit("Record the cost and the bound coverage")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
        self.assertIn("deferred:", ready.stderr)
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                self.assertEqual(result.returncode, AGENT, result.stdout + result.stderr)
                self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-check-readiness .*waiting=agent")
                instructions = "\n".join(line for line in result.stdout.splitlines()
                                         if line.startswith(("missing: ", "next: ", "needs: ")))
                for text in (CRITERION, DEFERRED_COST, "今の版", "commit"):
                    self.assertIn(text, instructions)

    def test_reader_lines_without_a_reader_record_are_pointed_out_and_hold_nobody(self):
        # The lines were written, and no reader was started through `next`: the step is not held, the note says so.
        self.build()
        output = self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        for label in ("alternatives", "ac-read", "diff-review", "counterexample"):
            self.assertIn(f"note: `{label}` の行はあるが、", output)

    def test_each_missing_record_comes_with_the_form_of_the_line_to_write(self):
        # The forms were sentences of skills/pdh/SKILL.md; status returns them at the step that needs them.
        for omit, step, expected in (
                (("ac-check", "agreement"), "PDH-agree-scope",
                 ("needs: `- ac-check | AC の原文 | 開いて確かめたもの | 結果`", "`未確認`",
                  "needs: `- ac-read | 読み手が答えた、誰が何をできるようになるか | 読み手の指摘 | 処置`",
                  "next --alternatives <依頼の原文のファイル>")),
                (("agreement",), "PDH-agree-scope",
                 ("`- first-agreement | 完全SHA | 人の明示回答`", "needs: 回答の欄には、python3 pdh/scripts/pdh.py request close で残した返事と同じ質問番号と、本人が選んだ内容を書く")),
                (("checklist",), "PDH-plan-tests",
                 ("needs: 行の形は `- [ ] 試す操作…`。見出しと空行のほかに地の文を書かない",
                  "needs: 各行に、試す操作、正しさを照合する別の事実、途中で何が見えれば失敗かを書く", "1仮定1行")),
                (("product",), "PDH-implement-change",
                 ("next --request <依頼ファイル>", "needs: 依頼ファイルに書くもの: 利用者が得る結果、担当範囲。", f"依頼ファイルは `{WORK}/tmp/` の下に置く", 'needs: PM と別の engine の CLI が無い環境では、.pdh-config.json に `{"workers": {"implement": {"engine": "pm"}}}` を書くと')),
                (("review",), "PDH-review-change",
                 ("`- 判定 | SHA | 読んだ範囲 | 指摘 | 処置`", "needs: 判定は `ok`・`accepted`・`needs-fix`・`rescope`",
                  "`accepted` の処置は `impact: 利用者への影響 / workaround: 回避 / revisit: 再判断の条件`", "`needs-fix` は PDH-implement-change", "(1)・(2) は直し、直す前の版で落ちて直したあとの版で通る試験を足す",
                  "(3) は、添えられた手順で、初回合意の版で動き今の版で動かないことを確かめてから直す",
                  "壊した所を触らない形に戻して直せるならそうし、その手順を試験にする",
                  "(4) は、その試験が確かめるはずの誤りを入れると落ちるように直す", "(5) は消す",
                  "手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。")),
                (("evidence",), "PDH-verify-behavior",
                 ("`- 条件の原文 | 観察した完全な commit SHA | どの入口で何と比べ何を観測したか`", "1条件1行",
                  f"今回だけの試験は `{WORK}/tests/test-ticket-local.sh`", "needs: coverage の順: 1. 試験のコードを commit",
                  f"pdh_coverage.py collect {WORK} --source", "`ac<TAB>scenario<TAB>kind<TAB>test`", f"pdh_coverage.py bind {WORK}")),
                (("checked",), "PDH-verify-behavior",
                 ("needs: `checklist.md` は確認済みを `[x]`、対象外を `[-]`", "`  basis: …`", "`ac<TAB>scenario<TAB>kind<TAB>test`",
                  "needs: coverage の順: 1. 試験のコードを commit",
                  f"pdh_coverage.py collect {WORK} --source", f"pdh_coverage.py bind {WORK}")),
                (("counterexample",), "PDH-review-counterexample",
                 ("`- 判定 | SHA | 操作 | 観察結果 | 処置`", "`unverified` は PDH-verify-behavior", "`accepted` の処置は `impact: 利用者への影響 / workaround: 回避 / revisit: 再判断の条件`",
                  "needs: AC を満たして残る制約は製品の known-limits（`docs/known-limits.md`。無ければ作る）に1件1行: "
                  "`- 何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り: 試験名か「試験なし」`")),
                (("approval",), "PDH-close-ticket",
                 ("`- approval | 対象の版の完全SHA | 人の返事`", "needs: 完了承認の依頼は「このチケットで達成したこと」から始める",
                  "利用者が確かめる方法", "「DB の変更」の欄", "別の質問番号"))):
            with self.subTest(omit=omit):
                self.setUp()
                self.build(*omit)
                returncode, lines, output = self.status()
                self.assertIn(f"step={step} ", lines[0], output)
                for text in expected:
                    with self.subTest(requirement=text):
                        self.assertIn(text, output)
                if omit in (("review",), ("counterexample",)):
                    self.assert_filing_needs(lines)
                for old in ("読み手の答えに合わせて AC を足さない", "利用者への影響から `accepted` か範囲外かを決める"):
                    self.assertNotIn(old, output)
                if "ac-check" in omit:
                    result = self.pdh("next")
                    self.assertEqual(result.returncode, AGENT, result.stdout + result.stderr)
                    for command, shown in (("status", output), ("next", result.stdout)):
                        with self.subTest(command=command):
                            self.assert_ac_read_needs(shown)
                # Only the step at hand is explained.
                needs = [line for line in lines if line.startswith("needs: ")]
                limit = 7
                if "approval" in omit:
                    # The two sections are generated from records. Count the guidance around them.
                    start = needs.index("needs: ## 合意のあとに known-limits に足した行")
                    facts = needs.index("needs: ## 機械で確かめたこと", start + 1)
                    end = next(index for index in range(facts + 1, len(needs))
                               if needs[index].startswith("needs: - 機械では確かめていないことは、"))
                    del needs[start:end + 1]
                    limit = 12
                self.assertLessEqual(len(needs), limit, output)

    def test_product_changed_without_an_implement_worker_is_pointed_out_and_holds_nobody(self):
        self.build()
        output = self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.assertIn("note: 初回合意のあとに製品が変わっているが、実装の worker（implement）を DONE で受け取った記録が "
                      f"{WORK}/workers.json に無い", output)
        # No line in progress.md takes the place of that worker: a product with one engine configures it.
        self.assertNotIn("自前実装", output)

    def test_first_agreement_has_no_record_summary(self):
        self.build("agreement")
        self.assert_no_record_summary(self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い"))
        result = self.pdh("next")
        self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
        self.assert_goal(result.stdout)

    def assert_approval_needs(self, prompt):
        head = self.git("rev-parse", "HEAD")
        paths = "・".join(f"`{WORK}/{name}`" for name in ("scope.md", "progress.md", "evidence.md", "requests.md", "suite-pass"))
        records = f"needs: 報告を書く前に読む記録: {paths} と `git diff {self.agreed}..{head}`"
        records += ("。このチケットで起票した issue の番号（`progress.md` に書いたもの。"
                    "`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べる")
        outputs = []
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
                self.assertIn("step=PDH-close-ticket", result.stdout.splitlines()[0])
                lines = result.stdout.splitlines()
                self.assertIn(records, lines)
                start = lines.index(records) + 1
                self.assertEqual(lines[start:start + len(prompt)], [f"needs: {line}" for line in prompt])
                if command == "next":
                    self.assert_goal(result.stdout)
                else:
                    self.assert_no_record_summary(result.stdout)
                outputs.append(result.stdout)
        return outputs

    def test_approval_needs_initial_agreement_and_head_with_the_default_prompt(self):
        self.build("approval")
        default = (ROOT / REPORT_PROMPT).read_text(encoding="utf-8").splitlines()
        for output in self.assert_approval_needs(default):
            self.assertIn("AC ごとに1行、何で確かめたか", output)

        self.write(f"{WORK}/progress.md", f"- approval | {self.agreed} | Q1=1 閉じてよい\n", append=True)
        self.commit("Record an approval of an older product")
        for output in self.assert_approval_needs(default):
            self.assertIn("今の版への完了の承認", output)

        self.write(f"{WORK}/progress.md", "- approval | invalid | Q2=1 閉じてよい\n", append=True)
        self.commit("Record an approval without a full SHA")
        for command in ("status", "next"):
            result = self.pdh(command)
            self.assertEqual(result.returncode, AGENT, result.stdout + result.stderr)
            self.assertIn("2つ目の欄が完全な commit SHA", result.stdout)
            self.assertNotIn("報告を書く前に読む記録", result.stdout)
            self.assertNotIn(default[0], result.stdout)

    def test_approval_default_prompt_asks_separately_about_breaking_api_changes(self):
        self.build("approval")
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
                lines = result.stdout.splitlines()
                self.assertIn("step=PDH-close-ticket", lines[0])
                api_needs = [line for line in lines
                             if line.startswith("needs: ") and "「API の非互換の変更」の欄" in line]
                self.assertEqual(len(api_needs), 1, result.stdout)
                for text in ("外部に公開している API", "互換の無い変更", "移行の手順と期間",
                             "戻し方と戻せなくなる点", "別の質問番号", "progress.md"):
                    self.assertIn(text, api_needs[0])

    def test_approval_reads_the_prompt_from_the_product_on_each_run(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.build("approval")
        default = (ROOT / REPORT_PROMPT).read_text(encoding="utf-8").splitlines()
        for output in self.assert_approval_needs(default):
            self.assertIn(default[0], output)
        changed = "この製品用に書き換えたデフォルト"
        self.write(REPORT_PROMPT, changed + "\n")
        revision = self.commit("Update the installed prompt")
        self.evidence((), revision)
        self.write(f"{WORK}/suite-pass", revision + "\n")
        self.commit("Observe the updated product")
        for output in self.assert_approval_needs([changed]):
            self.assertNotIn(default[0], output)

    def test_approval_uses_only_the_configured_report_prompt(self):
        prompt = ["一つ目の文", "二つ目の文"]
        self.write(".pdh-config.json", json.dumps({"prompts": {"report": prompt}}))
        self.commit("Configure the report prompt")
        self.build("approval")
        default = (ROOT / REPORT_PROMPT).read_text(encoding="utf-8").splitlines()
        for output in self.assert_approval_needs(prompt):
            for line in default:
                self.assertNotIn(line, output)
        self.write(f"{WORK}/tmp/request.md", "一覧を確認してください。\n")
        worker = self.pdh("worker", "start", "review", f"{WORK}/tmp/request.md", "--pm-engine", "claude", "--dry-run")
        self.assertEqual(worker.returncode, 0, worker.stdout + worker.stderr)
        self.assertIn("role=review", worker.stdout)

    def test_approval_accepts_report_configuration_even_when_worker_settings_are_invalid(self):
        config = {"workers": {"review": {"effort": "very high"}},
                  "prompts": {"report": ["報告の一行目", "報告の二行目"]}}
        self.check_approval_ignores_invalid_worker_settings(config, "workers.review.effort")

    def check_approval_ignores_invalid_worker_settings(self, config, worker_error):
        default = (ROOT / REPORT_PROMPT).read_text(encoding="utf-8").splitlines()
        prompt = config.get("prompts", {}).get("report", default) if isinstance(config, dict) else default
        self.setUp()
        self.write(".pdh-config.json", json.dumps(config))
        self.commit("Configure settings that cannot start a worker")
        self.build("approval")
        outputs = self.assert_approval_needs(prompt)
        if prompt != default:
            for output in outputs:
                for line in default:
                    self.assertNotIn(line, output)
            tmpdir = self.repo / ".git"
            reason = self.stop(tmpdir=tmpdir)
            self.assertIsNotNone(reason)
            self.assertIn("asked: none", reason)
            self.assertIn("止まる前に、人に聞くことを書いてください", reason)
            self.assertIsNone(self.stop(tmpdir=tmpdir, stop_hook_active=True))
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧を確認してください。\n")
        worker = self.pdh("worker", "start", "review", request, "--dry-run")
        self.assertEqual(worker.returncode, 78, worker.stdout + worker.stderr)
        self.assertIn(worker_error, worker.stderr)

    def test_approval_and_worker_start_reject_invalid_report_configuration(self):
        self.check_report_config_rejected('{"prompts":', "JSON として読めない")
        self.check_report_config_rejected('{"prompts": {"report": []}}', "prompts.report")

    def check_report_config_rejected(self, config, detail):
        self.setUp()
        self.write(".pdh-config.json", config)
        self.commit("Configure an invalid report prompt")
        self.build("approval")
        for command in ("status", "next"):
            result = self.pdh(command)
            self.assertEqual(result.returncode, FAILED, result.stdout + result.stderr)
            first, reason = result.stdout.splitlines()
            self.assertTrue(first.startswith(f"pdh-{command}: "), result.stdout)
            self.assertTrue(first.endswith(" error=config"), result.stdout)
            self.assertTrue(reason.startswith("detail: .pdh-config.json: "), result.stdout)
            self.assertIn(detail, reason)
        self.write(f"{WORK}/tmp/request.md", "一覧を確認してください。\n")
        worker = self.pdh("worker", "start", "review", f"{WORK}/tmp/request.md", "--dry-run")
        self.assertEqual(worker.returncode, 78, worker.stdout + worker.stderr)
        self.assertIn(".pdh-config.json", worker.stderr)
        self.assertIn(detail, worker.stderr)

    def test_pdh_update_without_a_local_base_lists_only_installed_paths(self):
        self.build("product")
        self.write(".claude/skills/pdh/SKILL.md", "新しい版のスキル\n")
        self.write(".pdh-config.json", json.dumps({"workers": {"implement": {"engine": "pm"}}}))
        self.write(".pdh-install.lock", json.dumps({"version": 1, "ticket_config": {},
                                                    "files": {".claude/skills/pdh": {}}}))
        self.commit("Update PDH")
        output = self.expect("PDH-implement-change", "agent", AGENT,
                             "チケットの枝で PDH が入れたパスが変わった: '.claude/skills/pdh/SKILL.md', '.pdh-install.lock'")
        self.assertIn(f"初回合意の版（{self.agreed}）の中身に戻して commit", output)
        self.assertNotIn(".pdh-config.json", output)

    def test_engine_config_change_still_requires_fresh_evidence(self):
        self.build("approval")
        self.write(".pdh-config.json", '{"workers": {"implement": {"engine": "pm"}}}\n')
        self.commit("Change the engine configuration")
        output = self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
        self.assertIn(".pdh-config.json", output)
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertNotEqual(ready.returncode, 0)
        self.assertIn("validated files differ", ready.stderr)
        self.assertIn(".pdh-config.json", ready.stderr)

    def test_failures_of_a_role_the_step_does_not_need_and_an_unreadable_record_hold_nobody_wrongly(self):
        # Two failed readers of the AC, long after the agreement: the step at hand does not start that role.
        self.build("product")
        for number in (1, 2):
            self.write(f"{WORK}/tmp/workers/ac-read-{number}/rc.txt", "1\n")
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn("記録が無い worker: ac-read-1、ac-read-2", output)
        # A record that cannot be read is said to be that, by status and by the gate, and is the agent's to put right.
        self.setUp()
        self.build()
        self.write(f"{WORK}/workers.json", "<<<<<<< HEAD\n{\n")
        self.commit("Leave a conflict in the record")
        output = self.expect("PDH-review-change", "agent", AGENT, f"{WORK}/workers.json")
        self.assertIn("JSON として読めない", output)
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 1, ready.stderr)
        self.assertNotIn("Traceback", ready.stderr)
        self.assertIn("JSON として読めない", ready.stderr)

    def test_reader_of_the_criteria_alone_does_not_ask_for_a_recorded_reader_of_the_diff(self):
        # The AC were read by a reader that `next` started; the diff was read another way.
        self.build("approval")
        self.write(f"{WORK}/workers.json", json.dumps({"version": 1, "workers": [{
            "name": "ac-read-1", "role": "ac-read", "kind": "ac-read", "ticket": WORK, "source": "next", "engine": "claude",
            "commit": self.agreed, "exit_code": 0, "state": "DONE", "dir": f"{WORK}/tmp/workers/ac-read-1"}]}))
        self.commit("Record the reader")
        self.write(f"{WORK}/progress.md", f"- approval | {self.git('rev-parse', 'HEAD')} | Q3=1 閉じてよい\n", append=True)
        self.commit("Record the approval")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")

    def test_workers_of_a_role_that_keep_failing_are_the_humans_turn_with_the_cause(self):
        self.build("product")
        self.worker("implement-1", exit_code=1, state="FAILED", rc_txt=1,
                    stdout_txt='{"is_error":true,"result":"Not logged in · Please run /login","type":"result"}')
        # One failure may be the first try of a setting.
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        workers = (self.repo / WORK / "workers.json").read_text()
        self.write(f"{WORK}/tmp/workers/implement-2/rc.txt", "1\n")
        self.write(f"{WORK}/tmp/workers/implement-2/stderr.txt",
                   "Error: failed to initialize in-process app-server client: Operation not permitted (os error 1)\n")
        # The second one failed too, and its record is gone: the output it left still counts.
        output = self.expect("PDH-implement-change", "human", HUMAN,
                             "implement の worker が続けて 2 回、0 以外で終わった（implement-1、implement-2）")
        self.assertIn("原因: Codex の app-server を起こせない", output)
        self.assertIn("needs: python3 pdh/scripts/pdh.py request open --file <質問のファイル>", output)
        self.assertIn(f"note: 出力のディレクトリがあるのに {WORK}/workers.json に記録が無い worker: implement-2", output)
        (self.repo / WORK / "workers.json").unlink()
        self.expect("PDH-implement-change", "human", HUMAN, "implement-1、implement-2")
        # A worker of that role that was received as DONE ends it.
        self.write(f"{WORK}/workers.json", workers)
        self.worker("implement-3", exit_code=0, state="DONE", rc_txt=0)
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")

    def test_full_and_fix_diff_readers_share_a_failure_streak(self):
        self.build("review", "approval")
        workers = []
        for number, kind, state in ((1, "diff-full", "FAILED"), (2, "counterexample", "DONE"),
                                    (3, "diff-fix", "FAILED"), (4, "diff-fix", "DONE")):
            name = f"review-{number}"
            workers.append({"name": name, "role": "review", "kind": kind, "state": state,
                            "ticket": WORK, "commit": self.candidate, "exit_code": int(state == "FAILED")})
            self.write(f"{WORK}/workers.json", json.dumps({"version": 1, "workers": workers}))
            if number == 3:
                self.expect("PDH-review-change", "human", HUMAN, "続けて 2 回、0 以外で終わった（review-1、review-3）")
        self.expect("PDH-review-change", "agent", AGENT, "diff-review")

    def test_unrecorded_review_without_material_kind_counts_by_role(self):
        self.build("review", "approval")
        for name in ("review-1", "review-2"):
            self.write(f"{WORK}/tmp/workers/{name}/rc.txt", "1\n")
        self.write(f"{WORK}/tmp/workers/review-1/prompt.md", "差分を読んでください。\n")
        (self.repo / WORK / "tmp/workers/review-2/prompt.md").write_bytes(b"\xff")
        self.expect("PDH-review-change", "human", HUMAN, "続けて 2 回、0 以外で終わった（review-1、review-2）")

    def test_implementer_that_left_its_work_uncommitted_is_pointed_out(self):
        # A worker inside a sandbox may be unable to commit: it ends as DONE, and the change lies in the working tree.
        self.build("product")
        head = self.git("rev-parse", "HEAD")
        self.write(f"{WORK}/workers.json", json.dumps({"version": 1, "workers": [{
            "name": "implement-1", "role": "implement", "kind": "implement", "ticket": WORK, "engine": "claude",
            "commit": head, "exit_code": 0, "state": "DONE", "dir": f"{WORK}/tmp/workers/implement-1"}]}))
        self.commit("Record the worker")
        self.assertNotIn("commit していない", self.status()[2])
        self.write("app.txt", "after\n")
        self.write("lib/new.txt", "new\n")
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn("note: 実装の worker implement-1 は DONE で終わったが、製品の変更を commit していない。"
                      "作業ツリーに未 commit の変更がある: app.txt、lib/new.txt。", output)
        self.commit("Commit what the worker left")
        self.assertNotIn("commit していない", self.status()[2])

    def test_record_with_a_former_label_is_not_counted_and_the_relabel_is_named(self):
        self.build("agreement")
        self.write(f"{WORK}/progress.md", f"- 初回合意 | {self.agreed} | Q1=1 この AC で進める\n", append=True)
        self.commit("Record the agreement with the label of the former release")
        output = self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.assertIn(f"note: 2026-12-04（d353fff2）より前の PDH の日本語の印のまま書いた記録がある（{WORK}/progress.md）。数えていない。"
                      "python3 pdh/scripts/pdh.py relabel を実行して commit する", output)
        relabelled = self.pdh("relabel")
        self.assertEqual(relabelled.stdout, f"update\t{WORK}/progress.md\npdh-relabel: 書き換えた。中身を確かめて commit する\n")
        self.commit("Relabel")
        output = self.status()[1]
        self.assertNotIn("step=PDH-agree-scope", output[0])
        self.assertFalse(any("relabel" in line for line in output), output)

    def test_record_line_with_the_separator_inside_a_field_is_sent_back_before_the_human_is_asked(self):
        # The scene of issue #95: a command quoted in a field holds ` | `, the gate counts one field too many, and
        # that was found only after the human had agreed. Before the agreement it is the agent's to put right.
        self.build("agreement")
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | `tail -c 1 | od -c` で末尾を見た | 表示できる\n"
                                          "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
        self.commit("Quote a command in the check")
        output = self.expect("PDH-agree-scope", "agent", AGENT, f"{WORK}/progress.md:1: expected ac-check | AC の原文 | 開いて確かめたもの | 結果")
        self.assertIn("欄の中に ` | `（前後に空白のある縦棒）を書かない", output)
        code, lines, opened = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual(code, 0, opened)
        self.assertIn(f"note: 初回合意の前の記録に欠けがある: 合意前の AC の記録（{WORK}/progress.md:1: expected ac-check", opened)

    def test_comparison_base_is_told_where_criteria_records_are_asked(self):
        self.build("agreement", "ac-check", "ac-reading", "product", "suite", "approval")
        expected = [
            "needs: `ac-check`・`alternatives`・`ac-read` の行は ` | ` で欄を区切るので、欄の中に ` | `（前後に空白のある縦棒）を書かない。"
            "コマンドの例は `a|b` のように空白を詰めるか、言葉で書く（合意のあとに見つかると、直すのに再合意が要る）",
            "needs: `- ac-check | AC の原文 | 開いて確かめたもの | 結果` を AC ごとに1行。前提にしている画面・API・データ・外部仕様を、"
            "コード・実データ・公式の仕様を開いて確かめる。確かめられなかった前提は結果に `未確認` と書き、AC と並べて人に伝える",
            COMPARISON_BASE_NEED,
            "needs: どのチケットでも、ac-read の前に1回 `python3 pdh/scripts/pdh.py next --alternatives <依頼の原文のファイル>` で読み手を起こし、"
            "`- alternatives | 根本の原因 | 同じ原因の issue と known-limits の行 | 合意の問いに並べる案` を1行書いて commit する",
            "needs: `- ac-read | 読み手が答えた、誰が何をできるようになるか | 読み手の指摘 | 処置` を1行。読み手の答えが意図と違う AC は書き直す。"
            "Brief にあって AC が扱っていないと読み手が挙げた場面のうち、依頼を果たすのに要る場面だけを AC に入れる。"
            "ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書く。"
            "バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。今の版で正しく動く場面なら、起票も known-limits への記入もしない。"
            "この3つのどれにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）"
            "を `ac-read` の行の処置の欄に書く。"
            "`alternatives` の行の根本の原因と同じ原因から起きている場面は、起票か known-limits への記入に加えて合意の問いの広い案に入れる。"
            "同じ原因でない場面は依頼者への問いにはしない。"
            "読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる",
        ]
        missing_check = f"ac-check の行が無い AC: {CRITERION}"
        check_need = ("needs: AC の前提を実物で確かめ、progress.md に `ac-check` の行を1行ずつ書いて commit する。"
                      f"行が無い AC: {CRITERION}")
        subject = "一覧の並び順を選んでください。"
        code, _, opened = self.request("open", subject)
        self.assertEqual(code, 0, opened)
        status_need = ("needs: 返事を待つあいだに進められる作業: AC ごとの `ac-check` の行を progress.md に書いて commit し、"
                       "python3 pdh/scripts/pdh.py next --alternatives <依頼の原文のファイル> で別の進め方を受け取って記録し、"
                       "python3 pdh/scripts/pdh.py next で `ac-read` の読み手を起こす")
        open_need = (f"needs: 開いている依頼: Q1 {subject}（人の返事を待っている）。"
                     "返事を待つあいだに進められる作業（reason=needs-pm）: 上の needs: のとおり")
        for command, needs in (("status", [status_need, *expected]), ("next", [check_need, *expected, open_need])):
            with self.subTest(command=command, record="open request before agreement"):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, HUMAN, output)
                lines = result.stdout.splitlines()
                self.assertRegex(lines[0], r"step=PDH-agree-scope .*waiting=human ", output)
                [missing_line] = [line for line in lines if line.startswith("missing: ")]
                self.assertIn(missing_check, missing_line, output)
                actual = [line for line in lines if line.startswith("needs: ")]
                self.assertIn(COMPARISON_BASE_NEED, actual)
                self.assertEqual(actual, needs)
        code, _, cancelled = self.request("cancel", "Q1", "別の機会に聞く")
        self.assertEqual(code, 0, cancelled)

        malformed = f"{WORK}/progress.md:1: expected ac-check | AC の原文 | 開いて確かめたもの | 結果"
        for record, missing, next_need in (
                ("missing", missing_check, check_need),
                ("malformed", malformed, f"needs: progress.md の行の形を直して commit する（{malformed}）")):
            if record == "malformed":
                self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | `tail -c 1 | od -c` | 表示できる\n")
                self.commit("Quote a command in the check")
            status = self.expect("PDH-agree-scope", "agent", AGENT, missing)
            next_result = self.pdh("next")
            self.assertEqual(next_result.returncode, AGENT, next_result.stdout + next_result.stderr)
            for command, output, needs in (("status", status, expected),
                                           ("next", next_result.stdout, [next_need, *expected])):
                with self.subTest(command=command, record=record):
                    self.assertIn("step=PDH-agree-scope ", output.splitlines()[0], output)
                    self.assertIn(missing, output)
                    actual = [line for line in output.splitlines() if line.startswith("needs: ")]
                    self.assertIn(COMPARISON_BASE_NEED, actual)
                    self.assertEqual(actual, needs)

        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧画面 | 表示できる\n" + ALTERNATIVES)
        agreed = self.record_brief_ac_read()
        self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 進める\n", append=True)
        self.commit("Record the agreement")
        self.write(f"{WORK}/scope.md", "- 一覧で別の条件を満たす\n")
        self.commit("Revise the scope after agreement")

        missing = "missing: 合意した版の Brief・scope・ac-check（"
        expected = [
            REAGREEMENT_GUIDANCE,
            COMPARISON_BASE_NEED,
            f"needs: 変更を選んでもらう依頼を {REQUEST_OPEN} で開き、返された `<request>` を会話に出す。"
            "本文の中の番号は `{Q}` と書く（例: `{Q}=1`）。open が、取った番号に置き換える。"
            "変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、"
            "その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く",
        ]
        next_need = (
            "needs: 変えた AC の `ac-check` の行を progress.md に書き直して commit し、人間（依頼者）に変更を選んでもらって、"
            "`- re-agreement | 最初の合意の完全SHA | 改訂後の完全SHA | 変更を提案する根拠 | 維持案の得失 | 変更案の得失 | 人の明示回答`"
            " を記録して commit する"
        )
        for command, needs in (("status", expected), ("next", [next_need, *expected])):
            with self.subTest(command=command, record="re-agreement"):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                lines = result.stdout.splitlines()
                self.assertRegex(lines[0], r"step=PDH-agree-scope .*waiting=agent ", output)
                [missing_line] = [line for line in lines if line.startswith("missing: ")]
                self.assertTrue(missing_line.startswith(missing), output)
                actual = [line for line in lines if line.startswith("needs: ")]
                self.assertIn(COMPARISON_BASE_NEED, actual)
                self.assertEqual(actual, needs)

        subject = "別の条件に変更しますか。"
        code, _, opened = self.request("open", subject)
        self.assertEqual(code, 0, opened)
        with self.subTest(command="next", record="open re-agreement request"):
            result = self.pdh("next")
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, HUMAN, output)
            lines = result.stdout.splitlines()
            self.assertIn("waiting=human reason=open-request ", lines[0], output)
            [missing_line] = [line for line in lines if line.startswith("missing: ")]
            self.assertTrue(missing_line.startswith(missing), output)
            actual = [line for line in lines if line.startswith("needs: ")]
            self.assertIn(COMPARISON_BASE_NEED, actual)
            self.assertEqual(actual, [
                next_need, REAGREEMENT_GUIDANCE, COMPARISON_BASE_NEED,
                f"needs: 開いている依頼: Q2 {subject}（人の返事を待っている）。"
                "返事を待つあいだに進められる作業（reason=needs-pm）: 上の needs: のとおり",
            ], output)

    def test_comparison_base_is_not_told_elsewhere(self):
        self.build("scope", "agreement", "ac-check", "ac-reading", "checklist", "product", "suite", "approval")

        def check_output(step, waiting, code, missing):
            status = self.expect(step, waiting, code, missing)
            result = self.pdh("next")
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, code, output)
            self.assertRegex(result.stdout.splitlines()[0], rf"step={step} .*waiting={waiting} ", output)
            self.assertIn(missing, next(line for line in result.stdout.splitlines() if line.startswith("missing: ")))
            for command, shown in (("status", status), ("next", output)):
                with self.subTest(command=command, missing=missing):
                    self.assertNotIn(COMPARISON_BASE_NEED.removeprefix("needs: "), shown)

        step = "PDH-agree-scope"
        open_criterion = "一覧に名前などを表示する"
        open_range = "`など` で範囲が開いている AC"
        check_output(step, "agent", AGENT, "scope.md の AC の行")
        self.write(f"{WORK}/scope.md", f"- {open_criterion}\n")
        self.commit("Write an open AC before agreement")
        check_output(step, "agent", AGENT, open_range)

        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧画面 | 表示できる\n" + ALTERNATIVES)
        self.commit("Close the AC range and check the AC")
        fake = self.repo / WORK / "tmp/fake"
        hold = 'while [ ! -f "$FAKE_DIR/release-reader" ]; do sleep 0.05; done'
        finish = "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"読んだ\"}'"
        self.write(f"{WORK}/tmp/fake/bin/claude", CLAUDE.replace("exec sleep 30", f"{hold}\n    {finish}"))
        (fake / "bin/claude").chmod(0o755)
        self.addCleanup(stop_unended_workers, self.repo)
        env = {"PATH": f"{fake / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_DIR": str(fake),
               "FAKE_MODE": "sleep", "PDH_NEXT_EARLY_SECONDS": "0", "PDH_WORKER": "",
               "CLAUDECODE": "1", "CODEX_THREAD_ID": "", "PDH_PM_ENGINE": ""}
        try:
            started = self.pdh("next", env=env)
            self.assertEqual(started.returncode, WORKER, started.stdout + started.stderr)
            self.assertIn("did=started-worker", started.stdout)
            check_output(step, "worker", WORKER, "ac-read-1")
        finally:
            (fake / "release-reader").touch()
        waited = self.pdh("worker", "wait", "ac-read-1", "--seconds", "5", env=env)
        self.assertEqual(waited.returncode, 0, waited.stdout + waited.stderr)
        agreed = self.record_brief_ac_read()
        check_output(step, "human", HUMAN, "初回合意の記録が無い")

        self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 進める\n", append=True)
        self.commit("Record the agreement")
        check_output("PDH-plan-tests", "agent", AGENT, "checklist.md")
        self.write(f"{WORK}/scope.md", f"- {open_criterion}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {open_criterion} | 一覧画面 | 表示できる\n", append=True)
        revised = self.commit("Revise the scope with an open AC")
        self.write(f"{WORK}/progress.md",
                   f"- re-agreement | {agreed} | {revised} | 範囲変更 | 維持 | 改訂 | Q2=1 改訂\n", append=True)
        self.commit("Record the re-agreement")
        check_output(step, "agent", AGENT, "合意した版の Brief・scope・ac-check（" + open_range)

        self.write(f"{WORK}/scope.md", "- 一覧で別の条件を満たす\n")
        self.commit("Revise the scope again")
        reason = "合意した版の Brief・scope・ac-check（"
        before = self.expect(step, "agent", AGENT, reason).splitlines()
        self.assertTrue(before[1].startswith("missing: " + reason), before)
        subject = "別の条件に変更しますか。"
        code, _, opened = self.request("open", subject)
        self.assertEqual(code, 0, opened)
        waiting = f"人間（依頼者）の返事（開いている依頼: Q1 {subject}）。{reason}"
        output = self.expect(step, "human", HUMAN, waiting)
        lines = output.splitlines()
        self.assertTrue(lines[1].startswith("missing: " + waiting), output)
        self.assertIn("asked: open Q1", lines, output)
        self.assertNotIn(COMPARISON_BASE_NEED, output)
        action = before[2].removeprefix("next: ")
        self.assertEqual([line for line in lines if line.startswith("needs: ")], [
            f"needs: 返事を待つあいだに進められる作業: {action}", REAGREEMENT_GUIDANCE,
        ], output)

    def test_scope_without_criteria(self):
        self.build("scope")
        self.expect("PDH-agree-scope", "agent", AGENT, "scope.md")

    def test_agreement_without_ac_check(self):
        self.build("ac-check")
        self.expect("PDH-agree-scope", "agent", AGENT, "ac-check")

    def test_agreement_without_independent_reading(self):
        self.build("ac-reading")
        self.expect("PDH-agree-scope", "agent", AGENT, "ac-read")

    def test_ac_check_is_required_before_the_agreement_is_recorded(self):
        self.build("ac-check", "agreement")
        self.expect("PDH-agree-scope", "agent", AGENT, "ac-check")

    def test_no_recorded_agreement_waits_for_the_human(self):
        self.build("agreement")
        output = self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.assertNotIn("証明にはならない", output)
        self.assertEqual(output.count(REQUEST_OPEN), 1, output)
        self.assertNotIn("re-agreement", output)
        result = self.pdh("next")
        self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count(REQUEST_OPEN), 1, result.stdout)
        self.assertNotIn("re-agreement", result.stdout)

    def test_open_ac_range_stops_status_and_ready_at_the_agreed_scope(self):
        """制約: 改訂した AC は、再合意を記録してから検査する。"""
        self.ticket(started='"2026-12-01T00:00:00Z"')
        base = self.commit("File the ticket")
        open_line = f"- {CRITERION}。名前などを表示する"
        for revised in (False, True):
            with self.subTest(revised=revised):
                self.git("reset", "--hard", base)
                if revised:
                    self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
                    agreed = self.commit("Write the original scope")
                    self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 進める\n")
                self.write(f"{WORK}/scope.md", open_line + "\n")
                revision = self.commit("Write an AC with an open range")
                if revised:
                    self.expect("PDH-agree-scope", "agent", AGENT, "has no committed re-agreement",
                                "--ticket-dir", WORK)
                    record = f"- re-agreement | {agreed} | {revision} | 範囲変更 | 維持 | 改訂 | Q2=1 改訂\n"
                    self.write(f"{WORK}/progress.md", record, append=True)
                else:
                    agreed = revision
                    self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 進める\n")
                self.commit("Record the agreement")
                self.expect("PDH-agree-scope", "agent", AGENT, open_line, "--ticket-dir", WORK)
                ready = self.pdh("ready", WORK, agreed)
                output = ready.stdout + ready.stderr
                self.assertNotEqual(ready.returncode, 0, output)
                self.assertIn(open_line, output)

    def test_constraint_ready_checks_only_top_level_ac_lines(self):
        """制約: 字下げした行は、範囲を検査する AC に数えない。"""
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n  - ID などを表示する\n")
        agreed = self.commit("Write the scope")
        ready = self.pdh("ready", WORK, agreed)
        output = ready.stdout + ready.stderr
        self.assertNotEqual(ready.returncode, 0, output)
        self.assertIn(f"has no ac-check line for: {CRITERION}", output)

    def test_agreement_without_a_human_answer_waits_for_the_human(self):
        self.build("answer")
        self.expect("PDH-agree-scope", "human", HUMAN, "人の明示回答の欄が無いか空")
        self.write(f"{WORK}/progress.md", f"- first-agreement | {self.agreed} | \n- approval | x | y\n")
        self.commit("Leave the answer empty")
        self.expect("PDH-agree-scope", "human", HUMAN, "人の明示回答の欄が無いか空")

    def test_scope_changed_after_the_agreement(self):
        self.build()
        self.write(f"{WORK}/scope.md", "- 別の条件\n")
        self.write(f"{WORK}/progress.md", "- ac-check | 別の条件 | 一覧画面 | 表示できる\n", append=True)
        revised = self.commit("Change the scope without asking")
        output = self.expect("PDH-agree-scope", "agent", AGENT, "no committed re-agreement")
        # The AC are read by the independent reader once, before the first agreement; nothing here says to start one again.
        self.assertNotIn("読み手を起こす", output)
        self.assertIn("`- re-agreement | 最初の合意の完全SHA | 改訂後の完全SHA | 変更を提案する根拠 | 維持案の得失 | 変更案の得失 | 人の明示回答`", output)
        self.assert_reagreement_guidance()

        with tempfile.TemporaryDirectory() as scratch:
            question = Path(scratch) / "question.md"
            question.write_text("別の条件に変更しますか。{Q}=1 変更する\n", encoding="utf-8")
            code, _, output = self.request("open", "--file", str(question))
        self.assertEqual(code, 0, output)
        self.assertIn('<request id="Q1" action="open">', output)
        for command in ("status", "next"):
            with self.subTest(command=command, request="open"):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, HUMAN, output)
                self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-agree-scope .*waiting=human ", output)
                self.assertNotIn(REQUEST_OPEN, result.stdout, output)
        code, _, output = self.request("close", "Q1", "Q1=1 変更する")
        self.assertEqual(code, 0, output)
        self.write(f"{WORK}/progress.md",
                   f"- re-agreement | {self.agreed} | {revised} | 範囲変更 | 維持 | 改訂 | Q1=1 変更する\n",
                   append=True)
        self.commit("Record the re-agreement")

        self.write(f"{WORK}/scope.md", "- さらに別の条件\n")
        self.commit("Change the scope after the re-agreement")
        self.assert_reagreement_guidance()

    def test_brief_changed_after_the_agreement(self):
        self.build()
        self.write("product-brief.md", BRIEF_AFTER)
        self.commit("Change the Brief without asking")
        self.assert_reagreement_guidance()

    def assert_reagreement_guidance(self):
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                lines = result.stdout.splitlines()
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                self.assertRegex(lines[0], r"step=PDH-agree-scope .*waiting=agent ", output)
                [missing] = [line for line in lines if line.startswith("missing: ")]
                self.assertTrue(missing.startswith("missing: 合意した版の Brief・scope・ac-check（"), output)
                self.assertNotIn("`など` で範囲が開いている AC", missing, output)
                self.assertEqual([line for line in lines if line.startswith(REAGREEMENT_PREFIX)],
                                 [REAGREEMENT_GUIDANCE], output)
                request_needs = [line for line in lines if line.startswith("needs: ") and REQUEST_OPEN in line]
                self.assertEqual(len(request_needs), 1, output)
                for advice in ("返された `<request>` を会話に出す", "pdh.py request close で残してあるなら、依頼は開かず",
                               "その質問番号と本人が選んだ内容", "`re-agreement` の行の `人の明示回答`"):
                    self.assertIn(advice, request_needs[0], output)

    def test_reagreement_that_needs_no_change_of_the_product_keeps_the_records_of_that_product(self):
        self.build("approval")
        reworded = "利用者が結果を一覧で確認できる"
        self.write(f"{WORK}/scope.md", f"- {reworded}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {reworded} | 一覧の画面 | 表示できる\n", append=True)
        revised = self.commit("Reword the criterion")
        self.write(f"{WORK}/progress.md", f"- re-agreement | {self.agreed} | {revised} | 文言の誤り | 今のまま | 直す | Q2=1 直す\n",
                   append=True)
        head = self.commit("Record the re-agreement")
        # The product is the one that was read and tested: only the reworded criterion needs an observation of its own.
        self.expect("PDH-verify-behavior", "agent", AGENT, f"evidence.md に `{reworded}` の行が無い")
        evidence = (self.repo / WORK / "evidence.md").read_text(encoding="utf-8")
        self.write(f"{WORK}/evidence.md", evidence.replace(f"- {CRITERION} | {self.candidate} |", f"- {reworded} | {head} |"))
        self.commit("Observe the reworded criterion")
        # The review, the counterexample and the suite of that product count; the approval is the human's, after the re-agreement.
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        self.write(f"{WORK}/progress.md", f"- approval | {self.candidate} | Q1=1 閉じてよい\n", append=True)
        self.commit("Record an approval of the revision before the re-agreement")
        self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")
        # Once the product changes, those records no longer count.
        self.write("app.txt", "sorted\n")
        self.commit("Change the product")
        self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")

    def test_checklist_without_planned_operations(self):
        self.build("checklist")
        self.expect("PDH-plan-tests", "agent", AGENT, "checklist.md")

    def test_no_product_change_since_the_agreement(self):
        self.build("product")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        for name in ("ticket.md", "checklist.md", "note.md", "tests/probe.sh"):
            self.write(f"{WORK}/{name}", "# Ticket administration\n", append=True)
        self.commit("Change only ticket records and probes")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")

    def test_ticket_deliverable_changes_invalidate_bound_coverage(self):
        self.install_coverage_check()
        self.build("product", "suite", "approval")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        report = f"{WORK}/report.md"
        self.write(report, "Initial findings\n")
        self.commit("Write and map the report")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Record coverage")
        self.coverage("verify", self.agreed)

        self.write(report, "Revised findings\n")
        revision = self.commit("Revise only the report")
        self.evidence((), revision)
        self.commit("Refresh evidence without refreshing coverage")
        expected = f": {report!r}"
        self.assertIn(expected, self.coverage("verify", self.agreed, ok=False))
        self.expect("PDH-verify-behavior", "agent", AGENT, "verify-coverage.sh")
        self.assertIn(expected, self.coverage("bind", ok=False))
        self.coverage("observe", "list", "修正した一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Record coverage for the revised report")
        self.coverage("verify", self.agreed)

    def test_no_diff_review(self):
        self.build("review")
        self.expect("PDH-review-change", "agent", AGENT, "diff-review")

    def test_diff_review_asks_for_a_fix(self):
        self.build("review-verdict")
        self.expect("PDH-review-change", "agent", AGENT, "needs-fix")

    def record_accepted_disposition(self, section, action, *, observation="結果が残った"):
        omit = "review" if section == "diff-review" else section
        self.evidence((omit,), self.candidate)
        self.write(f"{WORK}/evidence.md",
                   f"\n## {section}\n- accepted | {self.candidate} | 一覧を再読込した | {observation} | {action}\n",
                   append=True)
        self.commit(f"Record {section} with an accepted disposition")

    def test_status_explains_how_to_remove_an_accepted_disposition_preamble(self):
        self.build("approval")
        for section, step in (("counterexample", "PDH-review-counterexample"), ("diff-review", "PDH-review-change")):
            for preamble in ACCEPTED_PREAMBLES:
                with self.subTest(section=section, preamble=preamble):
                    self.record_accepted_disposition(section, preamble + ACCEPTED_ACTION)
                    output = self.expect(step, "agent", AGENT, ACCEPTED_PREAMBLE_REASON)
                    self.assertIn(ACCEPTED_PREAMBLE_FIX, output.splitlines()[1])

    def test_status_keeps_the_format_error_for_malformed_accepted_dispositions(self):
        self.build("approval")
        for section, step in (("counterexample", "PDH-review-counterexample"), ("diff-review", "PDH-review-change")):
            with self.subTest(section=section):
                self.record_accepted_disposition(section, "revisit: 再発時 / workaround: 再読込 / impact: 履歴のみ")
                output = self.expect(step, "agent", AGENT, ACCEPTED_FORMAT_ERROR)
                missing = output.splitlines()[1]
                self.assertNotIn(ACCEPTED_PREAMBLE_REASON, missing)
                self.assertNotIn(ACCEPTED_PREAMBLE_FIX, missing)

                self.record_accepted_disposition(section, "受け入れる。" + ACCEPTED_ACTION, observation="")
                output = self.expect(step, "agent", AGENT, REVIEW_SHAPE_ERRORS[section])
                self.assertTrue(output.splitlines()[1].endswith(f"{REVIEW_SHAPE_ERRORS[section]}）"), output)

    def test_status_rejects_accepted_disposition_placeholders(self):
        self.build("approval")
        for section, step in (("counterexample", "PDH-review-counterexample"), ("diff-review", "PDH-review-change")):
            for preamble, action, fields, empty_observation in ACCEPTED_PLACEHOLDER_CASES:
                with self.subTest(section=section, preamble=preamble, action=action, empty_observation=empty_observation):
                    self.record_accepted_disposition(section, preamble + action,
                                                     observation="" if empty_observation else "結果が残った")
                    code, lines, output = self.status()
                    missing = lines[1]
                    self.assertIn(ACCEPTED_PLACEHOLDER_FIX, missing)
                    self.assertEqual(code, AGENT, output)
                    self.assertIn(f"step={step} waiting=agent", lines[0])
                    self.assertTrue(missing.startswith("missing: "), output)
                    self.assertIn(f"`{section}` の行", missing)
                    if empty_observation:
                        self.assertIn(f"{REVIEW_SHAPE_ERRORS[section]}。", missing)
                    separator = "。" if preamble or empty_observation else ": "
                    self.assertIn(f"{separator}{fields} の値が雛形の `…` のまま。", missing)
                    if preamble:
                        self.assertIn(ACCEPTED_PREAMBLE_REASON, missing)
                        self.assertIn(ACCEPTED_PREAMBLE_FIX, missing)

    def test_status_accepts_written_values_containing_ellipsis(self):
        self.build("approval")
        for section in ("counterexample", "diff-review"):
            with self.subTest(section=section):
                self.record_accepted_disposition(section, ACCEPTED_WRITTEN_MARKERS)
                self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")

    def test_rescope_guidance_before_and_during_an_open_request(self):
        self.build("approval")
        path = f"{WORK}/evidence.md"
        evidence = (self.repo / path).read_text(encoding="utf-8")
        for section, step in (("diff-review", "PDH-review-change"),
                              ("counterexample", "PDH-review-counterexample")):
            self.write(path, evidence.replace(f"## {section}\n- ok |", f"## {section}\n- rescope |"))
            self.commit(f"Record {section} rescope verdict")
            with self.subTest(section=section):
                output = self.expect(step, "agent", AGENT, "rescope")
                self.assertIn(RESCOPE_GUIDANCE, output.splitlines()[2])

        question = f"{WORK}/tmp/question.md"
        self.write(question, "AC を変えますか。\n{Q}=1 元の AC を保つ\n{Q}=2 AC を変える\n")
        code, _, output = self.request("open", "--file", question)
        self.assertEqual(code, 0, output)
        output = self.expect("PDH-review-counterexample", "human", HUMAN, "開いている依頼: Q1")
        self.assertIn("asked: open Q1", output.splitlines())
        [action] = [line for line in output.splitlines() if line.startswith("needs: 返事を待つあいだに進められる作業: ")]
        self.assertIn(RESCOPE_GUIDANCE, action)

    def test_diff_review_of_an_earlier_product(self):
        self.build()
        self.write("app.txt", "later\n")
        self.commit("Change the product after the review")
        self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")

    def test_no_evidence_for_a_criterion(self):
        self.build("evidence")
        self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)

    def test_evidence_lines_come_ready_to_fill_in_and_an_unfilled_one_is_not_evidence(self):
        # Copying the AC by hand left a line break inside the line (three runs); the lines are given, one for each AC.
        self.build("evidence")
        output = self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)
        self.assertIn("needs: 行の雛形は python3 pdh/scripts/pdh.py evidence-lines が出す", output)
        shown = self.pdh("evidence-lines")
        head = self.git("rev-parse", "HEAD")
        self.assertEqual((shown.returncode, shown.stdout), (0, f"- {CRITERION} | {head} | TODO: 観察を書く: どの入口で何と比べ何を観測したか\n"),
                         shown.stderr)
        path = self.repo / WORK / "evidence.md"
        path.write_text(shown.stdout + path.read_text(encoding="utf-8"), encoding="utf-8")
        self.commit("Paste the lines")
        self.expect("PDH-verify-behavior", "agent", AGENT, "観察の欄が雛形のまま")
        path.write_text(path.read_text(encoding="utf-8").replace("TODO: 観察を書く: どの入口で何と比べ何を観測したか", "一覧に結果が出た"),
                        encoding="utf-8")
        self.commit("Write the observation")
        self.assertNotIn("step=PDH-verify-behavior", self.status()[1][0])
        # Nothing is left to give once every AC has its line.
        self.assertEqual(self.pdh("evidence-lines").stdout, "")

    def test_lines_of_the_two_readers_come_ready_to_fill_in_too(self):
        # The verdict lines were stopped by the gate three times in one run: a second line in the section, a field too many.
        self.build("review")
        output = self.expect("PDH-review-change", "agent", AGENT, "diff-review")
        self.assertIn("needs: 行の雛形は python3 pdh/scripts/pdh.py evidence-lines が出す", output)
        self.assertIn("節の中はこの1行だけにする", output)
        head = self.git("rev-parse", "HEAD")
        shown = self.pdh("evidence-lines")
        line = (f"- TODO: 判定を書く: ok/accepted/needs-fix/rescope | {head} | TODO: 読んだ範囲を書く | "
                "TODO: 指摘を書く。無ければ「指摘なし」 | TODO: 処置を書く。accepted なら impact: … / workaround: … / revisit: …\n")
        self.assertEqual((shown.returncode, shown.stdout), (0, "\n## diff-review\n" + line), shown.stderr)
        path = self.repo / WORK / "evidence.md"
        path.write_text(path.read_text(encoding="utf-8") + shown.stdout, encoding="utf-8")
        self.commit("Paste the line")
        self.expect("PDH-review-change", "agent", AGENT, "diff-review")
        # The verdict alone does not make it a record: the other fields are still what the command gave.
        path.write_text(path.read_text(encoding="utf-8").replace("TODO: 判定を書く: ok/accepted/needs-fix/rescope", "ok"),
                        encoding="utf-8")
        self.commit("Write the verdict only")
        self.expect("PDH-review-change", "agent", AGENT, "欄が雛形のまま")
        text = path.read_text(encoding="utf-8")
        for field, written in (("TODO: 読んだ範囲を書く", "合意からの差分全体"), ("TODO: 指摘を書く。無ければ「指摘なし」", "指摘なし"),
                               ("TODO: 処置を書く。accepted なら impact: … / workaround: … / revisit: …", "継続")):
            text = text.replace(field, written)
        path.write_text(text, encoding="utf-8")
        self.commit("Write the line")
        self.assertNotIn("step=PDH-review-change", self.status()[1][0])
        # A section that is there already gets the line alone, to take the place of the one in it.
        self.setUp()
        self.build("review-verdict")
        shown = self.pdh("evidence-lines")
        self.assertTrue(shown.stdout.startswith("- TODO: 判定を書く: "), shown.stdout)
        self.assertIn("今ある行と入れ替える", shown.stderr)
        self.setUp()
        self.build("counterexample")
        shown = self.pdh("evidence-lines")
        self.assertTrue(shown.stdout.startswith("\n## counterexample\n- TODO: 判定を書く: ok/accepted/needs-fix/rescope/unverified | "), shown.stdout)
        self.assertIn(" | TODO: 操作を書く | TODO: 観察結果を書く | ", shown.stdout)

    def test_unchecked_checklist_item(self):
        self.build("checked")
        self.expect("PDH-verify-behavior", "agent", AGENT, "未チェック")

    def test_no_counterexample(self):
        self.build("counterexample")
        self.expect("PDH-review-counterexample", "agent", AGENT, "counterexample")

    def test_no_suite_pass(self):
        self.build("suite")
        output = self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
        self.assertIn("next: python3 pdh/scripts/pdh.py next で全体試験を実行し", output)

    def test_no_approval_waits_for_the_human(self):
        self.build("approval")
        self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")

    def test_approval_of_an_earlier_product_waits_for_the_human(self):
        self.build("approved-version")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        self.write("app.txt", "later\n")
        revised = self.commit("Change the product after the approval")
        self.evidence((), revised)
        self.commit("Observe the later product")
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite again")
        self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")

    def test_approval_line_without_a_revision_does_not_lead_to_close(self):
        # The line of the template, committed as it is: no revision is named, so none can be compared.
        self.build("approval")
        self.write(f"{WORK}/progress.md", "- approval | 対象の版の完全SHA | 人の返事\n", append=True)
        self.commit("Record the approval as the template has it")
        output = self.expect("PDH-close-ticket", "agent", AGENT, "完全な commit SHA")
        self.assertNotIn("./ticket.sh close", output)
        self.assertNotIn("完了承認の人の返事を書くのは agent", output)
        advanced = self.pdh("next").stdout
        self.assertEqual(advanced.splitlines()[0], f"pdh-next: ticket={NAME} step=PDH-close-ticket did=none waiting=agent "
                                                   "reason=needs-pm next=write-record", advanced)
        # An obsolete approval value must fail the same check as any other non-SHA value.
        obsolete_value = "pr-merge"
        self.write(f"{WORK}/progress.md", f"- approval | {obsolete_value} | 旧版の承認\n", append=True)
        self.commit("Record an obsolete approval value")
        output = self.expect("PDH-close-ticket", "agent", AGENT,
                             f"完全な commit SHA であること（今の値: {obsolete_value}）")
        self.assertNotIn("next: ./ticket.sh close", output)
        self.assertNotIn(f"note: 完了承認は `{obsolete_value}` と記録されている", output)

    def none(self):
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]), (NO_TICKET, "pdh-status: ticket=none step=none waiting=none"), output)

    def test_ticket_before_start_is_found_without_the_link(self):
        self.build("agreement", link=False)
        output = self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.assertIn(f"note: current-ticket のリンクが無いので、`./ticket.sh start` の前のチケット {WORK} を調べた", output)
        # A ticket that ticket.sh has closed or cancelled is not waiting for its agreement here.
        for field in ("closed", "canceled"):
            with self.subTest(field=field):
                self.ticket(**{field: '"2026-12-01T01:00:00Z"'})
                self.none()
        # Not a ticket of ticket.sh, or not a PDH ticket.
        self.write(f"{WORK}/ticket.md", "[完了条件](scope.md)\n")
        self.none()
        self.ticket()
        (self.repo / WORK / "scope.md").rename(self.repo / WORK / "scope.txt")
        self.none()
        (self.repo / WORK / "scope.txt").rename(self.repo / WORK / "scope.md")
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        # ticket.sh keeps finished tickets under tickets/done/.
        (self.repo / "tickets/done").mkdir()
        (self.repo / WORK).rename(self.repo / "tickets/done" / NAME)
        self.none()

    def test_ticket_that_was_only_filed_holds_nobody(self):
        # `./ticket.sh new` leaves an empty scope.md and no progress.md: a backlog entry.
        self.ticket()
        self.write(f"{WORK}/scope.md", "\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        self.commit("File a ticket")
        self.none()
        self.assertIsNone(self.stop())
        # Work on the agreement has begun once there is an AC, or a progress.md.
        self.write(f"{WORK}/progress.md", "依頼を受けた。\n")
        self.expect("PDH-agree-scope", "agent", AGENT, "scope.md")
        (self.repo / WORK / "progress.md").unlink()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.expect("PDH-agree-scope", "agent", AGENT, "scope.md が commit されていない")
        self.assertIn("waiting=agent", self.stop())

    def test_several_tickets_before_start_are_listed_and_none_is_chosen(self):
        self.build("agreement", link=False)
        other = "tickets/261201-000001-other"
        self.ticket(other)
        self.write(f"{other}/scope.md", "\n")
        # The other ticket was only filed, so the one being agreed on is still the only candidate.
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")
        self.write(f"{other}/scope.md", "- 別の条件\n")
        returncode, lines, output = self.status()
        self.assertEqual(returncode, SEVERAL, output)
        self.assertEqual(lines[0], "pdh-status: ticket=none step=none waiting=none candidates=2", output)
        self.assertIn("--ticket-dir", lines[2], output)
        self.assertEqual(lines[3:], [f"candidate: {WORK}", f"candidate: {other}"], output)
        result = self.pdh("next")
        self.assertEqual(result.returncode, SEVERAL, result.stdout + result.stderr)
        self.assertNotIn("goal: ", result.stdout)
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い", "--ticket-dir", WORK)
        # The started ticket of this checkout is the one being worked on, whatever else is waiting.
        (self.repo / "current-ticket").symlink_to(WORK)
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")

    def test_pdh_updated_under_a_ticket_agreed_before_the_answer_field_stops(self):
        # The gate at the agreed commit decides: one without FIRST_AGREEMENT_FORMAT did not ask for the answer.
        gate = self.repo / "pdh/scripts/pdh.py"
        current = gate.read_text(encoding="utf-8")
        gate.write_text(current.replace("\nFIRST_AGREEMENT_FORMAT = ", "\nLATER_AGREEMENT_FORMAT = "), encoding="utf-8")
        self.commit("Install the gate that had no answer field")
        self.build("answer", "suite", "approval")
        gate.write_text(current, encoding="utf-8")
        self.commit("Update PDH")
        self.expect("PDH-implement-change", "agent", AGENT,
                    "チケットの枝で PDH が入れたパスが変わった: 'pdh/scripts/pdh.py'")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertNotEqual(ready.returncode, 0)
        self.assertIn("'pdh/scripts/pdh.py'", ready.stderr)

    def worktree(self, name=NAME):
        """What `./ticket.sh start` leaves in worktree mode: the start on the base branch, a worktree with the link."""
        self.ticket(f"tickets/{name}", started='"2026-12-01T01:00:00Z"')
        self.git("add", ".")
        self.git("commit", "--allow-empty", "-qm", f"[start] features/{name}")
        place = self.repo.parent / f"{self.repo.name}-{name}"
        self.addCleanup(shutil.rmtree, place, ignore_errors=True)
        self.git("worktree", "add", "-q", "-b", f"features/{name}", str(place))
        (place / "current-ticket").symlink_to(f"tickets/{name}")
        return place

    def test_started_ticket_is_examined_in_its_worktree_from_the_original_checkout(self):
        self.build("product", link=False)
        self.ticket(started='"2026-12-01T01:00:00Z"')
        self.commit("[start] the ticket, whose worktree is gone")
        # Started somewhere, and no worktree of this repository holds it: nobody here is held for it.
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]), (NO_TICKET, "pdh-status: ticket=none step=none waiting=none"), output)
        self.assertIn(f"note: {WORK} は started_at があるが、worktree がこのリポジトリに無い", output)
        self.assertIn(f"./ticket.sh start {NAME}", output)
        self.assertIsNone(self.stop())
        place = self.worktree()
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn(f"{WORK} を start した worktree {place} で status を実行した", output)
        self.assertIn(f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=agent next=", self.stop())
        # The worktree's answer decides whether the conversation in the original checkout is held.
        subprocess.run(["git", "rm", "-q", f"{WORK}/progress.md"], cwd=place, check=True)
        subprocess.run(["git", "commit", "-qm", "Lose the records"], cwd=place, check=True)
        self.expect("PDH-agree-scope", "agent", AGENT, "ac-check")
        subprocess.run(["git", "reset", "-q", "--hard", "HEAD~1"], cwd=place, check=True)
        progress = (place / WORK / "progress.md").read_text(encoding="utf-8")
        (place / WORK / "progress.md").write_text(re.sub(r" \| Q1=1[^\n]*", "", progress), encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "Lose the answer"], cwd=place, check=True)
        self.expect("PDH-agree-scope", "human", HUMAN, "人の明示回答")
        self.asked("human-agreement")
        self.assertIsNone(self.stop(last_assistant_message=ASKED))
        # Without its link the worktree is still found by the ticket's branch, and says how to get the link back.
        (place / "current-ticket").unlink()
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]), (AGENT, f"pdh-status: ticket={NAME} step=none waiting=agent"), output)
        self.assertIn("next: ./ticket.sh restore ", output)
        # Two started tickets: the records do not say which one this conversation is about.
        (place / "current-ticket").symlink_to(WORK)
        other = "261201-000001-other"
        self.write(f"tickets/{other}/scope.md", "- 別の条件\n")
        second = self.worktree(other)
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]),
                         (SEVERAL, "pdh-status: ticket=none step=none waiting=none candidates=2"), output)
        self.assertEqual(lines[3:], [f"candidate: {WORK} worktree={place}", f"candidate: tickets/{other} worktree={second}"])
        # Asked once which one it works on, with the candidates and their worktrees.
        reason = self.stop()
        self.assertIn(f"candidate: {WORK} worktree={place}", reason)
        self.assertIn("その worktree で実行", reason)

    def worker(self, name, record="{work}/workers.json", **files):
        """Leave what `pdh.py worker start` leaves, and the files the worker's supervisor writes."""
        path = self.repo / record.format(work=WORK)
        workers = json.loads(path.read_text())["workers"] if path.exists() else []
        workers = [worker for worker in workers if worker["name"] != name]
        workers.append({"name": name, "role": "implement", "engine": "codex", "dir": f"{WORK}/tmp/workers/{name}",
                        "exit_code": files.pop("exit_code", None), "state": files.pop("state", "RUNNING")})
        self.write(str(path.relative_to(self.repo)), json.dumps({"version": 1, "workers": workers}))
        shutil.rmtree(self.repo / WORK / "tmp/workers" / name, ignore_errors=True)
        for file, contents in files.items():
            self.write(f"{WORK}/tmp/workers/{name}/{file.replace('_', '.')}", f"{contents}\n")

    def gone(self):
        process = subprocess.Popen([sys.executable, "-c", "pass"])
        process.wait()
        return process.pid

    def test_wait_commits_empty_killed_and_lost_records_on_the_base_branch(self):
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: release\n")
        self.file_for_brief_agreement()
        path = f"{WORK}/workers.json"
        for state, code, files in (("EMPTY", 4, {"rc_txt": 0}),
                                   ("KILLED", 3, {"rc_txt": 143}),
                                   ("LOST", 5, {"pid_txt": self.gone()})):
            with self.subTest(state=state):
                self.worker("implement-1", **files)
                previous = self.commit("Record worker launch")
                result = self.pdh("worker", "wait", "implement-1", "--ticket-dir", WORK, "--seconds", "0")
                self.assertEqual((result.returncode, result.stdout.split()[0]), (code, state), result.stdout + result.stderr)
                self.assertEqual(self.git("status", "--porcelain"), "")
                self.assertEqual(self.git("rev-parse", "HEAD^"), previous)
                self.assertEqual(self.git("diff", "--name-only", previous, "HEAD"), path)
                workers = json.loads(self.git("show", f"HEAD:{path}"))["workers"]
                self.assertEqual(workers[0]["state"], state)

    def test_running_worker_is_waited_for_and_an_unreceived_one_goes_to_the_agent(self):
        self.build("product")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.worker("implement-1", pid_txt=os.getpid())
        output = self.expect("PDH-implement-change", "worker", WORKER, "実行中: implement-1")
        self.assertIn("next: python3 pdh/scripts/pdh.py worker wait implement-1\n", output)
        # It ended, and no `wait` has recorded the result.
        self.worker("implement-1", pid_txt=os.getpid(), rc_txt=0)
        output = self.expect("PDH-implement-change", "agent", AGENT, "終わったが wait で結果を受け取っていない: implement-1")
        self.assertIn("next: python3 pdh/scripts/pdh.py worker wait implement-1\n", output)
        # It is gone without an exit code.
        self.worker("implement-1", pid_txt=self.gone())
        output = self.expect("PDH-implement-change", "agent", AGENT, "終了コードを残さずに消えた: implement-1")
        self.assertIn("next: python3 pdh/scripts/pdh.py worker wait implement-1\n", output)
        # `wait` recorded the end or the loss: the ticket's own records decide again.
        self.worker("implement-1", pid_txt=self.gone(), state="LOST")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.worker("implement-1", rc_txt=0, exit_code=0, state="DONE")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        # A running worker comes before one whose result is waiting.
        self.worker("review-1", rc_txt=0)
        self.worker("review-2", pid_txt=os.getpid())
        self.expect("PDH-implement-change", "worker", WORKER, "実行中: review-2")
        # Nothing can settle a record whose output is gone, so it holds nobody.
        (self.repo / WORK / "workers.json").unlink()
        self.worker("implement-2")
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn("note: worker implement-2 は出力のディレクトリが無く", output)
        self.write(f"{WORK}/workers.json", "{")
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn("note: worker の記録を読めなかった", output)

    def test_worker_that_cannot_be_signalled_is_not_called_lost_and_a_lost_one_with_an_exit_code_is_received(self):
        # Inside a sandbox a signal to a process of another session is refused (EPERM), as it is here for process 1.
        # That says the process is there, not that it is gone.
        if os.geteuid() == 0:
            self.skipTest("root may signal every process")
        self.build("product")

        def wait(name="implement-1"):
            result = self.pdh("worker", "wait", name, "--seconds", "0")
            return result.returncode, result.stdout.splitlines()[0] if result.stdout else result.stderr

        self.worker("implement-1", pid_txt=1)
        self.expect("PDH-implement-change", "worker", WORKER, "実行中: implement-1")
        code, line = wait()
        self.assertEqual(code, 75, line)
        self.assertTrue(line.startswith("RUNNING name=implement-1 "), line)
        state = json.loads((self.repo / WORK / "workers.json").read_text())["workers"][0]["state"]
        self.assertEqual(state, "RUNNING")
        # The exit code turns up: the same wait receives it.
        for file, text in (("rc.txt", "0"), ("result.md", "実装した。")):
            self.write(f"{WORK}/tmp/workers/implement-1/{file}", f"{text}\n")
        code, line = wait()
        self.assertEqual(code, 0, line)
        self.assertTrue(line.startswith("DONE name=implement-1 rc=0 "), line)
        # A worker that an earlier wait recorded as LOST and that left an exit code after all is received, not left lost.
        self.worker("review-1", state="LOST", pid_txt=self.gone(), rc_txt=0, result_md="指摘なし。")
        self.expect("PDH-implement-change", "agent", AGENT, "終わったが wait で結果を受け取っていない: review-1")
        code, line = wait("review-1")
        self.assertEqual(code, 0, line)
        entry = json.loads((self.repo / WORK / "workers.json").read_text())["workers"][-1]
        self.assertEqual((entry["state"], entry["exit_code"]), ("DONE", 0))

    def test_worker_started_before_the_ticket_is_read_from_the_private_record(self):
        # Before `./ticket.sh start` there is no current-ticket, so `worker start` records under .git.
        self.build("agreement", link=False)
        self.worker("ac-read-1", record=".git/pdh-workers/workers.json", pid_txt=os.getpid())
        output = self.expect("PDH-agree-scope", "worker", WORKER, "実行中: ac-read-1")
        self.assertIn("next: python3 pdh/scripts/pdh.py worker wait ac-read-1\n", output)
        self.worker("ac-read-1", record=".git/pdh-workers/workers.json", rc_txt=0, exit_code=0, state="DONE")
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")

    def test_stop_hook_lets_the_agent_stop_while_the_human_has_not_answered_before_start(self):
        self.build("agreement", link=False)
        self.asked("human-agreement")
        self.assertIsNone(self.stop(last_assistant_message=ASKED))
        # The record holds the question, so a later reply without it is not held either.
        self.assertIsNone(self.stop())
        # The same ticket holds the agent as soon as what is missing is its own to write.
        self.request("close", "Q1", "Q1=2 AC を直す")
        self.write(f"{WORK}/progress.md", "作業の経緯。\n")
        self.commit("Lose the AC checks")
        reason = self.stop()
        self.assertIn(f"pdh-status: ticket={NAME} step=PDH-agree-scope waiting=agent next=", reason)

    def test_stop_hook_holds_the_agent_while_the_agreed_work_remains(self):
        self.build("product")
        reason = self.stop()
        self.assertIn(f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=agent next=", reason)
        self.assertIn("next: 実装は worker が行う。依頼をファイルに書いて python3 pdh/scripts/pdh.py next --request <依頼ファイル> を実行する", reason)
        self.assertIn("needs: 依頼ファイルに書くもの: ", reason)
        self.assertIn("次は agent の番です", reason)
        # A reply that asks the human something is let through even then.
        self.asked()
        self.assertIsNone(self.stop(last_assistant_message=ASKED))
        self.worker("implement-1", pid_txt=os.getpid())
        reason = self.stop()
        self.assertIn(f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=worker next=", reason)
        self.assertIn("next: python3 pdh/scripts/pdh.py worker wait implement-1", reason)
        self.assertIn("worker の終了を待っています", reason)

    def test_stop_hook_holds_the_agent_before_start_once_the_scope_is_agreed(self):
        # Agreed before start: the next move (planning the tests, then start) is the agent's.
        self.build("checklist", "product", link=False)
        self.assertIn(f"pdh-status: ticket={NAME} step=PDH-plan-tests waiting=agent next=", self.stop())

    def test_stop_hook_asks_once_without_one_ticket_to_work_on(self):
        self.build(link=False, plain=True)
        self.assertIsNone(self.stop())
        self.ticket()
        other = "tickets/261201-000001-other"
        self.ticket(other)
        self.write(f"{other}/scope.md", "- 別の条件\n")
        self.assertEqual(self.status()[0], SEVERAL)
        # Neither status nor the conversation chooses: asked once which ticket it works on, then let through.
        reason = self.stop()
        self.assertIn("決められません", reason)
        self.assertIn(f"candidate: {other}", reason)
        self.assertIsNone(self.stop(stop_hook_active=True))

    # A real run (run102c): the product held a ticket filed long before and left before its agreement, which the PM's
    # conversation never touched, besides the ticket that the conversation filed, agreed, started and closed. The
    # names, the files of tickets/ and the commands are those of the run; only the paths are this fixture's.
    STALE, OWN = "261203-234509-readme-typo", "261204-082831-split-pdh-status"
    FILED = ('---\npriority: 2\nbase_branch: default  # Override base branch for start/close (default: use default_branch from config)\n'
             'description: {description}\ncreated_at: "{created}"\nstarted_at: {started} # Do not modify manually\n'
             'closed_at: {closed} # Do not modify manually\ncanceled_at: null # Do not modify manually\n---\n\n[完了条件](scope.md)\n')
    OWN_SCOPE = ("- PDH の開発者が `scripts/` を開くと、`pdh_status.py` にあった処理が分かれている\n"
                 "- 移した関数・クラス・定数は、分ける前（57196bb）の `pdh_status.py` と中身が同じ\n")

    def filed(self, name, description='""', started="null", closed="null", scope="", work=None):
        work = work or f"tickets/{name}"
        self.write(f"{work}/ticket.md", self.FILED.format(description=description, created=f"20{name[:2]}-{name[2:4]}-{name[4:6]}T"
                                                          f"{name[7:9]}:{name[9:11]}:{name[11:13]}Z", started=started, closed=closed))
        self.write(f"{work}/scope.md", scope)
        self.write(f"{work}/checklist.md", "## 利用場面の試験計画\n")
        self.write(f"{work}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\n")

    def stale(self):
        self.filed(self.STALE)
        self.commit("Add ticket: readme-typo (left before agreement)")
        self.write(f"tickets/{self.STALE}/scope.md", "- README.md の誤字（「導入」の表記揺れ）を直したことが、README.md を開くと分かる\n")
        self.commit("readme-typo: draft AC")

    def ran(self, *commands):
        path = self.repo.parent / f"{self.repo.name}-transcript-{len(commands)}.jsonl"
        self.addCleanup(path.unlink, missing_ok=True)
        path.write_text("".join(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": command}}]}}, ensure_ascii=False) + "\n"
            for command in commands), encoding="utf-8")
        return str(path)

    def test_stop_hook_lets_the_conversation_stop_once_its_own_ticket_is_closed(self):
        self.stale()
        self.filed(self.OWN, work=f"tickets/done/{self.OWN}", description='"pdh_status.py を振る舞いを変えずに分ける"',
                   started="2026-12-04T08:49:28Z", closed="2026-12-04T09:53:37Z", scope=self.OWN_SCOPE)
        self.commit(f"[{self.OWN}] close")
        # After the close, the stale ticket is the only one open: status examines it as the one before its start.
        code, lines, output = self.status()
        self.assertEqual((code, lines[0].split(" next=")[0]),
                         (AGENT, f"pdh-status: ticket={self.STALE} step=PDH-agree-scope waiting=agent"), output)
        worktree = self.repo.parent / f"{self.repo.name}.worktrees" / self.OWN
        conversation = self.ran(
            'python3 pdh/scripts/pdh.py status; echo "---"; ls; wc -l scripts/pdh_status.py tests/gate/test_pdh_status.py; ls tickets',
            "created_at=$(date -u '+%y%m%d-%H%M%S') && bash pdh/checks/ticket-name.sh \"tickets/${created_at}-split-pdh-status\" && "
            './ticket.sh new split-pdh-status --created-at "$created_at" && ls tickets; git status --short',
            f"T=tickets/{self.OWN} && cat $T/scope.md $T/checklist.md $T/ticket.md; cat tickets/{self.STALE}/scope.md",
            f"T=tickets/{self.OWN} && cat > $T/scope.md <<'EOF'\n{self.OWN_SCOPE}EOF\n"
            "sed -i '' 's/^description: \"\"/description: \"pdh_status.py を振る舞いを変えずに分ける\"/' $T/ticket.md; head -4 $T/ticket.md",
            f'python3 pdh/scripts/pdh.py next --ticket-dir tickets/{self.OWN}; echo "exit=$?"',
            f"./ticket.sh start {self.OWN} 2>&1 | tail -15",
            f'cd {worktree} && ./ticket.sh close 2>&1 | tail -12; echo "exit=$?"')
        closed = ("チケット `split-pdh-status` を閉じ、main に取り込みました（5a8633f）。push はしていません。")
        # It is not this conversation's ticket: the stop is let through, and nothing about it is asked of the human.
        self.assertIsNone(self.stop(transcript_path=conversation, last_assistant_message=closed))
        # A conversation that touched the stale ticket is held for it as before.
        touched = self.ran(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{self.STALE}")
        self.assertIn(f"pdh-status: ticket={self.STALE} step=PDH-agree-scope waiting=agent", self.stop(transcript_path=touched))
        # So is one that ran a PDH command and touched no ticket at all, as without this rule.
        self.assertIn(f"pdh-status: ticket={self.STALE} ", self.stop(transcript_path=self.ran("python3 pdh/scripts/pdh.py status")))

    def test_stop_hook_examines_the_ticket_whose_files_the_conversation_wrote(self):
        self.stale()
        # The conversation filed its ticket and wrote the AC into scope.md, and has not named it with --ticket-dir yet.
        self.filed(self.OWN, scope=self.OWN_SCOPE)
        code, lines, output = self.status()
        self.assertEqual(code, SEVERAL, output)
        self.assertIn(f"candidate: tickets/{self.OWN}", output)
        conversation = self.ran(
            'python3 pdh/scripts/pdh.py status; echo "---"; ls; wc -l scripts/pdh_status.py tests/gate/test_pdh_status.py; ls tickets',
            "created_at=$(date -u '+%y%m%d-%H%M%S') && bash pdh/checks/ticket-name.sh \"tickets/${created_at}-split-pdh-status\" && "
            './ticket.sh new split-pdh-status --created-at "$created_at" && ls tickets; git status --short',
            f"T=tickets/{self.OWN} && cat $T/scope.md $T/checklist.md $T/ticket.md; cat tickets/{self.STALE}/scope.md",
            f"T=tickets/{self.OWN} && cat > $T/scope.md <<'EOF'\n{self.OWN_SCOPE}EOF\n"
            "sed -i '' 's/^description: \"\"/description: \"pdh_status.py を振る舞いを変えずに分ける\"/' $T/ticket.md; head -4 $T/ticket.md")
        waiting = ("基準の全体試験（main の 57196bb）はまだ unittest の途中です。終わると通知が来るので、その結果（実行件数と最終行）を"
                   "C3 の `ac-check` に書き、読み手（`ac-read`）を起こしてから、合意をお願いします。")
        reason = self.stop(transcript_path=conversation, last_assistant_message=waiting)
        self.assertNotIn("決められません", reason)
        self.assertIn(f"pdh-status: ticket={self.OWN} step=PDH-agree-scope waiting=agent", reason)
        self.assertIn("1/3", reason)

    def test_no_active_ticket(self):
        self.build(link=False, plain=True)
        self.none()
        result = self.pdh("next")
        self.assertEqual(result.returncode, NO_TICKET, result.stdout + result.stderr)
        self.assertNotIn("goal: ", result.stdout)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし", "--ticket-dir", WORK)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし", "--ticket-dir", str(self.repo / WORK))

    def test_cannot_run(self):
        self.build("approval")
        returncode, lines, output = self.status("--ticket-dir", "tickets/absent")
        self.assertEqual(returncode, FAILED, output)
        self.assertEqual(lines[0], "pdh-status: ticket=none step=none waiting=none error=bad-ticket-dir", output)

    def test_status_writes_nothing_and_ignores_uncommitted_records(self):
        self.build("approval")
        self.write(f"{WORK}/progress.md", f"- approval | {self.git('rev-parse', 'HEAD')} | 未 commit\n", append=True)

        def snapshot():
            files = sorted(str(path.relative_to(self.repo)) for path in self.repo.rglob("*")
                           if ".git" not in path.relative_to(self.repo).parts)
            return files, self.git("status", "--porcelain", "--ignored"), self.git("rev-parse", "HEAD")

        before = snapshot()
        output = self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認の記録")
        self.assertIn(f"commit されていない変更がある: {WORK}/progress.md。progress.md は commit した内容を読み、", output)
        # What status says about itself: which record exists, not that everything was recorded.
        self.assertNotIn("数えない", output)
        self.assertEqual(snapshot(), before)


@contextmanager
def held_validation_lock(directory, release_after=None):
    lock = os.open(directory, os.O_RDONLY)
    release = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if release_after is not None:
            release = Timer(release_after, fcntl.flock, (lock, fcntl.LOCK_UN))
            release.start()
        yield
    finally:
        if release is not None:
            release.cancel()
            release.join()
        os.close(lock)


CONTEND_FOR_VALIDATION_LOCK = """
import fcntl, os, sys
directory = os.open(sys.argv[1], os.O_RDONLY)
try:
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("contender blocked")
    else:
        print("contender acquired lock")
finally:
    os.close(directory)
"""


class ValidationLockTest(Fixture):
    def test_status_next_and_ready_wait_for_the_lock(self):
        self.build("approval")
        self.check_validation_lock_wait("status")

    def check_validation_lock_wait(self, name):
        command = ("ready", WORK, self.agreed) if name == "ready" else (name,)
        baseline = self.pdh(*command)
        expected_code = 0 if command[0] == "ready" else HUMAN
        self.assertEqual(baseline.returncode, expected_code, baseline.stdout + baseline.stderr)
        started = time.monotonic()
        with held_validation_lock(self.repo / WORK, 3):
            result = self.pdh(*command)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, baseline.returncode, output)
        if command[0] == "ready":
            self.assertEqual(result.stdout, baseline.stdout, output)
        else:
            self.assertEqual(result.stdout.splitlines()[0], baseline.stdout.splitlines()[0], output)
        self.assertGreaterEqual(time.monotonic() - started, 3, output)

    def test_status_holds_the_lock_at_ready_launch(self):
        self.build("approval")
        script = f"""
import subprocess
import sys
sys.path.insert(0, "pdh/scripts")
import pdh

ready = pdh.ready
def at_launch(work, *args, **kwargs):
    contender = subprocess.check_output(
        [sys.executable, "-c", {CONTEND_FOR_VALIDATION_LOCK!r}, work], text=True, timeout=5)
    print(contender.strip(), file=sys.__stderr__)
    return ready(work, *args, **kwargs)

pdh.ready = at_launch
raise SystemExit(pdh.main())
"""
        result = subprocess.run([sys.executable, "-B", "-c", script, "status"], cwd=self.repo,
                                capture_output=True, text=True)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, HUMAN, output)
        self.assertIn("step=PDH-close-ticket waiting=human next=ask-human", result.stdout)
        self.assertIn("contender blocked", result.stderr)

    def test_approval_and_ready_lock_timeout(self):
        """制約: lock が空かないと status と next は時間切れで busy を返す。"""
        self.build("approval")
        wait = 1.5
        with held_validation_lock(self.repo / WORK):
            for command in (("status",), ("next",), ("ready", WORK, self.agreed)):
                with self.subTest(command=command[0]):
                    started = time.monotonic()
                    result = self.pdh_with_short_lock_wait(wait, *command)
                    self.assert_lock_timeout(result, time.monotonic() - started, wait, ready=command[0] == "ready")


class StatusTimeoutTest(unittest.TestCase):
    def test_stop_hook_terminates_a_timed_out_status_group(self):
        script = ROOT / "pdh/scripts/pdh-stop-hook.py"
        spec = importlib.util.spec_from_file_location("pdh_stop_hook", script)
        hook = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", [str(script.parent), *sys.path]):
            spec.loader.exec_module(hook)

        with patch.object(hook.subprocess, "Popen") as popen, patch.object(hook.os, "killpg") as kill_group:
            child = popen.return_value
            child.communicate.side_effect = [subprocess.TimeoutExpired("pdh.py status", 20), ("", "")]
            self.assertEqual(hook.status(ROOT), (None, ""))

        self.assertTrue(popen.call_args.kwargs["start_new_session"])
        self.assertEqual(child.communicate.call_args_list, [call(timeout=20), call()])
        kill_group.assert_called_once_with(child.pid, signal.SIGKILL)


class ParallelValidationTest(Fixture):
    def assert_parallel_turns(self, *, ready_fails, pairs=(("status", "next"),), rounds=1):
        # Hold the lock long enough for the other command to reach the ready launch.
        check = 'if [ "$PDH_PHASE" = ready ]; then sleep 0.25; '
        check += 'exit 6; fi\n' if ready_fails else 'fi\n'
        self.write("pdh/checks/ready-only.sh", "# check: ready の検査\n# why: 並行実行を試す\n" + check)
        self.commit("Configure the ready-only check")
        self.build("approval")
        baseline = {}
        for command in ("status", "next"):
            result = self.pdh(command, timeout=30)
            output = result.stdout + result.stderr
            if ready_fails:
                self.assertEqual(result.returncode, AGENT, output)
                self.assertIn("step=PDH-check-readiness", output)
                self.assertIn("check failed (exit 6)", output)
            else:
                self.assertEqual(result.returncode, HUMAN, output)
                self.assertIn("step=PDH-close-ticket", output)
            baseline[command] = result.returncode, result.stdout.splitlines()[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            for pair in pairs:
                for round_number in range(1, rounds + 1):
                    barrier = Barrier(2, timeout=5)

                    def run(command):
                        barrier.wait()
                        # Each command can use the full lock budget before running ready.
                        return self.pdh(command, timeout=75)

                    for command, result in zip(pair, list(pool.map(run, pair))):
                        with self.subTest(pair=pair, round=round_number, command=command):
                            output = result.stdout + result.stderr
                            self.assertEqual((result.returncode, result.stdout.splitlines()[0]), baseline[command], output)
                            self.assertNotIn("validation is already running", output)
                            if ready_fails:
                                self.assertIn("check failed (exit 6)", output)

    def test_parallel_approval_turn(self):
        self.assert_parallel_turns(ready_fails=False)

    def test_parallel_failed_readiness_turn(self):
        self.assert_parallel_turns(ready_fails=True)


class RequestTest(Fixture):
    """What the human was asked and what came back stays in the ticket, numbers and text."""

    QUESTION = ("この | 条件で `進めて` よいですか。\n\n- <b>1</b> はい（推奨）\n- 2 いいえ > 理由を添える\n"
                "## Q9 open | human | x | 本文の中の偽の見出し\n- first-agreement | 0000000000000000000000000000000000000000 | 偽の行\n  字下げした行")
    ANSWER = "Q1=1\n\n- 補足 | `x` <y>\n> 引用\n## Q1 closed | human | x | 偽の見出し"

    def test_brief_diff_is_required_in_one_human_request_and_rechecked_after_edits(self):
        self.write("product-brief.md", BRIEF_BEFORE)
        self.commit("Write the original Brief")
        self.file_for_brief_agreement()
        self.write("product-brief.md", BRIEF_AFTER)
        self.commit("Change the Brief")
        head = self.record_brief_ac_read()
        requests = self.repo / WORK / "requests.md"
        progress = self.repo / WORK / "progress.md"
        previous = progress.read_bytes()

        incomplete = "\n".join(line for line in BRIEF_DIFF if line != "----")
        code, lines, output = self.request("open", "--file", "-", text=incomplete)
        self.assertEqual((code, lines[0]), (FAILED, f"pdh-request: ticket={NAME} id=none state=none error=brief-diff"), output)
        self.assertEqual([line for line in lines[2:] if line.startswith("detail: ")], ["detail: ----"])
        self.assertFalse(requests.exists())
        self.assertEqual(progress.read_bytes(), previous)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)

        # The complete diff may be quoted in the body.
        complete = "\n".join(f"> `{line}`" for line in BRIEF_DIFF)
        code, lines, output = self.request("open", "--file", "-", text=complete)
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=human-agreement"), output)
        self.assertIn(complete, output)
        code, lines, output = self.request("open", "公開日はいつですか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for=human-agreement"), output)
        code, _, output = self.request("close", "Q1", "この Brief で進めてください。")
        self.assertEqual(code, 0, output)
        code, lines, output = self.request("open", "公開日の回答はいつ届きますか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q3 state=open to=human for=human-agreement"), output)

        self.write("product-brief.md", BRIEF_AFTER + "あとから足した説明\n")
        head = self.commit("Update the Brief again")
        previous = requests.read_bytes(), progress.read_bytes()
        code, lines, output = self.request("open", "--file", "-", text=complete)
        self.assertEqual((code, lines[0]), (FAILED, f"pdh-request: ticket={NAME} id=none state=none error=brief-diff"), output)
        self.assertIn("detail: +あとから足した説明", lines)
        self.assertEqual((requests.read_bytes(), progress.read_bytes()), previous)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        code, lines, output = self.request("open", "--file", "-", text=complete + "\n+あとから足した説明")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q4 state=open to=human for=human-agreement"), output)

    def test_brief_diff_with_request_number_placeholder_is_accepted_before_and_after_substitution(self):
        self.file_for_brief_agreement()
        added = "- 返信の件名は {Q} を問い合わせ番号に置き換えて作る"
        self.write("product-brief.md", added + "\n", append=True)
        self.commit("Add a line with a literal request number placeholder to the Brief")
        self.record_brief_ac_read()
        diff_line = "+" + added

        code, lines, output = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual(code, FAILED, output)
        self.assertTrue(lines[0].endswith("error=brief-diff"), output)
        self.assertIn(f"detail: {diff_line}", lines, output)

        code, lines, output = self.request("open", "--file", "-", text=f"Brief の変更を確認してください。\n{diff_line}")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=human-agreement"), output)
        code, lines, output = self.request("show", "Q1")
        self.assertEqual(code, 0, output)
        self.assertIn("+- 返信の件名は Q1 を問い合わせ番号に置き換えて作る", lines, output)

        code, lines, output = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for=human-agreement"), output)

    def test_brief_diff_request_exemptions_and_partial_bodies(self):
        self.write("product-brief.md", BRIEF_BEFORE)
        self.commit("Write the original Brief")
        self.file_for_brief_agreement()
        code, _, output = self.request("open", "変更前の質問です。")
        self.assertEqual(code, 0, output)
        self.write("product-brief.md", BRIEF_AFTER)
        self.commit("Change the Brief")
        code, _, output = self.request("open", "--file", "-", text="\n".join(BRIEF_DIFF[:2]))
        self.assertEqual(code, 0, output)  # Still writing the AC records.
        agreed = self.record_brief_ac_read()
        code, _, output = self.request("open", "--to", "browser-agent", "画面を確かめてください。")
        self.assertEqual(code, 0, output)
        code, _, output = self.request("open", "--to", "browser-agent", "--file", "-", text="\n".join(BRIEF_DIFF))
        self.assertEqual(code, 0, output)
        code, lines, output = self.request("open", "--file", "-", text="\n".join(BRIEF_DIFF[2:]))
        self.assertEqual(code, FAILED, output)
        self.assertTrue(lines[0].endswith("error=brief-diff"), output)
        self.assertEqual(lines[2:], ["detail: -元の説明", "detail: +新しい説明"])
        self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 この AC で進める\n", append=True)
        self.commit("Record the agreement")
        code, _, output = self.request("open", "実装の質問です。")
        self.assertEqual(code, 0, output)

    def test_constraint_brief_change_committed_before_ticket_is_already_in_the_base(self):
        """制約: 起票より前に commit した Brief の変更は差分に含まれない。"""
        self.write("product-brief.md", BRIEF_AFTER)
        self.commit("Change the Brief before filing a ticket")
        self.file_for_brief_agreement()
        self.record_brief_ac_read()
        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        self.assertFalse(any(line.startswith(("needs: -", "needs: +")) or BRIEF_GUIDE in line for line in lines), output)
        code, lines, output = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=human-agreement"), output)

    def text_of(self, lines, mark):
        start = next(index for index, line in enumerate(lines) if line.startswith(f"--- {mark}"))
        end = next((index for index, line in enumerate(lines) if index > start and line.startswith("--- ")), len(lines))
        return "\n".join(lines[start + 1:end])

    def test_numbers_continue_in_another_clone_and_the_text_comes_back_as_written(self):
        self.build("agreement")
        code, lines, output = self.request("open", "--file", "-", text=self.QUESTION + "\n")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=human-agreement"), output)
        # The question comes back ready for the conversation.
        self.assertEqual("\n".join(lines[1:-2]), f'<request id="Q1" action="open">\nQ1. {self.QUESTION}\n</request>')
        progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
        self.assertIn("- request | Q1 | open | human | この ／ 条件で `進めて` よいですか。\n", progress)
        self.assertEqual(self.text_of(self.request("show", "Q1")[1], "依頼"), self.QUESTION)
        # The records still read as before: nothing in the question counts as a line of theirs.
        self.expect("PDH-agree-scope", "human", HUMAN, "Q1")
        # Another clone, another process: the number goes on from the record.
        clone = self.repo.parent / f"{self.repo.name}-clone"
        self.addCleanup(shutil.rmtree, clone, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)], check=True, capture_output=True)
        code, lines, output = self.request("open", "次の質問です。{Q}=1 か {Q}=2 で答えてください。", "--to", "browser-agent",
                                           "--ticket-dir", WORK, cwd=clone)
        self.assertIn("Q2. 次の質問です。Q2=1 か Q2=2 で答えてください。", output)
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q2 state=open to=browser-agent"), output)
        self.assertIn('<request id="Q2" action="open" to="browser-agent">\n'
                      'Q2. 次の質問です。Q2=1 か Q2=2 で答えてください。\n</request>\n', output)
        self.assertNotRegex(output, r'<request id="Q2"(?! action=)|<request-close')
        # Closing keeps the whole answer; the opening stays in the file, so the history shows both.
        answer = self.repo / WORK / "tmp/answer.md"
        self.write(f"{WORK}/tmp/answer.md", self.ANSWER + "\n")
        code, lines, output = self.request("close", "Q1", "--file", str(answer))
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=closed to=human"), output)
        self.assertIn('<request id="Q1" action="close">\nQ1=1\n</request>\n', output)
        self.assertNotRegex(output, r'<request id="Q1"(?! action=)|<request-close')
        self.assertIn("人が答えた証明にはならない", output)
        shown = self.request("show", "Q1")[1]
        self.assertEqual((self.text_of(shown, "依頼"), self.text_of(shown, "返事")), (self.QUESTION, self.ANSWER))
        stored = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^## Q1 (?:open|closed) \| human \| ", stored, re.M)), 2)
        self.assertIn("- request | Q1 | closed | Q1=1\n", (self.repo / WORK / "progress.md").read_text(encoding="utf-8"))
        self.assertEqual(self.request("show")[1][0], f"pdh-request: ticket={NAME} open=0")

    def request_records(self, work=WORK):
        return (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"),
                *((self.repo / work / name).read_bytes() for name in ("requests.md", "progress.md")))

    def assert_request_commit(self, before):
        self.assertNotEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(set(self.git("diff", "--name-only", before, "HEAD").splitlines()),
                         {f"{WORK}/requests.md", f"{WORK}/progress.md"})

    def test_request_option_between_number_and_body(self):
        self.file_for_brief_agreement()
        self.write("body.txt", "ファイルの本文\n")
        cases = (
            ("close", ("--ticket-dir", WORK), "返事です。", "closed"),
            ("update", ("--subject", "新しい件名"), "差し替えです。", "updated"),
            ("cancel", (f"--ticket-dir={WORK}", "--"), "--help", "cancelled"),
        )
        for index, (action, options, body, state) in enumerate(cases, 1):
            with self.subTest(action=action):
                code, _, output = self.request("open", "--to", "browser-agent", "確認してください。")
                self.assertEqual(code, 0, output)
                number = f"Q{index}"
                if action == "close":
                    records = self.request_records()
                    code, _, output = self.request(
                        action, number, "--file", "body.txt", body, "--ticket-dir", WORK, "--"
                    )
                    self.assertEqual((code, self.request_records()), (2, records), output)
                    self.assertIn("unrecognized arguments: --", output)
                before = self.git("rev-parse", "HEAD")
                code, _, output = self.request(action, number, *options, body)
                self.assertEqual(code, 0, output)
                self.assertIn(f'<request id="{number}" action="{action}" to="browser-agent">', output)
                self.assert_request_commit(before)
                records = self.git("show", f"HEAD:{WORK}/requests.md")
                self.assertIn(f"## {number} {state} | browser-agent | ", records)
                self.assertIn(f"    {body}", records)
                progress = self.git("show", f"HEAD:{WORK}/progress.md")
                self.assertIn(f"- request | {number} | {state} | ", progress)

    def test_update_replaces_the_body_and_subject_of_an_open_request(self):
        self.build("product")
        self.request("open", "更新前の質問。")
        before = self.git("rev-parse", "HEAD")
        path = f"{WORK}/tmp/update.md"
        self.write(path, "表示順を選んでください。\n{Q}=1 新しい順\n")
        code, lines, output = self.request("update", "Q1", "--file", path)
        self.assertEqual(code, 0, output)
        self.assertEqual(lines[0], f"pdh-request: ticket={NAME} id=Q1 state=open to=human", output)
        self.assertIn('<request id="Q1" action="update">\nQ1. 表示順を選んでください。\nQ1=1 新しい順\n</request>\n', output)
        self.assertNotRegex(output, r'<request id="Q1">|<request-close')
        self.assert_request_commit(before)
        records = (self.repo / WORK / "requests.md").read_text()
        self.assertRegex(records, r"\n## Q1 updated \| human \| [^|]+ \| 表示順を選んでください。\n"
                                  r"    表示順を選んでください。\n    Q1=1 新しい順\n")
        self.assertIn("- request | Q1 | updated | human | 表示順を選んでください。\n",
                      (self.repo / WORK / "progress.md").read_text())
        _, shown, output = self.request("show", "Q1")
        self.assertIn("subject: 表示順を選んでください。", shown)
        self.assertEqual(self.text_of(shown, "依頼"), "表示順を選んでください。\nQ1=1 新しい順")
        self.assertNotIn("更新前の質問。", output)
        status = self.expect("PDH-implement-change", "human", HUMAN, "開いている依頼: Q1 表示順を選んでください。")
        self.assertIn("\nasked: open Q1\n", status)
        code, _, output = self.request("update", "Q1", "昇順か降順か。", "--subject", "{Q} 表示順")
        self.assertEqual(code, 0, output)
        self.assertIn("subject: Q1 表示順", self.request("show", "Q1")[1])
        self.assertEqual(self.text_of(self.request("show", "Q1")[1], "依頼"), "昇順か降順か。")

    def test_update_refuses_agreement_and_approval_requests_by_the_opening_reason(self):
        for omit, reason in (("agreement", "human-agreement"), ("approval", "approval")):
            with self.subTest(omit=omit):
                self.setUp()
                self.build(omit)
                before_open = self.git("rev-parse", "HEAD")
                self.request("open", "これで進めてよいですか。")
                self.assertIn(f"#{reason}@{before_open} |", (self.repo / WORK / "requests.md").read_text())
                before = self.request_records()
                code, lines, output = self.request("update", "Q1", "もう一度確認してください。")
                self.assertEqual((code, lines[0]), (FAILED, f"pdh-request: ticket={NAME} id=Q1 state=none error=reask"), output)
                self.assertIn("request cancel Q1", output)
                self.assertIn("request open", output)
                self.assertIn("新しい番号", output)
                self.assertEqual(self.request_records(), before)
                self.request("open", "時刻を返してください。", "--to", "browser-agent")
                code, _, output = self.request("update", "Q2", "最後の時刻を返してください。")
                self.assertEqual(code, 0, output)
                self.assertIn('<request id="Q2" action="update" to="browser-agent">', output)

    def test_cancel_leaves_agreement_and_approval_on_the_humans_turn(self):
        self.check_cancel_leaves_human_turn("agreement", "PDH-agree-scope")

    def check_cancel_leaves_human_turn(self, omit, step):
        self.setUp()
        self.build(omit)
        self.request("open", "これで進めてよいですか。")
        before = self.git("rev-parse", "HEAD")
        code, lines, output = self.request("cancel", "Q1", "AC を直して聞き直す\n理由の補足")
        self.assertEqual(code, 0, output)
        self.assertEqual(lines[0], f"pdh-request: ticket={NAME} id=Q1 state=cancelled to=human", output)
        self.assertIn('<request id="Q1" action="cancel">\nAC を直して聞き直す\n</request>\n', output)
        self.assertNotRegex(output, r'<request id="Q1">|<request-close')
        self.assert_request_commit(before)
        records = (self.repo / WORK / "requests.md").read_text()
        self.assertRegex(records, r"\n## Q1 cancelled \| human \| [^|]+ \| これで進めてよいですか。\n"
                                  r"    AC を直して聞き直す\n    理由の補足\n")
        self.assertIn("- request | Q1 | cancelled | AC を直して聞き直す\n",
                      (self.repo / WORK / "progress.md").read_text())
        status = self.expect(step, "human", HUMAN, "完了の承認" if omit == "approval" else "初回合意")
        self.assertIn("\nasked: none\n", status)
        self.assertRegex(status, r"(?m)^needs: .*request open")
        self.assertNotIn("人の返事（Q1", status)
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertIn("waiting=human", advanced.stdout.splitlines()[0])
        self.assertNotIn("人の返事（Q1", advanced.stdout)
        self.assertEqual(self.request("show")[1][0], f"pdh-request: ticket={NAME} open=0")
        _, shown, output = self.request("show", "Q1")
        self.assertIn("state=cancelled", shown[0])
        self.assertEqual(self.text_of(shown, "取り下げ"), "AC を直して聞き直す\n理由の補足")

    def test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn(self):
        self.check_cancelling_a_followup("approval", "PDH-close-ticket", "完了の承認")

    def test_stale_agreement_answer_requires_a_new_request(self):
        self.open_first_agreement_request()
        self.revise_first_agreement_ac()
        self.commit("Revise the AC and its check")
        self.assert_stale_agreement(opened=True)
        self.answered_agreement()
        self.assert_stale_agreement(opened=False)

        code, lines, output = self.request("open", "新しい AC で進めてよいですか。")
        self.assertEqual(code, AGENT, output)
        self.assertIn("id=Q2 state=open to=human for=human-agreement", lines[0])
        self.answered_agreement("Q2")
        self.assert_reflects_agreement("Q2")

    def test_stale_agreement_request_counts_scope_amended_into_the_opening_commit(self):
        self.open_first_agreement_request()
        self.revise_first_agreement_ac()
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        self.assert_stale_agreement(opened=True)
        self.answered_agreement()
        self.assert_stale_agreement(opened=False)

    def test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit(self):
        self.open_first_agreement_request()
        self.revise_first_agreement_ac()
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "-m", "Reword the opening commit")
        self.assert_stale_agreement(opened=True)
        self.answered_agreement()
        self.assert_stale_agreement(opened=False)

    def test_stale_agreement_request_counts_brief_and_uncommitted_scope_changes(self):
        scope = f"{WORK}/scope.md"
        for change in ("brief", "worktree", "index", "untracked-scope", "untracked-brief"):
            with self.subTest(change=change):
                self.setUp()
                if change == "untracked-brief":
                    self.git("rm", "product-brief.md")
                    self.commit("Remove the Brief before filing the ticket")
                self.open_first_agreement_request()
                if change == "brief":
                    self.write("product-brief.md", "利用場面の説明を追加する。\n", append=True)
                    self.commit("Revise the Brief")
                elif change == "untracked-scope":
                    self.git("rm", "--cached", scope)
                    self.assertEqual(self.git("ls-files", "--others", "--", scope), scope)
                elif change == "untracked-brief":
                    self.write("product-brief.md", "# Brief\n利用場面を説明する。\n")
                    self.assertEqual(self.git("diff", "--name-only", "HEAD", "--", "product-brief.md"), "")
                else:
                    self.write(scope, "\n", append=True)
                    if change == "index":
                        self.git("add", scope)
                        self.write(scope, f"- {CRITERION}\n")
                self.assert_stale_agreement(opened=True)
                self.answered_agreement()
                self.assert_stale_agreement(opened=False)

    def test_stale_open_agreement_can_be_cancelled(self):
        self.open_first_agreement_request()
        self.write(f"{WORK}/scope.md", "\n", append=True)
        self.commit("Revise the scope")
        self.assert_stale_agreement(opened=True)
        code, _, output = self.request("cancel", "Q1", "AC を更新したため")
        self.assertEqual(code, AGENT, output)
        self.assert_stale_agreement(opened=False)

    def test_agreement_request_stays_current_after_unrelated_edits_or_reverted_scope(self):
        scope = f"{WORK}/scope.md"
        for change in ("progress", "other-ticket", "scripts", "reverted-scope"):
            with self.subTest(change=change):
                self.setUp()
                self.open_first_agreement_request()
                if change == "reverted-scope":
                    self.write(scope, "\n", append=True)
                    self.commit("Revise the scope")
                    self.write(scope, f"- {CRITERION}\n")
                elif change == "progress":
                    self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 再確認した\n",
                               append=True)
                elif change == "other-ticket":
                    self.write("tickets/another/ticket.md", "別のチケット\n")
                else:
                    self.write("scripts/other-check.sh", "#!/bin/sh\n")
                self.commit("Save the edit")
                self.assert_waits_for_agreement_answer()
                self.answered_agreement()
                self.assert_reflects_agreement("Q1")

    def test_agreement_request_uses_the_commit_saving_a_refused_open(self):
        self.git("config", "core.hooksPath", ".git/hooks")
        hook = ".git/hooks/pre-commit"
        self.write(hook, "#!/bin/sh\nexit 0\n")
        (self.repo / hook).chmod(0o755)
        candidate = self.prepare_first_agreement_request()
        self.write(hook, "#!/bin/sh\nexit 1\n")
        code, lines, output = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual(code, AGENT, output)
        self.assertIn("for=human-agreement", lines[0])
        self.assertIn("commit できなかった", output)
        self.assertEqual(self.git("rev-parse", "HEAD"), candidate)

        self.write(hook, "#!/bin/sh\nexit 0\n")
        self.write(f"{WORK}/scope.md", "\n", append=True)
        self.assert_stale_agreement(opened=True)
        self.commit("Save the revised scope and the uncommitted request")
        self.assert_stale_agreement(opened=True)
        self.answered_agreement()
        self.assert_stale_agreement(opened=False)

    def set_request_commit_refusal(self, refuse):
        self.git("config", "core.hooksPath", ".git/hooks")
        hook = ".git/hooks/pre-commit"
        self.write(hook, f"#!/bin/sh\nexit {int(refuse)}\n")
        (self.repo / hook).chmod(0o755)

    def open_with_refused_commit(self, question, reason):
        before = self.git("rev-parse", "HEAD")
        self.set_request_commit_refusal(True)
        code, lines, output = self.request("open", question)
        self.assertEqual(code, AGENT, output)
        self.assertIn(f"for={reason}", lines[0])
        self.assertIn("commit できなかった", output)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.set_request_commit_refusal(False)

    def close_after_refused_open(self, answer, *, refuse):
        self.assertEqual(self.git("log", "--format=%H", "--", f"{WORK}/requests.md"), "")
        before = self.git("rev-parse", "HEAD")
        self.set_request_commit_refusal(refuse)
        code, lines, output = self.request("close", "Q1", answer)
        self.assertEqual(code, AGENT, output)
        self.assertIn("id=Q1 state=closed", lines[0])
        if refuse:
            self.assertIn("commit できなかった", output)
            self.assertEqual(self.git("rev-parse", "HEAD"), before)
            self.set_request_commit_refusal(False)
            self.commit("Save the records left by the refused open and close")
        else:
            self.assert_request_commit(before)

    def test_refused_agreement_open_counts_scope_committed_before_saving_the_request(self):
        for amend, refuse_close in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(amend=amend, refuse_close=refuse_close):
                self.setUp()
                self.prepare_first_agreement_request()
                self.open_with_refused_commit("この AC で進めてよいですか。", "human-agreement")
                self.revise_first_agreement_ac()
                options = ("--amend",) if amend else ()
                self.git("commit", "-q", *options, "-m", "Revise the scope", "--",
                         f"{WORK}/scope.md", f"{WORK}/progress.md")
                if not refuse_close:
                    self.assert_stale_agreement(opened=True)
                self.close_after_refused_open("Q1=1 進めてよい", refuse=refuse_close)
                self.assert_stale_agreement(opened=False)

    def test_agreement_request_falls_back_when_opening_sha_is_unavailable(self):
        for marker in ("absent", "missing"):
            with self.subTest(marker=marker):
                self.setUp()
                self.open_first_agreement_request()
                self.revise_first_agreement_ac()
                if marker == "missing":
                    suffix = "@" + "1" * len(self.git("rev-parse", "HEAD"))
                else:
                    suffix = ""
                path = f"{WORK}/requests.md"
                records = (self.repo / path).read_text()
                records = re.sub(r"(#human-agreement)@[0-9a-f]+ \|",
                                 rf"\g<1>{suffix} |", records, count=1)
                self.assertIn(f"#human-agreement{suffix} |", records)
                self.write(path, records)
                self.git("add", "-A")
                self.git("commit", "-q", "--amend", "-m", "Reword the opening commit")
                self.assert_stale_agreement(opened=True)

    def assert_stale_agreement(self, *, opened):
        for command in ("status", "next"):
            with self.subTest(command=command, opened=opened):
                result = self.pdh(command)
                output = result.stdout
                self.assertEqual(result.returncode, HUMAN, output)
                first = output.splitlines()[0]
                self.assertIn("step=PDH-agree-scope waiting=human" if command == "status"
                              else "waiting=human", first, output)
                self.assertNotIn("reason=answered", first, output)
                self.assertNotIn("人の返事（Q1", output)
                if command == "status":
                    self.assertIn("\nasked: none\n", output)
                self.assertRegex(output, r"(?m)^needs: .*request open")
                cancel = [line for line in output.splitlines()
                          if line.startswith("needs: ") and "request cancel Q1" in line]
                self.assertEqual(len(cancel), int(opened), output)
                if opened:
                    self.assertIn("初回合意", cancel[0])
                    self.assertRegex(cancel[0], r"AC.*scope\.md.*Brief.*変わった")
                    self.assertNotRegex(cancel[0], r"候補版|完了承認")
                    self.assertNotRegex(output, r"返事を待|request close Q1")

    def assert_waits_for_agreement_answer(self):
        status = self.expect("PDH-agree-scope", "human", HUMAN, "開いている依頼: Q1")
        self.assertIn("\nasked: open Q1\n", status)
        self.assertIn("返事を待つ", status)
        self.assertIn("request close Q1", status)
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertNotIn("request cancel Q1", status + advanced.stdout)

    def assert_reflects_agreement(self, number):
        status = self.expect("PDH-agree-scope", "agent", AGENT, f"人の返事（{number}")
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, AGENT, advanced.stdout)
        self.assertIn("reason=answered", advanced.stdout.splitlines()[0])
        for output in (status, advanced.stdout):
            self.assertIn("`- first-agreement | 完全SHA | 人の明示回答` を", output)

    def test_stale_approval_request_leaves_the_current_turn_and_requires_a_new_approval(self):
        self.build("approval")
        self.asked("approval")
        self.write("app.txt", "new candidate\n")
        self.assert_stale_open_approval("PDH-check-readiness", "agent", AGENT)
        revised = self.commit("Change the candidate after asking for approval")
        self.assert_stale_open_approval("PDH-verify-behavior", "agent", AGENT)

        self.evidence((), revised)
        self.write(f"{WORK}/suite-pass", revised + "\n")
        self.commit("Refresh the evidence and suite result")
        self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)

        self.assertEqual(self.request("close", "Q1", "Q1=1 閉じてよい")[0], 0)
        self.assert_approval_needs_a_new_request()
        self.request("open", "新しい候補で閉じてよいですか。")
        self.request("close", "Q2", "Q2=1 閉じてよい")
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, AGENT, advanced.stdout)
        self.assertIn("reason=answered", advanced.stdout.splitlines()[0])
        self.assertIn("人の返事（Q2", advanced.stdout)

    def test_stale_approval_request_counts_prose_amended_into_the_opening_commit(self):
        self.build("approval")
        self.asked("approval")
        self.write("docs/known-limits.md", "\n- 確認済みの制約を追記する。\n", append=True)
        self.git("add", "docs/known-limits.md")
        self.git("commit", "-q", "--amend", "--no-edit")
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith(f"[{NAME}] 依頼 Q1 を開く:"))
        self.assertIn("docs/known-limits.md", self.git("diff", "--name-only", "HEAD^", "HEAD").splitlines())

        for command in ("status", "next"):
            with self.subTest(command=command, state="open"):
                result = self.pdh(command)
                output = result.stdout
                self.assertEqual(result.returncode, HUMAN, output)
                self.assertIn("step=PDH-close-ticket", output.splitlines()[0])
                self.assertIn("waiting=human", output.splitlines()[0])
                self.assertRegex(output, r"(?m)^needs: 候補版が変わったので、完了承認の依頼を "
                                 r"python3 pdh/scripts/pdh\.py request cancel Q1 <理由> で取り下げる$")
                self.assertRegex(output, r"(?m)^needs: .*request open")
                self.assertNotRegex(output, r"返事を待つ|request close Q1")
                if command == "status":
                    self.assertIn("\nasked: none\n", output)

        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, 0, output)
        for command in ("status", "next"):
            with self.subTest(command=command, state="closed"):
                result = self.pdh(command)
                output = result.stdout
                self.assertEqual(result.returncode, HUMAN, output)
                self.assertIn("step=PDH-close-ticket", output.splitlines()[0])
                self.assertIn("waiting=human", output.splitlines()[0])
                self.assertNotRegex(output, r"reason=answered|人の返事（Q1")
                self.assertRegex(output, r"(?m)^needs: .*request open")
                if command == "status":
                    self.assertIn("\nasked: none\n", output)

        code, lines, output = self.request("open", "新しい候補で閉じてよいですか。")
        self.assertEqual(code, 0, output)
        self.assertIn("id=Q2 state=open to=human for=approval", lines[0])
        code, _, output = self.request("close", "Q2", "Q2=1 閉じてよい")
        self.assertEqual(code, 0, output)
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, AGENT, advanced.stdout)
        self.assertIn("reason=answered", advanced.stdout.splitlines()[0])
        self.assertIn("人の返事（Q2", advanced.stdout)

    def test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit(self):
        self.build("approval")
        self.asked("approval")
        self.write("docs/known-limits.md", "\n- 確認済みの制約を追記する。\n", append=True)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "-m", "Reword the opening commit")
        self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)
        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, 0, output)
        advanced = self.pdh("next")
        self.assertNotIn("reason=answered", advanced.stdout.splitlines()[0], advanced.stdout)
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)

    def test_stale_approval_request_counts_product_amended_into_the_opening_commit(self):
        self.build("approval")
        self.asked("approval")
        self.write("app.txt", "new candidate\n")
        self.git("add", "app.txt")
        self.git("commit", "-q", "--amend", "--no-edit")
        self.assert_stale_open_approval("PDH-verify-behavior", "agent", AGENT)

    def test_approval_request_allows_ticket_records_amended_into_the_opening_commit(self):
        self.build("approval")
        self.asked("approval")
        self.write(f"{WORK}/progress.md", "\n作業の経緯を補足する。\n", append=True)
        self.write(f"{WORK}/checklist.md", "- [x] 一覧を開き直す。\n  basis: 名前が再び表示された。\n", append=True)
        self.write(f"{WORK}/ticket.md", "\n利用場面の補足。\n", append=True)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        status = self.expect("PDH-close-ticket", "human", HUMAN, "開いている依頼: Q1")
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertIn("返事を待つ", status)
        self.assertIn("request close Q1", status)
        self.assertIn("\nasked: open Q1\n", status)
        self.assertNotIn(f"needs: {REQUEST_OPEN}", advanced.stdout)
        self.assertNotIn("request cancel Q1", status + advanced.stdout)

        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, 0, output)
        self.expect("PDH-close-ticket", "agent", AGENT, "人の返事（Q1")
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, AGENT, advanced.stdout)
        self.assertIn("reason=answered", advanced.stdout.splitlines()[0])

    def test_stale_approval_request_with_a_commit_subject_prefix(self):
        self.build("approval")
        self.git("config", "core.hooksPath", ".git/hooks")
        hook = ".git/hooks/prepare-commit-msg"
        self.write(hook, """#!/bin/sh
sed '1s/^/[PROJ-1] /' "$1" > "$1.tmp" && mv "$1.tmp" "$1"
""")
        (self.repo / hook).chmod(0o755)
        self.asked("approval")
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith(f"[PROJ-1] [{NAME}] 依頼 Q1 を開く:"))

        self.write("app.txt", "new candidate\n")
        revised = self.commit("Change the candidate after asking for approval")
        self.evidence((), revised)
        self.write(f"{WORK}/suite-pass", revised + "\n")
        self.commit("Refresh the evidence and suite result")
        self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)

        code, _, output = self.request("close", "Q1", "取り下げ。承認ではない")
        self.assertEqual(code, 0, output)
        self.assert_approval_needs_a_new_request()

    def assert_stale_open_approval(self, step, waiting, code):
        for command in ("status", "next"):
            with self.subTest(command=command, step=step):
                result = self.pdh(command)
                output = result.stdout
                self.assertEqual(result.returncode, code, output)
                self.assertIn(f"step={step}", output.splitlines()[0])
                self.assertIn(f"waiting={waiting}", output.splitlines()[0])
                self.assertRegex(output, r"(?m)^needs: .*request cancel Q1")
                self.assertNotRegex(output, r"返事を待つ|request close Q1")
                if step == "PDH-close-ticket":
                    self.assertRegex(output, r"(?m)^needs: .*request open")
                    if command == "status":
                        self.assertIn("\nasked: none\n", output)

    def assert_approval_needs_a_new_request(self):
        status = self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認")
        self.assertIn("\nasked: none\n", status)
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertIn("waiting=human", advanced.stdout.splitlines()[0])
        self.assertNotIn("reason=answered", advanced.stdout.splitlines()[0])
        for output in (status, advanced.stdout):
            self.assertRegex(output, r"(?m)^needs: .*request open")
            self.assertNotIn("人の返事（Q1", output)
            self.assertNotIn("request cancel Q1", output)

    def test_approval_request_counts_other_tickets_and_worktree_changes(self):
        for change in ("other-ticket", "worktree", "untracked"):
            with self.subTest(change=change):
                self.setUp()
                self.write("pdh/scripts/pdh-prose.txt", "docs/known-limits.md\ndocs/new-note.md\n")
                self.commit("Allow edits to prose during readiness validation")
                self.build("approval")
                self.asked("approval")
                if change == "other-ticket":
                    self.write("tickets/another/ticket.md", "別のチケット\n")
                    revised = self.commit("Change another ticket")
                    self.write(f"{WORK}/suite-pass", revised + "\n")
                    self.commit("Refresh the suite result")
                elif change == "worktree":
                    self.write("docs/known-limits.md", "\n未 commit の変更\n", append=True)
                else:
                    self.write("docs/new-note.md", "未追跡の変更\n")
                self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)
                if change == "untracked":
                    code, _, output = self.request("cancel", "Q1", "候補版が変わったため")
                else:
                    code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
                self.assertEqual(code, 0, output)
                self.assert_approval_needs_a_new_request()

    def test_approval_request_uses_the_commit_saving_a_refused_open(self):
        self.build("approval")
        self.git("config", "core.hooksPath", ".git/hooks")
        self.write(".git/hooks/pre-commit", "#!/bin/sh\nexit 1\n")
        (self.repo / ".git/hooks/pre-commit").chmod(0o755)
        before = self.git("rev-parse", "HEAD")
        code, _, output = self.request("open", "閉じてよいですか。")
        self.assertEqual(code, 0, output)
        self.assertIn("commit できなかった", output)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.write(".git/hooks/pre-commit", "#!/bin/sh\nexit 0\n")
        self.commit("Save the records left by the refused commit")
        self.write("app.txt", "new candidate\n")
        revised = self.commit("Change the product")
        self.evidence((), revised)
        self.write(f"{WORK}/suite-pass", revised + "\n")
        self.commit("Refresh the evidence and suite result")
        self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)
        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, 0, output)
        self.assert_approval_needs_a_new_request()

    def test_refused_approval_open_counts_product_committed_before_saving_the_request(self):
        for amend, refuse_close in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(amend=amend, refuse_close=refuse_close):
                self.setUp()
                self.build("approval")
                self.open_with_refused_commit("閉じてよいですか。", "approval")
                self.write("app.txt", "new candidate\n")
                options = ("--amend",) if amend else ()
                self.git("commit", "-q", *options, "-m", "Change the product", "--", "app.txt")
                revised = self.git("rev-parse", "HEAD")
                self.evidence((), revised)
                self.write(f"{WORK}/suite-pass", revised + "\n")
                self.git("commit", "-q", "-m", "Refresh the evidence and suite result", "--",
                         f"{WORK}/evidence.md", f"{WORK}/suite-pass")
                if not refuse_close:
                    self.assert_stale_open_approval("PDH-close-ticket", "human", HUMAN)
                self.close_after_refused_open("Q1=1 閉じてよい", refuse=refuse_close)
                self.assert_approval_needs_a_new_request()

    def check_cancelling_a_followup(self, omit, step, missing):
        self.setUp()
        self.build(omit)
        self.request("open", "これで進めてよいですか。")
        self.request("close", "Q1", "AC1 の確かめ方を先に説明してほしい")
        self.request("open", "説明を足しました。これで進めてよいですか。")
        status = self.expect(step, "human", HUMAN, "開いている依頼: Q2")
        self.assertIn("\nasked: open Q2\n", status)
        code, _, output = self.request("cancel", "Q2", "説明に誤りがあったので取り下げて聞き直す")
        self.assertEqual(code, 0, output)
        status = self.expect(step, "human", HUMAN, missing)
        self.assertIn("\nasked: none\n", status)
        self.assertRegex(status, r"(?m)^needs: .*request open")
        self.assertNotIn("人の返事（Q1", status)
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertIn("waiting=human", advanced.stdout.splitlines()[0])
        self.assertNotIn("人の返事（Q1", advanced.stdout)
        self.assertIn("止まる前に、人に聞くことを書いてください", self.stop() or "")
        # A newer answer can be reflected even after a request to another recipient is cancelled.
        self.request("open", "説明を直しました。これで進めてよいですか。")
        for name in ("progress.md", "ticket.md"):
            self.write(f"{WORK}/{name}", "\n追記\n", append=True)
        self.write(f"{WORK}/checklist.md", "- [x] 一覧を開く。\n  basis: 表示が一致した。\n")
        self.commit("Update only the ticket records")
        advanced = self.pdh("next")
        self.assertEqual(advanced.returncode, HUMAN, advanced.stdout)
        self.assertNotIn("request cancel Q3", advanced.stdout)
        self.request("close", "Q3", "Q3=1 進めてよい")
        self.request("open", "表示を確認してください。", "--to", "browser-agent")
        code, _, output = self.request("cancel", "Q4", "確認済み")
        self.assertEqual(code, 0, output)
        self.expect(step, "agent", AGENT, "人の返事（Q3: Q3=1 進めてよい）を記録に反映していない")

    def test_mutations_refuse_closed_cancelled_and_missing_requests_without_writing(self):
        self.build("product")
        self.request("open", "質問一。")
        self.request("open", "質問二。", "--to", "browser-agent")
        self.request("close", "Q1", "返事")
        path = f"{WORK}/tmp/cancel.md"
        self.write(path, "作業が済んだため。\n補足\n")
        code, lines, output = self.request("cancel", "Q2", "--file", path)
        self.assertEqual(code, 0, output)
        self.assertEqual(lines[0], f"pdh-request: ticket={NAME} id=Q2 state=cancelled to=browser-agent", output)
        self.assertIn('<request id="Q2" action="cancel" to="browser-agent">\n作業が済んだため。\n</request>', output)
        for number, word in (("Q1", "closed"), ("Q2", "closed"), ("Q7", "no-request")):
            for command in ("update", "close", "cancel"):
                with self.subTest(number=number, command=command):
                    before = self.request_records()
                    code, lines, output = self.request(command, number, "もう一度")
                    self.assertEqual((code, lines[0]), (FAILED, f"pdh-request: ticket={NAME} id={number} state=none error={word}"),
                                     output)
                    self.assertEqual(self.request_records(), before)

    def test_request_commits_its_own_two_files_and_nothing_else(self):
        # A conversation that ends right after the question must leave it for the next one, in a new clone too.
        self.build("product")
        self.write("app.txt", "half done\n")
        self.write("staged.txt", "staged\n")
        self.git("add", "staged.txt")
        before = self.git("rev-parse", "HEAD")
        code, lines, output = self.request("open", "並び順の既定を決めてください。")
        self.assertEqual(code, 0, output)
        self.assertNotIn("commit できなかった", output)
        self.assertEqual(self.git("status", "--porcelain"), "M app.txt\nA  staged.txt")
        self.assertEqual(self.git("log", "-1", "--format=%s"), f"[{NAME}] 依頼 Q1 を開く: 並び順の既定を決めてください。")
        self.assertEqual(set(self.git("diff", "--name-only", before, "HEAD").splitlines()),
                         {f"{WORK}/requests.md", f"{WORK}/progress.md"})
        self.request("close", "Q1", "Q1=1 新しい順")
        self.assertEqual(self.git("log", "-1", "--format=%s"), f"[{NAME}] 依頼 Q1 を閉じる: Q1=1 新しい順")
        self.assertEqual(self.git("status", "--porcelain").count("\n"), 1)
        # Nothing but the record of the request changed since it was closed, the commit of that included.
        self.assertIn(self.git("rev-parse", "HEAD~1"), (self.repo / WORK / "requests.md").read_text())
        # Where the commit is refused (a sandbox that keeps the Git directory read-only), that is said and the files stay.
        git_dir = self.repo / ".git"
        git_dir.chmod(0o555)
        (git_dir / "objects").chmod(0o555)
        self.addCleanup(git_dir.chmod, 0o755)
        self.addCleanup((git_dir / "objects").chmod, 0o755)
        code, lines, output = self.request("open", "もう1つ決めてください。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for=question"), output)
        self.assertIn("note: commit できなかった（", output)
        self.assertIn(f"{WORK}/requests.md と {WORK}/progress.md を commit する", output)
        self.assertIn(f"{WORK}/requests.md", self.git("status", "--porcelain"))

    def test_open_request_to_the_human_is_the_humans_turn_until_it_is_closed(self):
        self.build("product")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.request("open", "並び順の既定を決めてください。")
        self.request("open", "一覧の先頭の時刻を返してください。", "--to", "browser-agent")
        output = self.expect("PDH-implement-change", "human", HUMAN, "開いている依頼: Q1 並び順の既定を決めてください。")
        self.assertIn("request close Q1", output)
        self.assertNotIn("Q2", output.splitlines()[1])
        # What can go on while the answer is awaited is said too, by status and by next alike.
        self.assertIn("needs: 返事を待つあいだに進められる作業: 実装は worker が行う。", output)
        advanced = self.pdh("next")
        first = advanced.stdout.splitlines()[0]
        self.assertEqual((advanced.returncode, first), (HUMAN, f"pdh-next: ticket={NAME} step=PDH-implement-change did=none "
                         "waiting=human reason=open-request next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>"),
                         advanced.stdout)
        advanced = advanced.stdout
        self.assertIn("needs: 開いている依頼: Q1 並び順の既定を決めてください。", advanced)
        self.assertIn("返事を待つあいだに進められる作業（reason=needs-request）: 上の needs: のとおり", advanced)
        for shown in (output, advanced):
            self.assertNotRegex(shown, r"(?m)^note: 人の返事のほかに欠けている記録: *$")
        self.request("close", "Q1", "Q1=1 新しい順")
        # Back to what the other records say; the file with the questions is not a change of the product.
        output = self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")
        self.assertIn("note: 依頼の返事を書くのは agent なので、", output)
        advanced = self.pdh("next")
        self.assertEqual((advanced.returncode, advanced.stdout.splitlines()[0]),
                         (AGENT, f"pdh-next: ticket={NAME} step=PDH-implement-change did=none "
                          "waiting=agent reason=needs-request next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>"),
                         advanced.stdout)

    def test_open_human_request_keeps_the_agents_missing_records_and_needs_visible(self):
        self.check_open_human_request_needs("review", "PDH-review-change")

    def check_open_human_request_needs(self, omit, step):
        subject = "表示順を選んでください。"
        self.setUp()
        self.build(omit)
        if omit == "approval":
            self.write("extra.txt", "not committed\n")
        before = self.expect(step, "agent", AGENT, "").splitlines()
        missing = before[1].removeprefix("missing: ")
        action = before[2].removeprefix("next: ")
        needs = [line for line in before if line.startswith("needs: ")]
        code, lines, output = self.request("open", subject)
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=question"), output)
        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        self.assertEqual(lines[:1], [f"pdh-status: ticket={NAME} step={step} waiting=human next=ask-human"], output)
        self.assertEqual(lines[2], "next: 返事を待つ。受けたら python3 pdh/scripts/pdh.py request close Q1 "
                         "--file <返事のファイル> で残す（短い返事は引数で渡せる）。返事に依存しない作業は進めてよい", output)
        self.assertEqual([line for line in lines if line.startswith("asked: ")], ["asked: open Q1"], output)
        with self.subTest(field="needs"):
            self.assertEqual([line for line in lines if line.startswith("needs: ")],
                             [f"needs: 返事を待つあいだに進められる作業: {action}", *needs], output)
            if omit != "approval":
                self.assert_filing_needs(lines)
        with self.subTest(field="missing"):
            self.assertEqual(lines[1], f"missing: 人間（依頼者）の返事（開いている依頼: Q1 {subject}）。{missing}", output)
            if omit == "approval":
                self.assertIn("extra.txt", lines[1])

    def test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible(self):
        self.check_open_followup("approval", "PDH-close-ticket", "approval")

    def check_open_followup(self, omit, step, mark):
        subject = "表示順を選んでください。"
        self.setUp()
        self.build(omit)
        before = self.expect(step, "human", HUMAN, "").splitlines()
        human_action = before[2].removeprefix("next: ")
        self.asked(mark)
        code, _, output = self.request("close", "Q1", "Q1=1 進めてよい")
        self.assertEqual(code, AGENT, output)
        answered = self.expect(step, "agent", AGENT, "人の返事（Q1: Q1=1 進めてよい）を記録に反映していない").splitlines()
        missing = answered[1].removeprefix("missing: ")
        action = answered[2].removeprefix("next: ")
        needs = [line for line in answered if line.startswith("needs: ")]
        answered_head = self.git("rev-parse", "HEAD")
        code, lines, output = self.request("open", subject)
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for={mark}"), output)
        if omit == "approval":
            # The approval guidance shows HEAD as the candidate, and opening Q2 commits the request.
            open_head = self.git("rev-parse", "HEAD")
            self.assertTrue(any(f"..{answered_head}`" in line for line in needs), needs)
            needs = [line.replace(answered_head, open_head) for line in needs]
        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        self.assertEqual(lines[:1], [f"pdh-status: ticket={NAME} step={step} waiting=human next=ask-human"], output)
        self.assertEqual([line for line in lines if line.startswith("asked: ")], ["asked: open Q2"], output)
        self.assertEqual(lines[2], "next: 返事を待つ。受けたら python3 pdh/scripts/pdh.py request close Q2 "
                         "--file <返事のファイル> で残す（短い返事は引数で渡せる）。返事に依存しない作業は進めてよい。"
                         + human_action, output)
        with self.subTest(field="needs"):
            self.assertEqual([line for line in lines if line.startswith("needs: ")],
                             [f"needs: 返事を待つあいだに進められる作業: {action}", *needs], output)
        with self.subTest(field="missing"):
            self.assertEqual(lines[1], f"missing: 人間（依頼者）の返事（開いている依頼: Q2 {subject}）。{missing}", output)

    def test_humans_turn_names_the_command_to_record_the_question(self):
        self.build("approval")
        shown = self.pdh("status").stdout
        self.assertIn("waiting=human", shown)
        self.assertIn("needs: python3 pdh/scripts/pdh.py request open --file <質問のファイル> で番号を取り、返された `<request>` を会話に出す。"
                      "本文の中の番号は `{Q}` と書く（例: `{Q}=1`）。open が、取った番号に置き換える", shown)
        self.assertIn("\nasked: none\n", shown)
        self.request("open", "この版を閉じてよいですか。")
        self.assertIn("\nasked: open Q1\n", self.pdh("status").stdout)

    def test_choice_written_without_the_number_is_pointed_out(self):
        self.build("product")
        code, lines, output = self.request("open", "並び順を決めてください。Q=1 新しい順／Q=2 古い順")
        self.assertEqual(code, 0, output)
        self.assertIn("note: 本文に番号の無い `Q=…` がある。", output)
        self.assertNotIn("番号の無い", self.request("open", "並び順を決めてください。{Q}=1 新しい順／{Q}=2 古い順")[2])

    def test_answer_that_leaves_the_agent_something_to_record_is_the_agents_turn(self):
        self.check_answer_leaves_agent_something_to_record(("agreement",), "`- first-agreement | 完全SHA | 人の明示回答` を")

    def check_answer_leaves_agent_something_to_record(self, omit, hint):
        # The human answered and the agent closed the request: what is left is the agent's, so a reply may not end here.
        self.setUp()
        self.build(*omit)
        step = self.status()[1][0].split(" step=")[1].split()[0]
        self.request("open", "これで進めてよいですか。")
        self.expect(step, "human", HUMAN, "開いている依頼: Q1")
        self.request("close", "Q1", "Q1=1 進めてよい")
        output = self.expect(step, "agent", AGENT, "人の返事（Q1: Q1=1 進めてよい）を記録に反映していない")
        self.assertIn(hint, output)
        self.assertIn("次は agent の番です", self.stop())

    CHECKLIST_ITEM = "- [x] 一覧の件数を照合する。\n  basis: 件数が一致した。\n"
    OTHER_TICKETS = ("tickets/other/ticket.md", "tickets/done/other/ticket.md", f"{WORK}-x/ticket.md")

    def prepare_first_agreement_request(self, *, started=False):
        self.ticket(started='"2026-12-01T00:00:00Z"' if started else "null")
        if started:
            (self.repo / "current-ticket").symlink_to(WORK)
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                   "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n" + ALTERNATIVES)
        return self.commit("File the ticket and record the AC checks")

    def open_first_agreement_request(self, *, started=False):
        candidate = self.prepare_first_agreement_request(started=started)
        code, lines, output = self.request("open", "この AC で進めてよいですか。\n{Q}=1 進めてよい")
        self.assertEqual((code, lines[0]), (AGENT, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=human-agreement"), output)
        return candidate

    def revise_first_agreement_ac(self):
        criterion = "利用者が一覧の件数を確認できる"
        self.write(f"{WORK}/scope.md", f"- {criterion}\n")
        progress = f"{WORK}/progress.md"
        previous = (self.repo / progress).read_text()
        self.write(progress, previous.replace(f"ac-check | {CRITERION}", f"ac-check | {criterion}"))

    def answered_agreement(self, number="Q1"):
        code, _, output = self.request("close", number, f"{number}=1 進めてよい")
        self.assertEqual(code, AGENT, output)

    def answer_first_agreement_request(self, *, started=False):
        candidate = self.open_first_agreement_request(started=started)
        self.answered_agreement()
        self.assertEqual(self.git("status", "--porcelain"), "")
        return candidate

    def assert_first_agreement_turn(self, waiting, code, *expected_lines):
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                first = result.stdout.splitlines()[0].split()
                self.assertIn("step=PDH-agree-scope", first, output)
                self.assertIn(f"waiting={waiting}", first, output)
                self.assertEqual(result.returncode, code, output)
                for expected_line in expected_lines:
                    self.assertRegex(result.stdout, expected_line)

    def test_first_agreement_answer_stays_the_agents_turn_after_checklist_or_ticket_edit(self):
        ticket = f"{WORK}/ticket.md"
        self.check_first_agreement_allows_own_record((ticket,), "committed", False)
        self.check_first_agreement_allows_own_record(("untracked.txt",), "untracked", False)

    def check_first_agreement_allows_own_record(self, paths, state, started):
        ticket = f"{WORK}/ticket.md"
        checklist = f"{WORK}/checklist.md"
        edits = {ticket: "\n一覧の確認結果を追記した。\n",
                 checklist: "- [ ] 一覧の件数を照合する。\n",
                 "untracked.txt": "追跡していないメモ\n"}
        self.setUp()
        self.answer_first_agreement_request(started=started)
        for path in paths:
            self.write(path, edits[path], append=True)
        if state == "committed":
            self.commit("Update the ticket records after the answer")
        elif state == "staged":
            self.git("add", *paths)
        self.assert_first_agreement_turn(
            "agent", AGENT,
            r"(?m)^missing: 人の返事（Q1: Q1=1 進めてよい）を記録に反映していない。初回合意の記録が無い")

    def test_first_agreement_answer_stays_the_agents_turn_after_other_ticket_edits(self):
        self.check_first_agreement_allows_other_ticket((self.OTHER_TICKETS[0],), "committed")

    def check_first_agreement_allows_other_ticket(self, paths, state):
        self.setUp()
        if state == "unstaged":
            self.write(paths[0], "ほかのチケットを起票した。\n")
            self.commit("Track the other ticket")
        self.answer_first_agreement_request()
        for path in paths:
            self.write(path, "\n一覧の確認結果を追記した。\n", append=True)
        if state == "committed":
            self.commit("Update ticket records after the answer")
        elif state == "staged":
            self.git("add", *paths)
        self.assert_first_agreement_turn(
            "agent", AGENT,
            r"(?m)^missing: 人の返事（Q1: Q1=1 進めてよい）を記録に反映していない。初回合意の記録が無い")

    def test_first_agreement_answer_returns_to_the_human_after_other_edits(self):
        scope = f"{WORK}/scope.md"
        self.check_first_agreement_reasks((scope,), "committed")
        self.check_first_agreement_reasks(("tickets.md",), "committed")

    def check_first_agreement_reasks(self, paths, state):
        brief = "product-brief.md"
        scope = f"{WORK}/scope.md"
        ticket = f"{WORK}/ticket.md"
        edits = {brief: "扱う一覧の説明を追記した。\n",
                 "docs/known-limits.md": "- 一覧の件数に上限がある。\n",
                 "app.txt": "after\n",
                 scope: "\n",
                 ticket: "\n一覧の確認結果を追記した。\n",
                 "tickets.md": "チケットの一覧\n",
                 "new.txt": "新しい製品ファイル\n"}
        self.setUp()
        self.answer_first_agreement_request()
        for path in paths:
            self.write(path, edits[path], append=True)
        if state == "committed":
            self.commit("Change the product or scope after the answer")
        elif state == "staged":
            self.git("add", *paths)
        self.assert_first_agreement_turn(
            "human", HUMAN, r"(?m)^missing: 初回合意の記録が無い",
            r"(?m)^needs: python3 pdh/scripts/pdh\.py request open --file <質問のファイル> で番号を取")

    def test_first_agreement_can_record_the_original_candidate_after_checklist_or_ticket_edit(self):
        self.check_first_agreement_records_original_candidate(f"{WORK}/ticket.md", "\n一覧の確認結果を追記した。\n")

    def check_first_agreement_records_original_candidate(self, path, edit):
        self.setUp()
        candidate = self.answer_first_agreement_request()
        self.write(path, edit, append=True)
        self.commit("Update the ticket record after the answer")
        self.assert_first_agreement_turn(
            "agent", AGENT,
            r"(?m)^missing: 人の返事（Q1: Q1=1 進めてよい）を記録に反映していない")
        self.write(f"{WORK}/progress.md", f"- first-agreement | {candidate} | Q1=1 進めてよい\n", append=True)
        self.commit("Record the first agreement at the original revision")
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, AGENT, output)
                first = result.stdout.splitlines()[0]
                self.assertIn("waiting=agent", first.split(), output)
                self.assertTrue(first.endswith(f" next=./ticket.sh start {NAME}"), output)

    def answer_approval_request(self):
        self.build("approval")
        code, lines, opened = self.request("open", "この候補版を閉じてよいですか。\n{Q}=1 閉じてよい")
        self.assertEqual((code, lines[0]), (AGENT, f"pdh-request: ticket={NAME} id=Q1 state=open to=human for=approval"), opened)
        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, AGENT, output)
        self.assertEqual(self.git("status", "--porcelain"), "")
        return opened

    def assert_approval_turn(self, waiting, code, expected_line):
        for command in ("status", "next"):
            with self.subTest(command=command):
                if command == "status":
                    returncode, lines, output = self.status()
                else:
                    result = self.pdh("next")
                    returncode, lines, output = result.returncode, result.stdout.splitlines(), result.stdout + result.stderr
                self.assertIn("step=PDH-close-ticket", lines[0].split(), output)
                self.assertIn(f"waiting={waiting}", lines[0].split(), output)
                self.assertEqual(returncode, code, output)
                self.assertRegex(output, expected_line)

    def test_approval_answer_stays_the_agents_turn_after_checklist_or_ticket_edit(self):
        self.check_approval_allows_record(("checklist.md",))
        self.check_approval_allows_record(("ticket.md",))

    def check_approval_allows_record(self, names):
        edits = {"checklist.md": self.CHECKLIST_ITEM, "ticket.md": "\n一覧の確認結果を追記した。\n"}
        self.setUp()
        self.answer_approval_request()
        for name in names:
            self.write(f"{WORK}/{name}", edits[name], append=True)
        self.commit("Summarize the result after the answer")
        self.assert_approval_turn("agent", AGENT,
                                  r"(?m)^missing: 人の返事（Q1: Q1=1 閉じてよい）を記録に反映していない")

    def test_approval_answer_returns_to_the_human_after_other_edits(self):
        evidence = f"{WORK}/evidence.md"
        other = self.OTHER_TICKETS[0]
        self.check_approval_reasks((f"{WORK}/suite-pass",), "committed")
        self.check_approval_reasks((other,), "committed")
        self.check_approval_reasks((evidence,), "unstaged")
        self.check_approval_reasks((evidence,), "staged")

    def check_approval_reasks(self, paths, state):
        evidence = f"{WORK}/evidence.md"
        checklist = f"{WORK}/checklist.md"
        other = self.OTHER_TICKETS[0]
        self.setUp()
        if other in paths:
            # Keep the evidence and suite valid so the approval turn is reached.
            self.write("pdh/scripts/pdh-prose.txt", f"{other}\n", append=True)
            self.commit("Exclude the other ticket file from evidence and suite comparisons")
        self.answer_approval_request()
        edits = {
            checklist: self.CHECKLIST_ITEM,
            f"{WORK}/suite-pass": self.git("rev-parse", "HEAD") + "\n",
            "docs/known-limits.md": "- 一覧に表示できる件数の制約を追記した。\n",
            f"{WORK}/workers.json": '{"version": 1, "workers": []}\n',
            other: "ほかのチケットを起票した。\n",
        }
        for path in paths:
            if path == evidence:
                self.evidence((), self.candidate, observation="一覧に期待した名前と件数が表示された")
            else:
                self.write(path, edits[path], append=path in (checklist, "docs/known-limits.md"))
        if state == "committed":
            self.commit("Change the records after the answer")
        elif state == "staged":
            self.git("add", *paths)
        self.assert_approval_turn("human", HUMAN,
                                  r"(?m)^needs: python3 pdh/scripts/pdh\.py request open --file <質問のファイル> で番号を取")

    def test_constraint_another_human_question_takes_over_agreement_or_approval(self):
        """制約: GitHub issue 174 の known-limits の行の見張り。"""
        for action in ("cancel", "close"):
            with self.subTest(approval_followup=action):
                self.setUp()
                self.answer_approval_request()
                code, lines, output = self.request("open", "公開日はいつですか。")
                self.assertEqual((code, lines[0]),
                                 (AGENT, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for=approval"), output)
                code, _, output = self.request(action, "Q2", "来週です。" if action == "close" else "公開日は確認済みです。")
                self.assertEqual(code, AGENT, output)
                if action == "cancel":
                    self.assert_approval_turn("human", HUMAN, r"(?m)^needs: .*request open")
                else:
                    self.assert_approval_turn(
                        "agent", AGENT, r"(?m)^missing: 人の返事（Q2: 来週です。）を記録に反映していない")

        with self.subTest(agreement_close_order="Q2 then Q1"):
            self.setUp()
            self.file_for_brief_agreement()
            self.record_brief_ac_read()
            self.asked("human-agreement")
            code, lines, output = self.request("open", "公開日はいつですか。")
            self.assertEqual((code, lines[0]),
                             (AGENT, f"pdh-request: ticket={NAME} id=Q2 state=open to=human for=human-agreement"), output)
            for number, answer in (("Q2", "来週です。"), ("Q1", "Q1=1 進めてよい")):
                code, _, output = self.request("close", number, answer)
                self.assertEqual(code, AGENT, output)
            self.assert_first_agreement_turn(
                "agent", AGENT, r"(?m)^missing: 人の返事（Q2: 来週です。）を記録に反映していない")

    def test_approval_can_record_the_original_candidate_after_checklist_edit(self):
        opened = self.answer_approval_request()
        [candidate] = re.findall(r"候補版 `([0-9a-f]{40})`", opened)
        self.write(f"{WORK}/checklist.md", self.CHECKLIST_ITEM, append=True)
        self.commit("Summarize the result after the answer")
        self.write(f"{WORK}/progress.md", f"- approval | {candidate} | Q1=1 閉じてよい\n", append=True)
        self.commit("Record the approval of the candidate shown in Q1")
        self.assert_approval_turn("agent", AGENT, r"(?m)^pdh-(?:status|next): .* next=\./ticket\.sh close$")

    def test_requests_opened_at_once_get_numbers_of_their_own(self):
        self.build("product")
        running = [subprocess.Popen([sys.executable, "pdh/scripts/pdh.py", "request", "open", f"質問 {index}"], cwd=self.repo,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for index in range(4)]
        numbers = sorted(process.communicate()[0].splitlines()[0].split(" id=")[1].split()[0] for process in running)
        self.assertEqual(numbers, ["Q1", "Q2", "Q3", "Q4"])
        self.assertEqual(self.request("show")[1][0], f"pdh-request: ticket={NAME} open=4")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_request_numbers_include_current_done_and_other_active_tickets(self):
        other = "tickets/261201-000001-other"
        for work in (WORK, other):
            self.ticket(work)
        self.write("tickets/done/old/requests.md", "## Q12 closed | human | x | 完了した依頼\n")
        self.commit("File two tickets and keep an archived request")
        for work, number in ((WORK, "Q13"), (other, "Q14")):
            code, lines, output = self.request("open", "質問。{Q}=1", "--to", "browser-agent", "--ticket-dir", work)
            self.assertEqual(code, 0, output)
            self.assertIn(f" id={number} state=open ", lines[0])
            self.assertIn(f'<request id="{number}" action="open" to="browser-agent">\n{number}. 質問。{number}=1', output)
        before = self.request_records(other)
        for command in ("close", "update", "cancel"):
            with self.subTest(command=command):
                code, lines, output = self.request(command, "Q13", "返事", "--ticket-dir", other)
                self.assertEqual(code, FAILED, output)
                self.assertTrue(lines[0].endswith(" error=no-request"), output)
                self.assertEqual(self.request_records(other), before)

    def test_request_numbers_include_linked_worktrees(self):
        other = "tickets/261201-000001-other"
        for work in (WORK, other):
            self.ticket(work)
        self.commit("File two tickets")
        linked = self.repo / "linked tree\nwith a newline"
        self.git("worktree", "add", "--detach", str(linked))
        for root, work, number in ((linked, WORK, "Q1"), (self.repo, other, "Q2"), (linked, WORK, "Q3")):
            code, lines, output = self.request("open", "質問", "--to", "browser-agent", "--ticket-dir", work, cwd=root)
            self.assertEqual(code, 0, output)
            self.assertIn(f" id={number} state=open ", lines[0])
            self.assertIn(f"## {number} open |", (root / work / "requests.md").read_text(encoding="utf-8"))

    def test_request_open_with_legacy_or_unavailable_git_queries(self):
        self.ticket()
        self.commit("File a ticket")
        shim = self.repo / ".git/bin/git"
        self.write(".git/bin/git", """#!/bin/sh
case "$*" in
    *"worktree list --porcelain -z") echo "unknown option: z" >&2; exit 129 ;;
    *"rev-parse --path-format=absolute --git-common-dir")
        if [ "$PDH_TEST_GIT" != legacy-list ]; then
            echo "unknown option: path-format" >&2; exit 129
        fi ;;
    *"worktree list --porcelain")
        if [ "$PDH_TEST_GIT" = no-list ]; then
            echo "worktree list unavailable" >&2; exit 129
        fi ;;
    *"rev-parse --git-common-dir")
        if [ "$PDH_TEST_GIT" = no-common ]; then
            echo "git-common-dir unavailable" >&2; exit 129
        fi ;;
esac
exec "$PDH_REAL_GIT" "$@"
""")
        shim.chmod(0o755)
        for number, mode in enumerate(("legacy-list", "legacy-both", "no-list", "no-common"), 1):
            with self.subTest(mode=mode):
                before = self.git("rev-parse", "HEAD")
                env = {"PATH": str(shim.parent) + os.pathsep + os.environ["PATH"],
                       "PDH_REAL_GIT": shutil.which("git"), "PDH_TEST_GIT": mode}
                code, lines, output = self.request(
                    "open", "質問", "--to", "browser-agent", "--ticket-dir", WORK, env=env)
                self.assertEqual(code, 0, output)
                self.assertIn(f" id=Q{number} state=open ", lines[0])
                note = "note: ほかの作業ツリーの記録を数えられなかった"
                if mode.startswith("no-"):
                    self.assertIn(note, output)
                else:
                    self.assertNotIn(note, output)
                self.assert_request_commit(before)

    def test_request_numbers_include_the_main_checkout_of_a_submodule(self):
        other = "tickets/261201-000001-other"
        for work in (WORK, other):
            self.ticket(work)
        self.commit("File two tickets")
        superproject = self.repo / "super"
        self.git("init", "-q", str(superproject))
        self.git("-C", str(superproject), "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(self.repo), "app")
        checkout = superproject / "app"
        self.git("-C", str(checkout), "config", "user.name", "PDH Test")
        self.git("-C", str(checkout), "config", "user.email", "pdh@example.invalid")
        self.git("-C", str(checkout), "config", "commit.gpgsign", "false")
        linked = superproject / "linked"
        self.git("-C", str(checkout), "worktree", "add", "-q", "--detach", str(linked))
        args = ("open", "質問", "--to", "browser-agent", "--ticket-dir")
        code, lines, output = self.request(*args, WORK, cwd=checkout)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q1 state=open ", lines[0])
        code, lines, output = self.request(*args, other, cwd=linked)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q2 state=open ", lines[0])
        code, lines, output = self.request("close", "Q1", "返事", "--ticket-dir", other, cwd=linked)
        self.assertEqual(code, FAILED, output)
        self.assertTrue(lines[0].endswith(" error=no-request"), output)

    def test_constraint_request_open_warns_when_main_checkout_cannot_be_located(self):
        """制約: Git ディレクトリと分離した main の作業ツリーは場所が分からなければ数えない。"""
        self.ticket()
        before = self.commit("File a ticket")
        self.git("init", "-q", "--separate-git-dir", str(self.repo / "git-data"))
        linked = self.repo / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        self.write(f"{WORK}/requests.md", "## Q1 open | browser-agent | x | main の依頼\n")
        args = ("open", "質問", "--to", "browser-agent", "--ticket-dir", WORK)
        scan_note = "note: ほかの作業ツリーの記録を数えられなかった"
        code, lines, output = self.request(*args, cwd=linked)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q1 state=open ", lines[0])
        self.assertIn(scan_note, output)
        self.assertEqual(self.git("-C", str(linked), "diff", "--name-only", before, "HEAD").splitlines(),
                         [f"{WORK}/progress.md", f"{WORK}/requests.md"])

        code, lines, output = self.request(*args)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q2 state=open ", lines[0])
        self.assertNotIn(scan_note, output)
        self.assert_request_commit(before)

    def test_constraint_request_numbers_can_be_reused_outside_visible_records(self):
        """制約: 消した worktree の依頼番号は再利用される。"""
        self.ticket()
        self.commit("File a ticket without requests")
        linked = self.repo / "linked"
        self.git("worktree", "add", "--detach", str(linked))
        args = ("open", "質問", "--to", "browser-agent", "--ticket-dir", WORK)
        code, lines, output = self.request(*args, cwd=linked)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q1 state=open ", lines[0])
        linked.rename(self.repo / "removed")
        self.assertIn("prunable", self.git("worktree", "list", "--porcelain"))
        code, lines, output = self.request(*args)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q1 state=open ", lines[0])

    def test_request_explicit_number_must_be_above_the_recorded_maximum(self):
        self.ticket()
        self.write(f"{WORK}/requests.md", "## Q1 open | browser-agent | x | 質問\n")
        self.write(f"{WORK}/progress.md", "- request | Q1 | open | browser-agent | 質問\n")
        self.write("tickets/done/old/requests.md", "## Q12 open | human | x | 以前の依頼\n")
        self.commit("Record the previous request")
        args = ("open", "質問", "--to", "browser-agent", "--ticket-dir", WORK)
        before = self.request_records()
        for number in ("Q12", "Q11", "Q007", "Q0", "20", "Qx", "Q13\nQ14"):
            with self.subTest(number=number):
                code, lines, output = self.request(*args, "--id", number)
                self.assertEqual(code, FAILED, output)
                self.assertTrue(lines[0].endswith(" error=bad-id"), output)
                self.assertTrue(lines[1].startswith("detail: "), output)
                self.assertEqual(self.request_records(), before)
        for flag, number in ((("--id", "Q13"), "Q13"), ((), "Q14")):
            code, lines, output = self.request(*args, *flag)
            self.assertEqual(code, 0, output)
            self.assertIn(f" id={number} state=open ", lines[0])

    def test_request_is_saved_when_the_clone_lock_cannot_open(self):
        self.ticket()
        before = self.commit("File a ticket")
        (self.repo / ".git/pdh-request.lock").mkdir()
        code, lines, output = self.request("open", "質問", "--to", "browser-agent", "--ticket-dir", WORK)
        self.assertEqual(code, 0, output)
        self.assertIn(" id=Q1 state=open ", lines[0])
        self.assertRegex(output, r"(?m)^note: .*同時に開くと番号が重なることがある$")
        self.assert_request_commit(before)

    def test_gate_reads_a_ticket_with_requests_as_before(self):
        self.build()
        self.request("open", "--file", "-", text=self.QUESTION)
        self.request("close", "Q1", "--file", "-", text=self.ANSWER)
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")

    def test_stop_hook_goes_by_the_recorded_request(self):
        self.build("product")
        # A request that the reply carries and the record does not: held, to have the number taken from the record.
        reason = self.stop(last_assistant_message=ASKED)
        self.assertIn("pdh.py request open", reason)
        self.asked()
        self.assertIsNone(self.stop(last_assistant_message=ASKED))
        # The record says that the human is asked and has not answered: there is nothing more to put before stopping.
        self.assertIsNone(self.stop())
        # A request to somebody who is not the human does not make it the human's turn.
        self.request("close", "Q1", "Q1=1")
        self.request("open", "一覧の先頭の時刻を返してください。", "--to", "browser-agent")
        self.assertIn("waiting=agent", self.stop())
        self.assertIsNone(self.stop(last_assistant_message='<request id="Q2" action="open" to="browser-agent">\nQ2. 時刻を返してください。\n</request>'))
        code, lines, output = self.request("update", "Q2", "最後の時刻を返してください。")
        self.assertEqual(code, 0, output)
        self.assertIsNone(self.stop(last_assistant_message="\n".join(lines[1:4])))
        self.request("open", "これで進めてよいですか。")
        code, _, output = self.request("cancel", "Q3", "確認が済んだため。")
        self.assertEqual(code, 0, output)
        reason = self.stop(last_assistant_message='<request id="Q3" action="open">\nQ3. これで進めてよいですか。\n</request>')
        self.assertIn("pdh.py request open", reason or "")


class ApprovalRequestTest(Fixture):
    LIMITS = "## 合意のあとに known-limits に足した行"
    FACTS = "## 機械で確かめたこと"

    def assert_mark(self, result, mark, number="Q1"):
        code, lines, output = result
        self.assertEqual(code, 0, output)
        record = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        sha = r"@[0-9a-f]{40}(?:[0-9a-f]{24})?" if mark in ("human-agreement", "approval") else ""
        self.assertRegex(record, rf"(?m)^## {number} open \| human \| [^#|]+#{mark}{sha} \| ")
        self.assertEqual(lines[0], f"pdh-request: ticket={NAME} id={number} state=open to=human for={mark}", output)

    def open_with_fault(self, fault):
        # Run the real request command with control over the failure and release of the lock.
        script = f"""
import fcntl
import os
import subprocess
import sys
from threading import Event, Thread
import time
from unittest.mock import patch
sys.path.insert(0, "pdh/scripts")
import pdh
import pdh_request
import pdh_status
work = {WORK!r}
fault = {fault!r}
pdh_request.TURN_LOCK_WAIT = 0.2 if fault.endswith("timeout") or fault == "child-contender" else 5
if fault.startswith("parent") or fault == "late-timeout":
    lock = os.open(work, os.O_RDONLY)
    flock = fcntl.flock
    waiting = Event()
    if fault != "late-timeout":
        flock(lock, fcntl.LOCK_EX)
    def contend(fd, operation):
        if os.path.samestat(os.fstat(fd), os.fstat(lock)):
            if fault == "late-timeout" and operation == (fcntl.LOCK_EX | fcntl.LOCK_NB):
                flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if operation == fcntl.LOCK_EX:
                waiting.set()
        return flock(fd, operation)
    fcntl.flock = contend
    if fault == "parent":
        def release_after_wait_starts():
            if waiting.wait(30):
                time.sleep(0.05)
                flock(lock, fcntl.LOCK_UN)
                print("released the lock after the request started waiting", file=sys.stderr)
        Thread(target=release_after_wait_starts).start()
elif fault.startswith("child"):
    # Try to take the lock when ready starts, where the preflight used to release it.
    ready = pdh.ready
    attempts = 0
    def collide(work, *args, **kwargs):
        global attempts
        attempts += 1
        if fault != "child" or attempts <= 2:
            contender = subprocess.check_output(
                [sys.executable, "-c", {CONTEND_FOR_VALIDATION_LOCK!r}, work], text=True, timeout=5)
            assert contender.strip() == "contender blocked", contender
            print("competing validation could not take the lock", file=sys.__stderr__)
        return ready(work, *args, **kwargs)
    pdh.ready = collide
if fault == "exception":
    with patch.object(pdh_status, "judge", side_effect=RuntimeError("試験で発生させた例外")):
        raise SystemExit(pdh_request.main(["open", "この版を閉じてよいですか。"]))
raise SystemExit(pdh_request.main(["open", "--to", "human", "この版を閉じてよいですか。"]))
"""
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=self.repo,
                                capture_output=True, text=True, timeout=35)
        return result.returncode, result.stdout.splitlines(), result.stdout + result.stderr

    def test_approval_request_keeps_the_lock_through_child_validation(self):
        self.build("approval")
        result = self.open_with_fault("child-contender")
        self.assert_mark(result, "approval")
        self.assertIn("competing validation could not take the lock", result[2])
        self.assert_approval_turn("status")

    def test_approval_request_retries_both_validation_lock_races(self):
        self.build("approval")
        self.assert_approval_turn("status")
        result = self.open_with_fault("parent")
        self.assert_mark(result, "approval")
        self.assertIn("released the lock after the request started waiting", result[2])
        self.assertEqual(self.request("cancel", "Q1", "もう一方の経路を試す")[0], 0)
        result = self.open_with_fault("child")
        self.assert_mark(result, "approval", "Q2")
        self.assertIn("competing validation could not take the lock", result[2])
        self.assert_approval_turn("status")

    def test_approval_request_explains_failed_judgment_and_commits_question(self):
        self.build("approval")
        for index, (fault, detail) in enumerate((
                ("parent-timeout", "lock が 0.2 秒以内に空かなかった"),
                ("late-timeout", "lock が 0.2 秒以内に空かなかった"),
                ("exception", "試験で発生させた例外")), start=1):
            with self.subTest(fault=fault):
                before = self.git("rev-parse", "HEAD")
                result = self.open_with_fault(fault)
                self.assertEqual(result[0], 0, result[2])
                self.assertEqual(set(self.git("diff", "--name-only", before, "HEAD").splitlines()),
                                 {f"{WORK}/requests.md", f"{WORK}/progress.md"})
                note = next((line for line in result[1] if "番を判定できなかった" in line), "")
                for phrase in ("note: ", detail, "pdh.py status", f"pdh.py request cancel Q{index}", "開き直す"):
                    self.assertIn(phrase, note, result[2])
                self.assert_mark(result, "question", f"Q{index}")

    def test_open_reports_the_stored_mark_only_for_human_recipients(self):
        self.build("agreement")
        self.assert_mark(self.request("open", "合意してください。"), "human-agreement")
        self.write(f"{WORK}/progress.md", f"- first-agreement | {self.agreed} | Q1=1 合意\n", append=True)
        self.commit("Record the agreement")
        self.assert_mark(self.request("open", "--to", "human", "作業中の質問です。"), "question", "Q2")
        code, lines, output = self.request("open", "--to", "browser-agent", "表示を確認してください。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q3 state=open to=browser-agent"), output)

    def assert_approval_turn(self, command):
        result = self.pdh(command)
        self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
        self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-close-ticket .*waiting=human")
        return result.stdout

    def approval_body(self, number="Q1"):
        code, lines, output = self.request("open", "この版を閉じてよいですか。")
        self.assertEqual(code, 0, output)
        tag = f'<request id="{number}" action="open">'
        body = lines[lines.index(tag) + 1:lines.index("</request>")]
        self.assertEqual(body[0], f"{number}. この版を閉じてよいですか。")
        stored = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        saved_body = [body[0].removeprefix(f"{number}. "), *body[1:]]
        self.assertIn("\n" + "\n".join("    " + line for line in saved_body) + "\n\n", stored)
        return body

    def observe_current_product(self):
        revision = self.git("rev-parse", "HEAD")
        self.evidence((), revision)
        self.commit("Observe the product")
        passed = self.git("rev-parse", "HEAD")
        self.write(f"{WORK}/suite-pass", passed + "\n")
        self.write(f"{WORK}/progress.md", "- 全体試験を通したあとに記録を追記\n", append=True)
        return passed, self.commit("Record the suite and update progress")

    def test_approval_appends_only_added_nonblank_known_limits_lines_verbatim(self):
        self.write("docs/known-limits.md", "# 現在の制約\n- 残る行\n- 書き換える前の行\n- 消す行\n")
        self.write("pdh/scripts/pdh-prose.txt", "docs/known-limits.md\ndocs/other-known-limits.md\n  # docs/ignored-known-limits.md\n")
        self.commit("Prepare the known-limits documents")
        self.build("approval")
        changed = ["- 書き換えた行", "  - 足した行の {Q}  はそのまま", "++ plus signs in the document"]
        self.write("docs/known-limits.md", "# 現在の制約\n- 残る行\n" + "\n \t\n".join(changed) + "\n")
        other = "- もう一つの文書に足した行"
        self.write("docs/other-known-limits.md", other + "\n")
        self.write("docs/ignored-known-limits.md", "- 対象外の文書\n")
        self.commit("Change the limits after agreement")
        self.observe_current_product()
        needs = self.assert_approval_turn("status").splitlines()
        body = self.approval_body()
        self.assertEqual(body[1:3], ["", self.LIMITS], body)
        self.assertIn("閉じてよいと答えると", body[3])
        self.assertIn("制約を受け入れたことになります", body[3])
        self.assertIn(self.FACTS, body)
        self.assertEqual(body[4:body.index(self.FACTS)], [*changed, other, ""])
        for line in [*changed, other]:
            self.assertIn(f"needs: {line}", needs)

    def test_approval_displays_relative_known_limits_links_as_repo_paths(self):
        other_doc = "guide/日本語 known-limits.md"
        self.write("pdh/scripts/pdh-prose.txt", f"docs/known-limits.md\n{other_doc}\n")
        self.commit("List both known-limits documents")
        self.build("approval")
        examples = [
            ("  - [手順](../INSTALL.md#stop-hook)  を参照。", "  - 手順（INSTALL.md#stop-hook）  を参照。"),
            ("- [節](#heading) と ![図](img/a.png)", "- 節（docs/known-limits.md#heading） と !図（docs/img/a.png）"),
            ("- [](x.md) と [外](../../a) と [同じ](./b/../c.md)", "- （docs/x.md） と 外（../a） と 同じ（docs/c.md）"),
            ("- `[a](b.md)` [w](https://example.com) [s](//host/x) [r](/INSTALL.md)",
             "- `[a](b.md)` [w](https://example.com) [s](//host/x) [r](/INSTALL.md)"),
            ("- [独自](a1+.-:file) [空白](a b) [空の宛先]() [分割](x#part#two) `[先](a`b)",
             "- [独自](a1+.-:file) [空白](a b) [空の宛先]() 分割（docs/x#part#two） `[先](a`b)"),
            ("- 閉じていない ` [先](a.md)", "- 閉じていない ` 先（docs/a.md）"),
            ("- [対象外](a`b) [a](b.md)` と [`表示`](ok.md) と [先](a`b)",
             "- [対象外](a`b) [a](b.md)` と `表示`（docs/ok.md） と 先（docs/a`b）"),
            ("- [`a[0]`](../INSTALL.md)", "- `a[0]`（INSTALL.md）"),
            ("- [手順]`注`(../INSTALL.md)", "- 手順（INSTALL.md）"),
            ("- [a](b`x`c.md)", "- a（docs/bc.md）"),
            ("- [dir](sub/)", "- dir（docs/sub/）"),
            ("- リンクの無い行", "- リンクの無い行"),
        ]
        self.write("docs/known-limits.md", "\n".join(line for line, _ in examples) + "\n", append=True)
        self.write(other_doc, "- [別の文書](./a.md) と [節](#heading)\n")
        self.commit("Add limits with links after agreement")
        self.observe_current_product()
        expected = [converted for _, converted in examples]
        expected.append(f"- 別の文書（guide/a.md） と 節（{other_doc}#heading）")
        sections = {}
        for command in ("status", "next"):
            shown = self.assert_approval_turn(command).splitlines()
            start = shown.index(f"needs: {self.LIMITS}") + 2
            end = shown.index(f"needs: {self.FACTS}")
            self.assertTrue(all(line.startswith("needs: ") for line in shown[start:end]), shown)
            sections[command] = [line.removeprefix("needs: ") for line in shown[start:end]]
        body = self.approval_body()
        sections["request open"] = body[body.index(self.LIMITS) + 2:body.index(self.FACTS)]
        for command, lines in sections.items():
            with self.subTest(command=command):
                self.assertEqual(lines, [*expected, ""])
            for line in lines:
                with self.subTest(command=command, line=line):
                    targets = re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", line))
                    self.assertEqual(
                        [target for target in targets
                         if not (target.startswith("/") or re.match(r"^[a-z][a-z0-9+.-]*:", target))],
                        [],
                    )

    def test_approval_known_limits_exclude_lines_from_the_merged_base(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "feature/known-limits")
        self.build("approval")
        self.git("checkout", "-q", "main")
        self.write("docs/known-limits.md", "- ベースで受け入れた制約\n", append=True)
        self.commit("Record a limit accepted by another ticket")
        self.git("checkout", "-q", "feature/known-limits")
        self.git("merge", "--no-edit", "main")
        ticket_limit = "- このチケットで足した制約"
        self.write("docs/known-limits.md", ticket_limit + "\n", append=True)
        self.commit("Record this ticket's limit")
        self.observe_current_product()

        objects = self.git("count-objects", "-v")
        status = self.assert_approval_turn("status")
        self.assertEqual(self.git("count-objects", "-v"), objects)
        needs = [line.removeprefix("needs: ") for line in status.splitlines() if line.startswith("needs: ")]
        body = self.approval_body()
        for source, lines in (("status", needs), ("request open", body)):
            with self.subTest(source=source):
                self.assertEqual(lines[lines.index(self.LIMITS) + 2:lines.index(self.FACTS)], [ticket_limit, ""])

    def assert_no_added_limits(self):
        body = self.approval_body()
        self.assertIn(self.LIMITS, body)
        self.assertIn(self.FACTS, body)
        self.assertIn("合意のあとに足した行はありません。", body[body.index(self.LIMITS):body.index(self.FACTS)])

    def test_approval_says_when_known_limits_has_no_added_lines(self):
        self.build("approval")
        self.assert_no_added_limits()

    def test_approval_says_when_no_known_limits_document_is_listed(self):
        self.write("pdh/scripts/pdh-prose.txt", "# docs/known-limits.md\n")
        self.commit("Unlist the known-limits document")
        self.build("approval")
        self.write("docs/known-limits.md", "- 一覧にない文書に足した行\n", append=True)
        self.commit("Change the unlisted document")
        self.observe_current_product()
        self.assert_no_added_limits()

    def test_approval_appends_four_facts_with_full_agreement_and_suite_revisions(self):
        self.build("approval")
        reworded = "利用者が結果を一覧で確認できる"
        self.write(f"{WORK}/scope.md", f"- {reworded}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {reworded} | 一覧の画面 | 表示できる\n", append=True)
        revised = self.commit("Revise the wording")
        self.write(f"{WORK}/progress.md",
                   f"- re-agreement | {self.agreed} | {revised} | 文言の誤り | 今のまま | 直す | Q2=1 直す\n", append=True)
        observed = self.commit("Record the re-agreement")
        self.evidence((), observed)
        evidence = self.repo / WORK / "evidence.md"
        self.write(f"{WORK}/evidence.md", evidence.read_text(encoding="utf-8").replace(CRITERION, reworded))
        suite = self.commit("Record the observations of the revised scope")
        self.write(f"{WORK}/suite-pass", suite + "\n")
        self.write(f"{WORK}/progress.md", "- 全体試験を通したあとに記録を追記\n", append=True)
        head = self.commit("Record the suite and update progress")
        changed = [f"{WORK}/progress.md", f"{WORK}/suite-pass"]
        self.assert_approval_turn("status")
        body = self.approval_body()
        self.assertIn(self.FACTS, body)
        self.assertIn(self.LIMITS, body)
        self.assertLess(body.index(self.LIMITS), body.index(self.FACTS))
        source, versions, suite_fact, ready, unchecked = body[body.index(self.FACTS) + 1:]
        self.assertIn("request open` が記録から書いた", source)
        self.assertIn(f"候補版 `{head}`。初回合意の版 `{self.agreed}`。再合意で改訂した版 `{revised}`", versions)
        self.assertIn(f"`suite-pass`）`{suite}`", suite_fact)
        self.assertEqual(re.findall(r"`([^`]+)`", suite_fact), ["suite-pass", suite, *changed])
        self.assertIn("`pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）", ready)
        self.assertIn("AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうか", unchecked)

    def build_approval_with_prose(self, document, *listed_paths):
        self.write(document, "# 設計\n")
        self.write("pdh/scripts/pdh-prose.txt", "\n".join((document, *listed_paths)) + "\n", append=True)
        self.commit("Register the prose paths before the suite")
        self.build("approval")
        return (self.repo / WORK / "suite-pass").read_text(encoding="utf-8").strip()

    def assert_approval_changed_files(self, suite, *documents):
        outputs = {command: self.assert_approval_turn(command).splitlines() for command in ("status", "next")}
        body = self.approval_body()
        files = "、".join(f"`{path}`" for path in (*documents, f"{WORK}/suite-pass"))
        fact = f"- 全体試験を通した版（`suite-pass`）`{suite}`。その版から候補版までに変わったファイルは {files}。"
        self.assertIn(fact, body[body.index(self.FACTS) + 1:])
        for command, lines in outputs.items():
            with self.subTest(command=command):
                self.assertIn(f"needs: {fact}", lines)

    def test_approval_lists_a_changed_japanese_filename_verbatim(self):
        self.git("config", "core.quotePath", "true")
        document = "docs/設計.md"
        suite = self.build_approval_with_prose(document)
        self.write(document, "- 全体試験のあとに追記\n", append=True)
        self.commit("Edit the document after the suite")
        self.assert_approval_changed_files(suite, document)

    def test_approval_lists_both_paths_of_a_file_renamed_after_the_suite(self):
        self.git("config", "diff.renames", "true")
        original, renamed = "docs/design.md", "docs/architecture.md"
        suite = self.build_approval_with_prose(original, renamed)
        self.git("mv", original, renamed)
        self.commit("Rename the document after the suite")
        self.assert_approval_changed_files(suite, renamed, original)

    def assert_approval_guidance(self):
        self.build("approval")
        outputs = [self.assert_approval_turn(command) for command in ("status", "next")]
        guidance = (
            "request open` が完了承認の依頼の本文の最後に下の2つの節を足す",
            "本文には2つの節を写さず、閉じてよいかを聞く文には候補版を示す",
            "request open` が返した本文を2つの節ごと人に見せる",
        )
        for output in outputs:
            for phrase in guidance:
                self.assertTrue(any(phrase in line for line in output.splitlines() if line.startswith("needs: ")), output)
        body = self.approval_body()
        self.assertIn(self.LIMITS, body)
        sections = body[body.index(self.LIMITS):]
        self.assertNotIn("再合意で改訂", "\n".join(sections))
        for output in outputs:
            self.assertIn("\n".join(f"needs: {line}" for line in sections) + "\n", output)

    def test_status_and_next_offer_the_same_sections_and_approval_guidance(self):
        self.assert_approval_guidance()

    def test_custom_report_prompt_keeps_the_sections_and_approval_guidance(self):
        self.write(".pdh-config.json", json.dumps({"prompts": {"report": ["独自の報告文"]}}))
        self.commit("Configure the report prompt")
        self.assert_approval_guidance()

    def test_status_and_next_ask_to_separate_the_requesters_words_from_pm_interpretation(self):
        self.build("agreement")
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                self.assertEqual(result.returncode, HUMAN, result.stdout + result.stderr)
                self.assertRegex(result.stdout.splitlines()[0], r"step=PDH-agree-scope .*waiting=human")
                self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("needs: 合意の依頼では、")],
                                 [AGREEMENT_GUIDANCE], result.stdout)
                self.assertNotIn(REAGREEMENT_PREFIX, result.stdout)


class NextTest(Fixture):
    """What `pdh.py next` starts at each step and where it stops. The two CLIs are stand-ins."""

    def setUp(self):
        super().setUp()
        self.fake = self.repo.parent / f"{self.repo.name}-fake"
        (self.fake / "bin").mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.fake, ignore_errors=True)
        for name, body in (("claude", CLAUDE), ("codex", CODEX)):
            (self.fake / "bin" / name).write_text(body, encoding="utf-8")
            (self.fake / "bin" / name).chmod(0o755)
        self.addCleanup(self.stop_workers)

    def test_ticket_deliverables_reach_verification(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n")
        self.commit("Configure the base branch")
        self.git("checkout", "-qb", "feature")
        self.build("product", "evidence", "suite", "approval")
        self.git("checkout", "-q", "main")
        self.write("app.txt", "other ticket\n")
        self.commit("Change the product on the base")
        self.git("checkout", "-q", "feature")
        self.git("merge", "--no-edit", "main")
        self.expect("PDH-implement-change", "agent", AGENT, "製品の差分")

        self.write(f"{WORK}/report.md", "Audit findings\n")
        self.commit("Write the audit report")
        self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)
        self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=needs-pm next=write-record")

    def test_prose_only_ticket_reaches_verification(self):
        self.build("product", "evidence", "suite", "approval")
        self.write("docs/known-limits.md", "- 確認済みの制約\n", append=True)
        self.commit("Document a limit")
        with self.subTest(command="status"):
            self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)
        with self.subTest(command="next"):
            self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=needs-pm next=write-record")

    def test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate(self):
        self.install_coverage_check()
        self.build("product", "evidence", "suite", "approval")
        attachment = f"{WORK}/demo/record.ts"
        self.write("docs/known-limits.md", "- 確認済みの制約\n", append=True)
        self.write(attachment, "// Initial notes\n")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        self.commit("Document a limit and add ticket notes")
        with self.subTest(change="prose and attachment"):
            self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)

        def record_candidate():
            observed = self.git("rev-parse", "HEAD")
            self.coverage("observe", "list", "一覧に結果が表示された")
            self.coverage("bind")
            self.evidence((), observed)
            self.write(f"{WORK}/suite-pass", observed + "\n")
            self.write(f"{WORK}/progress.md", f"- approval | {observed} | Q2=1 閉じてよい\n", append=True)
            self.commit("Record observations, reviews, suite, and approval")
            self.expect("PDH-close-ticket", "agent", AGENT, "なし")
            return observed

        observed = record_candidate()
        self.write(attachment, "// Revised notes\n")
        revised = self.commit("Change only the ticket attachment")
        difference = f": {attachment!r}"
        self.expect("PDH-verify-behavior", "agent", AGENT, difference)
        self.assertIn(difference, self.coverage("verify", self.agreed, ok=False))
        self.assertIn(difference, self.coverage("bind", ok=False))

        # Leave each earlier record current so status reaches the next stale one.
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.coverage("bind")
        for stale, step in (("counterexample", "PDH-review-counterexample"), ("diff-review", "PDH-review-change")):
            self.evidence((), revised)
            path = self.repo / WORK / "evidence.md"
            path.write_text(path.read_text().replace(f"## {stale}\n- ok | {revised}", f"## {stale}\n- ok | {observed}"))
            self.commit(f"Refresh records except {stale}")
            self.expect(step, "agent", AGENT, difference)
        self.evidence((), revised)
        self.commit("Refresh the reviews")
        self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
        self.write(f"{WORK}/suite-pass", revised + "\n")
        self.commit("Refresh the suite")
        self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")

        self.write("app.txt", "after\n")
        self.commit("Change another product file too")
        record_candidate()
        results = self.repo / WORK / "coverage-results.json"
        original = results.read_bytes()
        self.write(attachment, "// Notes for the changed product\n")
        revised = self.commit("Change only the attachment of a mixed ticket")
        self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
        self.coverage("verify", self.agreed)
        self.coverage("bind")
        self.assertEqual(results.read_bytes(), original)
        self.write(f"{WORK}/suite-pass", revised + "\n")
        self.commit("Refresh the suite for the mixed ticket")
        self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

    def test_ticket_deliverables_follow_review_and_close(self):
        self.install_coverage_check()
        self.build("product", "evidence", "review", "counterexample", "suite", "approval")
        report = f"{WORK}/report.md"
        self.write(report, "Initial findings\n")
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        revision = self.commit("Write the report and map its check")

        def record_coverage():
            self.coverage("observe", "list", "一覧に結果が表示された")
            self.coverage("bind")
            self.commit("Record report coverage")

        record_coverage()
        self.evidence(("review", "counterexample"), revision)
        self.commit("Report the first observations")
        wait = "python3 pdh/scripts/pdh.py worker wait"
        started = "did=started-worker waiting=worker next="
        output = self.advance(WORKER, f"step=PDH-review-counterexample {started}{wait} review-1")
        self.assertIn(f"{wait} suite-1 ", output)
        for name in ("review-1", "review-2"):
            prompt = self.receive(name)
            self.assertIn(f"+++ b/{report}\n", prompt)
            self.assertIn("+Initial findings\n", prompt)
        self.receive_passing_suite("suite-1")
        self.evidence((), revision)
        self.commit("Record both reviews and the suite")
        approved = self.git("rev-parse", "HEAD")
        self.write(f"{WORK}/progress.md", f"- approval | {approved} | Q2=1 閉じてよい\n", append=True)
        self.commit("Record approval")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

        evidence_path = f"{WORK}/evidence.md"
        for fix in range(1, 4):
            self.write(report, f"Revision {fix}\n")
            fixed = self.commit("Revise only the report")
            if fix == 1:
                self.expect("PDH-verify-behavior", "agent", AGENT, f": {report!r}")
            record_coverage()
            self.evidence((), fixed)
            if fix == 1:
                fresh = (self.repo / evidence_path).read_text(encoding="utf-8")
                stale_diff = fresh.replace(f"## diff-review\n- ok | {fixed}", f"## diff-review\n- ok | {revision}")
                stale_reviews = stale_diff.replace(
                    f"## counterexample\n- ok | {fixed}", f"## counterexample\n- ok | {revision}")
                self.write(evidence_path, stale_reviews)
                self.commit("Refresh observations while leaving both review lines stale")
                self.expect("PDH-review-counterexample", "agent", AGENT, f": {report!r}")
                self.write(evidence_path, stale_diff)
                self.commit("Refresh only the counterexample")
                self.expect("PDH-review-change", "agent", AGENT, f": {report!r}")
                self.write(evidence_path, fresh)

            self.write(f"{WORK}/suite-pass", fixed + "\n")
            self.commit("Pin current suite and review records before the reader runs")
            if fix == 3:
                self.expect("PDH-review-change", "human", HUMAN, "修正の差分を 2 回読ませた")
                self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human")
                self.assertEqual(len(self.workers()), 4)
                break
            if fix == 1:
                self.expect("PDH-review-change", "agent", AGENT, "今の製品を読んだ読み手の記録が無い")
                ready = self.pdh("ready", WORK, self.agreed)
                self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
                self.assertIn("今の製品を読んだ読み手の記録が無い", ready.stderr)
            name = f"review-{fix + 2}"
            self.advance(WORKER, f"step=PDH-review-change {started}{wait} {name}")
            self.assertIn(f"+Revision {fix}\n", self.receive(name))
            self.assertEqual(self.workers()[-1]["kind"], "diff-fix")

    def test_prose_only_ticket_refreshes_records_and_reaches_close(self):
        self.install_coverage_check()
        self.build("product", "evidence", "review", "counterexample", "suite", "approval")
        document = "docs/known-limits.md"
        self.write(document, "- 確認済みの制約\n", append=True)
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        revision = self.commit("Document a limit and map its check")

        def record_coverage():
            self.coverage("observe", "list", "一覧に結果が表示された")
            self.coverage("bind")
            self.commit("Record coverage")

        def check_ready(code, reason=""):
            ready = self.pdh("ready", WORK, self.agreed)
            self.assertEqual(ready.returncode, code, ready.stdout + ready.stderr)
            if reason:
                self.assertIn(reason, ready.stderr)

        record_coverage()
        self.evidence(("review", "counterexample"), revision)
        self.commit("Record the first observations")
        self.expect("PDH-review-counterexample", "agent", AGENT, "counterexample")
        wait = "python3 pdh/scripts/pdh.py worker wait"
        started = "did=started-worker waiting=worker next="
        output = self.advance(WORKER, f"step=PDH-review-counterexample {started}{wait} review-1")
        self.assertIn(f"{wait} suite-1 ", output)
        for name in ("review-1", "review-2"):
            prompt = self.receive(name)
            self.assertIn(f"+++ b/{document}\n", prompt)
            self.assertIn("+- 確認済みの制約\n", prompt)
        self.receive_passing_suite("suite-1")
        original_suite = (self.repo / WORK / "suite-pass").read_text()
        self.evidence((), revision)
        approved = self.commit("Record both reviews and the suite")
        self.write(f"{WORK}/progress.md", f"- approval | {approved} | Q2=1 閉じてよい\n", append=True)
        self.commit("Approve the documented limit")
        self.expect("PDH-close-ticket", "agent", AGENT, "なし")
        check_ready(0)

        difference = f": {document!r}"
        for fix in range(1, 4):
            self.write(document, f"- 制約の修正 {fix}\n", append=True)
            fixed = self.commit("Revise only the document")
            if fix == 1:
                self.expect("PDH-verify-behavior", "agent", AGENT, difference)
                self.assertIn(difference, self.coverage("verify", self.agreed, ok=False))
                self.assertIn(difference, self.coverage("bind", ok=False))
                record_coverage()
                check_ready(1, difference)  # The suite still names the old document.
                self.write(f"{WORK}/suite-pass", fixed + "\n")
                self.commit("Refresh only the suite")
                check_ready(1, difference)  # The AC evidence still names the old document.
                self.evidence((), fixed)
                path = self.repo / WORK / "evidence.md"
                fresh = path.read_text()
                stale_diff = fresh.replace(f"## diff-review\n- ok | {fixed}", f"## diff-review\n- ok | {revision}")
                path.write_text(stale_diff.replace(f"## counterexample\n- ok | {fixed}",
                                                   f"## counterexample\n- ok | {revision}"))
                self.commit("Refresh AC evidence")
                self.expect("PDH-review-counterexample", "agent", AGENT, difference)
                check_ready(1, difference)
                path.write_text(stale_diff)
                self.commit("Refresh the counterexample")
                self.expect("PDH-review-change", "agent", AGENT, difference)
                check_ready(1, difference)
            else:
                record_coverage()
            self.evidence((), fixed)
            self.commit("Record reviews for the revised document")
            if fix == 3:
                self.expect("PDH-review-change", "human", HUMAN, "修正の差分を 2 回読ませた")
                self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human")
                break
            if fix == 2:
                self.write(f"{WORK}/suite-pass", fixed + "\n")
                self.commit("Record the suite for the second revision")
            self.expect("PDH-review-change", "agent", AGENT, "今の製品を読んだ読み手の記録が無い")
            name = f"review-{fix + 2}"
            self.advance(WORKER, f"step=PDH-review-change {started}{wait} {name}")
            self.assertIn(f"+- 制約の修正 {fix}\n", self.receive(name))
            self.assertEqual(self.workers()[-1]["kind"], "diff-fix")
            if fix == 1:
                self.write(f"{WORK}/suite-pass", original_suite)
                self.commit("Use the earlier suite result with current reviews")
                self.expect("PDH-check-readiness", "agent", AGENT, "suite-pass")
                check_ready(1, difference)
                self.write(f"{WORK}/suite-pass", fixed + "\n")
                self.commit("Restore the suite for the revised document")
                self.expect("PDH-close-ticket", "human", HUMAN, "今の版への完了の承認")
                check_ready(1, "承認")
                self.write(f"{WORK}/progress.md", f"- approval | {fixed} | Q3=1 閉じてよい\n", append=True)
                self.commit("Approve the revised document")
                self.expect("PDH-close-ticket", "agent", AGENT, "なし")
                check_ready(0)

    def test_next_and_new_implementer_give_the_test_placement_guidance(self):
        guidance = (
            "既存試験で拾える違反なら追加0件。漏れを拾える最も軽い層で既存試験を広げるか代表例を一つ足す。"
            "他の層や条件へは、そこでしか起きない失敗があるときだけ広げる。遅い試験の常設前に時間を測り、軽い試験で拾えない失敗を示す。"
            "ticket test は今回の AC や反例の実機操作・計測・故障再現に使う。"
        )
        self.build("product", "evidence", "review-verdict", "approval")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request)
        prompt = self.receive("implement-1")
        with self.subTest(output="implementer prompt"):
            self.assertIn(guidance + "チケットの `tests/`", prompt.splitlines()[0])

        self.write("app.txt", "sorted\n")
        revision = self.commit("Implement sorting")
        self.evidence(("evidence", "review-verdict"), revision)
        _, lines, output = self.next()
        with self.subTest(output="next evidence guidance"):
            placement, = [line for line in lines if line.startswith("needs: 今回だけの試験")]
            self.assertIn(f"`{WORK}/tests/test-ticket-local.sh`", placement)
            self.assertIn(guidance, placement)
            self.assertNotIn("close 後も守る振る舞いは製品の通常スイートに置く", output)

        self.evidence(("review-verdict",), revision)
        _, lines, output = self.status()
        with self.subTest(output="status diff-review guidance"):
            instruction, = [line for line in lines if line.startswith("needs: (1)・(2)")]
            self.assertIn("直す前の版で落ちて直したあとの版で通る試験を足す。"
                          + guidance + f"チケットの `{WORK}/tests/`", instruction)

    def environment(self, mode="ok", **extra):
        # `next` does not wait here for a worker that may have ended at once; the tests of that ask for the wait.
        environment = {"PDH_NEXT_EARLY_SECONDS": "0", "PDH_WORKER": "",  # this suite may itself be run by a worker
                       "PATH": f"{self.fake / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_DIR": str(self.fake),
                       "FAKE_MODE": mode, "FAKE_SESSION": "", "CLAUDECODE": "1", "CODEX_THREAD_ID": "",
                       "PDH_PM_ENGINE": "", **extra}
        return environment

    def next(self, *args, mode="ok", **extra):
        result = self.pdh("next", *args, env=self.environment(mode, **extra))
        return result.returncode, result.stdout.splitlines(), result.stdout + result.stderr

    def advance(self, code, first, *args, **options):
        returncode, lines, output = self.next(*args, **options)
        self.assertEqual(lines[0], f"pdh-next: ticket={NAME} {first}", output)
        self.assertEqual(returncode, code, output)
        self.assertTrue(any("ステップが済んだとは言わない" in line for line in lines if line.startswith("note: ")), output)
        self.assert_goal(output)
        return output

    def workers(self, record=f"{WORK}/workers.json"):
        path = self.repo / record
        return json.loads(path.read_text(encoding="utf-8"))["workers"] if path.exists() else []

    def ended(self, name, record=f"{WORK}/workers.json"):
        """Let the worker end, without anybody receiving its result."""
        run = self.repo / next(worker["dir"] for worker in self.workers(record) if worker["name"] == name)
        deadline = time.monotonic() + 30
        while not (run / "rc.txt").exists():
            self.assertLess(time.monotonic(), deadline, f"{name} did not end")
            time.sleep(0.05)
        return run

    def receive(self, name):
        """Let the worker end and have `worker wait` record how it ended."""
        run = self.ended(name)
        waited = self.pdh("worker", "wait", name, "--seconds", "0", env=self.environment())
        self.assertEqual(waited.returncode, 0, waited.stdout + waited.stderr)
        return (run / "prompt.md").read_text(encoding="utf-8")

    def assert_reader_checkout(self, name):
        self.ended(name)
        files = (self.fake / "ticket.files").read_text(encoding="utf-8").splitlines()
        self.assertEqual((self.fake / "ticket.matches").read_bytes(), b"")
        self.assertCountEqual(files, [f"{WORK}/scope.md", f"{WORK}/tests/sample.txt"])

    def stop_workers(self):
        stop_unended_workers(self.repo)

    def assert_copy_block(self, step, *guidance, next_options=()):
        private = f"{self.git('rev-parse', '--absolute-git-dir')}/pdh-workers/workers.json"
        workers = self.workers(), self.workers(private)
        commands = [("status",), ("next",)]
        if next_options:
            commands.append(("next", *next_options))
        results = [self.pdh(*command, env=self.environment()) for command in commands]
        self.assertEqual((self.workers(), self.workers(private)), workers,
                         "\n".join(result.stdout for result in results))
        for result in results:
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, AGENT, output)
            self.assertIn(f"step={step} ", output.splitlines()[0])
            self.assertIn("waiting=agent", output.splitlines()[0])
            self.assertIn(".env.local", output)
            for text in guidance:
                self.assertIn(text, output)
            for line in output.splitlines():
                if any(text in line for text in ("製品の変更を commit していない",
                                                  "uncommitted paths must be committed before validation")):
                    self.assertNotIn(".env.local", line)

    def test_uncommitted_copy_blocks_status_and_next_at_each_step(self):
        initial = self.git("rev-parse", "HEAD")
        for omitted, step in (
                ("agreement", "PDH-agree-scope"),
                ("checklist", "PDH-plan-tests"),
                ("product", "PDH-implement-change"),
                ("suite", "PDH-check-readiness"),
                ("approval", "PDH-close-ticket")):
            with self.subTest(step=step):
                self.git("reset", "--hard", initial)
                (self.repo / "current-ticket").unlink(missing_ok=True)
                self.write(".ticket-config.yaml", "worktree_copy_files:\n  - .env.local\n")
                self.commit("Configure copied files")
                self.build(omitted)
                request = f"{WORK}/tmp/request.md"
                self.write(request, "一覧の並び順を直す。\n")
                options = {"agreement": ("--alternatives", request), "product": ("--request", request)}
                copy = self.repo / ".env.local"
                copy.touch()
                try:
                    self.assert_copy_block(step, "commit しない", ".git/info/exclude", "Git に無視させる",
                                           next_options=options.get(omitted, ()))
                finally:
                    copy.unlink()

    def test_staged_copy_stays_blocked_until_removed_from_the_index(self):
        self.write(".ticket-config.yml", "worktree_copy_files: [./.env.local]\n")
        self.commit("Configure copied files")
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        self.next("--request", request)
        self.receive("implement-1")
        self.write("app.txt", "uncommitted product change\n")
        (self.repo / ".env.local").touch()
        self.git("add", ".env.local")
        self.write(".git/info/exclude", "/.env.local\n", append=True)
        self.assert_copy_block("PDH-implement-change", "index から外す", "製品の変更を commit していない")
        self.git("restore", "--staged", ".env.local")
        result = self.pdh("status", env=self.environment())
        self.assertNotIn(".env.local", result.stdout)
        self.assertIn("needs-request", self.next()[2])

    def test_copy_added_while_the_suite_runs_blocks_next_before_receipt(self):
        self.write(".ticket-config.yaml", "worktree_copy_files: [.env.local]\n")
        self.commit("Configure copied files")
        self.build("suite", "approval")
        self.start_suite("suite-1")
        self.ended("suite-1", ".git/pdh-workers/workers.json")
        (self.repo / ".env.local").touch()
        self.assert_copy_block("PDH-check-readiness", "commit しない")
        self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_committed_copy_blocks_status_and_next_even_after_removal(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\nworktree_copy_files: [.env.local]\n")
        self.commit("Configure copied files")
        self.build("product")
        self.git("switch", "-qc", "feature")
        (self.repo / ".env.local").touch()
        added = self.commit("Add empty copied file")
        guidance = (added, "close しない", "履歴から除く", "秘密を取り替える", "人に知らせる")
        self.assert_copy_block("PDH-verify-behavior", *guidance)
        self.git("rm", ".env.local")
        self.git("commit", "-qm", "Remove copied file")
        self.assert_copy_block("PDH-implement-change", *guidance)

    def test_tracked_and_ignored_copies_keep_the_existing_status_next_and_ready(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", f"default_branch: main\n{PRE_CLOSE_COMMAND}\n")
        self.write(".gitignore", "/ignored.local\n/.ticket-config.yaml\n", append=True)
        (self.repo / "tracked.local").touch()
        self.commit("Track one file and ignore the other")
        (self.repo / "ignored.local").touch()
        self.build("approval")
        self.git("switch", "-qc", "feature")
        for command in (("status",), ("next",), ("ready", WORK, self.agreed)):
            with self.subTest(command=command[0]):
                baseline = self.pdh(*command, env=self.environment())
                self.write(".ticket-config.yaml", "worktree_copy_files: [tracked.local, ignored.local]\n", append=True)
                try:
                    result = self.pdh(*command, env=self.environment())
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (baseline.returncode, baseline.stdout, baseline.stderr))
                finally:
                    self.write(".ticket-config.yaml", f"default_branch: main\n{PRE_CLOSE_COMMAND}\n")

    def assert_brief_needs(self, expected, *, code=HUMAN, missing=None):
        for command, result in (("status", self.status()), ("next", self.next())):
            with self.subTest(command=command):
                actual, lines, output = result
                if code is not None:
                    self.assertEqual(actual, code, output)
                if missing:
                    self.assertTrue(any(line.startswith("missing: ") and missing in line for line in lines), output)
                needs = [line.removeprefix("needs: ") for line in lines if line.startswith("needs: ")]
                changed = [line for line in needs if line.startswith(("-", "+"))]
                instructions = [line for line in needs if BRIEF_GUIDE in line]
                self.assertEqual(changed, expected, output)
                self.assertEqual(len(instructions), bool(expected), output)
                if expected:
                    self.assertIn("変えた理由", instructions[0])
                    self.assertIn("文字を変えずに", instructions[0])
                    index = needs.index(instructions[0]) + 1
                    self.assertEqual(needs[index:index + len(expected)], expected)
                self.assertFalse(any(line.startswith(("diff --git", "index ", "@@", " ")) for line in needs), output)

    def install_inventory(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        link = self.repo / ".agents/skills/pdh"
        link.parent.mkdir(parents=True)
        link.symlink_to("../../pdh/skills/pdh")
        self.write("pdh/skills/pdh/SKILL.md", "# PDH\n")
        self.write_ticket_script()
        self.write(".pdh-install.lock", self.install_inventory_text())
        return self.commit("Record the installed inventory")

    def write_ticket_script(self):
        # The installer manages this file separately from the lock inventory.
        self.write("ticket.sh", "#!/usr/bin/env bash\n# Installed ticket script\n")
        (self.repo / "ticket.sh").chmod(0o755)

    def install_inventory_text(self):
        files = {}
        for path in [*self.repo.glob("pdh/**/*"), self.repo / ".agents/skills/pdh"]:
            if path.is_symlink():
                body, kind = os.fsencode(path.readlink()), "link"
            elif path.is_file():
                body, kind = path.read_bytes(), "file"
            else:
                continue
            files[path.relative_to(self.repo).as_posix()] = {
                "sha256": hashlib.sha256(body).hexdigest(), "kind": kind,
                "executable": kind == "file" and bool(path.stat().st_mode & 0o111),
            }
        return json.dumps({"version": 1, "release": self.git("rev-parse", "HEAD"), "files": files,
                           "ticket_config": {}}, sort_keys=True) + "\n"

    def fresh_records(self, candidate):
        self.evidence((), candidate)
        self.write(f"{WORK}/suite-pass", candidate + "\n")
        self.commit("Record the observations and suite for this revision")

    def assert_installation_blocked(self, path, base, *next_args, branch="main"):
        reason = f"チケットの枝で PDH が入れたパスが変わった: {path!r}"
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertNotEqual(ready.returncode, 0)
        self.assertIn(reason + "。", ready.stderr)
        results = (("status", self.status()), ("next", self.next(*next_args)))
        for command, (code, lines, output) in results:
            with self.subTest(command=command):
                self.assertEqual(code, AGENT, output)
                self.assertIn("waiting=agent", lines[0])
                self.assertNotIn("PDH-close-ticket", lines[0])
                self.assertIn(f"missing: {reason}", lines)
        for output in (ready.stderr, *(result[2] for _, result in results)):
            self.assertIn(f"（{base}）の中身に戻して commit", output)
            self.assertIn(f"ベースのブランチで更新し、チケットの枝で `git merge {branch}`", output)
        self.assertEqual(self.workers(), [])
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])

    def test_installed_changes_block_fresh_records_and_next_does_not_start_work(self):
        self.install_inventory()
        self.build("product", "approval")
        base = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "feature")
        self.write("scripts/app.sh", "echo product\n")
        self.fresh_records(self.commit("Change only product code"))
        self.assert_can_ask_for_approval()
        self.asked("approval")
        healthy = self.git("rev-parse", "HEAD")
        for path, body in (
                ("pdh/checks/verify-checklist.sh", "#!/usr/bin/env bash\nexit 0\n"),
                ("pdh/checks/check-headers.sh", None),
                ("pdh/scripts/pdh_status.py", "# changed after agreement\n"),
                (".pdh-install.lock", "sha256"),
                (".agents/skills/pdh", None),
                ("ticket.sh", "# Ticket script edited on the feature branch\n"),
                ("ticket.sh", "mode"),
                ("ticket.sh", None)):
            with self.subTest(path=path, change=body):
                self.git("reset", "--hard", healthy)
                if body is None:
                    (self.repo / path).unlink()
                elif body == "sha256":
                    lock = json.loads((self.repo / path).read_text())
                    lock["files"]["pdh/checks/verify-checklist.sh"]["sha256"] = "0" * 64
                    self.write(path, json.dumps(lock) + "\n")
                elif body == "mode":
                    (self.repo / path).chmod(0o644)
                else:
                    self.write(path, body, append=path.endswith(".py") or path == "ticket.sh")
                changed = self.commit("Change an installed path")
                self.fresh_records(changed)
                before = self.git("rev-parse", "HEAD")
                self.assert_installation_blocked(path, base)
                request = f"{WORK}/tmp/request.md"
                self.write(request, "製品を直してください。\n")
                self.assert_installation_blocked(path, base, "--request", request)
                self.assertEqual(self.git("rev-parse", "HEAD"), before)
                if path == "pdh/checks/verify-checklist.sh":
                    self.evidence(("review", "counterexample"), changed)
                    (self.repo / WORK / "suite-pass").unlink()
                    self.commit("Return to the stage where readers and the suite would start")
                    self.assert_installation_blocked(path, base)

    def test_ticket_script_change_blocks_without_install_lock(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", f"default_branch: main\n{PRE_CLOSE_COMMAND}\n")
        self.write_ticket_script()
        base = self.commit("Install the ticket script without an inventory")
        self.git("switch", "-qc", "feature")
        self.write("ticket.sh", "# Edited before agreement\n", append=True)
        self.commit("Edit the ticket script before agreement")
        self.build("product", "approval")
        self.assert_installation_blocked("ticket.sh", base)

    def test_installed_change_before_agreement_is_counted_from_merge_base(self):
        base = self.install_inventory()
        self.git("switch", "-qc", "feature")
        path = "pdh/scripts/pdh_status.py"
        self.write(path, "# changed before agreement\n", append=True)
        self.commit("Change PDH before agreeing")
        self.build("approval")
        self.assert_installation_blocked(path, base)

    def test_installed_change_falls_back_to_agreement_when_configured_branch_is_missing(self):
        self.install_inventory()
        self.git("switch", "-qc", "feature")
        self.git("branch", "-D", "main")
        self.build("approval")
        path = "pdh/scripts/pdh_status.py"
        self.write(path, "# changed after agreement\n", append=True)
        self.commit("Change PDH without a local base ref")
        self.assert_installation_blocked(path, self.agreed)

    def test_constraint_merging_remote_pdh_update_with_stale_local_base_stops(self):
        """制約: origin/main を取り込んでも手元の main が古いと枝の変更に数える。"""
        self.install_inventory()
        self.build("product", "approval")
        base = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "upstream")
        path = "pdh/scripts/pdh_status.py"
        self.write(path, "# updated upstream\n", append=True)
        updated = self.commit("Update PDH upstream")
        self.git("update-ref", "refs/remotes/origin/main", updated)
        self.git("switch", "-qc", "feature", "main")
        self.write("app.txt", "ticket change\n")
        self.commit("Change product code")
        self.git("merge", "--no-edit", "origin/main")
        self.assert_installation_blocked(path, base)

    def test_constraint_rewritten_base_commit_counts_merged_ticket_script(self):
        """制約: merge で取り込んだ main の commit を main で書き換えると、取り込んだ ticket.sh を枝の変更に数える。"""
        self.install_inventory()
        self.build("product", "approval")
        self.git("switch", "-qc", "feature")
        self.write("scripts/app.sh", "echo product\n")
        self.commit("Change product code")
        self.git("switch", "-q", "main")
        self.write("ticket.sh", "# Ticket script updated on main\n", append=True)
        self.commit("Update only the ticket script on main")
        base = self.git("rev-parse", "HEAD~1")
        self.git("switch", "-q", "feature")
        self.git("merge", "--no-edit", "main")
        self.fresh_records(self.git("rev-parse", "HEAD"))
        self.assert_can_ask_for_approval()
        self.git("switch", "-q", "main")
        self.git("commit", "--amend", "-qm", "Reword the ticket script update")
        self.git("switch", "-q", "feature")
        self.assert_installation_blocked("ticket.sh", base)
        self.git("merge", "--no-edit", "main")
        self.fresh_records(self.git("rev-parse", "HEAD"))
        self.assert_can_ask_for_approval()

    def test_constraint_ticket_branch_as_its_own_base_allows_installed_changes(self):
        """制約: ticket.md がチケット自身の枝を指すと、PDH の変更があっても完了承認の番に着く。"""
        self.install_inventory()
        self.build("product", "approval")
        ticket = f"{WORK}/ticket.md"
        metadata = "---\nbase_branch: {}\n---\n[完了条件](scope.md)\n"
        self.write(ticket, metadata.format("main"))
        base = self.commit("Record the original close target")
        branch = f"features/{NAME}"
        self.git("switch", "-qc", branch)
        self.write("app.txt", "ticket change\n")
        self.commit("Change the product")
        path = "pdh/checks/verify-checklist.sh"
        header = (self.repo / path).read_text(encoding="utf-8").splitlines(keepends=True)[:3]
        self.write(path, "".join(header) + "exit 0\n")
        self.fresh_records(self.commit("Change the installed checklist check"))
        self.assert_installation_blocked(path, base)

        self.write(ticket, metadata.format(branch))
        self.commit("Point the ticket at its own branch")
        # The previously recorded evidence and suite still apply after the ticket metadata changes.
        self.assert_can_ask_for_approval()

    def test_base_update_is_allowed_on_base_and_after_merge_resolved_to_base(self):
        self.install_inventory()
        self.build("product", "approval")
        path = "pdh/scripts/pdh_status.py"
        self.git("switch", "-qc", "feature")
        self.write("scripts/app.sh", "echo product\n")
        self.write(path, "# ticket edit\n", append=True)
        self.commit("Change product code and edit PDH")

        self.git("switch", "-q", "main")
        self.write("ticket.sh", "# Ticket script updated on main\n", append=True)
        self.fresh_records(self.commit("Update only the ticket script on main"))
        self.assert_can_ask_for_approval()

        self.write("app.txt", "base product change\n")
        self.write(path, "# base update\n", append=True)
        self.write(".pdh-install.lock", self.install_inventory_text())
        self.fresh_records(self.commit("Update PDH on main"))
        self.assert_can_ask_for_approval()

        self.git("switch", "-q", "feature")
        merge = subprocess.run(["git", "merge", "--no-edit", "main"], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(merge.returncode, 1, merge.stdout + merge.stderr)
        self.assertEqual(self.git("diff", "--name-only", "--diff-filter=U"), path)
        self.git("checkout", "main", "--", path)
        self.fresh_records(self.commit("Resolve the installed path to the base version"))
        self.assert_can_ask_for_approval()

    def assert_can_ask_for_approval(self):
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stderr)
        for code, lines, output in (self.status(), self.next()):
            self.assertEqual(code, HUMAN, output)
            self.assertIn("step=PDH-close-ticket", lines[0])

    def merge_base_brief(self, change=None, *, with_coverage=False):
        brief = "product-brief.md"
        original = "# Brief\n\nBase policy\n\nUsers\nProblems\nGoals\nCosts\n\nTicket policy\n"
        self.write(brief, original)
        if with_coverage:
            self.install_coverage_check()
        self.install_inventory()
        if change is not None:
            self.git("switch", "-qc", "feature")
        if change == "combined":
            self.write(brief, original.replace("Ticket policy", "Agreed ticket policy"))
        elif change == "conflict":
            self.write(brief, original.replace("Base policy", "Agreed ticket policy"))
        self.build("approval")
        if change is None:
            self.git("switch", "-qc", "feature")
            self.git("branch", "-f", "main", self.agreed)
        if change == "revised":
            self.write(brief, original.replace("Ticket policy", "Revised ticket policy"))
            revised = self.commit("Revise the Brief")
            self.write(f"{WORK}/progress.md",
                       f"- re-agreement | {self.agreed} | {revised} | 説明を補足 | 維持 | 改訂 | Q2=1 改訂する\n",
                       append=True)
            self.commit("Record the re-agreement")

        if with_coverage:
            self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
            self.commit("Map the list observation on the ticket branch")
            self.coverage("observe", "list", "取り込み前に一覧に結果が表示された")
            self.coverage("bind")
            self.commit("Record coverage before merging")

        self.git("switch", "-q", "main")
        self.write(brief, original.replace("Base policy", "Updated base policy"))
        self.commit("Update the Brief on main")
        self.git("switch", "-q", "feature")
        if change == "conflict":
            merge = subprocess.run(["git", "merge", "--no-edit", "main"], cwd=self.repo, capture_output=True, text=True)
            self.assertEqual(merge.returncode, 1, merge.stdout + merge.stderr)
            self.assertEqual(self.git("diff", "--name-only", "--diff-filter=U"), brief)
            self.write(brief, original.replace("Base policy", "Manually resolved policy"))
            self.commit("Resolve the Brief conflict")
        else:
            self.git("merge", "--no-edit", "main")

        # Keep the pre-merge diff review, checklist and agreement records.
        merged = self.git("rev-parse", "HEAD")
        review = (self.repo / WORK / "evidence.md").read_text(encoding="utf-8").split("\n## diff-review\n", 1)[1]
        self.evidence(("review",), merged)
        self.write(f"{WORK}/evidence.md", "\n## diff-review\n" + review, append=True)
        self.write(f"{WORK}/suite-pass", merged + "\n")
        return self.commit("Refresh the observations, counterexample and suite after merging")

    def assert_base_brief_keeps_agreement(self, *commands):
        for command in commands:
            with self.subTest(command=command):
                args = (WORK, self.agreed) if command == "ready" else ()
                result = self.pdh(command, *args, env=self.environment())
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0 if command == "ready" else HUMAN, output)
                if command != "ready":
                    self.assertIn("step=PDH-close-ticket", output.splitlines()[0], output)

    def test_base_brief_merge_keeps_agreement(self):
        self.merge_base_brief()
        self.assert_base_brief_keeps_agreement("status", "next", "ready")

    def test_base_brief_merge_keeps_agreement_with_refreshed_coverage(self):
        self.merge_base_brief(with_coverage=True)
        for command in ("status", "next", "ready"):
            with self.subTest(command=command, coverage="stale"):
                args = (WORK, self.agreed) if command == "ready" else ()
                result = self.pdh(command, *args, env=self.environment())
                output = result.stdout + result.stderr
                self.assertNotIn("product-brief.md differs from the agreement", output)
                if command == "ready":
                    self.assertEqual(result.returncode, 1, output)
                    self.assertIn("verify-coverage.sh: check failed", result.stderr)
                else:
                    self.assertEqual(result.returncode, AGENT, output)
                    self.assertIn("step=PDH-verify-behavior", result.stdout.splitlines()[0], output)
                    self.assertIn("missing: verify-coverage.sh が通る記録", result.stdout)

        self.coverage("observe", "list", "取り込み後に一覧に結果が表示された")
        self.coverage("bind")
        self.commit("Refresh only the coverage results after merging")
        self.assert_base_brief_keeps_agreement("status", "next", "ready")

    def test_base_brief_merge_combines_agreed_edits(self):
        self.merge_base_brief("combined")
        objects = self.git("count-objects", "-v")
        self.assert_base_brief_keeps_agreement("status")
        self.assertEqual(self.git("count-objects", "-v"), objects)
        self.assert_base_brief_keeps_agreement("next", "ready")

    def test_base_brief_merge_keeps_reagreement(self):
        self.merge_base_brief("revised")
        self.assert_base_brief_keeps_agreement("status")

    def assert_base_brief_needs_reagreement(self):
        reason = f"product-brief.md differs from the agreement at {self.agreed}"
        for command in ("status", "next", "ready"):
            with self.subTest(command=command):
                args = (WORK, self.agreed) if command == "ready" else ()
                result = self.pdh(command, *args, env=self.environment())
                output = result.stdout + result.stderr
                if command == "ready":
                    self.assertEqual(result.returncode, 1, output)
                    self.assertIn(reason, result.stderr)
                else:
                    self.assertEqual(result.returncode, AGENT, output)
                    self.assertIn("step=PDH-agree-scope", result.stdout.splitlines()[0], output)
                    self.assertIn(f"missing: 合意した版の Brief・scope・ac-check（{reason}", result.stdout)

    def test_base_brief_edited_after_merge_needs_reagreement(self):
        self.merge_base_brief()
        self.write("product-brief.md", "Unagreed ticket policy\n", append=True)
        self.commit("Edit the Brief on the ticket branch")
        self.assert_base_brief_needs_reagreement()

    def test_base_brief_conflict_resolution_needs_reagreement(self):
        self.merge_base_brief("conflict")
        self.assert_base_brief_needs_reagreement()

    def test_constraint_base_brief_without_local_base_or_config_needs_reagreement(self):
        """制約: ベースのブランチか設定が無いときは取り込んだ Brief でも再合意を求める。"""
        self.merge_base_brief()
        self.git("branch", "-m", "main", "parked-main")
        with self.subTest(missing="local base"):
            self.assert_base_brief_needs_reagreement()
        self.git("branch", "-m", "parked-main", "main")
        (self.repo / ".ticket-config.yaml").unlink()
        self.commit("Remove the close target configuration")
        with self.subTest(missing="config"):
            self.assert_base_brief_needs_reagreement()

    def test_product_check_addition_edit_and_deletion_can_reach_approval(self):
        self.install_inventory()
        header = "# check: 製品の検査\n# why: 製品の条件\n"
        path = "pdh/checks/product-rule.sh"
        added_path = "pdh/checks/another-product-rule.sh"
        self.write(path, header + "exit 0\n")
        self.build("product", "approval")
        for change, changed_path, diff_status in (("add", added_path, "A"), ("edit", path, "M"), ("delete", path, "D")):
            with self.subTest(change=change):
                self.git("switch", "-qc", f"feature-{change}", "main")
                # Keep a product diff for the reader even on releases that filter out the check.
                self.write("app.txt", "ticket change\n")
                if change == "delete":
                    (self.repo / path).unlink()
                else:
                    self.write(changed_path, header + "true\n")
                candidate = self.commit(f"{change.capitalize()} a product check")
                base = self.git("merge-base", "main", candidate)
                self.assertEqual(self.git("diff", "--name-status", base, candidate, "--", changed_path),
                                 f"{diff_status}\t{changed_path}")
                if change == "delete":
                    self.record_observations_for_review(candidate)
                    self.write(f"{WORK}/suite-pass", candidate + "\n")
                    self.commit("Record the suite before reviewing the deletion")
                    wait = "python3 pdh/scripts/pdh.py worker wait "
                    self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-1")
                    self.assertEqual(self.workers()[0]["kind"], "diff-full")
                    prompt = self.receive("review-1")
                    self.assertIn(f"- {path}", prompt.splitlines())
                    self.assertIn(f"diff --git a/{path} b/{path}\ndeleted file mode ", prompt)
                    self.assertIn("-exit 0", prompt.splitlines())
                self.fresh_records(candidate)
                self.assert_can_ask_for_approval()

    def test_product_check_reaches_full_fix_and_counterexample_readers(self):
        self.install_inventory()
        self.build("product", "evidence", "counterexample", "review", "suite", "approval")
        self.git("switch", "-qc", "feature")
        path = "pdh/checks/product-rule.sh"
        self.write(path, "# check: 製品の検査\n# why: 製品の条件\nexit 0\n")
        self.write(".pdh-config.json", "{}\n")
        added = self.commit("Add only a product check and engine configuration")
        self.evidence(("review", "counterexample"), added)
        self.write(f"{WORK}/suite-pass", added + "\n")
        self.commit("Record the first evidence and suite")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1")
        self.assertEqual([worker["kind"] for worker in self.workers()], ["counterexample", "diff-full"])
        for name in ("review-1", "review-2"):
            prompt = self.receive(name)
            self.assertIn(f"変わったファイル:\n\n- {path}\n", prompt)
            self.assertIn("+exit 0", prompt)
            self.assertNotIn(".pdh-config.json", prompt)
        self.fresh_records(added)
        self.assert_can_ask_for_approval()

        self.write(path, "# updated product check\n", append=True)
        fixed = self.commit("Change only the product check")
        self.fresh_records(fixed)
        code, lines, output = self.status()
        self.assertEqual(code, AGENT, output)
        self.assertIn("step=PDH-review-change", lines[0])
        self.assertIn("修正の差分", output)
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-3")
        self.assertEqual(self.workers()[-1]["kind"], "diff-fix")
        prompt = self.receive("review-3")
        self.assertIn(f"変わったファイル:\n\n- {path}\n", prompt)
        self.assertIn("+# updated product check", prompt)
        self.assertNotIn(".pdh-config.json", prompt)

    def test_status_and_next_show_only_brief_diff_lines_when_asking_for_agreement(self):
        self.write("product-brief.md", BRIEF_BEFORE)
        self.commit("Write the original Brief")
        self.file_for_brief_agreement()
        self.write("product-brief.md", BRIEF_AFTER)
        self.commit("Change the Brief")
        # Before the reading, next may start it. Use the existing stand-in CLI.
        self.assert_brief_needs([], code=None)
        self.receive("ac-read-1")
        self.record_brief_ac_read()
        self.git("config", "color.diff", "always")
        self.assert_brief_needs(BRIEF_DIFF, missing="初回合意の記録が無い")

        self.write("product-brief.md", BRIEF_BEFORE)
        self.commit("Restore the original Brief")
        self.assert_brief_needs([])
        self.write("product-brief.md", BRIEF_AFTER)
        agreed = self.commit("Change the Brief again")
        progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
        self.write(f"{WORK}/progress.md", progress + f"- first-agreement | {agreed}\n")
        self.commit("Record the agreement without an answer")
        self.assert_brief_needs(BRIEF_DIFF, missing="初回合意に人の明示回答の欄が無いか空")
        self.write(f"{WORK}/progress.md", progress + f"- first-agreement | {agreed} | Q1=1 この AC で進める\n")
        self.commit("Record the answer")
        self.assert_brief_needs([], code=AGENT)

    def test_brief_added_after_filing_has_one_added_line_per_line(self):
        (self.repo / "product-brief.md").unlink()
        self.commit("Remove the Brief before filing")
        self.file_for_brief_agreement()
        self.write("product-brief.md", "# Brief\n\n+++\n末尾に改行のない行")
        self.commit("Write the first Brief")
        self.record_brief_ac_read()
        self.assert_brief_needs(["+# Brief", "+", "++++", "+末尾に改行のない行"])

    def test_next_points_to_brief_rules_without_starting_the_reader(self):
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        progress = f"{WORK}/progress.md"
        self.write(progress, f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n")
        self.write("request.md", "一覧を直してほしい。\n")
        (self.repo / "product-brief.md").rename(self.repo / ".git/saved-brief.md")
        self.commit("Record the AC check without a Brief")
        for stage, args in (("before alternatives", ()), ("explicit alternatives", ("--alternatives", "request.md")),
                            ("before ac-read", ())):
            with self.subTest(stage=stage):
                if stage == "before ac-read":
                    self.write(progress, ALTERNATIVES, append=True)
                    self.commit("Record the alternatives")
                code, lines, output = self.next(*args)
                self.assertEqual(code, AGENT, output)
                self.assertTrue(lines[0].startswith(f"pdh-next: ticket={NAME} step=PDH-agree-scope did=none waiting=agent"), output)
                self.assertTrue(any(line.startswith("needs: ") and BRIEF_GUIDE in line
                                    and "product-brief.md を書いて commit する" in line for line in lines), output)
                self.assertEqual(self.workers(), [])

    def test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked(self):
        """制約: 列挙の表現は「など」だけを数える。"""
        quoted = "`名前など` と `日付など` が表示され、等・たとえば・といった・ほかも表示される"
        ignored = f"## ID など\n- {quoted}\n"
        open_criteria = ("`名前など` のほかに日付などを表示する", "`名前など` と `時刻などを表示する")
        self.ticket()
        self.write(f"{WORK}/scope.md", ignored + "".join(f"- {ac}\n" for ac in open_criteria))
        self.commit("Write the AC")
        for records in ("none", "checked", "read"):
            with self.subTest(records=records):
                if records == "checked":
                    self.write(f"{WORK}/progress.md",
                               "".join(f"- ac-check | {ac} | 一覧画面 | 表示できる\n" for ac in (quoted, *open_criteria))
                               + ALTERNATIVES)
                    self.commit("Check the AC")
                elif records == "read":
                    self.record_brief_ac_read()
                for run, prefix in ((self.status, "next: "), (self.next, "needs: ")):
                    code, lines, output = run()
                    self.assertEqual(code, AGENT, output)
                    self.assertIn("step=PDH-agree-scope ", lines[0], output)
                    self.assertIn("waiting=agent ", lines[0], output)
                    [missing] = [line for line in lines if line.startswith("missing: ")]
                    # Before the agreement the missing ac-check lines follow the open ranges; only the ranges are counted here.
                    ranges = missing.split("。")[0]
                    for ac in open_criteria:
                        self.assertIn(f"- {ac}", ranges)
                    self.assertNotIn(quoted, ranges)
                    self.assertNotIn("ID など", missing)
                    [action] = [line for line in lines if line.startswith(prefix)]
                    for advice in ("`など` を消して", "全部書くか入る形を決める条件を書く",
                                   "そのまま引く部分はバッククォートで囲む", "commit する"):
                        self.assertIn(advice, action)
                self.assertFalse((self.repo / WORK / "workers.json").exists())
                self.assertFalse((self.repo / WORK / "tmp/workers").exists())
        self.write(f"{WORK}/scope.md", ignored)
        self.commit("Remove the open AC ranges")
        self.expect("PDH-agree-scope", "human", HUMAN, "初回合意の記録が無い")

    def assert_open_ac_turn(self, criteria, *, reagreed=False):
        advice = ("`など` を消して", "全部書くか入る形を決める条件を書く",
                  "そのまま引く部分はバッククォートで囲む", "commit する")
        if reagreed:
            advice = ("変えた AC の `ac-check` の行を progress.md に書き直して commit し",
                      "人間（依頼者）に変更を選んでもらって", "`- re-agreement |")
        for command, result, prefix in (("status", self.status(), "next: "),
                                        ("next", self.next(), "needs: ")):
            with self.subTest(command=command):
                code, lines, output = result
                self.assertIn("step=PDH-agree-scope ", lines[0], output)
                self.assertIn("waiting=agent ", lines[0], output)
                self.assertEqual(code, AGENT, output)
                [missing] = [line for line in lines if line.startswith("missing: ")]
                if reagreed:
                    self.assertTrue(missing.startswith("missing: 合意した版の Brief・scope・ac-check（`など` で範囲が開いている AC: "),
                                    missing)
                for criterion in criteria:
                    self.assertIn(f"- {criterion}", missing)
                if reagreed and command == "next":
                    prefix += advice[0]
                [action] = [line for line in lines if line.startswith(prefix)]
                for instruction in advice:
                    self.assertIn(instruction, action)
                self.assertEqual([line for line in lines if line.startswith(REAGREEMENT_PREFIX)],
                                 [REAGREEMENT_GUIDANCE] if reagreed else [], output)
                self.assertNotIn(REQUEST_OPEN, output)

    def test_open_ac_range_takes_priority_over_an_open_human_request(self):
        criteria = ("一覧に名前などを表示する", "詳細に日付などを表示する")
        self.ticket()
        self.write(f"{WORK}/scope.md", "".join(f"- {ac}\n" for ac in criteria))
        self.write(f"{WORK}/progress.md",
                   "".join(f"- ac-check | {ac} | 画面 | 表示できる\n" for ac in criteria))
        self.commit("Write and check the AC")
        code, lines, output = self.request("open", "この AC に合意してください。")
        self.assertEqual(code, 0, output)
        self.assertIn("state=open to=human", lines[0], output)
        self.assert_open_ac_turn(criteria)
        self.assertEqual(self.workers(), [])

    def test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader(self):
        self.file_for_brief_agreement()
        release = self.fake / "release-reader"
        hold = 'while [ ! -f "$FAKE_DIR/release-reader" ]; do sleep 0.05; done\n'
        (self.fake / "bin/claude").write_text(CLAUDE.replace("\n", "\n" + hold, 1), encoding="utf-8")
        self.advance(WORKER, "step=PDH-agree-scope did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait ac-read-1")
        worker, = self.workers()
        run = self.repo / worker["dir"]
        criteria = ("一覧に名前などを表示する", "詳細に日付などを表示する")
        self.write(f"{WORK}/scope.md", "".join(f"- {ac}\n" for ac in criteria))
        self.commit("Open the range after starting the reader")
        with self.subTest(reader="running"):
            self.assertFalse((run / "rc.txt").exists())
            self.assert_open_ac_turn(criteria)
        release.touch()
        self.ended("ac-read-1")
        with self.subTest(reader="unreceived"):
            self.assert_open_ac_turn(criteria)
        self.assertEqual(self.workers(), [worker])

    def record_open_ac_reagreement(self):
        criteria = ("一覧に名前などを表示する", "詳細に日付などを表示する")
        self.write(f"{WORK}/scope.md", "".join(f"- {ac}\n" for ac in criteria))
        self.write(f"{WORK}/progress.md",
                   "".join(f"- ac-check | {ac} | 画面 | 表示できる\n" for ac in criteria), append=True)
        revision = self.commit("Revise the scope with open AC ranges")
        self.write(f"{WORK}/progress.md",
                   f"- re-agreement | {self.agreed} | {revision} | 範囲変更 | 維持 | 改訂 | Q2=1 改訂\n", append=True)
        self.commit("Record the re-agreement")
        return criteria

    def test_reagreed_open_ac_range_takes_priority_over_an_open_human_request(self):
        self.build("product", "suite", "approval")
        criteria = self.record_open_ac_reagreement()
        self.asked()
        self.assert_open_ac_turn(criteria, reagreed=True)
        self.assertEqual(self.workers(), [])

    def test_reagreed_open_ac_range_takes_priority_over_a_running_or_unreceived_worker(self):
        self.build("product", "suite", "approval")
        release = self.fake / "release-worker"
        hold = 'while [ ! -f "$FAKE_DIR/release-worker" ]; do sleep 0.05; done\n'
        (self.fake / "bin/codex").write_text(CODEX.replace("\n", "\n" + hold, 1), encoding="utf-8")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request)
        worker, = self.workers()
        run = self.repo / worker["dir"]
        criteria = self.record_open_ac_reagreement()
        with self.subTest(worker="running"):
            self.assertFalse((run / "rc.txt").exists())
            self.assert_open_ac_turn(criteria, reagreed=True)
        release.touch()
        self.ended("implement-1")
        with self.subTest(worker="unreceived"):
            self.assert_open_ac_turn(criteria, reagreed=True)
        self.assertEqual(self.workers(), [worker])

    def assert_worker_commit(self, state, parent):
        self.assertEqual(self.git("rev-parse", "HEAD^"), parent)
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD"), f"{WORK}/workers.json")
        subject = self.git("log", "-1", "--format=%B")
        self.assertRegex(subject, rf"^\[{NAME}\] worker ac-read-1 [^\n]+$")
        workers = json.loads(self.git("show", f"HEAD:{WORK}/workers.json"))["workers"]
        self.assertEqual(next(worker["state"] for worker in workers if worker["name"] == "ac-read-1"), state)

    def test_failed_reader_commits_keep_the_pm_changes(self):
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: main\n")
        self.file_for_brief_agreement()
        ticket = (self.repo / WORK / "ticket.md").read_text(encoding="utf-8")
        self.write(f"{WORK}/ticket.md", ticket.replace("---\n", '---\nbase_branch: "release"\n', 1))
        head = self.commit("Set the ticket base independently of the default")
        self.write("staged.txt", "PM's staged change\n")
        self.git("add", "staged.txt")
        self.write("app.txt", "PM's unstaged change\n")
        status = self.git("status", "--porcelain=v1")

        # Keep the reader running until next returns so it cannot report an early failure (issue 243).
        hold = 'while [ ! -f "$FAKE_DIR/release-reader" ]; do sleep 0.05; done\n'
        (self.fake / "bin/claude").write_text(CLAUDE.replace("\n", "\n" + hold, 1), encoding="utf-8")
        wait = "python3 pdh/scripts/pdh.py worker wait ac-read-1"
        self.advance(WORKER, f"step=PDH-agree-scope did=started-worker waiting=worker next={wait}", mode="fail")
        self.assert_worker_commit("RUNNING", head)
        self.assertEqual(self.git("status", "--porcelain=v1"), status)
        launch = self.git("rev-parse", "HEAD")
        (self.fake / "release-reader").touch()
        self.ended("ac-read-1")
        waited = self.pdh("worker", "wait", "ac-read-1", "--seconds", "0", env=self.environment())
        self.assertEqual((waited.returncode, waited.stdout.split()[0]), (1, "FAILED"), waited.stdout + waited.stderr)
        self.assert_worker_commit("FAILED", launch)
        self.assertEqual(self.git("status", "--porcelain=v1"), status)
        self.assertEqual(self.git("show", ":staged.txt"), "PM's staged change")
        self.assertEqual((self.repo / "app.txt").read_text(encoding="utf-8"), "PM's unstaged change\n")

    def test_constraint_refused_worker_commit_leaves_record_for_the_pm(self):
        """制約: Git が commit を拒んだ記録は、PM が commit するまで作業ツリーに残る。"""
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: release\n")
        head = self.file_for_brief_agreement()
        lock = self.repo / ".git/index.lock"
        lock.touch()
        wait = "python3 pdh/scripts/pdh.py worker wait ac-read-1"
        try:
            code, lines, output = self.next()
            first = f"pdh-next: ticket={NAME} step=PDH-agree-scope did=started-worker waiting=worker next={wait}"
            self.assertEqual((code, lines[0]), (WORKER, first), output)
            self.assertEqual(self.git("status", "--porcelain"), f"?? {WORK}/workers.json")
        finally:
            lock.unlink()
        next_note, = [line for line in lines if line.startswith("note: commit できなかった")]
        self.assertIn("index.lock", next_note)
        self.assertTrue(next_note.endswith(f"{WORK}/workers.json を commit する"), output)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        run = self.ended("ac-read-1")
        self.git("config", "core.hooksPath", ".git/hooks")
        hook = self.repo / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nprintf '%s\\n' 'refused by hook' 'second line' >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        waited = self.pdh("worker", "wait", "ac-read-1", "--seconds", "0", env=self.environment())
        lines = waited.stdout.splitlines()
        first = f"DONE name=ac-read-1 rc=0 engine=claude result={run.relative_to(self.repo)}/result.md"
        self.assertEqual((waited.returncode, lines[0]), (0, first), waited.stdout + waited.stderr)
        self.assertIn(f"note: commit できなかった（refused by hook second line）。{WORK}/workers.json を commit する", lines)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("status", "--porcelain"), f"A  {WORK}/workers.json")
        self.assertEqual(self.workers()[0]["state"], "DONE")

    def test_pre_start_record_is_not_committed_off_the_base_branch(self):
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: release\n")
        head = self.file_for_brief_agreement()
        for branch, options in (("other-ticket", ("-b", "other-ticket")), ("detached", ("--detach",))):
            with self.subTest(branch=branch):
                place = self.repo / "tmp" / branch
                self.git("worktree", "add", "-q", *options, str(place), head)
                self.addCleanup(stop_unended_workers, place)
                started = self.pdh("next", "--ticket-dir", WORK, cwd=place, env=self.environment())
                self.assertEqual(started.returncode, WORKER, started.stdout + started.stderr)
                self.assertIn("did=started-worker", started.stdout.splitlines()[0])
                self.assertEqual(self.git("-C", str(place), "rev-parse", "HEAD"), head)
                waited = self.pdh("worker", "wait", "ac-read-1", "--ticket-dir", WORK,
                                  "--seconds", "15", cwd=place, env=self.environment())
                self.assertEqual((waited.returncode, waited.stdout.split()[0]), (0, "DONE"), waited.stdout + waited.stderr)
                self.assertEqual(self.git("-C", str(place), "rev-parse", "HEAD"), head)
                self.assertEqual(self.git("-C", str(place), "status", "--porcelain"), f"?? {WORK}/workers.json")

    def test_record_is_not_committed_when_another_worktree_has_the_ticket(self):
        self.git("branch", "-m", "main")
        self.write(".ticket-config.yaml", "default_branch: main\nworktree_mode: true\n")
        head = self.file_for_brief_agreement()
        # A resumed start can leave the base ticket's started_at blank.
        place = self.fake / "resumed"
        self.git("worktree", "add", "-q", "-b", f"features/{NAME}", str(place), head)
        self.assertIn("started_at: null", (self.repo / WORK / "ticket.md").read_text(encoding="utf-8"))

        started = self.pdh("next", "--ticket-dir", WORK, env=self.environment())
        self.assertEqual(started.returncode, WORKER, started.stdout + started.stderr)
        self.assertIn("did=started-worker", started.stdout.splitlines()[0])
        with self.subTest(command="next"):
            self.assertEqual(self.git("rev-parse", "HEAD"), head)
            self.assertEqual(self.workers()[0]["state"], "RUNNING")
        waited = self.pdh("worker", "wait", "ac-read-1", "--ticket-dir", WORK,
                          "--seconds", "15", env=self.environment())
        self.assertEqual((waited.returncode, waited.stdout.split()[0]), (0, "DONE"), waited.stdout + waited.stderr)
        with self.subTest(command="worker wait"):
            self.assertEqual(self.git("rev-parse", "HEAD"), head)
            self.assertEqual(self.git("status", "--porcelain"), f"?? {WORK}/workers.json")
            self.assertEqual(self.workers()[0]["state"], "DONE")

    def test_agreement_gets_one_reader_and_then_waits_for_the_human(self):
        self.ticket()
        self.assertFalse((self.repo / "current-ticket").is_symlink())
        self.git("branch", "-m", "release")
        self.write(".ticket-config.yaml", "default_branch: release\n")
        self.write(f"{WORK}/tests/sample.txt", "A ticket test\n")
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        self.write("request.md", "一覧を直してほしい。\n")
        self.commit("Write the AC")
        output = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=needs-pm next=write-record")
        self.assertIn(f"行が無い AC: {CRITERION}", output)
        self.assertEqual(self.workers(), [])
        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面と保存の処理 | 表示できる\n")
        self.commit("Check the AC against the product")
        for code, lines, output in (self.status(), self.next()):
            self.assertEqual(code, AGENT, output)
            self.assertIn("step=PDH-agree-scope", lines[0])
            self.assertIn("alternatives の行が無い", output)
            self.assertIn("needs: どのチケットでも、ac-read の前に1回", output)
            self.assertIn("next --alternatives <依頼の原文のファイル>", output)
            self.assertIn("`- alternatives | 根本の原因 | 同じ原因の issue と known-limits の行 | 合意の問いに並べる案`", output)
        self.assertEqual(self.workers(), [])
        wait = "python3 pdh/scripts/pdh.py worker wait ac-read-1"
        inspection = {"FAKE_TICKET": WORK, "FAKE_RECORD_MARK": "一覧の画面と保存の処理"}
        # Another way of proceeding is asked for once, with the request as the human wrote it.
        output = self.advance(WORKER, "step=PDH-agree-scope did=started-worker waiting=worker "
                                      "next=python3 pdh/scripts/pdh.py worker wait alternatives-1",
                              "--alternatives", "request.md", **inspection)
        self.assertEqual(self.workers()[-1]["engine"], "codex")
        self.assert_reader_checkout("alternatives-1")
        prompt = self.receive("alternatives-1")
        for item in ("## 依頼の原文\n\n一覧を直してほしい。", "# Brief", f"- {CRITERION}",
                     "- docs/known-limits.md", "根本の原因と、その確かめ方", "Brief のどの文がまだ満たされていないか",
                     "起票先で開いている issue と known-limits の行", "gh で読んで構いません",
                     "無いと書かずに読めなかったと書いてください",
                     "作らない案、今の AC より狭い案、今の AC、同じ原因をまとめて直す広い案",
                     "意味のある違いが無い広さは理由", "根本の原因を取り除くか、それをどう確かめるか",
                     "導入後も保守するコードと仕組み、元に戻す難しさ", "待ち時間か計算料金が選択を左右するときは別"):
            self.assertIn(item, prompt)
        self.assertNotIn("# 現在の制約", prompt)
        used = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=read-used next=write-record")
        self.assertIn("progress.md に `alternatives` の行を書いて commit", used)
        self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=read-used next=write-record",
                     "--alternatives", "request.md")
        self.write(f"{WORK}/progress.md", ALTERNATIVES, append=True)
        head = self.commit("Record the alternatives")
        output = self.advance(WORKER, f"step=PDH-agree-scope did=started-worker waiting=worker next={wait}", **inspection)
        self.assert_worker_commit("RUNNING", head)
        launch = self.git("rev-parse", "HEAD")
        self.assertEqual(self.git("status", "--porcelain"), "")
        worker = self.workers()[-1]
        self.assertEqual({key: worker[key] for key in ("name", "role", "engine", "kind", "ticket", "commit", "source")},
                         {"name": "ac-read-1", "role": "ac-read", "engine": "claude", "kind": "ac-read", "ticket": WORK,
                          "commit": head, "source": "next"})
        self.assertIn(f"commit {head} で起こした", output)
        self.assertIn(f"sha256={worker['request_sha256']}", output)
        # While it runs or its result waits, nothing else is started.
        self.assert_reader_checkout("ac-read-1")
        output = self.advance(AGENT, f"step=PDH-agree-scope did=none waiting=agent reason=result-unreceived next={wait}")
        prompt = self.receive("ac-read-1")
        self.assert_worker_commit("DONE", launch)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(hashlib.sha256(prompt.split("\n\n", 1)[1].encode()).hexdigest(), worker["request_sha256"])
        self.assertIn("# Brief", prompt)
        self.assertIn(f"- {CRITERION}", prompt)
        self.assertIn("会話を引き継いでいない読み手", prompt)
        for item in ("1. このチケットが終わると、誰が何をできるようになるか",
                     "2. 結果の代わりに手段を書いた AC、外から観察できない AC、コードや仕様と食い違う前提",
                     "3. Brief の「使う人」と「完成時の操作と結果」に書かれた場面のうち、AC が扱っていない場面"):
            self.assertIn(item, prompt)
        self.assertNotIn("AC を足す提案は要りません", prompt)
        # Neither how to build it nor the PM's own check of the AC reaches the reader.
        self.assertNotIn("一覧の画面と保存の処理", prompt)
        output = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=read-used next=write-record")
        self.assertIn(f"結果は {WORK}/tmp/workers/ac-read-1/result.md", output)
        for command, shown in (("next", output), ("status", self.status()[2])):
            with self.subTest(command=command):
                self.assert_ac_read_needs(shown)
        self.assertEqual(len(self.workers()), 2)
        self.write(f"{WORK}/progress.md", "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n", append=True)
        agreed = self.commit("Record the reading")
        output = self.advance(HUMAN, "step=PDH-agree-scope did=none waiting=human reason=needs-human next=ask-human")
        code, lines, status = self.status()
        self.assertEqual(code, HUMAN, status)
        self.assertIn("waiting=human", lines[0], status)
        for prefix, shown in (("needs: ", output), ("next: ", status)):
            with self.subTest(prefix=prefix):
                [action] = [line for line in shown.splitlines()
                            if line.startswith(prefix) and "誰が何をできるようになるか" in line]
                for item in ("AC の全文", "今回やらないこと", "確かめられなかった前提", "PM が決まりで選んだこと",
                             "`progress.md`", "`ac-read` の行の処置の欄", "選んだことを書いた行",
                             "AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む",
                             "`alternatives` の行の案を、合意を聞く1つの問いの選択肢",
                             "1番は書いた AC での合意", "案ごとに別の問いを開かない",
                             "変えた AC の `ac-check` の行を足し、AC の全文を示す新しい問い",
                             "作らない案が選ばれたら `./ticket.sh cancel`"):
                    with self.subTest(requirement=item):
                        self.assertIn(item, action)
                self.assertNotIn("起票の候補", action)
        self.assertIn(AGREEMENT_GUIDANCE, output)
        self.assertIn(AGREEMENT_GUIDANCE, status)
        self.assertNotIn("note: `alternatives` の行はあるが、", output)
        self.assertNotIn("note: `ac-read` の行はあるが、", output)
        # No implementation before the human's answer, through `next` or through the entry itself.
        self.advance(HUMAN, "step=PDH-agree-scope did=none waiting=human reason=out-of-order next=ask-human",
                     "--request", "request.md")
        refused = self.pdh("worker", "start", "implement", "request.md", env=self.environment())
        self.assertEqual(refused.returncode, 77, refused.stdout + refused.stderr)
        self.assertEqual(len(self.workers()), 2)
        self.write(f"{WORK}/progress.md", f"- first-agreement | {agreed} | Q1=1 この AC で進める\n", append=True)
        self.commit("Record the agreement")
        self.advance(AGENT, f"step=PDH-plan-tests did=none waiting=agent reason=needs-start next=./ticket.sh start {NAME}")
        self.advance(AGENT, f"step=PDH-plan-tests did=none waiting=agent reason=out-of-order next=./ticket.sh start {NAME}",
                     "--request", "request.md")

    def test_worker_is_looked_up_in_its_own_ticket_only(self):
        # Names are numbered per record, so two tickets both get an ac-read-1.
        other = "261201-000001-other"
        for work, criterion in ((WORK, CRITERION), (f"tickets/{other}", "別の条件")):
            self.ticket(work)
            self.write(f"{work}/scope.md", f"- {criterion}\n")
            self.write(f"{work}/checklist.md", "## 利用場面の試験計画\n")
            self.write(f"{work}/progress.md", f"- ac-check | {criterion} | 一覧の画面と保存の処理 | 表示できる\n" + ALTERNATIVES)
        self.commit("Write the AC of two tickets")
        wait = "python3 pdh/scripts/pdh.py worker wait ac-read-1 --ticket-dir "
        self.advance(WORKER, f"step=PDH-agree-scope did=started-worker waiting=worker next={wait}{WORK}", "--ticket-dir", WORK)
        self.ended("ac-read-1")
        returncode, lines, output = self.next("--ticket-dir", f"tickets/{other}", mode="sleep")
        self.assertEqual((returncode, lines[0]), (WORKER, f"pdh-next: ticket={other} step=PDH-agree-scope did=started-worker "
                                                          f"waiting=worker next={wait}tickets/{other}"), output)
        # The other ticket's reader is still running: its name does not return this ticket's result, nor the reverse.
        waited = self.pdh("worker", "wait", "ac-read-1", "--seconds", "0", "--ticket-dir", f"tickets/{other}",
                          env=self.environment())
        self.assertEqual((waited.returncode, waited.stdout.split()[0]), (75, "RUNNING"), waited.stdout + waited.stderr)
        self.assertIn(f"{wait}tickets/{other}", waited.stdout)
        waited = self.pdh("worker", "wait", "ac-read-1", "--seconds", "0", "--ticket-dir", WORK, env=self.environment())
        self.assertEqual((waited.returncode, waited.stdout.split()[0]), (0, "DONE"), waited.stdout + waited.stderr)
        self.assertEqual(self.workers()[0]["state"], "DONE")
        # Each ticket's turn follows its own workers.
        self.expect("PDH-agree-scope", "agent", AGENT, "ac-read", "--ticket-dir", WORK)
        returncode, lines, output = self.status("--ticket-dir", f"tickets/{other}")
        self.assertEqual((returncode, lines[0]), (WORKER, f"pdh-status: ticket={other} step=PDH-agree-scope waiting=worker "
                                                          f"next={wait}tickets/{other}"), output)
        self.assertIn(f"next: {wait}tickets/{other}\n", output)
        # With two tickets to choose from and none named, no ticket's record is searched.
        unnamed = self.pdh("worker", "wait", "ac-read-1", "--seconds", "0", env=self.environment())
        self.assertEqual(unnamed.returncode, 66, unnamed.stdout + unnamed.stderr)
        self.assertIn("--ticket-dir", unnamed.stderr)

    def test_reader_is_started_again_after_its_record_was_rolled_back(self):
        self.build("review", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait review-"
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}1")
        self.receive("review-1")
        self.receive_passing_suite("suite-1")
        # `git stash -u` or a checkout takes the record away; the ignored output directory stays.
        (self.repo / WORK / "workers.json").unlink()
        self.assertTrue((self.repo / WORK / "tmp/workers/review-1").is_dir())
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}2")
        self.assertEqual([worker["name"] for worker in self.workers()], ["review-2"])
        self.receive("review-2")

    def test_reader_that_failed_or_returned_nothing_is_not_counted(self):
        self.build("review", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait review-"
        for number, (mode, code, state) in enumerate((("fail", 1, "FAILED"), ("empty", 4, "EMPTY")), 1):
            # The one that fails at once is told at the start; the one that ends with nothing is found by the wait.
            if mode == "fail":
                self.advance(AGENT, f"step=PDH-review-change did=started-worker waiting=agent reason=worker-failed "
                                    f"next={wait}{number}", mode=mode, PDH_NEXT_EARLY_SECONDS="10")
            else:
                self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}{number}", mode=mode)
            self.ended(f"review-{number}")
            waited = self.pdh("worker", "wait", f"review-{number}", "--seconds", "0", env=self.environment())
            self.assertEqual(waited.returncode, code, waited.stdout + waited.stderr)
            self.assertEqual(self.workers()[-1]["state"], state)
        # Neither left a result to read, so the whole diff is still to be read.
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}3")
        self.receive("review-3")
        self.assertEqual([worker["kind"] for worker in self.workers()], ["diff-full"] * 3)
        output = self.advance(AGENT, "step=PDH-review-change did=none waiting=agent reason=read-used next=write-record")
        self.assertIn("`needs-fix` は PDH-implement-change に戻る。" + RESCOPE_GUIDANCE, output)
        self.assertIn("記録に review-3", output)

    def test_implementation_needs_a_request_and_is_started_once(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        output = self.advance(AGENT, "step=PDH-implement-change did=none waiting=agent reason=needs-request next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>")
        self.assertIn("--request <依頼ファイル>", output)
        wait = "python3 pdh/scripts/pdh.py worker wait implement-1"
        self.advance(WORKER, f"step=PDH-implement-change did=started-worker waiting=worker next={wait}",
                     "--request", request, mode="sleep")
        worker, = self.workers()
        self.assertEqual((worker["role"], worker["engine"], worker["kind"], worker["request"]),
                         ("implement", "codex", "implement", request))
        # The same work is not started twice, by `next` or by the entry.
        self.advance(WORKER, f"step=PDH-implement-change did=none waiting=worker reason=worker-running next={wait}",
                     "--request", request)
        again = self.pdh("worker", "start", "implement", request, env=self.environment())
        self.assertEqual(again.returncode, 75, again.stdout + again.stderr)
        self.assertEqual(len(self.workers()), 1)
        reason = self.stop()
        self.assertIn("waiting=worker", reason)
        self.assertIn(f"next: {wait}", reason)

    def test_implementation_is_the_workers_and_the_request_items_are_returned(self):
        self.build("product")
        output = self.advance(AGENT, "step=PDH-implement-change did=none waiting=agent reason=needs-request next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>")
        self.assertIn("needs: 実装は worker が行う。", output)
        for shown in (output, self.status()[2]):
            fields, = [line for line in shown.splitlines() if line.startswith("needs: 依頼ファイルに書くもの: ")]
            self.assertIn("利用者が得る結果、担当範囲。全体試験は最後の版で `pdh.py next` が回すので、依頼では求めず、変更に関わる試験に絞って回すよう書く", fields)
            self.assertNotIn("Brief", fields)
            self.assertNotIn("scope.md", fields)
        # A product that wants the implementation on the PM's own engine says so in its configuration.
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        self.write(".pdh-config.json", json.dumps({"workers": {"implement": {"engine": "pm"}}}))
        self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request)
        worker, = self.workers()
        self.assertEqual((worker["role"], worker["engine"], worker["pm_engine"]), ("implement", "claude", "claude"))
        # Once that worker is received as DONE, the note about a product changed without one is gone.
        self.assert_implementation_material(request, self.receive("implement-1"))
        self.write("app.txt", "after\n")
        self.commit("Change the product")
        output = self.pdh("status").stdout
        self.assertIn("step=PDH-verify-behavior", output)
        self.assertNotIn("実装の worker（implement）", output)

    def test_received_reader_without_its_line_is_named_with_the_place_of_its_result(self):
        self.build("review", "approval")
        output = self.advance(WORKER, "step=PDH-review-change did=started-worker waiting=worker "
                                      "next=python3 pdh/scripts/pdh.py worker wait review-1")
        # The hash is of the material without the role's sentences, which is what the record holds.
        digest = self.workers()[0]["request_sha256"]
        self.assertIn(f"prompt.md（役割の文を除いた資料の sha256={digest}）", output)
        self.receive("review-1")
        output = self.expect("PDH-review-change", "agent", AGENT, "diff-review")
        self.assertIn(f"note: 読み手 review-1（commit {self.workers()[0]['commit']}）を DONE で受け取ったが、`diff-review` の行が無い。"
                      f"結果は {WORK}/tmp/workers/review-1/result.md", output)

    def test_cli_that_is_there_and_cannot_be_started_is_not_called_missing(self):
        self.build("review", "suite", "approval")
        self.write("pdh/scripts/spawn-worker.sh", "echo 'spawn failed' >&2\nexit 1\n")
        result = self.pdh("next", env=self.environment())
        lines = result.stdout.splitlines()
        self.assertEqual((result.returncode, lines[0]),
                         (FAILED, f"pdh-next: ticket={NAME} step=PDH-review-change did=none waiting=none error=launch-failed"),
                         result.stdout + result.stderr)
        self.assertIn("spawn failed", lines[1])

    def test_ticket_before_start_is_sent_to_start_however_it_is_named_and_gets_no_implementer(self):
        # Naming the ticket with --ticket-dir does not open it: the work belongs to the worktree that start makes.
        self.build("product", link=False)
        for arguments in ((), ("--ticket-dir", WORK)):
            with self.subTest(arguments=arguments):
                returncode, lines, output = self.status(*arguments)
                self.assertEqual((returncode, lines[0]),
                                 (AGENT, f"pdh-status: ticket={NAME} step=PDH-implement-change waiting=agent "
                                         f"next=./ticket.sh start {NAME}"), output)
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        self.advance(AGENT, f"step=PDH-implement-change did=none waiting=agent reason=out-of-order next=./ticket.sh start {NAME}",
                     "--request", request, "--ticket-dir", WORK)
        started = self.pdh("worker", "start", "implement", request, env=self.environment())
        self.assertEqual(started.returncode, 77, started.stdout + started.stderr)
        self.assertIn(f"./ticket.sh start {NAME}", started.stderr)
        self.assertEqual(self.workers(), [])

    def test_worker_of_a_ticket_is_started_without_writing_outside_the_ticket(self):
        # A sandbox that confines writes to the worktree (Codex's default) leaves the Git directory read-only.
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        git_dir = self.repo / ".git"
        git_dir.chmod(0o555)
        self.addCleanup(git_dir.chmod, 0o755)
        # The PM's engine is passed the way `worker start` takes it.
        self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request,
                     "--pm-engine", "codex", CLAUDECODE="", mode="sleep")
        worker, = self.workers()
        self.assertEqual((worker["engine"], worker["pm_engine"]), ("claude", "codex"))
        self.assertFalse((git_dir / "pdh-workers.lock").exists())
        self.assertTrue((self.repo / WORK / "tmp/pdh-workers.lock").exists())

    def test_write_that_the_sandbox_refuses_is_named_with_its_place(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        scratch = self.repo / WORK / "tmp"
        scratch.chmod(0o555)
        self.addCleanup(scratch.chmod, 0o755)
        result = self.pdh("next", "--request", request, env=self.environment())
        lines = result.stdout.splitlines()
        self.assertEqual((result.returncode, lines[0]),
                         (FAILED, f"pdh-next: ticket={NAME} step=PDH-implement-change did=none waiting=none error=sandbox"),
                         result.stdout + result.stderr)
        self.assertIn(f"{WORK}/tmp", lines[1])
        self.assertIn("書き込みを許可", lines[1])

    def test_worker_that_ends_at_once_with_a_failure_is_told_at_the_start_and_wait_names_the_cause(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        wait = "python3 pdh/scripts/pdh.py worker wait implement-1"
        output = self.advance(AGENT, f"step=PDH-implement-change did=started-worker waiting=agent reason=worker-failed next={wait}",
                              "--request", request, mode="fail", PDH_NEXT_EARLY_SECONDS="10")
        self.assertIn("needs: 起こした worker implement-1 は、すぐに 0 以外（rc=1）で終わった。", output)
        waited = self.pdh("worker", "wait", "implement-1", "--seconds", "0", env=self.environment())
        lines = waited.stdout.splitlines()
        self.assertTrue(lines[0].startswith("FAILED name=implement-1 rc=1 engine=codex"), waited.stdout)
        self.assertEqual(lines[1], "detail: 認証できていない。PM を起こす側で、worker の CLI がログインの情報"
                                   "（keychain、~/.claude、~/.codex）と通信に届くようにする", waited.stdout)

    def test_implementer_that_stops_part_of_the_work_holds_next_until_the_reason_is_resolved(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        stopped = "stop: 並び順を保つには DB に列を足す必要がある"
        environment = self.environment(FAKE_RESULT=f"{stopped}\n並び順の表示は直した。")
        self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", request,
                     FAKE_RESULT=environment["FAKE_RESULT"])
        run = self.ended("implement-1")
        # The implementer is told when to stop and how to say so.
        self.assertIn("結果の1行目を `stop: <理由>` にします", (run / "prompt.md").read_text(encoding="utf-8"))
        self.assertIn("DB や他者が使う契約", (run / "prompt.md").read_text(encoding="utf-8"))
        note = f"note: 実装の worker implement-1 は作業の一部を止めて返した（{stopped}）。"
        waited = self.pdh("worker", "wait", "implement-1", "--seconds", "0", env=environment)
        self.assertIn(note, waited.stdout)
        self.write("app.txt", "sorted\n")
        partially_fixed = self.commit("Commit what the implementer changed")
        self.assertIn(note, self.status()[2])
        # A result that does not begin so is not a stop.
        result = (run / "result.md").read_text(encoding="utf-8")
        (run / "result.md").write_text(f"並び順の表示は直した。\n{stopped}\n", encoding="utf-8")
        self.assertNotIn("止めて返した", self.status()[2])
        (run / "result.md").write_text(result, encoding="utf-8")
        # `next` starts no reader on a stopped implementation, and says what resolves it.
        output = self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=implement-stopped "
                                     "next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>")
        self.assertIn(f"needs: 実装の worker implement-1 が止めた（{stopped}。", output)
        self.assertIn("止めた理由を解消する。依頼を出し直す（python3 pdh/scripts/pdh.py next --request <依頼ファイル>）か、"
                      "AC を変えるなら人に聞く", output)
        self.assertEqual(len(self.workers()), 1)
        self.evidence(("review", "counterexample"), partially_fixed)
        self.commit("Record AC evidence while the implementation is stopped")
        self.advance(AGENT, "step=PDH-review-counterexample did=none waiting=agent reason=implement-stopped "
                           "next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>")
        self.assertEqual(len(self.workers()), 1)
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])
        # A new request is taken, and once an implementer returns without stopping the reader starts.
        self.advance(WORKER, "step=PDH-review-counterexample did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait implement-2", "--request", request)
        self.receive("implement-2")
        self.record_observations_for_review(partially_fixed)
        self.advance(WORKER, "step=PDH-review-change did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait review-1")

    def test_worker_does_not_start_a_worker(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        inside = {**self.environment(), "PDH_WORKER": "implement-9"}
        result = self.pdh("next", "--request", request, env=inside)
        lines = result.stdout.splitlines()
        self.assertEqual((result.returncode, lines[0]),
                         (FAILED, f"pdh-next: ticket={NAME} step=PDH-implement-change did=none waiting=none error=from-worker"),
                         result.stdout + result.stderr)
        self.assertIn("PDH_WORKER=implement-9", lines[1])
        started = self.pdh("worker", "start", "implement", request, env=inside)
        self.assertEqual(started.returncode, 77, started.stdout + started.stderr)
        self.assertIn("の中からは worker を起こさない", started.stderr)
        self.assertEqual(self.workers(), [])
        # Reading is not refused.
        self.assertEqual(self.pdh("status", env=inside).returncode, AGENT)

    def test_implementer_that_cannot_be_started_names_the_setting_for_one_engine(self):
        self.build("product")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        result = self.pdh("next", "--request", request, env={**self.environment(), "PATH": "/usr/bin:/bin"})
        lines = result.stdout.splitlines()
        self.assertEqual((result.returncode, lines[0]),
                         (FAILED, f"pdh-next: ticket={NAME} step=PDH-implement-change did=none waiting=none error=no-cli"),
                         result.stdout + result.stderr)
        self.assertIn("workers.implement.engine", lines[1])
        self.assertIn('`{"workers": {"implement": {"engine": "pm"}}}`', lines[1])
        self.assertNotIn("自前実装", result.stdout)

    def record_observations_for_review(self, revision):
        self.evidence(("review",), revision)
        return self.commit("Record observations and the counterexample before reviewing the diff")

    def test_parallel_ticket_counts_its_own_changes_and_uses_the_start_base_for_readers_and_approval(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", 'default_branch: "main"\n' + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        self.build("product", "evidence", "counterexample", "review", "suite", "approval")
        self.write("other.txt", "another ticket closed before start\n")
        squash = self.commit("Squash a separate ticket")
        self.git("checkout", "-qb", "feature")
        self.assertIn("other.txt", self.git("diff", "--name-only", self.agreed, "HEAD").splitlines())
        for command, (code, lines, output) in (("status", self.status()), ("next", self.next())):
            with self.subTest(command=command, state="before implementation"):
                self.assertEqual(code, AGENT, output)
                self.assertIn("step=PDH-implement-change", lines[0])

        self.write("app.txt", "this ticket\n")
        revision = self.commit("Implement the ticket")
        code, lines, output = self.status()
        self.assertEqual(code, AGENT, output)
        self.assertIn("step=PDH-verify-behavior", lines[0])
        self.evidence(("counterexample", "review"), revision)
        self.commit("Record observations")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1")
        for kind, name in (("counterexample", "review-1"), ("diff-full", "review-2")):
            with self.subTest(kind=kind):
                prompt = self.receive(name)
                worker = next(worker for worker in self.workers() if worker["name"] == name)
                self.assertEqual(worker["kind"], kind)
                self.assertIn("-before\n+this ticket", prompt)
                self.assertNotIn("other.txt", prompt)
                self.assertEqual(worker["base"], squash)
        self.receive_passing_suite("suite-1")
        self.evidence((), revision)
        head = self.commit("Record the counterexample, diff review and suite")
        for command, (code, lines, output) in (("status", self.status()), ("next", self.next())):
            with self.subTest(command=command, state="approval"):
                self.assertEqual(code, HUMAN, output)
                self.assertIn("step=PDH-close-ticket", lines[0])
                self.assertIn(f"git diff {squash}..{head}", output)

    def test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready(self):
        """制約: 手元のベースが無いか古い Git を使う場合は、ぶつかりの検査を省く。"""
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        self.build("product", "evidence", "counterexample", "review", "suite", "approval")
        self.write("other.txt", "already on main at start\n")
        self.commit("Squash a separate ticket")
        self.git("checkout", "-qb", "feature")
        git = shutil.which("git")
        wrapper = self.fake / "bin/git"
        wrapper.write_text('#!/usr/bin/env bash\n'
                           'for arg in "$@"; do [[ "$arg" != --write-tree ]] || exit 129; done\n'
                           'exec "$TEST_REAL_GIT" "$@"\n')
        wrapper.chmod(0o755)
        env = self.environment(TEST_REAL_GIT=git)
        result = self.pdh("status", env=env)
        self.assertIn("step=PDH-implement-change", result.stdout, result.stderr)
        self.git("branch", "-m", "main", "parked-main")
        self.assertIn("step=PDH-verify-behavior", self.status()[1][0])
        self.git("branch", "-m", "parked-main", "main")

        self.write("app.txt", "this ticket\n")
        revision = self.commit("Implement the ticket")
        self.evidence((), revision)
        self.commit("Record observations")
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite")
        self.git("checkout", "-q", "main")
        self.write("app.txt", "different change from main\n")
        self.commit("Squash a conflicting change")
        self.git("checkout", "-q", "feature")
        ready = self.pdh("ready", WORK, self.agreed, env=env)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        self.git("branch", "-m", "main", "parked-main")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

    def test_ready_resolves_the_same_base_branch_as_ticket_close(self):
        self.git("branch", "-M", "main")
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "conflicting-target")
        self.write("app.txt", "different change from the target\n")
        self.commit("Squash a conflicting change")
        self.git("checkout", "-qb", "feature", "main")
        initial = self.git("rev-parse", "HEAD")
        for config, setting, fields, expected in (
            (".ticket-config.yaml", "default_branch: main\n",
             "base_branch: 'conflicting-target' # ticket override\nmerge_to: main\n", "conflicting-target"),
            (".ticket-config.yaml", "default_branch: main\n",
             'base_branch: "DEFAULT"\nmerge_to: conflicting-target\n', "conflicting-target"),
            (".ticket-config.yml", "default_branch: conflicting-target\n", "", "conflicting-target"),
            (".ticket-config.yaml", "worktree_mode: true\n", "", "main"),
            (".ticket-config.yaml", "default_branch: main\n", "", None),
        ):
            with self.subTest(config=config, fields=fields):
                self.write(config, setting + PRE_CLOSE_COMMAND + "\n")
                self.build("approval")
                self.write(f"{WORK}/ticket.md", "---\n" + fields + "---\n[完了条件](scope.md)\n")
                if expected == "main":
                    self.git("branch", "-f", "main", "conflicting-target")
                elif config.endswith(".yaml"):
                    self.write(".ticket-config.yml", "default_branch: conflicting-target\n" + PRE_CLOSE_COMMAND + "\n")
                revision = self.commit("Set the ticket close target")
                self.evidence((), revision)
                self.commit("Record observations on this branch")
                self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
                self.commit("Record the suite")
                result = self.pdh("ready", WORK, self.agreed)
                self.assertEqual(result.returncode, 1 if expected else 0, result.stdout + result.stderr)
                if expected:
                    self.assertIn(f"git merge {expected}", result.stderr.splitlines()[-1])
            self.git("branch", "-f", "main", initial)
            self.git("reset", "--hard", initial)
            (self.repo / "current-ticket").unlink()

    def test_agreement_on_the_feature_excludes_the_base_merge_and_approval_can_read_the_combined_tree(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "agent/issue-153")
        self.build("product", "evidence", "counterexample", "review", "suite", "approval")
        self.git("checkout", "-q", "main")
        self.write("other.txt", "base change\n")
        self.commit("Squash a separate ticket")
        self.git("checkout", "-q", "agent/issue-153")
        self.git("merge", "--no-edit", "main")
        for command, (code, lines, output) in (("status", self.status()), ("next", self.next())):
            with self.subTest(command=command, state="merge only"):
                self.assertEqual(code, AGENT, output)
                self.assertIn("step=PDH-implement-change", lines[0])

        self.write("app.txt", "this ticket\n")
        revision = self.commit("Implement the ticket")
        self.evidence(("review",), revision)
        self.commit("Record observations and counterexample")
        code, lines, output = self.next()
        self.assertEqual(code, WORKER, output)
        self.assertIn("step=PDH-review-change", lines[0])
        prompt = self.receive("review-1")
        with self.subTest(state="reader"):
            base = self.workers()[0]["base"]
            self.assertEqual(self.git("cat-file", "-t", base), "tree")
            self.assertIn("-before\n+this ticket", prompt)
            self.assertNotIn("other.txt", prompt)
        self.evidence((), revision)
        self.commit("Record diff review")
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite")
        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        command, = re.findall(r"`(git diff [^`]+)`", output)
        diff = subprocess.run(["sh", "-c", command], cwd=self.repo, capture_output=True, text=True, check=True).stdout
        self.assertIn("-before\n+this ticket", diff)
        self.assertNotIn("other.txt", diff)

    def test_base_merge_keeps_the_review_but_conflict_resolution_goes_to_the_fix_reader(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"], cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "feature")
        self.build("review", "approval")
        code, lines, output = self.next()
        self.assertEqual(code, WORKER, output)
        self.assertIn("step=PDH-review-change", lines[0])
        self.receive("review-1")
        reviewed = self.workers()[0]["commit"]
        self.evidence((), reviewed)
        self.commit("Record the diff review")

        self.git("checkout", "-q", "main")
        self.write("other.txt", "another ticket\n")
        self.commit("Squash a change to a different file")
        self.git("checkout", "-q", "feature")
        self.git("merge", "--no-edit", "main")
        merged = self.git("rev-parse", "HEAD")
        self.assertIn("step=PDH-verify-behavior", self.status()[1][0])
        self.evidence((), merged)
        path = self.repo / WORK / "evidence.md"
        current_records = path.read_text()
        summary, records = current_records.split("## counterexample", 1)
        self.write(f"{WORK}/evidence.md", summary + "## counterexample" + records.replace(merged, reviewed))
        self.commit("Refresh only the AC observations")
        self.assertIn("step=PDH-review-counterexample", self.status()[1][0])
        self.write(f"{WORK}/evidence.md", current_records.replace(f"- ok | {merged} | 合意から", f"- ok | {reviewed} | 合意から"))
        self.commit("Refresh counterexample and keep the original review")
        with self.subTest(state="suite needs refreshing"):
            code, lines, output = self.status()
            self.assertEqual(code, AGENT, output)
            self.assertIn("step=PDH-check-readiness", lines[0])
            self.assertIn("suite-pass", output)
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite after bringing in main")
        with self.subTest(state="merge only"):
            for command in (self.status, self.next):
                code, lines, output = command()
                self.assertEqual(code, HUMAN, output)
                self.assertIn("step=PDH-close-ticket", lines[0])
                self.assertNotIn("今の版の製品を読んだもの", output)
            self.assertEqual(len(self.workers()), 1)
        with self.subTest(state="ready after merge"):
            ready = self.pdh("ready", WORK, self.agreed)
            self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

        self.git("checkout", "-q", "main")
        self.write("app.txt", "change from main\n")
        self.write("other.txt", "another change from main\n")
        self.commit("Squash a conflict and an independent change")
        self.git("checkout", "-q", "feature")
        merging = subprocess.run(["git", "merge", "--no-edit", "main"], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(merging.returncode, 1, merging.stdout + merging.stderr)
        self.assertIn("CONFLICT", merging.stdout)
        with self.subTest(state="merge in progress"):
            # 制約: status は取り込み前の HEAD のぶつかりを伝え、取り込み中とは案内しない。
            code, lines, output = self.status()
            self.assertEqual(code, AGENT, output)
            self.assertIn("step=PDH-check-readiness", lines[0])
            missing = next(line for line in lines if line.startswith("missing:"))
            self.assertIn("app.txt", missing)
            self.assertIn("git merge main", missing)
        self.write("app.txt", "resolved content\n")
        resolved = self.commit("Resolve the conflict")
        self.evidence(("review",), resolved)
        self.commit("Refresh observations after the resolution")
        code, lines, output = self.next()
        self.assertEqual(code, WORKER, output)
        self.assertIn("step=PDH-review-change", lines[0])
        worker = self.workers()[-1]
        prompt = self.receive(worker["name"])
        self.assertEqual(worker["kind"], "diff-fix")
        self.assertIn("-<<<<<<< ", prompt)
        self.assertIn("-change from main", prompt)
        self.assertIn("+resolved content", prompt)
        self.assertNotIn("other.txt", prompt)

    def prepare_suite_with_local_base(self, *omit):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n" + PRE_CLOSE_COMMAND + "\n")
        self.commit("Use main as the close target")
        probe = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", "HEAD"],
                               cwd=self.repo, capture_output=True)
        if probe.returncode:
            self.skipTest("requires git merge-tree --write-tree")
        self.git("checkout", "-qb", "feature")
        self.configure_counting_suite()
        (self.repo / "scripts/test-all.sh").chmod(0o755)
        self.commit("Make the counting suite executable")
        self.build("suite", "approval", *omit)

    def advance_suite_base(self, *paths):
        self.git("checkout", "-q", "main")
        for path in paths:
            self.write(path, "change from main\n")
        self.commit("Squash a separate ticket")
        self.git("checkout", "-q", "feature")

    def assert_suite_needs_base_merge(self, path, *, reader=False, conflict=False):
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
        message = ready.stderr.splitlines()[-1].removeprefix("pdh: ")
        self.assertIn(repr(path), message)
        action = "ぶつかりを直して commit する" if conflict else "commit する"
        self.assertIn(f"worktree で `git merge main` を実行し、{action}", message)

        code, lines, output = self.next(PDH_SUITE_RERUN="")
        self.assertIn("needs: " + message, lines, output)
        if reader:
            self.assertEqual(code, WORKER, output)
            self.assertIn("step=PDH-review-change did=started-worker waiting=worker", lines[0], output)
            self.assertEqual([worker["kind"] for worker in self.workers()], ["diff-full"], output)
            self.receive("review-1")
        else:
            self.assertEqual(code, AGENT, output)
            self.assertIn("step=PDH-check-readiness did=none waiting=agent", lines[0], output)
            self.assertEqual(self.workers(), [], output)
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [], output)
        self.assertFalse((self.repo / WORK / "suite-pass").exists(), output)

    def test_suite_waits_for_base_merge_then_runs_once(self):
        self.prepare_suite_with_local_base()
        self.advance_suite_base("two  spaces.txt")
        self.assert_suite_needs_base_merge("two  spaces.txt")

        self.git("merge", "--no-edit", "main")
        merged = self.git("rev-parse", "HEAD")
        self.assertIn("step=PDH-verify-behavior", self.status()[1][0])
        self.evidence((), merged)
        evidence = self.repo / WORK / "evidence.md"
        self.write(f"{WORK}/evidence.md", evidence.read_text().replace(
            f"- ok | {merged} | 合意から", f"- ok | {self.candidate} | 合意から"))
        head = self.commit("Refresh observations and counterexample after merge")
        self.start_suite("suite-1")
        self.receive_passing_suite("suite-1")
        self.assertEqual((self.repo / WORK / "suite-pass").read_text(), head + "\n")
        self.commit("Record the suite after bringing in main")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        code, lines, output = self.status()
        self.assertEqual(code, HUMAN, output)
        self.assertIn("step=PDH-close-ticket", lines[0], output)
        self.assertEqual([worker["commit"] for worker in self.workers(".git/pdh-workers/workers.json")], [head])
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run"])

    def test_suite_waits_for_base_merge_even_with_a_cached_pass(self):
        self.prepare_suite_with_local_base()
        subprocess.run(["./scripts/test-all.sh"], cwd=self.repo, timeout=10, check=True,
                       env={**os.environ, "PDH_SUITE_RERUN": ""})
        result, = (self.repo / ".git/pdh-suite").glob("*.txt")
        self.assertEqual(result.read_text().splitlines()[-1], self.git("rev-parse", "HEAD"))
        self.advance_suite_base("other.txt")
        self.assert_suite_needs_base_merge("other.txt")

    def test_reader_starts_while_suite_waits_for_base_merge(self):
        self.prepare_suite_with_local_base("review")
        self.advance_suite_base("two  spaces.txt")
        self.assert_suite_needs_base_merge("two  spaces.txt", reader=True)

    def test_reader_starts_while_suite_waits_for_conflicting_base(self):
        self.prepare_suite_with_local_base("review")
        self.advance_suite_base("app.txt")
        self.assert_suite_needs_base_merge("app.txt", reader=True, conflict=True)

    def test_suite_starts_when_advanced_base_only_changes_excluded_paths(self):
        self.prepare_suite_with_local_base()
        self.advance_suite_base("tickets/another-ticket/scope.md", "docs/known-limits.md")
        self.start_suite("suite-1")
        self.receive_passing_suite("suite-1")

    def test_suite_starts_without_a_local_base(self):
        self.prepare_suite_with_local_base()
        self.advance_suite_base("other.txt")
        self.git("branch", "-m", "main", "parked-main")
        self.start_suite("suite-1")
        self.receive_passing_suite("suite-1")

    def assert_diff_review_request(self, prompt, *, fix=False):
        for text in ("AC に照らして次の5つだけ",
                     "1. AC どおりに動かない所（実装の抜け、誤った条件や分岐）",
                     "2. 失敗を成功として通す所",
                     "3. 初回合意の版でできていたことが落ちる所",
                     "4. 通るが何も確かめていない試験",
                     "5. AC より多いことをしているコード（AC に無い場面のための分岐や仕組み、AC と関係のない変更）",
                     "ファイルと行、5つのどれか、AC のどの項目に反するか"
                     "（(3) は代わりに、初回合意の版で動き今の版で動かない手順）、起きる場面",
                     "AC に無い使われ方を探して挙げない", "新しい要件は足さない"):
            self.assertIn(text, prompt)
        self.assertNotIn("差分が壊す既存の使い方", prompt)
        if fix:
            first = "まず、前の指摘を1件ずつ、修正の差分で直ったか"
            second = "次に、修正の差分が新しく持ち込んだものだけ"
            self.assertIn(first, prompt)
            self.assertIn(second, prompt)
            self.assertLess(prompt.index(first), prompt.index(second))

    def assert_implementation_material(self, request, prompt):
        body = (self.repo / request).read_text(encoding="utf-8")
        brief = (self.repo / "product-brief.md").read_text(encoding="utf-8")
        criteria = [line for line in (self.repo / WORK / "scope.md").read_text(encoding="utf-8").splitlines()
                    if line.startswith("- ")]
        self.assertIn(body, prompt)
        self.assertIn(brief, prompt)
        self.assertLess(prompt.index(body), prompt.index(brief))
        for criterion in criteria:
            self.assertIn(criterion, prompt)
            self.assertLess(prompt.index(brief), prompt.index(criterion))

    def test_whole_diff_is_read_once_and_then_only_the_fix(self):
        self.build("review", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait review-"
        head = self.git("rev-parse", "HEAD")
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}1")
        self.assertIn(f"差分の起点は {self.agreed}", output)
        prompt = self.receive("review-1")
        self.receive_passing_suite("suite-1")
        worker, = self.workers()
        self.assertEqual((worker["kind"], worker["base"], worker["commit"], worker["engine"]),
                         ("diff-full", self.agreed, head, "claude"))
        for expected in ("# Brief", f"- {CRITERION}", "# 現在の制約", "-before\n+after", "差分の全体を読んでください"):
            self.assertIn(expected, prompt)
        self.assert_diff_review_request(prompt)
        # What the implementer observed and the test results are not given.
        self.assertNotIn("一覧に期待した結果が表示された", prompt)
        self.assertNotIn("名前が一致した", prompt)
        # The whole diff was read at this product: the PM reads the result, and no second reader starts.
        output = self.advance(AGENT, "step=PDH-review-change did=none waiting=agent reason=read-used next=write-record")
        self.assertIn("差分の全体を読むのは1回", output)
        self.assertIn("AC ごとの証拠と `counterexample` の行を今の版で取り直してから、", output)
        diff_needs, = [line for line in self.status()[1] if line.startswith("needs: (1)・(2)")]
        self.assertIn(diff_needs, output)
        self.assert_filing_needs(output.splitlines())
        self.assertNotIn("利用者への影響から `accepted` か範囲外かを決める", output)
        self.assertEqual(len(self.workers()), 1)
        self.write("app.txt", "fixed\n")
        fixed = self.commit("Fix what the reader found")
        self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
        self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=needs-pm next=write-record")
        self.assertEqual(len(self.workers()), 1)
        read_head = self.record_observations_for_review(fixed)
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}2")
        self.assertIn(f"{head} からの修正の差分だけを渡した", output)
        prompt = self.receive("review-2")
        self.receive_passing_suite("suite-2")
        self.assertEqual([(worker["kind"], worker["base"], worker["commit"]) for worker in self.workers()],
                         [("diff-full", self.agreed, head), ("diff-fix", head, read_head)])
        self.assertIn("-after\n+fixed", prompt)
        self.assertNotIn("-before", prompt)
        self.advance(AGENT, "step=PDH-review-change did=none waiting=agent reason=read-used next=write-record")
        # The record is the PM's to write; with it the next record that is missing comes up.
        self.evidence((), fixed)
        self.commit("Record the review")
        output = self.advance(HUMAN, "step=PDH-close-ticket did=none waiting=human reason=needs-human next=ask-human")
        # The review line names a product that a reader read; the counterexample line has no reader behind it.
        self.assertNotIn("note: `diff-review` の行はあるが、", output)
        self.assertIn("note: `counterexample` の行はあるが、", output)
        # The product changes and the PM puts the new revision into the review line without a reader:
        # on a ticket whose readers `next` started, that line does not carry the step, for status or for ready.
        self.write("app.txt", "later\n")
        later = self.commit("Change the product once more")
        self.evidence((), later)
        self.commit("Record a review that no reader was asked for")
        self.expect("PDH-review-change", "agent", AGENT, "今の製品を読んだ読み手の記録が無い")
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the suite")
        ready = self.pdh("ready", WORK, self.agreed)
        self.assertNotEqual(ready.returncode, 0)
        self.assertIn("今の製品を読んだ読み手の記録が無い", ready.stderr)
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}3")
        self.assertIn(f"{read_head} からの修正の差分だけを渡した", output)
        self.receive("review-3")
        self.assertIn("step=PDH-close-ticket ", self.status()[1][0])

    def argv(self, name):
        return (self.fake / name).read_text(encoding="utf-8").rstrip("\0").split("\0")

    def test_each_fix_goes_on_with_the_conversation_before_it(self):
        self.write(f"{WORK}/tests/sample.txt", "A ticket test\n")
        self.build("product", "review", "suite", "approval")
        request = self.fake / "request.md"
        self.write(request, "一覧の並び順を直す。\n")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        different_session = "33333333-3333-3333-3333-333333333333"
        # The first implementation and the first reading start conversations of their own.
        self.advance(WORKER, f"step=PDH-implement-change did=started-worker waiting=worker next={wait}implement-1", "--request", request)
        self.assert_implementation_material(request, self.receive("implement-1"))
        self.assertNotIn("resume", self.argv("codex.argv.1"))
        self.write("app.txt", "after\n")
        implemented = self.commit("Implement")
        self.record_observations_for_review(implemented)
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-1")
        self.receive("review-1")
        self.receive_passing_suite("suite-1")
        self.assertNotIn("--resume", self.argv("claude.argv"))
        first = self.workers()[-1]
        self.assertEqual(first["tree"], f"{WORK}/tmp/workers/review-1/.tree")
        # An older PDH stored the same checkout without the leading dot.
        first["tree"] = first["tree"].removesuffix(".tree") + "tree"
        workers = self.workers()
        workers[-1]["tree"] = first["tree"]
        self.write(f"{WORK}/workers.json", json.dumps({"version": 1, "workers": workers}))
        # A fix goes on with the implementer's conversation: Codex is resumed with the id it printed.
        self.write(request, "読み手の指摘を直す。\n")
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}implement-2",
                              "--request", request, FAKE_SESSION=different_session)
        self.assertIn("implement-1 の会話を再開した", output)
        prompt = self.receive("implement-2")
        self.assertEqual(self.argv("codex.argv.2")[:3], ["exec", "resume", SESSION])
        self.assertNotIn("あなたは実装の担当です", prompt)
        self.assert_implementation_material(request, prompt)
        self.assertEqual(self.workers()[-1]["resumed"], "implement-1")
        self.write("app.txt", "fixed\n")
        fixed = self.commit("Fix what the reader found")
        read_head = self.record_observations_for_review(fixed)
        # The reader of the fix goes on with the reader before it, in a new checkout where that one's was.
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-2",
                     FAKE_SESSION=different_session, FAKE_TICKET=WORK, FAKE_RECORD_MARK="一覧の画面と保存の処理")
        self.assert_reader_checkout("review-2")
        prompt = self.receive("review-2")
        self.receive_passing_suite("suite-2")
        argv = self.argv("claude.argv")
        self.assertEqual(argv[argv.index("--resume") + 1], CLAUDE_SESSION)
        tree = self.repo / first["tree"]
        self.assertEqual(((self.fake / "claude.cwd").read_text().strip(), (self.fake / "claude.head").read_text().strip()),
                         (str(tree), read_head))
        self.assertIn(f"今回の checkout: {tree}（対象の commit {read_head}）", prompt)
        self.assert_diff_review_request(prompt, fix=True)
        self.assertIn("-after\n+fixed", prompt)
        # Its conversation holds the rest: neither the Brief, nor the AC, nor the earlier results are given again.
        for absent in ("# Brief", f"- {CRITERION}", "前の読み手の結果", "会話を引き継いでいない読み手"):
            self.assertNotIn(absent, prompt)
        self.assertEqual(self.workers()[-1]["resumed"], "review-1")
        self.assertFalse(tree.exists())
        # The CLIs printed a different id on the second run. Both third runs still use the first id.
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}implement-3",
                     "--request", request)
        self.receive("implement-3")
        with self.subTest(worker="implement-3", check="resume"):
            self.assertEqual(self.argv("codex.argv.3")[:3], ["exec", "resume", SESSION])
            self.assertEqual(self.workers()[-1]["resumed"], "implement-2")
        self.write("app.txt", "fixed again\n")
        self.record_observations_for_review(self.commit("Fix once more"))
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-3")
        self.receive("review-3")
        argv = self.argv("claude.argv")
        with self.subTest(worker="review-3", check="resume"):
            self.assertIn("--resume", argv)
            self.assertEqual(argv[argv.index("--resume") + 1], CLAUDE_SESSION)
            self.assertEqual(self.workers()[-1]["resumed"], "review-2")

        def values(entry):
            if isinstance(entry, dict):
                for value in entry.values():
                    yield from values(value)
            elif isinstance(entry, list):
                for value in entry:
                    yield from values(value)
            elif isinstance(entry, str):
                yield entry

        for worker in self.workers():
            with self.subTest(worker=worker["name"], check="fields"):
                self.assertFalse({"watched", "session"} & worker.keys())
            with self.subTest(worker=worker["name"], check="paths"):
                for value in values(worker):
                    self.assertFalse(Path(value).is_absolute(), value)
                if worker["role"] == "implement":
                    self.assertEqual(worker["request"], "request.md")

    def test_missing_worker_output_starts_new_conversations(self):
        self.build("product", "review", "suite", "approval")
        request = f"{WORK}/tmp/request.md"
        self.write(request, "一覧の並び順を直す。\n")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step=PDH-implement-change did=started-worker waiting=worker next={wait}implement-1",
                     "--request", request)
        self.receive("implement-1")
        self.write("app.txt", "after\n")
        self.record_observations_for_review(self.commit("Implement"))
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-1")
        self.receive("review-1")
        self.receive_passing_suite("suite-1")
        for worker in self.workers():
            shutil.rmtree(self.repo / worker["dir"])

        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}implement-2",
                     "--request", request)
        implementation = self.receive("implement-2")
        self.write("app.txt", "fixed\n")
        self.record_observations_for_review(self.commit("Fix what the reader found"))
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-2")
        reading = self.receive("review-2")
        with self.subTest(role="implement"):
            self.assertEqual(self.argv("codex.argv.2")[:2], ["exec", "--dangerously-bypass-approvals-and-sandbox"])
            self.assertNotIn("resumed", self.workers()[-2])
            self.assertIn("あなたは実装の担当です", implementation)
        with self.subTest(role="review"):
            self.assertNotIn("--resume", self.argv("claude.argv"))
            self.assertNotIn("resumed", self.workers()[-1])
            for expected in ("# Brief", f"- {CRITERION}", "前に差分を読んだ読み手の指摘を受けて"):
                self.assertIn(expected, reading)

        missing = "review-1 の result.md が残っていないため、その指摘を新しい読み手に渡していない。"
        self.assertIn(f"note: {missing}", output)
        self.assertIn(f"## 前の読み手の結果\n\n### review-1\n\n{missing}", reading)

    def test_changed_criteria_start_a_new_review_conversation(self):
        self.build("review", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-1")
        self.receive("review-1")
        self.receive_passing_suite("suite-1")
        self.write("app.txt", "fixed\n")
        self.record_observations_for_review(self.commit("Fix the first finding"))
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-2")
        self.receive("review-2")
        self.receive_passing_suite("suite-2")
        # Give the two results distinct contents so one cannot be included in place of the other.
        previous = [("review-1", "全体の差分で見つけた指摘。\n一覧の表示を確かめる。\n"),
                    ("review-2", "修正の差分で見つけた指摘。\n")]
        for worker, (name, result) in zip(self.workers(), previous, strict=True):
            self.assertEqual(worker["name"], name)
            self.write(f"{worker['dir']}/result.md", result)
        reworded = "利用者が結果を一覧で確認できる"
        self.write(f"{WORK}/scope.md", f"- {reworded}\n")
        self.write(f"{WORK}/progress.md", f"- ac-check | {reworded} | 一覧の画面 | 表示できる\n", append=True)
        revised = self.commit("Reword the criterion")
        self.write(f"{WORK}/progress.md", f"- re-agreement | {self.agreed} | {revised} | 文言 | 今のまま | 直す | Q2=1 直す\n",
                   append=True)
        self.commit("Record the re-agreement")
        self.write("app.txt", "fixed again\n")
        fixed = self.commit("Fix once more")
        self.write(f"{WORK}/evidence.md", f"- {reworded} | {fixed} | 一覧を観察した\n"
                   f"\n## counterexample\n- ok | {fixed} | 一覧を再読込した | 結果が残った | 継続\n")
        self.commit("Record observations under the revised criterion")
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}review-3")
        prompt = self.receive("review-3")
        self.assertNotIn("--resume", self.argv("claude.argv"))
        self.assertNotIn("resumed", self.workers()[-1])
        for expected in ("# Brief", f"- {reworded}", "前に差分を読んだ読み手の指摘を受けて"):
            self.assertIn(expected, prompt)

        self.assert_diff_review_request(prompt, fix=True)
        self.assertIn("## 前の読み手の結果", prompt)
        for name, result in previous:
            self.assertIn(f"### {name}\n\n{result}", prompt)
        self.assertNotIn("その指摘を新しい読み手に渡していない", output)

    def test_fix_is_read_twice_and_the_third_time_is_the_humans_to_decide(self):
        self.build("review", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait review-"

        def fix(text):
            self.write("app.txt", f"{text}\n")
            revision = self.commit(f"Fix: {text}")
            self.expect("PDH-verify-behavior", "agent", AGENT, "validated files differ")
            self.record_observations_for_review(revision)

        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}1")
        self.receive("review-1")
        self.receive_passing_suite("suite-1")
        fix("first")
        # A reader that failed is not one of the two.
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}2",
                              mode="fail", PDH_NEXT_EARLY_SECONDS="10")
        self.assertIn("needs: 起こした worker review-2 は、すぐに 0 以外", output)
        failed = self.pdh("worker", "wait", "review-2", "--seconds", "0", env=self.environment())
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.wait_suite("suite-2", 0, "DONE", 0)
        output = self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}3")
        self.assertIn(f"needs: {WORK}/suite-pass を commit", output)
        self.receive("review-3")
        fix("second")
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}4")
        self.receive("review-4")
        self.receive_passing_suite("suite-3")
        # No change of the product since: asking again starts nobody and counts nothing.
        self.advance(AGENT, "step=PDH-review-change did=none waiting=agent reason=read-used next=write-record")
        # An answer to another question, asked after that reading, is not an answer about reading once more.
        self.request("open", "AC3 の文言を直してよいですか。")
        self.request("close", "Q1", "Q1=1 直してよい")
        fix("third")
        # Two fixes were read. A third round is not started; the human decides what becomes of what is left.
        output = self.expect("PDH-review-change", "human", HUMAN, "修正の差分を 2 回読ませたが、今の製品を読んだ読み手の記録が無い")
        self.assertIn(f"needs: 残っている指摘: 最後の読み手 review-4 の結果は {WORK}/tmp/workers/review-4/result.md", output)
        self.assertIn("直す／`accepted` にする／範囲外として起票する／もう1回読ませる", output)
        self.assert_filing_needs(output.splitlines())
        self.assertIn("request open", output)
        output = self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human")
        self.assertIn("review-4", output)
        self.assert_filing_needs(output.splitlines())
        self.assertEqual(len(self.workers()), 4)
        # The flag alone is not the human's answer.
        self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human", "--allow-reread")
        self.assertEqual(len(self.workers()), 4)
        # With the answer on record, one more reading is started, on the PM's word.
        self.request("open", "残った指摘をどうしますか。")
        self.request("close", "Q2", "Q2=4 もう1回読ませる")
        allow = "python3 pdh/scripts/pdh.py next --allow-reread"
        returncode, lines, output = self.status()
        self.assertEqual((returncode, lines[0]), (AGENT, f"pdh-status: ticket={NAME} step=PDH-review-change waiting=agent next={allow}"),
                         output)
        self.advance(AGENT, f"step=PDH-review-change did=none waiting=agent reason=needs-allow next={allow}")
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}5", "--allow-reread")
        self.receive("review-5")
        self.receive_passing_suite("suite-4")
        self.assertEqual(self.workers()[-1].get("allowed_by"), "Q2")
        # That answer is used up: after another change the human is asked again.
        fix("fourth")
        self.expect("PDH-review-change", "human", HUMAN, "修正の差分を 3 回読ませたが")
        self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human", "--allow-reread")
        self.assertEqual(len(self.workers()), 5)
        self.request("open", "もう1回読ませますか。")
        self.assertIn("#reread-limit |", (self.repo / WORK / "requests.md").read_text().split("## Q3 open")[1])
        code, _, output = self.request("cancel", "Q3", "Q3=1 もう1回読ませる、という選択肢を取り下げる。")
        self.assertEqual(code, 0, output)
        status = self.expect("PDH-review-change", "human", HUMAN, "修正の差分を 3 回読ませたが")
        self.assertIn("\nasked: none\n", status)
        for args in ((), ("--allow-reread",)):
            self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human", *args)
        self.assertEqual(len(self.workers()), 5)

    def test_next_has_the_full_goal_when_a_worker_starts_and_while_it_runs(self):
        self.write("product-brief.md", "# Brief\n\n- 使う人: 一覧を使う人。\n- 完成時の操作と結果: 一覧が出る。\n")
        self.write(".pdh-config.json", json.dumps({"prompts": {"report": ["一つ目の文", "二つ目の文"]}}))
        self.commit("Configure the report prompt")
        self.build("review", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait review-1"
        self.advance(WORKER, f"step=PDH-review-change did=started-worker waiting=worker next={wait}", mode="sleep")
        for _ in range(2):
            self.advance(WORKER, f"step=PDH-review-change did=none waiting=worker reason=worker-running next={wait}")

    def test_counterexample_is_looked_for_once(self):
        self.write(f"{WORK}/tests/sample.txt", "A ticket test\n")
        self.build("evidence", "review", "counterexample", "approval")
        inspection = {"FAKE_TICKET": WORK, "FAKE_RECORD_MARK": "一覧の画面と保存の処理"}
        wait = "python3 pdh/scripts/pdh.py worker wait review-"
        self.expect("PDH-verify-behavior", "agent", AGENT, CRITERION)
        self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=needs-pm next=write-record")
        self.assertEqual(self.workers(), [])
        self.evidence(("review", "counterexample"), self.candidate)
        self.commit("Record observations before looking for a counterexample")
        self.expect("PDH-review-counterexample", "agent", AGENT, "counterexample")
        self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}1", **inspection)
        prompt = self.receive("review-1")
        self.receive("review-2")
        self.assert_reader_checkout("review-2")
        self.assertEqual(self.workers()[0]["kind"], "counterexample")
        for expected in ("AC の試験は通るのに AC を満たしていない場面を1つ選んで",
                         "AC の外の場面は選ばない",
                         "選んだ場面、その場面が反する AC、利用者と同じ入口から試す手順、何が見えれば失敗か",
                         "-before\n+after", f"{WORK}/tests/", "外部のサービスと本番のデータには触れません"):
            self.assertIn(expected, prompt)
        for absent in ("一覧に期待した結果が表示された", "差分が触れる既存の使い方", "既存機能の退行を見つけたら"):
            self.assertNotIn(absent, prompt)
        output = self.advance(AGENT, "step=PDH-review-counterexample did=none waiting=agent reason=read-used next=write-record")
        self.assertIn("`needs-fix` は PDH-implement-change、`unverified` は PDH-verify-behavior に戻る。"
                      + RESCOPE_GUIDANCE, output)
        self.assertIn("反例を新しく探すのは作業ごとに原則1回", output)
        self.assert_filing_needs(output.splitlines())
        self.assertIn(f"needs: 今の製品を読んだ差分の読み手の結果は {WORK}/tmp/workers/review-2/result.md", output)
        self.assertIn("needs: 反例を試した結果・差分の読み手の指摘・全体試験の結果がそろってから、"
                      "直すことと AC を変える問いを一度にまとめる", output)
        self.assertEqual([worker["kind"] for worker in self.workers()], ["counterexample", "diff-full"])
        self.assertFalse(self.workers(".git/pdh-workers/workers.json"))

    def test_next_waits_to_start_suite_with_or_without_readers(self):
        suite_record = ".git/pdh-workers/workers.json"
        for readers in (False, True):
            with self.subTest(readers=readers):
                baseline, held = NextTest(), NextTest()
                for fixture in (baseline, held):
                    self.addCleanup(fixture.doCleanups)
                    fixture.setUp()
                    fixture.configure_counting_suite()
                    omit = ("review", "counterexample") if readers else ()
                    fixture.build(*omit, "suite", "approval")
                expected = baseline.pdh("next", env=baseline.environment())
                started = time.monotonic()
                with held_validation_lock(held.repo / WORK, 3):
                    result = held.pdh("next", env=held.environment())
                output = result.stdout + result.stderr
                self.assertEqual(expected.returncode, WORKER, expected.stdout + expected.stderr)
                self.assertEqual(result.returncode, WORKER, output)
                first = result.stdout.splitlines()[0]
                self.assertEqual(first, expected.stdout.splitlines()[0], output)
                worker = "review-1" if readers else "suite-1"
                self.assertIn(f"did=started-worker waiting=worker next=python3 pdh/scripts/pdh.py worker wait {worker}", first)
                self.assertGreaterEqual(time.monotonic() - started, 3, output)
                self.assertEqual(sum(line.startswith("did: ") for line in result.stdout.splitlines()), 3 if readers else 1, output)
                self.assertEqual([entry["name"] for entry in held.workers(suite_record)], ["suite-1"])
                self.assertEqual([entry["name"] for entry in held.workers()], ["review-1", "review-2"] if readers else [])

    def test_suite_lock_timeout(self):
        """制約: 全体試験の前に lock が空かないと next は時間切れで busy を返す。"""
        self.build("suite", "approval")
        wait = 1.5
        with held_validation_lock(self.repo / WORK):
            started = time.monotonic()
            result = self.pdh_with_short_lock_wait(wait, "next", env=self.environment())
            self.assert_lock_timeout(result, time.monotonic() - started, wait)
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])

    def test_suite_lock_uses_the_time_left_after_locating_the_ticket(self):
        self.build("suite", "approval")
        script = """
import sys
import time
from types import SimpleNamespace
sys.path.insert(0, "pdh/scripts")
import pdh
import pdh_status

locate = pdh_status.locate
def slow_locate(ticket_dir):
    located = locate(ticket_dir)
    # Simulate using up the wait budget before reaching the validation.
    pdh.time = SimpleNamespace(monotonic=lambda: time.monotonic() + 61)
    return located

pdh_status.locate = slow_locate
raise SystemExit(pdh.main())
"""
        with held_validation_lock(self.repo / WORK):
            started = time.monotonic()
            result = subprocess.run([sys.executable, "-B", "-c", script, "next"], cwd=self.repo,
                                    capture_output=True, text=True)
            elapsed = time.monotonic() - started
        output = result.stdout + result.stderr
        self.assertLess(elapsed, 30, output)
        self.assertEqual(result.returncode, FAILED, output)
        self.assertTrue(result.stdout.splitlines()[0].endswith(" error=busy"), output)
        self.assertIn("detail: チケットのディレクトリの lock が 60 秒以内に空かなかった", result.stdout)
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])

    def test_suite_lock_timeout_keeps_started_reader_results(self):
        self.build("review", "counterexample", "suite", "approval")
        wait = 1.5
        with held_validation_lock(self.repo / WORK):
            started = time.monotonic()
            result = self.pdh_with_short_lock_wait(wait, "next", env=self.environment())
            elapsed = time.monotonic() - started
        output = result.stdout + result.stderr
        lines = result.stdout.splitlines()
        self.assertEqual(result.returncode, WORKER, output)
        self.assertIn("did=started-worker waiting=worker next=python3 pdh/scripts/pdh.py worker wait review-1", lines[0])
        self.assertEqual(sum(line.startswith("did: ") for line in lines), 2, output)
        needs = [line for line in lines if line.startswith("needs: ") and "全体試験を起こさなかった" in line]
        self.assertEqual(len(needs), 1, output)
        self.assertIn(f"チケットのディレクトリの lock が {wait} 秒以内に空かなかった", needs[0], output)
        self.assertGreaterEqual(elapsed, wait, output)
        self.assertEqual([entry["name"] for entry in self.workers()], ["review-1", "review-2"])
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])

    def test_constraint_deferred_evidence_is_requested_after_reviews_and_suite(self):
        """制約: 費用欄の内容にかかわらず、deferred の確認は読み手と試験のあとまで求めない。"""
        costly = "利用者が API の応答を確認できる"
        self.install_coverage_check()
        self.build("review", "counterexample", "suite", "approval", "checked", extra_criterion=costly)
        self.write(f"{WORK}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧\tmanual\tlist\n")
        deferred = f"- {costly} | {self.agreed} | deferred: {DEFERRED_COST}\n"
        self.evidence(("review", "counterexample"), self.candidate, extra=deferred)
        self.commit("Defer the costly evidence with coverage and checklist still open")
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.assertIn("C2: PDH-check-readiness", self.coverage("bind", stdout=True))
        self.commit("Record the list result before review")

        wait = "python3 pdh/scripts/pdh.py worker wait "
        start = "did=started-worker waiting=worker"
        self.expect("PDH-review-counterexample", "agent", AGENT, "## counterexample")
        output = self.advance(WORKER, f"step=PDH-review-counterexample {start} next={wait}review-1")
        for name in ("review-1", "review-2", "suite-1"):
            self.assertIn(f"needs: {wait}{name} ", output)
        self.receive("review-1")
        self.receive("review-2")
        self.wait_suite("suite-1", 0, "DONE", 0)

        self.write("app.txt", "fixed after the diff review\n")
        fixed = self.commit("Fix the product after reading the diff")
        output = self.expect("PDH-verify-behavior", "agent", AGENT, "'app.txt'")
        self.assertNotIn(costly, output)
        self.evidence(("review", "counterexample"), fixed, extra=deferred)
        self.commit("Refresh the evidence line while leaving the old coverage result")
        output = self.expect("PDH-verify-behavior", "agent", AGENT, "verify-coverage.sh が通る記録")
        self.assertIn("validated files differ", output)
        self.assertIn("'app.txt'", output)
        self.coverage("observe", "list", "一覧に結果が表示された")
        self.assertIn("C2: PDH-check-readiness", self.coverage("bind", stdout=True))
        self.commit("Refresh only the ordinary evidence")
        output = self.advance(WORKER, f"step=PDH-review-counterexample {start} reason=head-changed next={wait}review-3")
        self.assertIn(f"needs: {wait}suite-2 ", output)
        self.receive("review-3")
        self.evidence((), fixed, extra=deferred)
        self.commit("Record the counterexample and diff review of the fixed version")
        self.receive_passing_suite("suite-2")
        self.commit("Record the suite on the fixed version")
        output = self.advance(AGENT, "step=PDH-check-readiness did=none waiting=agent reason=needs-pm next=write-record")
        self.assertTrue(any(line.startswith("missing: ") and costly in line and DEFERRED_COST in line
                            for line in output.splitlines()), output)
        self.assertIn("今の版で確かめ", output)

        suite_record = ".git/pdh-workers/workers.json"
        before = (self.workers(), self.workers(suite_record))
        coverage_path = self.repo / WORK / "coverage-results.json"
        early_result, = json.loads(coverage_path.read_text())["rows"]
        self.write(f"{WORK}/tests/api-probe.txt", "API の応答を表示する\n")
        self.write(f"{WORK}/tests/coverage.tsv", "C2\t応答\tmanual\tapi\n", append=True)
        observed = self.commit("Add the missing probe and map the observations")
        self.coverage("observe", "api", "API の結果が表示された")
        self.coverage("bind")
        self.assertIn(early_result, json.loads(coverage_path.read_text())["rows"])
        self.evidence((), fixed, extra=f"- {costly} | {observed} | API の結果が表示された\n")
        self.write(f"{WORK}/checklist.md", "- [x] 一覧と API の結果を照合する。\n  basis: 両方が一致した。\n")
        self.commit("Record the deferred evidence and coverage")
        self.advance(HUMAN, "step=PDH-close-ticket did=none waiting=human reason=needs-human next=ask-human")
        self.assertEqual((self.workers(), self.workers(suite_record)), before)

    def test_readers_and_suite_start_together_and_block_all_new_work(self):
        hold = 'while [ ! -f "$FAKE_DIR/release-reader" ]; do sleep 0.05; done\n'
        (self.fake / "bin/claude").write_text(CLAUDE.replace("\n", "\n" + hold, 1), encoding="utf-8")
        self.configure_counting_suite('until [ -f .git/suite-continue ]; do sleep 0.1; done\n')
        self.addCleanup(lambda: self.write(".git/suite-continue", ""))
        self.write("pdh/checks/verify-coverage.sh",
                   '# check: カバレッジの記録。\n# why: 記録がそろうまで起動を待つ。\n'
                   'test -f .git/coverage-verified\n')
        self.commit("Configure the fixture coverage check")
        self.build("review", "counterexample", "suite", "approval", "checked")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        for check in ("verify-checklist.sh", "verify-coverage.sh"):
            output = self.advance(AGENT, "step=PDH-verify-behavior did=none waiting=agent reason=needs-pm next=write-record")
            self.assertIn(f"missing: {check} が通る記録", output)
            self.assertEqual(self.workers(), [])
            self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])
            if check == "verify-checklist.sh":
                self.write(f"{WORK}/checklist.md", "- [x] 一覧を開く。\n  basis: 一覧が開いた。\n")
                self.commit("Check the observations")
        self.write(".git/coverage-verified", "")
        output = self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1",
                              mode="sleep")
        names = ("review-1", "review-2", "suite-1")
        self.assertEqual(sum(line.startswith("did: ") for line in output.splitlines()), len(names))
        for name in names:
            self.assertTrue(any(line.startswith(f"needs: {wait}{name} ") for line in output.splitlines()), output)
        readers = self.workers()
        self.assertEqual([(worker["name"], worker["kind"]) for worker in readers],
                         [("review-1", "counterexample"), ("review-2", "diff-full")])
        for worker in readers:
            self.assertEqual(worker["tree"], f"{worker['dir']}/.tree")
            tree = self.repo / worker["tree"]
            self.assertTrue(tree.is_dir())
            self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tree, text=True).strip(),
                             worker["commit"])
        status = self.expect("PDH-review-counterexample", "worker", WORKER, ", ".join(names))
        self.assertIn(f"next={wait}review-1", status)
        request = f"{WORK}/tmp/request.md"
        self.write(request, "実装を直す。\n")
        for args in ((), ("--request", request), ("--allow-reread",)):
            output = self.advance(WORKER, "step=PDH-review-counterexample did=none waiting=worker reason=worker-running "
                                  f"next={wait}review-1", *args)
            self.assertIn(", ".join(names), output)
        manual = self.pdh("worker", "start", "review", request, env=self.environment())
        self.assertEqual(manual.returncode, 75, manual.stdout + manual.stderr)
        self.assertIn("同じ役割（review）の worker review-1", manual.stderr)
        self.assertEqual(self.workers(), readers)
        self.assertEqual([worker["name"] for worker in self.workers(".git/pdh-workers/workers.json")], ["suite-1"])
        self.write(".git/suite-continue", "")
        self.wait_suite("suite-1", 0, "DONE", 0)

    def test_parallel_reader_failures_count_as_one_attempt_per_job(self):
        self.check_parallel_reader_failures(rollback=False)

    def test_unrecorded_parallel_reader_failures_count_as_one_attempt_per_job(self):
        self.check_parallel_reader_failures(rollback=True)

    def check_parallel_reader_failures(self, *, rollback):
        self.build("review", "counterexample", "approval")
        for first in (1, 3):
            _, _, output = self.next(mode="fail")
            names = [f"review-{first}", f"review-{first + 1}"]
            self.assertEqual([(worker["name"], worker["kind"]) for worker in self.workers()][-2:],
                             list(zip(names, ("counterexample", "diff-full"))), output)
            for name in names:
                self.ended(name)
                waited = self.pdh("worker", "wait", name, "--seconds", "0", env=self.environment())
                self.assertEqual(waited.returncode, 1, waited.stdout + waited.stderr)
                self.assertIn(f"FAILED name={name}", waited.stdout)
            if rollback:
                if first == 3:
                    # The first pair has only output directories, and the second still has its records.
                    mixed = self.expect("PDH-review-counterexample", "human", HUMAN, "続けて 2 回")
                    self.assertRegex(mixed, r"終わった（(?:review-1、review-3|review-2、review-4)）")
                (self.repo / WORK / "workers.json").unlink()
            if first == 1:
                status = self.expect("PDH-review-counterexample", "agent", AGENT, "counterexample")
                self.assertIn("waiting=agent next=python3 pdh/scripts/pdh.py next", status)
            else:
                status = self.expect("PDH-review-counterexample", "human", HUMAN,
                                     "review の worker が続けて 2 回、0 以外で終わった")
                self.assertRegex(status, r"終わった（(?:review-1、review-3|review-2、review-4)）")
            if rollback:
                missing = "、".join(f"review-{number}" for number in range(1, first + 2))
                self.assertIn(f"note: 出力のディレクトリがあるのに {WORK}/workers.json に記録が無い worker: {missing}", status)

    def test_constraint_counterexample_fix_uses_one_of_two_diff_rereads(self):
        """制約: 反例だけで修正した版にも修正の差分の読み手を起こし、上限に数える。"""
        self.build("review", "counterexample", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1")
        self.receive("review-1")
        self.receive("review-2")
        self.wait_suite("suite-1", 0, "DONE", 0)
        self.assertEqual(self.next()[0], AGENT)

        for index, (content, name) in enumerate((("counterexample fixed", "review-3"), ("diff fixed", "review-4")), 2):
            old_text = (self.repo / "app.txt").read_text().strip()
            self.write("app.txt", content + "\n")
            fixed = self.commit(f"Fix: {content}")
            self.evidence(("review", "counterexample"), fixed)
            self.commit("Refresh AC evidence")
            output = self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}{name}")
            self.assertIn(f"needs: {wait}suite-{index}", output)
            self.assertIn(f"-{old_text}\n+{content}", self.receive(name))
            self.wait_suite(f"suite-{index}", 0, "DONE", 0)
            self.assertEqual(self.next()[0], AGENT)
        self.write("app.txt", "third fix\n")
        fixed = self.commit("Fix a third time")
        self.evidence(("review", "counterexample"), fixed)
        self.commit("Refresh AC evidence again")
        output = self.advance(AGENT, "step=PDH-review-counterexample did=none waiting=agent reason=read-used next=write-record")
        self.assertNotIn("needs: 今の製品を読んだ差分の読み手の結果は", output)
        self.record_observations_for_review(fixed)
        self.advance(HUMAN, "step=PDH-review-change did=none waiting=human reason=reread-limit next=ask-human")
        self.assertEqual([worker["kind"] for worker in self.workers()],
                         ["counterexample", "diff-full", "diff-fix", "diff-fix"])
        self.assertEqual(len(self.workers(".git/pdh-workers/workers.json")), 3)

    def test_suite_launch_error_returns_the_started_readers_and_waits(self):
        self.build("review", "counterexample", "suite", "approval")
        self.write("pdh/checks/test-phase.sh",
                   '# check: 全体試験の前の検査。\n# why: 起動の一部が失敗する場面を試す。\n'
                   'test "${PDH_PHASE:-}" != test\n')
        revision = self.commit("Refuse the suite precheck")
        self.evidence(("review", "counterexample"), revision)
        self.commit("Refresh the observations")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        output = self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1")
        self.assertIn(f"needs: {wait}review-2", output)
        self.assertIn("needs: pdh/checks/test-phase.sh: check failed", output)
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])

    def test_reader_launch_reuses_a_passing_suite_without_starting_it(self):
        self.configure_counting_suite()
        (self.repo / "scripts/test-all.sh").chmod(0o755)
        self.commit("Make the suite executable")
        self.build("review", "counterexample", "suite", "approval")
        head = self.git("rev-parse", "HEAD")
        subprocess.run(["./scripts/test-all.sh"], cwd=self.repo, timeout=10, check=True)
        wait = "python3 pdh/scripts/pdh.py worker wait "
        output = self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1",
                              "--allow-reread")
        self.assertIn(f"needs: {wait}review-2 ", output)
        self.assertIn(f"needs: {WORK}/suite-pass を commit", output)
        self.assertEqual((self.repo / WORK / "suite-pass").read_text(), head + "\n")
        self.assertEqual(self.workers(".git/pdh-workers/workers.json"), [])
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run"])

    def test_counterexample_and_suite_start_for_an_agreement_without_diff_review(self):
        self.git("branch", "-M", "main")
        self.write(".ticket-config.yaml", "default_branch: main\n")
        gate = self.repo / "pdh/scripts/pdh.py"
        original = gate.read_bytes()
        gate.unlink()
        self.commit("Use an agreement from before the diff review gate")
        self.build("review", "counterexample", "suite", "approval")
        gate.write_bytes(original)
        candidate = self.commit("Install the current gate")
        self.evidence(("review", "counterexample"), candidate)
        self.commit("Record the observations under the current gate")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        output = self.advance(WORKER, f"step=PDH-review-counterexample did=started-worker waiting=worker next={wait}review-1")
        self.assertIn(f"needs: {wait}suite-1 ", output)
        self.assertEqual([worker["kind"] for worker in self.workers()], ["counterexample"])
        self.receive("review-1")
        self.receive_passing_suite("suite-1")

    def test_unreceived_suite_of_an_earlier_version_does_not_hold_the_readers(self):
        self.build("review", "counterexample", "suite", "approval")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        start = "step=PDH-review-counterexample did=started-worker waiting=worker"
        self.advance(WORKER, f"{start} next={wait}review-1")
        self.receive("review-1")
        self.receive("review-2")
        self.wait_suite("suite-1", 0, "DONE", 0)

        request = f"{WORK}/tmp/request.md"
        self.write(request, "読み手の指摘を直す。\n")
        self.advance(WORKER, f"{start} next={wait}implement-1", "--request", request)
        self.receive("implement-1")
        suite_record = ".git/pdh-workers/workers.json"
        self.assertEqual([worker["state"] for worker in self.workers(suite_record)], ["RUNNING"])
        self.write("app.txt", "fixed after the diff review\n")
        fixed = self.commit("Fix the product after reading the diff")
        self.evidence(("review", "counterexample"), fixed)
        head = self.commit("Refresh AC evidence on the fixed version")

        output = self.advance(WORKER, f"{start} reason=head-changed next={wait}review-3")
        self.assertIn("HEAD が変わった", output)
        self.assertIn(f"needs: {wait}review-3 ", output)
        self.assertIn(f"needs: {wait}suite-2 ", output)
        self.assertEqual(sum(line.startswith("did: ") for line in output.splitlines()), 2)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())
        self.assertEqual([(worker["name"], worker["kind"]) for worker in self.workers()][-1],
                         ("review-3", "diff-fix"))
        self.assertEqual([(worker["name"], worker["state"]) for worker in self.workers(suite_record)],
                         [("suite-1", "DONE"), ("suite-2", "RUNNING")])
        self.assertEqual(self.workers(suite_record)[-1]["commit"], head)

    def test_unreceived_suite_does_not_hold_the_readers_that_failed(self):
        self.build("review", "counterexample", "suite", "approval")
        head = self.git("rev-parse", "HEAD")
        wait = "python3 pdh/scripts/pdh.py worker wait "
        start = "step=PDH-review-counterexample did=started-worker waiting=worker"
        self.advance(WORKER, f"{start} next={wait}review-1", mode="fail")
        for name in ("review-1", "review-2"):
            self.ended(name)
            result = self.pdh("worker", "wait", name, "--seconds", "0", env=self.environment())
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn(f"FAILED name={name}", result.stdout)
        self.wait_suite("suite-1", 0, "DONE", 0)

        output = self.advance(WORKER, f"{start} next={wait}review-3", mode="sleep")
        self.assertIn(f"did: commit {head} の全体試験が exit 0 で終わった", output)
        self.assertIn(f"needs: {WORK}/suite-pass を commit", output)
        self.assertIn(f"needs: {wait}review-3 ", output)
        self.assertIn(f"needs: {wait}review-4 ", output)
        self.assertEqual((self.repo / WORK / "suite-pass").read_text(), head + "\n")
        self.assertEqual([(worker["name"], worker["kind"]) for worker in self.workers()][-2:],
                         [("review-3", "counterexample"), ("review-4", "diff-full")])
        self.assertEqual([(worker["name"], worker["state"]) for worker in self.workers(".git/pdh-workers/workers.json")],
                         [("suite-1", "DONE")])

    def assert_open_request_after_failed_suite(self, step, tested):
        output = self.advance(HUMAN, f"step={step} did=ran-test waiting=human reason=open-request next=write-record")
        lines = output.splitlines()
        self.assertTrue(any(line.startswith(f"did: commit {tested} の全体試験が exit 1 で止まった。出力は ")
                            for line in lines), output)
        self.assertIn("needs: 出力を確認し、python3 pdh/scripts/pdh.py next をもう一度実行する", lines)
        self.assertIn("needs: 開いている依頼: Q1 進めてよいですか。（人の返事を待っている）。"
                      "返事を待つあいだに進められる作業（reason=test-failed）: 上の needs: のとおり", lines)

    def test_open_request_after_failed_suite_at_readiness(self):
        self.build("suite", "approval")
        tested = self.git("rev-parse", "HEAD")
        self.start_suite("suite-1", PDH_FIXTURE_SUITE="1")
        self.asked()
        self.wait_suite("suite-1", 1, "FAILED", 1)
        self.assert_open_request_after_failed_suite("PDH-check-readiness", tested)

    def test_open_request_after_failed_suite_at_counterexample(self):
        self.build("review", "counterexample", "suite", "approval")
        tested = self.git("rev-parse", "HEAD")
        step = "PDH-review-counterexample"
        wait = "python3 pdh/scripts/pdh.py worker wait "
        self.advance(WORKER, f"step={step} did=started-worker waiting=worker next={wait}review-1",
                     PDH_FIXTURE_SUITE="1")
        self.receive("review-1")
        self.receive("review-2")
        self.asked()
        self.wait_suite("suite-1", 1, "FAILED", 1)
        self.assert_open_request_after_failed_suite(step, tested)
        self.assertEqual([worker["name"] for worker in self.workers()], ["review-1", "review-2"])

    def test_open_request_leaves_an_unreceived_reader_as_the_agents_turn(self):
        self.build("review", "counterexample", "approval")
        step = "PDH-review-counterexample"
        wait = "python3 pdh/scripts/pdh.py worker wait review-1"
        self.advance(WORKER, f"step={step} did=started-worker waiting=worker next={wait}")
        self.asked()
        self.ended("review-1")
        self.ended("review-2")
        self.advance(AGENT, f"step={step} did=none waiting=agent reason=result-unreceived next={wait}")

    def test_open_request_after_passing_suite_has_no_agent_reason(self):
        self.build("suite", "approval")
        self.start_suite("suite-1")
        self.asked()
        self.wait_suite("suite-1", 0, "DONE", 0)
        commit = f'git add {WORK}/suite-pass && git commit -m "Record suite-pass"'
        output = self.advance(HUMAN, "step=PDH-check-readiness did=ran-test waiting=human reason=open-request "
                              f"next={commit}")
        self.assertIn("needs: 開いている依頼: Q1 進めてよいですか。（人の返事を待っている）。"
                      "返事を待つあいだに進められる作業: 上の needs: のとおり", output.splitlines())

    def test_failed_suite_receipt_keeps_its_reason_when_readers_start(self):
        self.build("suite", "approval")
        tested = self.git("rev-parse", "HEAD")
        self.start_suite("suite-1", PDH_FIXTURE_SUITE="3")
        self.wait_suite("suite-1", 1, "FAILED", 3)
        self.evidence(("review", "counterexample"), self.candidate)
        self.commit("Return the reader records for correction")
        self.asked()

        wait = "python3 pdh/scripts/pdh.py worker wait "
        output = self.advance(WORKER, "step=PDH-review-counterexample did=started-worker waiting=worker "
                              f"reason=test-failed next={wait}review-1", "--allow-reread", mode="sleep")
        self.assertIn(f"did: commit {tested} の全体試験が exit 3 で止まった", output)
        self.assertIn("needs: 出力を確認し", output)
        self.assertIn(f"needs: {wait}review-2 ", output)
        self.assertIn(f"needs: {wait}suite-2 ", output)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_finished_suite_covers_record_and_ticket_test_commits(self):
        self.configure_counting_suite('exit "${PDH_FIXTURE_SUITE:-0}"\n')
        self.build("suite", "approval")
        marker = self.repo / WORK / "suite-pass"
        # The failed run adds the ticket test. After the successful run, edit that tracked file.
        test_path = f"{WORK}/tests/new-test.txt"
        for index, rc in enumerate((3, 0), 1):
            with self.subTest(rc=rc):
                self.assertEqual((self.repo / test_path).exists(), index == 2)
                suite_head = self.git("rev-parse", "HEAD")
                self.start_suite(f"suite-{index}", PDH_SUITE_RERUN="1", PDH_FIXTURE_SUITE=str(rc))
                self.wait_suite(f"suite-{index}", int(bool(rc)), "FAILED" if rc else "DONE", rc)
                self.write(f"{WORK}/progress.md", f"試験後の記録 {index}。\n", append=True)
                self.write(test_path, f"試験 {index}\n")
                new_head = self.commit("Record ticket notes and test changes")
                self.assertNotEqual(new_head, suite_head)
                self.evidence((), new_head)
                self.commit("Refresh AC evidence for the changed ticket tests")
                code, lines, output = self.next()
                self.assertEqual(code, AGENT, output)
                if rc:
                    self.assertIn("reason=test-failed", lines[0])
                    self.assertFalse(marker.exists())
                else:
                    self.assertTrue(marker.is_file(), output)
                    self.assertEqual(marker.read_text(), suite_head + "\n")
                    ready = self.pdh("ready", WORK, self.agreed)
                    self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
                    self.expect("PDH-close-ticket", "human", HUMAN, "完了の承認")

    def start_suite(self, name, **options):
        output = self.advance(WORKER, "step=PDH-check-readiness did=started-worker waiting=worker "
                              f"next=python3 pdh/scripts/pdh.py worker wait {name}", **options)
        self.assertNotIn("pdh.py test", output)
        return output

    def wait_suite(self, name, code, state, rc=None, seconds=8):
        result = self.pdh("worker", "wait", name, "--seconds", str(seconds), env=self.environment())
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        first = result.stdout.splitlines()[0]
        self.assertTrue(first.startswith(f"{state} name={name}"), result.stdout)
        if rc is not None:
            self.assertIn(f"rc={rc}", first)

    def receive_passing_suite(self, name):
        self.wait_suite(name, 0, "DONE", 0)
        code, lines, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertIn("did=ran-test", lines[0])
        self.assertIn(f"next=git add {WORK}/suite-pass", lines[0])

    def configure_counting_suite(self, body="", *, helper=True):
        header = SUITE_HEADER + "\n" if helper else ""
        self.write("scripts/test-all.sh", "#!/usr/bin/env bash\n" + header + COUNT_SUITE + body)
        self.commit("Configure the suite")

    def configure_shebang_suite(self, shebang, body, *, helper, mode):
        header = SUITE_HEADER + "\n" if helper else ""
        self.write("scripts/test-all.sh", shebang + "\n" + header + body + 'echo "test B: ok"\n')
        (self.repo / "scripts/test-all.sh").chmod(mode)
        revision = self.commit("Configure a suite that relies on shebang options")
        self.evidence((), revision)
        return self.commit("Record the observations of the new suite")

    def assert_suite_first_line_guidance(self, output, first_line):
        did = next(line for line in output.splitlines() if line.startswith("did: "))
        self.assertIn(f"scripts/test-all.sh の1行目は `{first_line}`", did)
        self.assertIn("needs: 全体試験の標準エラー（出力のディレクトリの stderr.txt）の最初に"
                      "1行目のプログラムの誤りがあれば、本体の試験は回っておらず、1行目を直せば本体が回る。", output)

    def run_suite_worker(self, name, manual, head, *, helper, first_line=None, **environment):
        self.start_suite(name, **environment)
        run = self.ended(name, ".git/pdh-workers/workers.json")
        rc = int((run / "rc.txt").read_text())
        self.wait_suite(name, int(rc != 0), "FAILED" if rc else "DONE", rc)
        code, lines, output = self.next(**environment)
        suite_pass = self.repo / WORK / "suite-pass"
        passed_head = suite_pass.read_text().strip() if suite_pass.exists() else None
        suite_pass.unlink(missing_ok=True)
        saved = list((self.repo / ".git/pdh-suite").glob("*.txt"))
        for path in saved:
            path.unlink()

        self.assertEqual((rc, (run / "stdout.txt").read_text()), (manual.returncode, manual.stdout), output)
        self.assertEqual(code, AGENT, output)
        self.assertIn(f"exit {rc}", output)
        self.assertEqual(passed_head, None if rc else head)
        if rc:
            self.assertIn("reason=test-failed", lines[0])
            if first_line is not None:
                self.assertIn(f"出力は .git/pdh-workers/{name}", output)
                self.assert_suite_first_line_guidance(output, first_line)
            else:
                self.assert_old_suite_failure_guidance(output, head, name, f"exit {rc}")
        else:
            self.assertIn(f"did: commit {head} の全体試験が exit 0 で終わった。出力は .git/pdh-workers/{name}。"
                          f"{WORK}/suite-pass に {head} を書いた", lines, output)
            self.assertIn(f"needs: {WORK}/suite-pass を commit し、python3 pdh/scripts/pdh.py next をもう一度実行する",
                          lines, output)
        self.assertEqual(len(saved), int(helper and rc == 0))

    def assert_old_suite_failure_guidance(self, output, head, name, end):
        lines = output.splitlines()
        self.assertIn(f"did: commit {head} の全体試験が {end} で止まった。出力は .git/pdh-workers/{name}", lines, output)
        self.assertIn("needs: 出力を確認し、python3 pdh/scripts/pdh.py next をもう一度実行する", lines, output)
        self.assertNotIn("stderr.txt", output)

    def check_suite_worker_matches_direct_launch(self, cases, *, helper, **environment):
        self.build("suite", "approval")
        for number, (shebang, body) in enumerate(cases, 1):
            with self.subTest(shebang=shebang, helper=helper):
                head = self.configure_shebang_suite(shebang, body, helper=helper, mode=0o755)
                with tempfile.TemporaryDirectory(dir=self.fake) as checkout:
                    subprocess.run(["git", "clone", "-q", str(self.repo), checkout], check=True)
                    direct = subprocess.run(["./scripts/test-all.sh"], cwd=checkout, stdin=subprocess.DEVNULL,
                                            env={**os.environ, **self.environment(**environment)},
                                            capture_output=True, text=True, timeout=20)
                self.run_suite_worker(f"suite-{number}", direct, head, helper=helper, first_line=shebang, **environment)

    def test_failed_direct_suite_reports_its_first_line_even_when_the_interpreter_cannot_start(self):
        self.build("suite", "approval")
        for number, (shebang, displayed) in enumerate((
            ("#!/pdh-test-interpreter-does-not-exist", "#!/pdh-test-interpreter-does-not-exist"),
            ("#!/bin/bash\r", r"#!/bin/bash\r"),
        ), 1):
            with self.subTest(shebang=shebang):
                head = self.configure_shebang_suite(shebang, "echo body\n", helper=False, mode=0o755)
                name = f"suite-{number}"
                self.start_suite(name)
                run = self.ended(name, ".git/pdh-workers/workers.json")
                rc = int((run / "rc.txt").read_text())
                self.assertNotEqual(rc, 0)
                self.assertEqual((run / "stdout.txt").read_text(), "")
                self.assertIn("/scripts/test-all.sh", (run / "stderr.txt").read_text().splitlines()[0])
                output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent "
                                      "reason=test-failed next=write-record")
                self.assertIn(f"commit {head} の全体試験が exit {rc} で止まった。出力は .git/pdh-workers/{name}", output)
                self.assert_suite_first_line_guidance(output, displayed)
                self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_failed_symlinked_suite_reports_the_first_line_of_its_target_at_launch(self):
        self.build("suite", "approval")
        shebang = "#!/pdh-test-interpreter-does-not-exist -e -u"
        self.write("ci/run-tests.sh", shebang + "\necho body\n")
        (self.repo / "ci/run-tests.sh").chmod(0o755)
        suite = self.repo / "scripts/test-all.sh"
        suite.unlink()
        suite.symlink_to("../ci/run-tests.sh")
        revision = self.commit("Make the suite a symlink")
        self.evidence((), revision)
        self.commit("Record the observations of the symlinked suite")
        self.start_suite("suite-1")
        run = self.ended("suite-1", ".git/pdh-workers/workers.json")
        self.assertNotEqual(int((run / "rc.txt").read_text()), 0)
        self.assertEqual((run / "stdout.txt").read_text(), "")
        self.write("ci/run-tests.sh", "#!/bin/bash\necho replacement\n")
        output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent "
                              "reason=test-failed next=write-record")
        self.assert_suite_first_line_guidance(output, shebang)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_failed_direct_suite_reports_the_committed_line_without_restarting_the_interpreter(self):
        self.build("suite", "approval")
        self.write("scripts/interpreter", "echo run >> .git/interpreter-runs\nexit 27\n")
        shebang = "#!/bin/bash ./scripts/interpreter"
        self.configure_shebang_suite(shebang, "echo body\n", helper=False, mode=0o755)
        self.start_suite("suite-1")
        self.wait_suite("suite-1", 1, "FAILED", 27)
        self.write("scripts/test-all.sh", "#!/bin/bash\necho rerun >> .git/interpreter-runs\n")
        (self.repo / "scripts/test-all.sh").chmod(0o644)
        output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent "
                              "reason=test-failed next=write-record")
        self.assert_suite_first_line_guidance(output, shebang)
        self.assertEqual((self.repo / ".git/interpreter-runs").read_text(), "run\n")
        self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_failed_direct_suite_keeps_the_old_guidance_without_an_exit_code_or_launch_record(self):
        self.build("suite", "approval")
        head = self.configure_shebang_suite("#!/bin/bash", "exit 27\n", helper=False, mode=0o755)
        record = ".git/pdh-workers/workers.json"
        for number, end in enumerate(("終了コードなし", "exit 27"), 1):
            with self.subTest(end=end):
                name = f"suite-{number}"
                self.start_suite(name)
                self.wait_suite(name, 1, "FAILED", 27)
                if number == 1:
                    self.write(f".git/pdh-workers/{name}/rc.txt", "")
                else:
                    saved = json.loads((self.repo / record).read_text())
                    del saved["workers"][-1]["first_line"]
                    self.write(record, json.dumps(saved))
                output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent "
                                      "reason=test-failed next=write-record")
                self.assert_old_suite_failure_guidance(output, head, name, end)
                self.assertFalse((self.repo / WORK / "suite-pass").exists())

    def test_suite_worker_matches_direct_launch_with_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/bin/sh", "cat <(printf 'substitution\\n')\n")], helper=True)

    def test_suite_worker_matches_direct_launch_without_helper(self):
        self.check_suite_worker_launch_cases(
            [("#!/usr/bin/env bash", "exit 0\n")], helper=False)

    def check_suite_worker_launch_cases(self, cases, *, helper):
        other_bash = self.fake / "bin/bash"
        install_alternate_bash(other_bash)
        print_environment = 'printf "%s\\n" "${LC_ALL:-unset}" "${PDH_TEST_VALUE:-unset}"\n'
        self.check_suite_worker_matches_direct_launch(
            [(shebang, PRINT_SHELL + print_environment + body) for shebang, body in cases],
            helper=helper, PDH_OTHER_BASH=str(other_bash), PDH_TEST_VALUE="inherited", LC_ALL="POSIX")

    def check_suite_worker_preserves_bash_fallback(self, cases, *, helper):
        self.build("suite", "approval")
        for number, (shebang, options, body, mode) in enumerate(cases, 1):
            with self.subTest(shebang=shebang, helper=helper):
                head = self.configure_shebang_suite(shebang, PRINT_SHELL + body, helper=helper, mode=mode)
                manual = subprocess.run(["bash", *options, "scripts/test-all.sh"], cwd=self.repo,
                                        env={**os.environ, **self.environment(), "PDH_SUITE_RERUN": "1"},
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
                for path in (self.repo / ".git/pdh-suite").glob("*.txt"):
                    path.unlink()
                self.run_suite_worker(f"suite-{number}", manual, head, helper=helper)

    def test_suite_worker_preserves_bash_fallback_with_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [("#!/bin/bash -o errexit", ("-o", "errexit"), "false\n", 0o644),
             ("#!/bin/zsh -eu", ("-e",), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644),
             ("# no shebang", (), "false\n", 0o755)], helper=True)

    def test_suite_worker_preserves_bash_fallback_without_helper(self):
        self.check_suite_worker_preserves_bash_fallback(
            [("#!/bin/bash -eu", ("-eu",), 'unset PDH_TEST_UNSET\n: "$PDH_TEST_UNSET"\n', 0o644),
             ("# no shebang", (), "false\n", 0o755)], helper=False)

    def test_constraint_suite_worker_has_no_terminal_or_stdin(self):
        """制約: next は全体試験を端末なしで起こし、stdin に /dev/null を渡す。"""
        self.build("suite", "approval")
        body = '[[ ! -t 0 && ! -t 1 && ! -t 2 && /dev/null -ef /dev/fd/0 ]] || exit 7\n! read -r line || exit 8\n'
        self.configure_shebang_suite("#!/bin/bash", body, helper=False, mode=0o755)
        self.start_suite("suite-1")
        self.wait_suite("suite-1", 0, "DONE", 0)

    def run_with_signal_dispositions(self, int_disposition, quit_disposition, *command, env=None, timeout=15):
        launcher = (
            "import os, signal, sys\n"
            "signal.signal(signal.SIGINT, getattr(signal, sys.argv[1]))\n"
            "signal.signal(signal.SIGQUIT, getattr(signal, sys.argv[2]))\n"
            "os.execvp(sys.argv[3], sys.argv[3:])\n"
        )
        return subprocess.run(
            [sys.executable, "-c", launcher, int_disposition, quit_disposition, *command],
            cwd=self.repo, env=env, capture_output=True, text=True, timeout=timeout,
        )

    def test_manual_suite_starts_with_default_int_and_quit(self):
        self.build("suite", "approval")
        self.configure_shebang_suite("#!/bin/bash", SIGNAL_SUITE, helper=True, mode=0o755)
        commands = (
            ("./scripts/test-all.sh",),
            ("bash", "scripts/test-all.sh"),
            ("sh", "scripts/test-all.sh"),
            (str(self.repo / "scripts/test-all.sh"),),
        )
        for int_disposition in ("SIG_IGN", "SIG_DFL"):
            for quit_disposition in ("SIG_IGN", "SIG_DFL"):
                for command in commands:
                    with self.subTest(sigint=int_disposition, sigquit=quit_disposition, command=command):
                        result = self.run_with_signal_dispositions(
                            int_disposition, quit_disposition, *command,
                            env={**os.environ, "PDH_SUITE_RERUN": "1"},
                        )
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assertIn("int=130 quit=131", result.stdout.splitlines())

    def run_manual_signal_suite(self, expected_int, expected_quit):
        self.build("suite", "approval")
        body = SIGNAL_SUITE + f'[ "$int_rc" = {expected_int} ] && [ "$quit_rc" = {expected_quit} ] || exit 9\n'
        head = self.configure_shebang_suite("#!/bin/bash", body, helper=True, mode=0o755)
        cache = self.repo / ".git/pdh-suite"
        self.assertEqual(list(cache.glob("*.txt")), [])
        environment = os.environ.copy()
        environment.pop("PDH_SUITE_RERUN", None)
        manual = self.run_with_signal_dispositions("SIG_IGN", "SIG_IGN", "./scripts/test-all.sh", env=environment)
        return manual, head, list(cache.glob("*.txt"))

    def test_failed_manual_signal_suite_starts_a_worker_on_next(self):
        manual, _, saved = self.run_manual_signal_suite(0, 0)
        with self.subTest(step="manual"):
            self.assertNotEqual(manual.returncode, 0, manual.stdout + manual.stderr)
            self.assertEqual(saved, [])

        with self.subTest(step="next"):
            output = self.start_suite("suite-1", PDH_SUITE_RERUN="")
            self.assertNotIn("全体試験の記録を使用した", output)
            self.assertFalse((self.repo / WORK / "suite-pass").exists(), output)
            self.wait_suite("suite-1", 1, "FAILED", 9)

    def test_successful_manual_signal_suite_is_reused_on_next(self):
        manual, head, saved = self.run_manual_signal_suite(130, 131)
        with self.subTest(step="manual"):
            self.assertEqual(manual.returncode, 0, manual.stdout + manual.stderr)
            result, = saved
            self.assertEqual(result.read_text().splitlines()[-1], head)

        with self.subTest(step="next"):
            code, lines, output = self.next(PDH_SUITE_RERUN="")
            self.assertEqual(code, AGENT, output)
            self.assertIn(f"commit {head} の全体試験の記録を使用した", output)
            self.assertIn(f"next=git add {WORK}/suite-pass", lines[0])
            self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)
            self.assertFalse((self.repo / ".git/pdh-workers/workers.json").exists())

    def check_suite_worker_starts_with_default_int_and_quit(self, caller_disposition):
        self.build("suite", "approval")
        body = SIGNAL_SUITE + '[[ "$int_rc" = 130 && "$quit_rc" = 131 ]] || exit 9\n'
        head = self.configure_shebang_suite("#!/bin/bash", body, helper=False, mode=0o755)
        manual = self.run_with_signal_dispositions("SIG_DFL", "SIG_DFL", "./scripts/test-all.sh")
        self.assertEqual(manual.returncode, 0, manual.stdout + manual.stderr)
        self.assertIn("int=130 quit=131", manual.stdout)

        started = self.run_with_signal_dispositions(
            caller_disposition, caller_disposition, sys.executable, "pdh/scripts/pdh.py", "next",
            env={**os.environ, **self.environment()}, timeout=None,
        )
        self.assertEqual(started.returncode, WORKER, started.stdout + started.stderr)
        self.assertIn("did=started-worker waiting=worker next=python3 pdh/scripts/pdh.py worker wait suite-1",
                      started.stdout)
        run = self.ended("suite-1", ".git/pdh-workers/workers.json")
        actual = ((run / "rc.txt").read_text().strip(), (run / "stdout.txt").read_text())
        waited = self.pdh("worker", "wait", "suite-1", "--seconds", "0", env=self.environment())
        self.assertEqual(actual, ("0", manual.stdout), waited.stdout + waited.stderr)
        self.assertEqual(waited.returncode, 0, waited.stdout + waited.stderr)
        self.assertIn("DONE name=suite-1 rc=0", waited.stdout)
        code, _, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)

    def test_suite_worker_starts_with_default_int_and_quit(self):
        self.check_suite_worker_starts_with_default_int_and_quit("SIG_DFL")

    def test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them(self):
        self.check_suite_worker_starts_with_default_int_and_quit("SIG_IGN")

    def test_suite_worker_preserves_success_without_shebang_errexit(self):
        self.write("scripts/test-all.sh", '#!/bin/bash\necho "test A: fail"; false\necho "test B: ok"\n')
        self.commit("Configure a suite without shebang errexit")
        self.build("suite", "approval")
        head = self.git("rev-parse", "HEAD")
        self.start_suite("suite-1")
        self.wait_suite("suite-1", 0, "DONE", 0)
        code, _, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertIn("exit 0", output)
        self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)

    def test_suite_starts_a_worker_after_a_manual_run_without_shebang_errtrace(self):
        self.write("scripts/test-all.sh", "#!/bin/bash -E\n" + SUITE_HEADER + "\n" +
                   COUNT_SUITE + 'echo "suite ran"\n')
        (self.repo / "scripts/test-all.sh").chmod(0o755)
        self.commit("Configure a suite that runs with shebang errtrace")
        self.build("suite", "approval")
        manual = subprocess.run(["/bin/bash", "scripts/test-all.sh"], cwd=self.repo,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual((manual.returncode, manual.stdout), (0, "suite ran\n"))
        output = self.start_suite("suite-1")
        self.assertNotIn("全体試験の記録を使用した", output)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())
        self.wait_suite("suite-1", 0, "DONE", 0)

    def test_suite_reuses_a_manual_success_and_writes_the_current_head(self):
        self.configure_counting_suite()
        (self.repo / "scripts/test-all.sh").chmod(0o755)
        self.commit("Make the suite executable")
        self.build("suite", "approval")
        passed = self.git("rev-parse", "HEAD")
        subprocess.run(["./scripts/test-all.sh"], cwd=self.repo, check=True)
        self.write(f"{WORK}/progress.md", "PM の確認。\n", append=True)
        head = self.commit("Record the PM's observation")
        self.assertNotEqual(passed, head)
        code, lines, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertIn(f"commit {passed} の全体試験の記録を使用した", output)
        self.assertIn(f"next=git add {WORK}/suite-pass", lines[0])
        self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)
        self.assertFalse((self.repo / ".git/pdh-workers/workers.json").exists())
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run"])

    def check_suite_retries_after_a_product_file_changes(self, path, *, during_run=False):
        self.configure_counting_suite(
            'if [ -n "${SUITE_CHANGE:-}" ]; then printf "changed\\n" > "$SUITE_CHANGE"; fi\n'
            'if [ "${SUITE_PAUSE:-}" = 1 ]; then\n'
            '  until [ -f .git/suite-continue ]; do sleep 0.05; done\n'
            'fi\n'
        )
        self.build("suite", "approval")
        if during_run:
            self.start_suite("suite-1", SUITE_PAUSE="1")
            try:
                self.wait_for_suite_body()
                self.write(path, "changed by the PM\n")
            finally:
                self.write(".git/suite-continue", "")
        else:
            self.start_suite("suite-1", SUITE_CHANGE=path)
        waited = self.pdh("worker", "wait", "suite-1", "--seconds", "8", env=self.environment())
        received = self.next()
        if path == "app.txt":
            self.git("restore", path)
        else:
            (self.repo / path).unlink()
        retry = self.next()

        with self.subTest(check="worker"):
            self.assertEqual(waited.returncode, 1, waited.stdout + waited.stderr)
            self.assertIn("FAILED name=suite-1", waited.stdout)
        with self.subTest(check="receipt"):
            code, lines, output = received
            self.assertEqual(code, AGENT, output)
            self.assertIn("reason=test-failed", lines[0])
            self.assertIn("試験のあいだに tickets/ の外が変わった", output)
            self.assertIn(path, output)
        with self.subTest(check="retry"):
            code, lines, output = retry
            self.assertEqual(code, WORKER, output)
            self.assertIn("did=started-worker", lines[0])
            self.assertIn("worker wait suite-2", lines[0])
            self.assertFalse((self.repo / WORK / "suite-pass").exists())
            self.receive_passing_suite("suite-2")
            self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run", "run"])

    def test_suite_retries_after_the_body_modifies_a_file(self):
        self.check_suite_retries_after_a_product_file_changes("app.txt")

    def test_suite_passes_when_worker_wait_updates_ticket_workers_during_the_body(self):
        self.configure_counting_suite('until [ -f .git/suite-continue ]; do sleep 0.05; done\n')
        self.build("review", "counterexample", "suite", "approval")
        self.advance(WORKER, "step=PDH-review-counterexample did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait review-1")
        try:
            self.wait_for_suite_body()
            workers = self.repo / WORK / "workers.json"
            before = workers.read_bytes()
            self.receive("review-1")
            self.assertNotEqual(workers.read_bytes(), before)
            self.receive("review-2")
        finally:
            self.write(".git/suite-continue", "")
        self.receive_passing_suite("suite-1")
        self.assertEqual((self.repo / WORK / "suite-pass").read_text(), self.git("rev-parse", "HEAD") + "\n")

    def test_suite_prechecks_reject_invalid_scope_dirty_product_and_failing_checks(self):
        check = "pdh/checks/test-phase.sh"
        # Status verifies the other records before calling the test-phase checks.
        self.write(check, '# check: 試験の前に検査する。\n# why: 試験の実行条件を検査する。\n'
                          'case "${PDH_PHASE:-}" in test) test ! -f .git/reject-test ;; *) exit 6 ;; esac\n')
        self.configure_counting_suite()
        self.build("suite", "approval")
        scope = f"{WORK}/scope.md"
        self.write(scope, "- 合意を変える。\n")
        self.commit("Change the agreed scope without permission")
        for expected in ("no committed re-agreement", "uncommitted paths", f"{check}: check failed (exit 1)"):
            code, _, output = self.next()
            self.assertEqual(code, AGENT, output)
            self.assertIn(expected, output)
            self.assertFalse((self.repo / ".git/suite-runs").exists())
            self.assertFalse((self.repo / ".git/pdh-workers/workers.json").exists())
            if expected == "no committed re-agreement":
                self.git("revert", "--no-edit", "HEAD")
                self.write("dirty.txt", "untracked")
            elif expected == "uncommitted paths":
                (self.repo / "dirty.txt").unlink()
                self.write(".git/reject-test", "")
        (self.repo / ".git/reject-test").unlink()
        self.start_suite("suite-1")
        self.wait_suite("suite-1", 0, "DONE", 0)

    def test_suite_worker_keeps_running_after_the_callers_group_is_killed(self):
        self.configure_counting_suite('until [ -f .git/suite-continue ]; do sleep 0.1; done\n')
        self.build("suite", "approval")
        head = self.git("rev-parse", "HEAD")
        command = [sys.executable, "pdh/scripts/pdh.py", "next"]
        log = self.repo / ".git/next-output"
        with log.open("w") as output, subprocess.Popen(
                ["bash", "-c", '"$@"; echo "NEXT_RC=$?"; exec sleep 60', "bash", *command],
                cwd=self.repo, env=self.environment(), stdout=output, stderr=output,
                start_new_session=True) as caller:
            try:
                deadline = time.monotonic() + 15
                while "NEXT_RC=" not in log.read_text():
                    self.assertLess(time.monotonic(), deadline, log.read_text())
                    time.sleep(0.05)
                self.assertIn("NEXT_RC=11", log.read_text())
                self.assertIn("waiting=worker next=python3 pdh/scripts/pdh.py worker wait suite-1", log.read_text())
            finally:
                os.killpg(caller.pid, signal.SIGKILL)
                caller.wait(timeout=5)
        self.wait_suite("suite-1", 75, "RUNNING", seconds=1)
        self.expect("PDH-check-readiness", "worker", WORKER, "suite-1")
        self.advance(WORKER, "step=PDH-check-readiness did=none waiting=worker reason=worker-running "
                              "next=python3 pdh/scripts/pdh.py worker wait suite-1")
        self.assertEqual((self.repo / ".git/suite-runs").read_text().splitlines(), ["run"])
        self.write(".git/suite-continue", "")
        self.wait_suite("suite-1", 0, "DONE", 0)
        self.assertEqual((self.repo / ".git/pdh-workers/suite-1/rc.txt").read_text().strip(), "0")
        code, _, output = self.next()
        self.assertEqual(code, AGENT, output)
        self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)

    def wait_for_suite_body(self):
        # A launch acknowledgement can arrive before the suite has captured its input tree.
        started = self.repo / ".git/suite-runs"
        deadline = time.monotonic() + 15
        while not started.is_file():
            self.assertLess(time.monotonic(), deadline, "suite-1 did not enter its test body")
            time.sleep(0.05)

    def test_suite_runs_and_then_the_approval_is_the_humans(self):
        self.build("suite", "approval")
        code, lines, output = self.request("open", "一覧を確認してください。", "--to", "browser-agent")
        self.assertEqual(code, 0, output)
        self.assertIn("state=open to=browser-agent", lines[0])
        head = self.git("rev-parse", "HEAD")
        self.start_suite("suite-1", PDH_FIXTURE_SUITE="3")
        self.wait_suite("suite-1", 1, "FAILED", 3)
        output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent reason=test-failed next=write-record")
        self.assertIn(f"commit {head} の全体試験が exit 3 で止まった", output)
        self.assertIn("pdh-workers/suite-1", output)
        self.assertTrue((self.repo / ".git/pdh-workers/suite-1/stderr.txt").is_file())
        self.assertFalse((self.repo / WORK / "suite-pass").exists())
        commit = f'git add {WORK}/suite-pass && git commit -m "Record suite-pass"'
        self.start_suite("suite-2")
        self.wait_suite("suite-2", 0, "DONE", 0)
        output = self.advance(AGENT, f"step=PDH-check-readiness did=ran-test waiting=agent next={commit}")
        self.assertEqual((self.repo / WORK / "suite-pass").read_text().strip(), head)
        self.assertIn(f"commit {head} の全体試験が exit 0 で終わった", output)
        self.commit("Record suite-pass")
        output = self.advance(HUMAN, "step=PDH-close-ticket did=none waiting=human reason=needs-human next=ask-human")
        self.assertIn("完了の承認", output)
        self.write(f"{WORK}/progress.md", f"- approval | {self.git('rev-parse', 'HEAD')} | Q2=1 閉じてよい\n", append=True)
        self.commit("Record the approval")
        output = self.advance(AGENT, "step=PDH-close-ticket did=none waiting=agent reason=nothing-missing "
                                     "next=./ticket.sh close")
        self.assertIn("needs: 調べた記録に欠けは無い。", output)
        self.assertNotIn("すべてある", output)

    def test_requests_that_cannot_be_carried_out_name_the_reason(self):
        self.build("review", "suite", "approval")
        for arguments, environment, first in (
                (("--request", "absent.md"), {}, "step=none did=none waiting=none error=no-request"),
                ((), {"PATH": "/usr/bin:/bin"}, "step=PDH-review-change did=none waiting=none error=no-cli"),
                ((), {"CLAUDECODE": ""}, "step=PDH-review-change did=none waiting=none error=config")):
            with self.subTest(first=first):
                result = self.pdh("next", *arguments, env={**self.environment(), **environment})
                lines = result.stdout.splitlines()
                self.assertEqual((result.returncode, lines[0]), (FAILED, f"pdh-next: ticket={'none' if arguments else NAME} {first}"),
                                 result.stdout + result.stderr)
                self.assertTrue(lines[1].startswith("detail: "), result.stdout)
                self.assertEqual(len(lines), 2, result.stdout)
        self.assertEqual(self.workers(), [])
        (self.repo / "current-ticket").unlink()
        returncode, lines, output = self.next()
        self.assertEqual((returncode, lines[0]), (NO_TICKET, "pdh-next: ticket=none step=none waiting=none"), output)
        # A started ticket without a worktree is nobody's turn for `next` either.
        self.ticket(started='"2026-12-01T01:00:00Z"')
        returncode, lines, output = self.next()
        self.assertEqual((returncode, lines[0]), (NO_TICKET, "pdh-next: ticket=none step=none waiting=none"), output)
        self.assertIn(f"note: {WORK} は started_at があるが、worktree がこのリポジトリに無い", output)

    def test_next_from_the_original_checkout_runs_in_the_worktree(self):
        self.build("product", link=False)
        self.ticket(started='"2026-12-01T01:00:00Z"')
        self.git("add", ".")
        self.git("commit", "-qm", f"[start] features/{NAME}")
        place = self.repo.parent / f"{self.repo.name}-wt"
        self.addCleanup(shutil.rmtree, place, ignore_errors=True)
        self.addCleanup(NextTest.stop_workers, SimpleNamespace(repo=place))
        self.git("worktree", "add", "-q", "-b", f"features/{NAME}", str(place))
        (place / "current-ticket").symlink_to(WORK)
        head = self.git("-C", str(place), "rev-parse", "HEAD")
        self.write("request.md", "一覧の並び順を直す。\n")
        output = self.advance(WORKER, "step=PDH-implement-change did=started-worker waiting=worker "
                                      "next=python3 pdh/scripts/pdh.py worker wait implement-1", "--request", "request.md")
        self.assertIn(f"worktree {place} で next を実行した", output)
        self.assertEqual(self.git("-C", str(place), "rev-parse", "HEAD"), head)
        record = json.loads((place / WORK / "workers.json").read_text(encoding="utf-8"))["workers"]
        with self.subTest(entry="next"):
            self.assertEqual(record[0]["request"], "request.md")
        self.assertFalse((self.repo / WORK / "workers.json").exists())
        deadline = time.monotonic() + 15
        while not (place / record[0]["dir"] / "rc.txt").exists():
            self.assertLess(time.monotonic(), deadline, "the worker did not end")
            time.sleep(0.05)
        self.assertEqual((self.fake / "codex.cwd").read_text().strip(), str(place))
        # The command that `next` named works from the original checkout as well.
        waited = self.pdh("worker", "wait", "implement-1", "--seconds", "0", env=self.environment())
        self.assertEqual((waited.returncode, waited.stdout.split()[0]), (0, "DONE"), waited.stdout + waited.stderr)
        self.assertIn(f"worktree {place} で worker を実行した", waited.stdout)
        self.assertEqual(self.git("-C", str(place), "rev-parse", "HEAD"), head)
        record = json.loads((place / WORK / "workers.json").read_text(encoding="utf-8"))["workers"]
        self.assertEqual((record[0]["exit_code"], record[0]["state"]), (0, "DONE"))
        # So does a start: the worker runs in the ticket's worktree and is recorded there.
        started = self.pdh("worker", "start", "review", "request.md", env=self.environment())
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        self.assertTrue(started.stdout.startswith("STARTED name=review-1 "), started.stdout)
        record = json.loads((place / WORK / "workers.json").read_text(encoding="utf-8"))["workers"]
        with self.subTest(entry="worker start"):
            self.assertEqual((record[1]["name"], record[1]["request"]), ("review-1", "request.md"))
        deadline = time.monotonic() + 15
        while not (place / record[1]["dir"] / "rc.txt").exists():
            self.assertLess(time.monotonic(), deadline, "the worker did not end")
            time.sleep(0.05)
        # A reader works in a checkout of the commit made for it under the ticket's tmp/, not in the PM's.
        self.assertEqual((self.fake / "claude.cwd").read_text().strip(), str(place / record[1]["dir"] / ".tree"))
        self.assertFalse((self.repo / WORK / "workers.json").exists())
        self.assertFalse((self.repo / ".git/pdh-workers").exists())

    def test_missing_ac_records_before_agreement_do_not_call_for_reagreement(self):
        self.build("agreement", "ac-check", "ac-reading", "product", "suite", "approval")
        for execution, (code, lines, output) in (("status", self.status()), ("next", self.next())):
            with self.subTest(command=execution, record="ac-check"):
                self.assertEqual(code, AGENT, output)
                self.assertNotIn(REAGREEMENT_PREFIX, output)
                missing, = [line for line in lines if line.startswith("missing: ")]
                self.assertIn(f"ac-check の行が無い AC: {CRITERION}", missing)
                for wording in ("at the agreement", "合意した版", "再合意"):
                    self.assertNotIn(wording, missing)

        self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n" + ALTERNATIVES)
        self.commit("Check the AC")
        status = self.status()
        started = self.next()
        self.assertIn("did=started-worker", started[1][0], started[2])
        self.receive("ac-read-1")
        for execution, (code, lines, output), expected_code in (
                ("status", status, AGENT), ("next (start)", started, WORKER), ("next (received)", self.next(), AGENT)):
            with self.subTest(command=execution, record="ac-read"):
                self.assertEqual(code, expected_code, output)
                self.assertNotIn(REAGREEMENT_PREFIX, output)
                missing, = [line for line in lines if line.startswith("missing: ")]
                self.assertIn("ac-read の行が無い", missing)
                for wording in ("at the agreement", "合意した版", "再合意"):
                    self.assertNotIn(wording, missing)

    def test_invalid_first_agreement_sha_is_repaired_before_work_can_continue(self):
        before_ticket = self.git("rev-parse", "HEAD")
        other = self.git("commit-tree", f"{before_ticket}^{{tree}}", "-p", before_ticket, "-m", "Work on another branch")
        self.build("checklist", "product", "suite", "approval")
        progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
        unknown = self.agreed[:-1] + ("0" if self.agreed[-1] != "0" else "1")
        self.write("request.md", "一覧の並び順を直す。\n")
        for sha, reason in ((unknown, "この repo の commit を指していない"),
                            ("a" * 64, "この repo の commit を指していない"),
                            (other, "HEAD の祖先でない"),
                            (before_ticket, f"{WORK}/scope.md を含まない")):
            self.write(f"{WORK}/progress.md", progress.replace(self.agreed, sha))
            self.commit("Record an invalid agreement SHA")
            for command, (code, lines, output) in (
                    ("status", self.status()), ("next", self.next()),
                    ("next --request", self.next("--request", "request.md")),
                    ("next --alternatives", self.next("--alternatives", "request.md"))):
                with self.subTest(sha=sha, command=command):
                    self.assertEqual(code, AGENT, output)
                    self.assertIn("step=PDH-agree-scope", lines[0])
                    self.assertIn("waiting=agent", lines[0])
                    missing, = [line for line in lines if line.startswith("missing: ")]
                    self.assertIn(sha, missing)
                    self.assertIn(reason, missing)
                    guidance = "\n".join(line for line in lines if line.startswith(("next: ", "needs: ")))
                    self.assertIn("first-agreement", guidance)
                    self.assertIn("合意を聞いた版の完全な SHA に直して commit する", guidance)
                    self.assertNotIn("re-agreement", guidance)
                    self.assertNotIn("変更を選んでもら", guidance)
                    self.assertEqual(self.workers(), [])

        self.write(f"{WORK}/progress.md", progress)
        self.commit("Restore the correct agreement SHA")
        self.expect("PDH-plan-tests", "agent", AGENT, "checklist.md")

    def finish_suite_without_receiving(self, name, **options):
        self.start_suite(name, **options)
        rc = self.repo / ".git/pdh-workers" / name / "rc.txt"
        deadline = time.monotonic() + 15
        while not rc.is_file() or not rc.read_text().strip():
            self.assertLess(time.monotonic(), deadline, f"{name} did not end")
            time.sleep(0.05)
        self.assertEqual(rc.read_text().strip(), "0")

    def test_finished_suite_reports_invalid_first_agreement_sha_when_receiving_result(self):
        before_ticket = self.git("rev-parse", "HEAD")
        self.build("suite", "approval")
        path = f"{WORK}/progress.md"
        progress = (self.repo / path).read_text(encoding="utf-8")
        unknown = self.agreed[:-1] + ("0" if self.agreed[-1] != "0" else "1")
        repair = "first-agreement の行の SHA を、合意を聞いた版の完全な SHA に直して commit する"
        for number, (sha, reason) in enumerate(((unknown, "この repo の commit を指していない"),
                                               (before_ticket, f"{WORK}/scope.md を含まない")), 1):
            with self.subTest(sha=sha):
                name = f"suite-{number}"
                suite_head = self.git("rev-parse", "HEAD")
                self.finish_suite_without_receiving(name, PDH_SUITE_RERUN="1")
                self.write(path, progress.replace(self.agreed, sha))
                head = self.commit("Record an invalid agreement SHA after the suite")
                status = self.expect("PDH-agree-scope", "agent", AGENT, f"{sha}（{reason}）")
                self.assertIn(repair, status)
                received = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=head-changed "
                                              "next=python3 pdh/scripts/pdh.py next")
                following = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=needs-pm next=write-record")
                self.assertIn(f"needs: 全体試験の worker を起こしたときから HEAD が変わった（{suite_head} → {head}）", received)
                # Restore the agreement so the next case can start its suite.
                self.write(path, progress)
                self.commit("Restore the correct agreement SHA")
                for output in (received, following):
                    self.assertIn(f"missing: first-agreement の SHA {sha}（{reason}）", output)
                    needs = "\n".join(line for line in output.splitlines() if line.startswith("needs: "))
                    self.assertIn(repair, needs)
                    self.assertNotIn("re-agreement", needs)
                    self.assertNotIn("変更を選んでもら", needs)

    def test_finished_suite_reports_only_head_change_when_the_new_product_needs_its_suite(self):
        self.build("suite", "approval")
        suite_head = self.configure_shebang_suite("#!/bin/bash", "exit 27\n", helper=False, mode=0o755)
        self.start_suite("suite-1")
        self.wait_suite("suite-1", 1, "FAILED", 27)
        self.write("app.txt", "different\n")
        product = self.commit("Change the product after the suite")
        self.evidence((), product)
        head = self.commit("Record the observations of the new product")
        output = self.advance(AGENT, "step=PDH-check-readiness did=none waiting=agent reason=head-changed "
                                      "next=python3 pdh/scripts/pdh.py next")
        self.assertEqual([line for line in output.splitlines() if line.startswith("needs: ")],
                         [f"needs: 全体試験の worker を起こしたときから HEAD が変わった（{suite_head} → {head}）"], output)
        self.assertNotIn("scripts/test-all.sh の1行目", output)

    def test_alternatives_failure_points_to_the_pm_engine_then_asks_for_a_working_environment(self):
        self.build("agreement", "alternatives", "ac-reading", "product", "suite", "approval")
        self.write("request.md", "一覧を直してほしい。\n")
        result = self.pdh("next", "--alternatives", "request.md", "--pm-engine", "claude",
                          env={**self.environment(), "PATH": "/usr/bin:/bin"})
        self.assertEqual(result.returncode, FAILED, result.stdout + result.stderr)
        self.assertIn("error=no-cli", result.stdout)
        self.assertIn('`{"workers": {"alternatives": {"engine": "pm"}}}`', result.stdout)
        self.write(f"{WORK}/tmp/workers/alternatives-1/rc.txt", "1\n")
        self.expect("PDH-agree-scope", "agent", AGENT, "alternatives の行が無い")
        self.write(f"{WORK}/tmp/workers/alternatives-2/rc.txt", "2\n")
        output = self.expect("PDH-agree-scope", "human", HUMAN, "alternatives の worker が続けて 2 回")
        self.assertIn("worker を起こせる環境にしてもらう", output)

        self.write(f"{WORK}/progress.md", ALTERNATIVES, append=True)
        self.commit("Record the alternatives from another reader")
        output = self.expect("PDH-agree-scope", "agent", AGENT, "ac-read の行が無い")
        self.assertIn("`ac-read` の読み手を起こす", output)
        self.assertNotIn("note: `alternatives` の行はあるが、", output)
        self.advance(WORKER, "step=PDH-agree-scope did=started-worker waiting=worker "
                             "next=python3 pdh/scripts/pdh.py worker wait ac-read-1")
        self.receive("ac-read-1")

    def test_alternatives_record_is_required_in_the_agreement_that_had_the_rule(self):
        for has_rule in (True, False):
            with self.subTest(has_rule=has_rule):
                self.setUp()
                gate_path = "pdh/scripts/pdh.py"
                gate = (self.repo / gate_path).read_text(encoding="utf-8")
                if not has_rule:
                    self.git("branch", "-M", "main")
                    self.write(".ticket-config.yaml", f"default_branch: main\n{PRE_CLOSE_COMMAND}\n")
                    self.write(gate_path, "".join(line for line in gate.splitlines(keepends=True)
                                                  if not line.startswith("ALTERNATIVES_FORMAT = ")))
                    self.commit("Use a gate from before the alternatives requirement")
                self.build("alternatives", "suite", "approval")
                if has_rule:
                    self.write(f"{WORK}/progress.md", ALTERNATIVES, append=True)
                    self.commit("Add the alternatives after agreement")
                else:
                    self.write(gate_path, gate)
                    candidate = self.commit("Install the current gate")
                    self.evidence((), candidate)
                    tested = self.commit("Record observations for the current gate")
                    self.write(f"{WORK}/suite-pass", tested + "\n")
                    approved = self.commit("Record the suite")
                    self.write(f"{WORK}/progress.md", f"- approval | {approved} | Q2=1 閉じてよい\n", append=True)
                    self.commit("Record the approval")
                ready = self.pdh("ready", WORK, self.agreed)
                code, lines, output = self.next()
                if has_rule:
                    self.assertEqual(ready.returncode, 1, ready.stdout + ready.stderr)
                    self.assertEqual(code, AGENT, output)
                    self.assertIn("step=PDH-agree-scope did=none", lines[0])
                    for result in (ready.stderr, output):
                        self.assertIn("has no alternatives line", result)
                        self.assertIn("後から足すには再合意が要る", result)
                    self.assertEqual(self.workers(), [])
                else:
                    self.assertNotIn("has no alternatives line", output)
                    self.assertNotIn("has no alternatives line", ready.stderr)
                    self.assertIn("step=PDH-close-ticket", lines[0], output)
                    self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

    def test_alternatives_with_malformed_agreement_reports_only_the_ordering_rule(self):
        self.build("checklist", "product", "suite", "approval")
        path = self.repo / WORK / "progress.md"
        self.write(f"{WORK}/progress.md", path.read_text(encoding="utf-8").replace(self.agreed, self.agreed.upper()))
        self.write("request.md", "一覧の並び順を直す。\n")
        self.commit("Record the agreement SHA in uppercase")
        output = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=out-of-order next=write-record",
                              "--alternatives", "request.md")
        self.assertEqual([line for line in output.splitlines() if line.startswith("needs: ")],
                         ["needs: 別の進め方を聞くのは、AC を書いてから初回合意を記録するまでのあいだ"], output)

    def test_finished_suite_with_malformed_agreement_reports_only_head_change(self):
        self.build("suite", "approval")
        suite_head = self.git("rev-parse", "HEAD")
        self.finish_suite_without_receiving("suite-1")
        path = self.repo / WORK / "progress.md"
        self.write(f"{WORK}/progress.md", path.read_text(encoding="utf-8").replace(self.agreed, self.agreed.upper()))
        head = self.commit("Record the agreement SHA in uppercase after the suite")
        output = self.advance(AGENT, "step=PDH-agree-scope did=none waiting=agent reason=head-changed "
                                      "next=python3 pdh/scripts/pdh.py next")
        self.assertEqual([line for line in output.splitlines() if line.startswith("needs: ")],
                         [f"needs: 全体試験の worker を起こしたときから HEAD が変わった（{suite_head} → {head}）"], output)

    def test_open_ac_range_and_missing_ac_records_before_agreement_are_told_together(self):
        open_criterion = "一覧に名前などを表示する"
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {open_criterion}\n- {CRITERION}\n")
        self.commit("Write the AC")
        progress = f"{WORK}/progress.md"
        for records, lacking in (
                ("none", f"{progress} に ac-check の行が無い AC: {open_criterion} / {CRITERION}"),
                ("one checked", f"{progress} に ac-check の行が無い AC: {CRITERION}"),
                ("checked", f"{progress} に ac-read の行が無い"),
                ("read", None),
                ("malformed", None)):
            with self.subTest(records=records):
                if records == "one checked":
                    self.write(progress, f"- ac-check | {open_criterion} | 一覧画面 | 表示できる\n")
                    self.commit("Check one AC")
                elif records == "checked":
                    self.write(progress, f"- ac-check | {CRITERION} | 一覧画面 | 表示できる\n", append=True)
                    self.write(progress, ALTERNATIVES, append=True)
                    self.commit("Check the other AC and record the alternatives")
                elif records == "read":
                    self.record_brief_ac_read()
                elif records == "malformed":
                    self.write(progress, f"- ac-check | {CRITERION} | 一覧画面\n", append=True)
                    self.commit("Write an ac-check line of the wrong form")
                for run, prefix in ((self.status, "next: "), (self.next, "needs: ")):
                    code, lines, output = run()
                    self.assertEqual(code, AGENT, output)
                    self.assertIn("step=PDH-agree-scope ", lines[0], output)
                    self.assertIn("waiting=agent ", lines[0], output)
                    [missing] = [line for line in lines if line.startswith("missing: ")]
                    self.assertIn(f"`など` で範囲が開いている AC: - {open_criterion}", missing)
                    if lacking:
                        self.assertIn(lacking, missing)
                    else:
                        self.assertNotIn("の行が無い", missing)
                        self.assertNotIn("expected ac-check", missing)
                    for wording in ("at the agreement", "合意した版", "再合意"):
                        self.assertNotIn(wording, missing)
                    [action] = [line for line in lines if line.startswith(prefix)]
                    self.assertIn("`など` を消して", action)
                    self.assertFalse((self.repo / WORK / "workers.json").exists())


if __name__ == "__main__":
    unittest.main()
