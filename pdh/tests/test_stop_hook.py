"""Exercise the Stop hook against a stand-in for `pdh.py status`."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from migration import STOP_COMMAND
from pdh_branch import BRANCH_RULE

# This suite may itself be run inside a worker that `pdh.py worker` started: what it tests runs as the PM's.
os.environ.pop("PDH_WORKER", None)
ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts/pdh-stop-hook.py"
STATUS = "pdh-status: ticket=261201-090000-sample step=PDH-implement waiting={waiting}\nmissing: suite-pass\nnext: python3 pdh/scripts/pdh.py test"
# Stands in for the `status` subcommand: the agreed first line and exit codes only.
FAKE = """import os, sys, time
with open(os.environ["FAKE_CALLS"], "a") as calls:
    calls.write(" ".join(sys.argv[1:]) + "\\n")
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
chosen = "_CHOSEN" if "--ticket-dir" in sys.argv else ""
sys.stdout.write(os.environ.get("FAKE" + chosen + "_OUTPUT", ""))
raise SystemExit(int(os.environ["FAKE" + chosen + "_CODE"]))
"""
# Stands in for the copy of `pdh.py` in the worktree of a started ticket.
ELSEWHERE = """import os, sys
with open(os.environ["FAKE_CALLS"], "a") as calls:
    calls.write("worktree " + " ".join(sys.argv[1:]) + "\\n")
sys.stdout.write(os.environ["FAKE_CHOSEN_OUTPUT"])
raise SystemExit(int(os.environ["FAKE_CHOSEN_CODE"]))
"""
SEVERAL = ("pdh-status: ticket=none step=none waiting=none candidates=2\nmissing: 調べるチケットを1つに決められない\n"
           "next: python3 pdh/scripts/pdh.py status --ticket-dir <下の candidate のどれか>\n")
# A release from before `status` existed rejects the subcommand.
FORMER = """import argparse
parser = argparse.ArgumentParser()
parser.add_subparsers(dest="command", required=True).add_parser("ready")
parser.parse_args()
"""
REQUEST = '確認をお願いします。\n\n<request id="Q3">\nQ3. 本番で実行してよいですか。\n</request>\n'
ASK = "人に聞くことを"  # the advice of a stop that the hook holds on the human's turn
CLOSED = '<request id="Q3" action="close">\nQ3=1 を受け取った。\n</request>'
CANCELLED = '<request id="Q3" action="cancel">\n不要になった。\n</request>'
LEGACY_CLOSED = '<request-close id="Q3">\nQ3=1 を受け取った。\n</request-close>'


RUNNING_SUBAGENT = {"type": "subagent", "status": "running"}


class StopHookFixture(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.product = Path(scratch.name) / "product"
        scripts = self.product / "pdh/scripts"
        scripts.mkdir(parents=True)
        shutil.copyfile(HOOK, scripts / HOOK.name)
        shutil.copyfile(HOOK.with_name("pdh_branch.py"), scripts / "pdh_branch.py")
        self.status = scripts / "pdh.py"
        self.status.write_text(FAKE)
        self.calls = Path(scratch.name) / "calls"
        self.calls.write_text("")
        self.temp = Path(scratch.name) / "temp"
        self.temp.mkdir()

    def environment(self, code, waiting):
        # This suite may itself be run by a worker; the hook under test is the PM's unless a test says otherwise.
        return {**{key: value for key, value in os.environ.items() if key != "PDH_WORKER"},
                "TMPDIR": str(self.temp), "FAKE_CALLS": str(self.calls),
                "FAKE_CODE": str(code), "FAKE_OUTPUT": STATUS.format(waiting=waiting) + "\n"}

    def stop(self, code=0, waiting="agent", raw=None, env=None, without=(), **event):
        event = {"session_id": "session-a", "cwd": str(self.product), "hook_event_name": "Stop",
                 "stop_hook_active": False, "last_assistant_message": "状況は次のとおりです。", **event}
        for key in without:
            del event[key]
        result = subprocess.run(
            [sys.executable, str(self.product / "pdh/scripts" / HOOK.name)],
            input=json.dumps(event) if raw is None else raw, capture_output=True, text=True,
            cwd=self.product, env={**self.environment(code, waiting), **(env or {})},
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        if not result.stdout:
            return None
        decision = json.loads(result.stdout)
        self.assertEqual(set(decision), {"decision", "reason"})
        self.assertEqual(decision["decision"], "block")
        return decision["reason"]

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.product), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def load_hook(self):
        spec = importlib.util.spec_from_file_location("pdh_stop_hook", self.product / "pdh/scripts" / HOOK.name)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        return hook

    def asked(self):
        return self.calls.read_text().splitlines()

    def counter(self, session="session-a"):
        return self.temp / f"pdh-stop-hook-{os.getuid()}" / hashlib.sha256(session.encode()).hexdigest()

    def transcript(self, *entries, name="transcript.jsonl"):
        path = self.temp / name
        path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries))
        return str(path)

    @staticmethod
    def claude(command, tool="Bash", key="command"):
        return {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "調べます。"}, {"type": "tool_use", "name": tool, "input": {key: command}}]}}

    @staticmethod
    def said(role, text):
        return {"type": role, "message": {"role": role, "content": [{"type": "text", "text": text}]}}


class StopHookTest(StopHookFixture):
    def test_subagent_stops_without_asking_for_the_status(self):
        self.assertIsNone(self.stop(agent_id="agent-7", agent_type="Explore"))
        self.assertIsNone(self.stop(hook_event_name="SubagentStop"))
        self.assertEqual(self.asked(), [])

    def test_running_background_subagent_allows_stop_on_any_turn(self):
        (self.product / "tickets/261201-090000-sample").mkdir(parents=True)
        for case, status in {
            "agent": {},
            "worker": {"code": 11, "waiting": "worker"},
            "human": {"code": 10, "env": {"FAKE_OUTPUT": STATUS.format(waiting="human") + "\nasked: none\n"}},
            "several tickets": {"code": 13, "env": {"FAKE_OUTPUT": SEVERAL}},
            "unrecorded request": {"last_assistant_message": REQUEST},
        }.items():
            with self.subTest(case=case):
                self.assertIsNone(self.stop(session_id=case, background_tasks=[None, RUNNING_SUBAGENT], **status))
        self.assertEqual(self.asked(), [])

    def test_running_background_subagent_leaves_stop_records_untouched(self):
        several = {"code": 13, "env": {"FAKE_OUTPUT": SEVERAL}}
        self.assertIn("決められません", self.stop(**several))
        self.assertIsNone(self.stop(**several))
        self.assertIn("1/3", self.stop())
        self.assertIn("2/3", self.stop())
        worker = {"code": 11, "waiting": "worker"}
        self.assertIn("waiting=worker", self.stop(**worker))
        counter = self.counter()
        picked = counter.with_name(counter.name + ".picked")
        before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in (counter, picked)}

        for status in (worker, several):
            self.assertIsNone(self.stop(background_tasks=[RUNNING_SUBAGENT], **status))
            for path, snapshot in before.items():
                self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertIn("3/3", self.stop(background_tasks=[]))
        self.assertIsNone(self.stop(background_tasks=[]))

    def test_constraint_background_tasks_without_running_subagent_keep_stop_decisions(self):
        """制約: background の Bash や Codex CLI の Stop 入力では従来どおり止める。"""
        for shape, event in {
            "missing": {},
            "empty": {"background_tasks": []},
            "shell": {"background_tasks": [{"type": "shell", "status": "running"}]},
            "completed": {"background_tasks": [{"type": "subagent", "status": "completed"}]},
            "string": {"background_tasks": "running"},
            "object": {"background_tasks": RUNNING_SUBAGENT},
            "not an object": {"background_tasks": [None, "subagent"]},
        }.items():
            for code, waiting, reason in (
                (0, "agent", "1/3"),
                (11, "worker", "まだ止まれません（worker の終了待ち）"),
                (10, "human", ASK),
            ):
                with self.subTest(shape=shape, waiting=waiting):
                    self.assertIn(reason, self.stop(code=code, waiting=waiting, session_id=f"{shape}-{waiting}", **event))

    def test_worker_started_by_the_entry_stops_without_asking_for_the_status(self):
        # A worker is the same CLI in the same product; held, it would wait for its own end.
        self.assertIsNone(self.stop(code=11, waiting="worker", env={"PDH_WORKER": "review-1"}))
        self.assertEqual(self.asked(), [])
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker"))

    def test_constraint_removed_stop_hook_switch_is_ignored(self):
        retired_setting = {"PDH_STOP_HOOK": "off"}
        for code, waiting, reason in (
            (10, "human", ASK),
            (0, "agent", "PDH-implement"),
            (11, "worker", "waiting=worker"),
        ):
            with self.subTest(waiting=waiting):
                status = STATUS.format(waiting=waiting) + "\nasked: none\n"
                env = {"FAKE_OUTPUT": status}
                default = self.stop(code=code, waiting=waiting, session_id=f"default-{waiting}", env=env)
                self.assertIn(reason, default)
                self.assertEqual(self.stop(code=code, waiting=waiting, session_id=f"off-{waiting}",
                                           env={**env, **retired_setting}), default)

    def test_reply_waiting_for_an_answer_stops(self):
        for action in ("open", "update", "other", None):
            with self.subTest(action=action):
                request = REQUEST if action is None else REQUEST.replace('id="Q3"', f'id="Q3" action="{action}"')
                self.assertIsNone(self.stop(last_assistant_message=request))
        self.assertIsNone(self.stop(last_assistant_message=REQUEST + CLOSED +
                                    '\n<request id="Q4" action="open" to="browser-agent">\nQ4. 開いてください。\n</request>'))
        # The body may quote code; only the tags must stand outside of it.
        self.assertIsNone(self.stop(last_assistant_message=(
            '<request id="Q5" action="open">\nQ5. `pdh.py test` を実行してよいですか。\n```\nQ5=1\n```\n</request>')))
        # Naming the tag before the request does not hide the request.
        self.assertIsNone(self.stop(last_assistant_message="返事が要るので <request> で聞きます。\n\n" + REQUEST))
        self.assertEqual(self.asked(), ["status"] * 7)

    def test_terminal_tags_end_the_wait_for_the_same_number(self):
        opened = REQUEST.replace('id="Q3"', 'id="Q3" action="open"')
        for index, terminal in enumerate((CLOSED, CANCELLED, LEGACY_CLOSED)):
            for position, message in enumerate((opened + terminal, terminal + "\n" + opened, terminal)):
                with self.subTest(terminal=terminal, position=position):
                    reason = self.stop(session_id=f"terminal-{index}-{position}", last_assistant_message=message)
                    self.assertIn("PDH-implement", reason or "", message)
        self.assertEqual(self.asked(), ["status"] * 9)

    def test_reply_that_only_mentions_a_request_does_not_wait_for_an_answer(self):
        mentions = (
            "人の返事が要るなら `<request>` で聞きます。いまは報告だけです。",
            "人の返事が要るなら <request> で聞きます。いまは報告だけです。",
            "<request>\n番号のない依頼\n</request>",
            '<request id="">\n番号が空の依頼\n</request>',
            '<request id="Q3">\n閉じていない依頼',
            '<request id="Q3">\n \n</request>',
            '<request id="Q3"></request>',
            '書き方は `<request id="Q3">Q3. 例です。</request>` です。',
            '書き方の例です。\n\n```text\n<request id="Q3">\nQ3. 例です。\n</request>\n```\n',
            '書き方の例です。\n\n~~~\n<request id="Q3">\nQ3. 例です。\n</request>\n~~~\n',
            '閉じていない fence の中です。\n\n```\n<request id="Q3">\nQ3. 例です。\n</request>\n',
            # Closed in prose, quoted open in code: nothing waits.
            REQUEST + CLOSED + '\n`<request id="Q4" action="update">Q4. 例</request>`',
        )
        for number, message in enumerate(mentions):
            self.assertIn("PDH-implement", self.stop(session_id=f"session-{number}", last_assistant_message=message) or "", message)
        # A close that is only quoted leaves the request open.
        self.assertIsNone(self.stop(last_assistant_message=REQUEST + '\n閉じるときは `<request-close id="Q3">` と書きます。'))
        self.assertIsNone(self.stop(last_assistant_message=REQUEST + "\n`" + CLOSED + "`"))
        self.assertIsNone(self.stop(last_assistant_message=REQUEST + "\n```xml\n" + CANCELLED + "\n```"))

    def test_no_ticket_stops(self):
        self.assertIsNone(self.stop(code=12, waiting="none"))
        self.assertEqual(self.asked(), ["status"])

    def test_several_tickets_without_one_named_are_asked_about_once_in_a_session(self):
        mine, other = "261201-090000-sample", "261201-090001-other"
        several = {"FAKE_OUTPUT": SEVERAL + f"candidate: tickets/{mine}\ncandidate: tickets/{other}\n"}
        ran = self.transcript(self.claude("python3 pdh/scripts/pdh.py status"))
        reason = self.stop(code=13, env=several, transcript_path=ran)
        self.assertIn("決められません", reason)
        self.assertIn(f"candidate: tickets/{mine}", reason)
        self.assertIn(f"candidate: tickets/{other}", reason)
        self.assertIn("status --ticket-dir", reason)  # the `next:` of the status
        self.assertIn("その worktree で実行します", reason)
        self.assertIn("このまま返答を終えてかまいません", reason)
        # The second stop of the same chain is let through, and the chain ends with it.
        self.assertIsNone(self.stop(code=13, env=several, transcript_path=ran, stop_hook_active=True))
        self.assertFalse(self.counter().exists())
        # A later reply of the same session starts a new chain, and is still not asked again.
        self.assertIsNone(self.stop(code=13, env=several, transcript_path=ran))
        self.assertIsNone(self.stop(code=13, env=several, transcript_path=ran))
        # A session that cannot keep the mark is not asked at all, so as not to be asked at every stop.
        self.assertIsNone(self.stop(code=13, env=several, transcript_path=ran, without=("session_id",)))
        # Without a transcript the session is taken to have run a command, as everywhere else.
        self.assertIn("決められません", self.stop(code=13, env=several, session_id="session-b"))
        # A malformed status output is not a reason to hold.
        self.assertIsNone(self.stop(code=13, env={"FAKE_OUTPUT": "something else\n"}, session_id="session-c", transcript_path=ran))
        self.assertEqual(self.asked(), ["status"] * 7)
        # A conversation that ran no PDH command is not held, and status is not asked.
        self.calls.write_text("")
        elsewhere = self.transcript(self.claude("ls tickets"), self.said("user", "pdh.py について教えて"), name="elsewhere.jsonl")
        self.assertIsNone(self.stop(code=13, env=several, session_id="session-d", transcript_path=elsewhere))
        self.assertEqual(self.asked(), [])

    def test_human_turn_is_held_once_until_the_reply_asks_the_human(self):
        reason = self.stop(code=10, waiting="human")
        self.assertIn(STATUS.format(waiting="human"), reason)
        self.assertIn(ASK, reason)
        # The form of the request and of its closing comes with the reason; skills/pdh/SKILL.md does not repeat it.
        for form in ("`python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で番号を取り、返された `<request>` を会話に出して",
                     "返事を受けたら `pdh.py request close <番号>` で残します"):
            self.assertIn(form, reason)
        # Nothing tells the agent to write an answered request once more.
        self.assertNotIn("同じ依頼をもう一度", reason)
        self.assertLess(len(reason.split("\n\n")[-1]), 260)
        self.assertIn("<request", reason)
        self.assertNotIn("/3", reason)
        # Asked once: a reply that still has no request is let through.
        self.assertIsNone(self.stop(code=10, waiting="human", stop_hook_active=True))
        # The next prompt is asked again, and a reply with an open request is not.
        self.assertIn(ASK, self.stop(code=10, waiting="human"))
        self.assertIsNone(self.stop(code=10, waiting="human", stop_hook_active=True, last_assistant_message=REQUEST))
        self.assertIn(ASK, self.stop(code=10, waiting="human", last_assistant_message=REQUEST + CLOSED))
        # Stops held on the agent's turn do not use up the one on the human's.
        self.assertIn("1/3", self.stop(session_id="session-b"))
        self.assertIn(ASK, self.stop(code=10, waiting="human", session_id="session-b", stop_hook_active=True))
        self.assertIsNone(self.stop(code=10, waiting="human", session_id="session-b", stop_hook_active=True))

    def test_session_that_ran_no_pdh_command_is_not_held(self):
        unrelated = self.transcript(
            self.said("user", "pdh/scripts/pdh.py status と ./ticket.sh start は何をしますか。"),
            self.claude("ls -la && ./ticket.sh list && cat pdh/scripts/pdh_status.py"),
            self.claude("pdh/scripts/pdh.py", tool="Read", key="file_path"),
            self.said("assistant", "python3 pdh/scripts/pdh.py status を実行すると番が分かります。"),
            # Another hook's reason, as an engine records it.
            {"type": "system", "subtype": "stop_hook_summary", "content": "python3 pdh/scripts/pdh.py status の出力"},
            {"type": "response_item", "payload": {"type": "function_call", "name": "send_message",
                                                  "arguments": json.dumps({"message": "python3 pdh/scripts/pdh.py status"})}},
        )
        for code, waiting in ((0, "agent"), (10, "human"), (11, "worker")):
            self.assertIsNone(self.stop(code=code, waiting=waiting, transcript_path=unrelated), waiting)
        self.assertEqual(self.asked(), [])
        # The checkout links to the ticket, as where the gate refused a close: a ticket that `status` found among the others
        # is held for only when the session touched it (test_ticket_found_without_the_link_is_held_for_only_when_the_session_touched_it).
        (self.product / "tickets/261201-090000-sample").mkdir(parents=True)
        (self.product / "current-ticket").symlink_to("tickets/261201-090000-sample")
        ran = {
            "claude-pdh": self.claude("cd ../product.worktrees/x && python3 pdh/scripts/pdh.py status"),
            "claude-start": self.claude("./ticket.sh start 261201-090000-sample"),
            "claude-close": self.claude("git add -A && ./ticket.sh close"),
            "codex-function": {"type": "response_item", "payload": {
                "type": "function_call", "name": "exec_command",
                "arguments": json.dumps({"cmd": "python3 pdh/scripts/pdh.py next", "workdir": "/product"})}},
            "codex-shell": {"type": "response_item", "payload": {
                "type": "function_call", "name": "shell",
                "arguments": json.dumps({"command": ["bash", "-lc", "./ticket.sh start 261201-090000-sample"]})}},
            "codex-code": {"type": "response_item", "payload": {
                "type": "custom_tool_call", "name": "exec",
                "input": 'text(await tools.exec_command({cmd:"python3 pdh/scripts/pdh.py test"}))'}},
            "codex-local": {"type": "response_item", "payload": {
                "type": "local_shell_call", "action": {"type": "exec", "command": ["python3", "pdh/scripts/pdh.py", "status"]}}},
        }
        for name, entry in ran.items():
            path = self.transcript(self.said("user", "続けて。"), self.claude("ls"), entry, self.said("assistant", "済み。"),
                                   name=f"{name}.jsonl")
            self.assertIn("PDH-implement", self.stop(session_id=name, transcript_path=path) or "", name)
            self.assertIn(ASK, self.stop(code=10, waiting="human", session_id=name + "-human", transcript_path=path) or "", name)

    def test_transcript_that_cannot_be_read_holds_as_before(self):
        directory = self.temp / "directory.jsonl"
        directory.mkdir()
        for number, path in enumerate((None, "", 7, str(self.temp / "missing.jsonl"), str(directory))):
            self.assertIn("PDH-implement", self.stop(session_id=f"session-{number}", transcript_path=path) or "", path)
        # Lines that are not JSON, or cut short while being written, are skipped.
        path = self.temp / "broken.jsonl"
        path.write_text('not json pdh.py\n' + json.dumps(self.claude("python3 pdh/scripts/pdh.py status")) + '\n{"type": "assistant", "pdh.py')
        self.assertIn("PDH-implement", self.stop(transcript_path=str(path)))
        path.write_text('not json pdh.py\n{"type": "assistant", "pdh.py')
        self.assertIsNone(self.stop(session_id="session-x", transcript_path=str(path)))

    def test_session_that_touched_one_of_several_tickets_is_held_for_it(self):
        mine, other = "261201-090000-sample", "261201-090001-other"
        place = self.temp / "product.worktrees" / mine
        (place / "pdh/scripts").mkdir(parents=True)
        (place / "pdh/scripts/pdh.py").write_text(ELSEWHERE)
        chosen = {"FAKE_CHOSEN_OUTPUT": STATUS.format(waiting="agent") + "\n", "FAKE_CHOSEN_CODE": "0"}

        def several(*candidates):
            return {**chosen, "FAKE_OUTPUT": SEVERAL + "".join(f"candidate: {line}\n" for line in candidates)}

        started = several(f"tickets/{mine} worktree={place}", f"tickets/{other} worktree={self.temp / 'elsewhere'}")
        touched = self.transcript(self.claude(f"./ticket.sh start {mine}"), self.claude("python3 pdh/scripts/pdh.py status"))
        reason = self.stop(code=13, env=started, transcript_path=touched)
        self.assertIn(STATUS.format(waiting="agent"), reason)
        self.assertIn(f"note: ", reason)
        self.assertIn(f"tickets/{mine}", reason)
        self.assertIn(str(place), reason)
        self.assertIn("1/3", reason)
        self.assertEqual(self.asked(), ["status", "worktree status"])
        # A ticket without a worktree is examined where the hook runs.
        self.calls.write_text("")
        reason = self.stop(code=13, env=several(f"tickets/{mine}", f"tickets/{other}"), session_id="session-b",
                           transcript_path=self.transcript(self.claude(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{mine}")))
        self.assertIn(STATUS.format(waiting="agent"), reason)
        self.assertEqual(self.asked(), ["status", f"status --ticket-dir tickets/{mine}"])
        # The human's turn of that ticket is asked for, too.
        self.assertIn(ASK, self.stop(code=13, env={**started, "FAKE_CHOSEN_CODE": "10"}, session_id="session-c", transcript_path=touched))
        # Both tickets, neither, or no transcript: the hook does not choose.
        self.calls.write_text("")
        both = self.transcript(self.claude(f"./ticket.sh start {mine} && ./ticket.sh start {other}"), name="both.jsonl")
        neither = self.transcript(self.claude("python3 pdh/scripts/pdh.py status"), self.claude(f"cat tickets/{mine}/scope.md"),
                                  name="neither.jsonl")
        for number, path in enumerate((both, neither, None)):
            # Asked once which ticket it works on; the stop after that is let through.
            reason = self.stop(code=13, env=started, session_id=f"session-n{number}", transcript_path=path)
            self.assertIn("決められません", reason, path)
            self.assertIn(f"candidate: tickets/{mine}", reason)
            self.assertIsNone(self.stop(code=13, env=started, session_id=f"session-n{number}", transcript_path=path), path)
        self.assertEqual(self.asked(), ["status"] * 6)
        # Once the session names the ticket, the next stop of the same chain examines it.
        self.calls.write_text("")
        self.assertIn("決められません", self.stop(code=13, env=started, session_id="session-p", transcript_path=neither))
        named = self.transcript(self.claude("python3 pdh/scripts/pdh.py status"),
                                self.claude(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{mine}"), name="named.jsonl")
        reason = self.stop(code=13, env=started, session_id="session-p", transcript_path=named, stop_hook_active=True)
        self.assertIn(STATUS.format(waiting="agent"), reason)
        self.assertIn("1/3", reason)
        self.assertEqual(self.asked(), ["status", "status", "worktree status"])

    def several_with_a_started_one(self, mine, other):
        """`status` in the original checkout: this session's ticket started in its worktree, another before its start."""
        place = self.temp / "product.worktrees" / mine
        (place / "pdh/scripts").mkdir(parents=True)
        (place / "pdh/scripts/pdh.py").write_text(ELSEWHERE)
        return place, {"FAKE_CHOSEN_OUTPUT": STATUS.replace("261201-090000-sample", mine).format(waiting="agent") + "\n",
                       "FAKE_CHOSEN_CODE": "0",
                       "FAKE_OUTPUT": SEVERAL + f"candidate: tickets/{other}\ncandidate: tickets/{mine} worktree={place}\n"}

    def test_ticket_named_only_in_what_a_command_writes_is_not_one_the_session_works_on(self):
        # As in a PM's conversation of a real run: the progress.md that a command writes names the other open ticket,
        # and the same command runs `pdh.py status`. The hook went on asking which ticket, and let every stop through.
        mine, other = "261203-160224-split-pdh-status", "261203-160109-readme-typo"
        place, started = self.several_with_a_started_one(mine, other)
        wrote = (f"W={place}; cd $W && T=tickets/{mine}\ncat > $T/progress.md <<'EOF'\n# 進捗\n\n"
                 f"- 残っている別チケット `{other}`（合意前）は今回触らない\nEOF\n"
                 'git add -A $T && git commit -qm "split-pdh-status: draft AC" && python3 pdh/scripts/pdh.py status')
        ran = self.transcript(self.claude(f"git add tickets/{mine} && ./ticket.sh start {mine} 2>&1 | tail -15"),
                              self.claude(wrote), self.claude(f"cd {place} && python3 pdh/scripts/pdh.py next"))
        reason = self.stop(code=13, env=started, transcript_path=ran)
        self.assertIn(f"pdh-status: ticket={mine} ", reason)
        self.assertIn("1/3", reason)
        self.assertIn("2/3", self.stop(code=13, env=started, transcript_path=ran, stop_hook_active=True))
        self.assertEqual(self.asked(), ["status", "worktree status"] * 2)
        # The same in the forms a command names the ticket with: a variable set in the command, and Codex CLI's calls.
        named = {
            "variable": self.claude(f'T=tickets/{mine} && python3 pdh/scripts/pdh.py request close Q1 --ticket-dir $T "Q1=2。{other} は後で"'),
            "codex-exec": {"type": "response_item", "payload": {"type": "function_call", "name": "exec_command", "arguments": json.dumps(
                {"cmd": f"cat > notes.md <<'EOF'\n{other} は、閉じてから ./ticket.sh start {other} で始める\nEOF\n"
                        f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{mine}"})}},
            # A later conversation that only enters the worktree, by a variable or by Codex CLI's working directory.
            "worktree": self.claude(f"W={place} && cd $W && python3 pdh/scripts/pdh.py next --allow-reread 2>&1 | head -20"),
            "codex-workdir": {"type": "response_item", "payload": {"type": "function_call", "name": "exec_command", "arguments": json.dumps(
                {"cmd": "python3 pdh/scripts/pdh.py status", "workdir": str(place)})}},
            # What a here-document holds is text, even when it reads as a command.
            "heredoc": self.claude(f"cat > $T/tmp/request.md <<EOF\n読み手は python3 pdh/scripts/pdh.py status --ticket-dir tickets/{other} を実行しない\n"
                                   f"EOF\npython3 pdh/scripts/pdh.py next --ticket-dir tickets/{mine}"),
            "codex-local": {"type": "response_item", "payload": {"type": "local_shell_call", "action": {
                "type": "exec", "command": ["python3", "pdh/scripts/pdh.py", "status", "--ticket-dir", f"tickets/{mine}/"]}}},
        }
        for name, entry in named.items():
            self.calls.write_text("")
            path = self.transcript(entry, name=f"{name}.jsonl")
            self.assertIn(f"pdh-status: ticket={mine} ", self.stop(code=13, env=started, session_id=name, transcript_path=path) or "", name)
            self.assertEqual(self.asked(), ["status", "worktree status"], name)
        # A name that a command only mentions does not choose, wherever it stands outside the arguments.
        self.calls.write_text("")
        mentioned = self.transcript(self.claude(f"python3 pdh/scripts/pdh.py status && echo '{mine} を進める' && ls tickets/{mine}"),
                                    name="mentioned.jsonl")
        self.assertIn("決められません", self.stop(code=13, env=started, session_id="mentioned", transcript_path=mentioned))
        self.assertEqual(self.asked(), ["status"])

    def test_ticket_whose_files_the_session_wrote_is_one_it_works_on(self):
        # As in a PM's conversation of a real run: it filed its ticket and wrote the AC into scope.md before any command
        # named the ticket, while another ticket waited before its agreement. The hook asked which ticket it works on.
        mine, other = "261204-082831-split-pdh-status", "261203-234509-readme-typo"
        place, started = self.several_with_a_started_one(mine, other)
        status = self.claude("python3 pdh/scripts/pdh.py status")
        wrote = {
            "redirect": self.claude(f"T=tickets/{mine} && cat > $T/scope.md <<'EOF'\n- {other} の AC ではない\nEOF\nhead -4 $T/ticket.md"),
            "append": self.claude(f'echo "- ac-check | AC | 開いたもの | 結果" >> {place}/tickets/{mine}/progress.md'),
            "tee": self.claude(f"printf '%s\\n' x | tee -a tickets/{mine}/tmp/q-agree.md"),
            "claude-write": self.claude(f"{self.product}/tickets/{mine}/progress.md", tool="Write", key="file_path"),
            "claude-edit": self.claude(f"{place}/tickets/{mine}/scope.md", tool="Edit", key="file_path"),
            "codex-patch": {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "apply_patch", "input":
                            f"*** Begin Patch\n*** Update File: tickets/{mine}/progress.md\n@@\n+- ac-check | AC | 開いたもの | 結果\n*** End Patch\n"}},
            "codex-code": {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "input":
                           f'text(await tools.apply_patch("*** Begin Patch\\n*** Add File: {place}/tickets/{mine}/tmp/q.md\\n+Q\\n*** End Patch\\n"))'}},
        }
        for name, entry in wrote.items():
            self.calls.write_text("")
            path = self.transcript(status, entry, name=f"{name}.jsonl")
            self.assertIn(f"pdh-status: ticket={mine} ", self.stop(code=13, env=started, session_id=name, transcript_path=path) or "", name)
            self.assertEqual(self.asked(), ["status", "worktree status"], name)
        # Reading a ticket's files, or writing elsewhere, does not touch it.
        read = (self.claude(f"cat tickets/{mine}/scope.md > /dev/null 2>&1 && wc -l < tickets/{mine}/progress.md"),
                self.claude(f"{self.product}/tickets/{mine}/scope.md", tool="Read", key="file_path"),
                self.claude(f"python3 - tickets/{mine} > tmp/out.txt <<'EOF'\nopen('tickets/{other}/x', 'w')\nEOF"))
        for number, entry in enumerate(read):
            path = self.transcript(status, entry, name=f"read-{number}.jsonl")
            self.assertIn("決められません", self.stop(code=13, env=started, session_id=f"read-{number}", transcript_path=path) or "", number)
        # A conversation that only wrote a ticket's file and ran no PDH command is not held: it may be about something else.
        self.calls.write_text("")
        self.assertIsNone(self.stop(code=13, env=started, session_id="edit-only", transcript_path=self.transcript(wrote["claude-edit"])))
        self.assertEqual(self.asked(), [])

    def test_ticket_found_without_the_link_is_held_for_only_when_the_session_touched_it(self):
        # As in a PM's conversation of a real run: once its ticket was closed, the only open ticket was another one, filed long
        # before and left before its agreement. `status` examined it as the ticket before its start, and the hook held the
        # agent, who asked the human about a ticket nobody had asked for.
        mine, other = "261204-082831-split-pdh-status", "261203-234509-readme-typo"
        found = {"FAKE_OUTPUT": (
            f"pdh-status: ticket={other} step=PDH-agree-scope waiting=agent next=python3 pdh/scripts/pdh.py next\n"
            "missing: 合意した版の Brief・scope・ac-check・ac-read\n"
            "next: AC ごとの `ac-check` の行を progress.md に書いて commit し、python3 pdh/scripts/pdh.py next で `ac-read` の読み手を起こす\n"
            f"note: current-ticket のリンクが無いので、`./ticket.sh start` の前のチケット tickets/{other} を調べた\n")}
        worktree = self.temp / "product.worktrees" / mine
        ran = {
            "named-and-closed": (self.claude(f"./ticket.sh start {mine} 2>&1 | tail -15"),
                                 self.claude(f'cd {worktree} && ./ticket.sh close 2>&1 | tail -12; echo "exit=$?"')),
            # A conversation that never named its ticket: closing one is touching it, whichever it was.
            "closed": (self.claude("python3 pdh/scripts/pdh.py next"), self.claude("git add -A && ./ticket.sh close")),
            "wrote-another": (self.claude("python3 pdh/scripts/pdh.py status"),
                              self.claude(f"{self.product}/tickets/{mine}/scope.md", tool="Write", key="file_path")),
        }
        for name, entries in ran.items():
            path = self.transcript(*entries, name=f"{name}.jsonl")
            self.assertIsNone(self.stop(env=found, session_id=name, transcript_path=path), name)
        # Several such tickets, none of them touched: the conversation is not asked which one it works on either.
        several = {"FAKE_OUTPUT": SEVERAL + f"candidate: tickets/{other}\ncandidate: tickets/261201-090001-other\n"}
        self.assertIsNone(self.stop(code=13, env=several, session_id="several", transcript_path=self.transcript(*ran["closed"])))
        # The ticket that the session touched is held for as before, and so is any while the session touched none.
        touched = self.transcript(self.claude(f"python3 pdh/scripts/pdh.py status --ticket-dir tickets/{other}"), name="touched.jsonl")
        self.assertIn("1/3", self.stop(env=found, session_id="touched", transcript_path=touched))
        untouched = self.transcript(self.claude(f"cd {worktree} && python3 pdh/scripts/pdh.py status"), name="untouched.jsonl")
        self.assertIn("1/3", self.stop(env=found, session_id="untouched", transcript_path=untouched))
        # The ticket that the checkout links to is not one that `status` found: it is held for whatever the session touched.
        (self.product / "tickets" / other).mkdir(parents=True)
        (self.product / "current-ticket").symlink_to(f"tickets/{other}")
        for name, entries in ran.items():
            path = self.transcript(*entries, name=f"{name}.jsonl")
            self.assertIn("1/3", self.stop(env=found, session_id=f"linked-{name}", transcript_path=path) or "", name)

    def test_requests_are_read_in_the_worktree_the_hook_asked(self):
        mine, other = "261203-234535-split-pdh-status", "261203-234509-readme-typo"
        place, started = self.several_with_a_started_one(mine, other)
        ran = self.transcript(self.claude(f"./ticket.sh start {mine} 2>&1 | tail -15"),
                              self.claude(f"W={place} && cd $W && python3 pdh/scripts/pdh.py next 2>&1"))
        (self.product / "tickets" / mine).mkdir(parents=True, exist_ok=True)
        work = place / "tickets" / mine
        work.mkdir(parents=True, exist_ok=True)
        (work / "requests.md").write_text("## Q3 open | human\n\nQ3. 本番で実行してよいですか。\n")
        self.assertIsNone(self.stop(code=13, env=started, transcript_path=ran, last_assistant_message=REQUEST))
        self.assertEqual(self.asked(), ["status", "worktree status"])

    def test_human_turn_goes_by_what_the_record_says_was_asked(self):
        def human(asked, **event):
            output = STATUS.format(waiting="human") + f"\nasked: {asked}\n"
            return self.stop(code=10, waiting="human", env={"FAKE_OUTPUT": output}, **event)

        # Asked and waiting: there is nothing more to ask, so the stop is let through.
        self.assertIsNone(human("open Q5"))
        # Nobody was asked: held once, to have the question recorded and put.
        self.assertIn(ASK, human("none", session_id="session-d"))
        self.assertIsNone(human("none", session_id="session-d", stop_hook_active=True))

    def test_pending_report_from_an_older_version_does_not_affect_stopping(self):
        work = self.product / "tickets/261201-090000-sample"
        (work / "tmp").mkdir(parents=True)
        (work / "requests.md").write_text("## Q3 open | human\n\nQ3. 本番で実行してよいですか。\n")
        path = work / "tmp/pdh-reports.json"
        previous = json.dumps({"step": "PDH-close-ticket", "count": 1, "pending": [
            {"finished": "PDH-check-readiness", "next": "PDH-close-ticket", "n": 1,
             "text": '<report finished="PDH-check-readiness" next="PDH-close-ticket" n="1">本文</report>'}]})
        path.write_text(previous)
        ran = self.transcript(self.claude("python3 pdh/scripts/pdh.py next"))
        status = STATUS.format(waiting="human") + "\nasked: open Q3\n"
        self.assertIsNone(self.stop(code=10, env={"FAKE_OUTPUT": status}, transcript_path=ran))
        self.assertEqual(path.read_text(), previous)
        reason = self.stop(session_id="agent", transcript_path=ran)
        self.assertIn(STATUS.format(waiting="agent"), reason)
        self.assertIn("1/3", reason)
        self.assertNotIn("<report", reason)
        self.assertNotIn("まだ人に伝えていません", reason)
        self.assertEqual(path.read_text(), previous)

    def test_request_that_the_record_does_not_hold_is_not_a_way_out_of_the_agents_turn(self):
        (self.product / "tickets/261201-090000-sample").mkdir(parents=True)
        self.assertIn("pdh.py request open", self.stop(last_assistant_message=REQUEST))
        # Written a second time, it is still not a question the record knows: the turn is counted as the agent's.
        self.assertIn("1/3", self.stop(last_assistant_message=REQUEST, stop_hook_active=True))

    def test_agent_turn_says_when_a_reply_may_end_and_how_to_end_it_otherwise(self):
        reason = self.stop()
        advice = reason.split("\n\n")[-1]
        for text in ("次は agent の番です", "返答を終えてよいのは、`status` が人の番を返したときだけ", "聞かれたことに答えたうえで、上の `next:` の作業を続けて",
                     "`python3 pdh/scripts/pdh.py request open` で人に聞きます"):
            self.assertIn(text, advice)
        self.assertNotIn("これ以上は止めません", advice)
        self.assertLess(len(advice), 230)
        self.stop(stop_hook_active=True)
        last = self.stop(stop_hook_active=True)
        self.assertIn("3/3", last)
        self.assertIn("これ以上は止めません。続けないなら、`pdh.py request open` で理由を人に伝えてください", last)

    def test_agent_turn_and_worker_wait_continue_with_the_status_as_reason(self):
        reason = self.stop(code=0)
        self.assertIn(STATUS.format(waiting="agent"), reason)
        self.assertNotIn("worker の終了を待っています", reason)
        reason = self.stop(code=11, waiting="worker", session_id="session-b")
        self.assertIn(STATUS.format(waiting="worker"), reason)
        self.assertIn("worker の終了を待っています", reason)

    def test_codex_input_gets_the_same_decision(self):
        reason = self.stop(turn_id="turn-1", model="gpt-5", transcript_path=None,
                           permission_mode="default", last_assistant_message=None)
        self.assertIn(STATUS.format(waiting="agent"), reason)

    def test_failures_of_the_hook_let_the_agent_stop(self):
        for code in (2, 1, 3, 130):
            self.assertIsNone(self.stop(code=code), code)
        # Exit 0 without the agreed first line is not a status.
        self.assertIsNone(self.stop(code=0, env={"FAKE_OUTPUT": "ok\n"}))
        self.assertIsNone(self.stop(raw="not json"))
        self.assertIsNone(self.stop(raw="[]"))
        self.status.write_text(FORMER)
        self.assertIsNone(self.stop())
        self.status.unlink()
        self.assertIsNone(self.stop())

    def test_slow_status_lets_the_agent_stop(self):
        hook = self.load_hook()
        hook.STATUS_TIMEOUT = 0.5
        before = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(before)))
        os.environ.update(self.environment(0, "agent"))
        self.addCleanup(setattr, tempfile, "tempdir", tempfile.tempdir)
        tempfile.tempdir = str(self.temp)
        event = {"session_id": "session-a", "cwd": str(self.product), "stop_hook_active": False}
        self.assertIn("PDH-implement", hook.decide(event))
        os.environ["FAKE_SLEEP"] = "5"
        self.assertIsNone(hook.decide(event))

    def test_fourth_stop_in_a_row_is_let_through(self):
        self.assertIn("1/3", self.stop())
        self.assertIn("2/3", self.stop(stop_hook_active=True))
        # Another session keeps its own count.
        self.assertIn("1/3", self.stop(session_id="session-b"))
        self.assertIn("3/3", self.stop(stop_hook_active=True))
        self.assertIsNone(self.stop(stop_hook_active=True))
        self.assertIn("2/3", self.stop(session_id="session-b", stop_hook_active=True))
        # The next prompt starts a new chain.
        self.assertIn("1/3", self.stop())
        # A stop for another reason ends the chain as well.
        self.assertIsNone(self.stop(code=12, waiting="none", stop_hook_active=True))
        self.assertIsNone(self.stop(stop_hook_active=True))

    def test_chain_is_counted_without_stop_hook_active(self):
        # An engine that never says a stop follows a block: the time since the last block tells.
        for without in ((), ("stop_hook_active",)):
            session = f"session-{len(without)}"
            for count in ("1/3", "2/3", "3/3"):
                self.assertIn(count, self.stop(session_id=session, without=without))
            self.assertIsNone(self.stop(session_id=session, without=without))
            self.assertFalse(self.counter(session).exists())
        # A block long ago belongs to an earlier prompt.
        self.assertIn("1/3", self.stop())
        self.assertIn("2/3", self.stop())
        old = time.time() - 11 * 60
        os.utime(self.counter(), (old, old))
        self.assertIn("1/3", self.stop())
        # The engine's own word still continues a chain, however long the agent worked in between.
        os.utime(self.counter(), (old, old))
        self.assertIn("2/3", self.stop(stop_hook_active=True))

    def test_worker_wait_is_limited_by_time_and_not_by_count(self):
        for _ in range(5):
            reason = self.stop(code=11, waiting="worker", stop_hook_active=True if _ else False)
            self.assertIn("worker の終了を待っています", reason)
            self.assertNotIn("/3", reason)
        # Waiting did not use up the agent's own three.
        self.assertIn("1/3", self.stop(stop_hook_active=True))
        self.assertIn("2/3", self.stop(stop_hook_active=True))
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker", stop_hook_active=True))
        self.assertIn("3/3", self.stop(stop_hook_active=True))
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker", stop_hook_active=True))
        self.assertIsNone(self.stop(stop_hook_active=True))
        # A wait that has gone on for hours is let through.
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker"))
        state = json.loads(self.counter().read_text())
        state["waiting"] -= 3 * 60 * 60
        self.counter().write_text(json.dumps(state))
        self.assertIsNone(self.stop(code=11, waiting="worker", stop_hook_active=True))
        # The clock starts again with the next wait, not with the first of the chain.
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker"))
        state = json.loads(self.counter().read_text())
        state["waiting"] -= 3 * 60 * 60
        self.counter().write_text(json.dumps(state))
        self.assertIn("1/3", self.stop(stop_hook_active=True))
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker", stop_hook_active=True))

    def test_chain_that_cannot_be_counted_is_held_once(self):
        self.assertIn("1/3", self.stop(session_id=None))
        self.assertIsNone(self.stop(session_id=None, stop_hook_active=True))
        # Somebody else's hook continued the turn: there is no count of ours to rely on.
        self.assertIsNone(self.stop(session_id="session-c", stop_hook_active=True))
        # A count that cannot be read is not trusted.
        self.assertIn("1/3", self.stop(session_id="session-d"))
        self.counter("session-d").write_text("garbage")
        self.assertIsNone(self.stop(session_id="session-d", stop_hook_active=True))
        # The count has no place to live.
        shutil.rmtree(self.temp / f"pdh-stop-hook-{os.getuid()}")
        (self.temp / f"pdh-stop-hook-{os.getuid()}").write_text("")
        self.assertIn("1/3", self.stop())
        self.assertIsNone(self.stop(stop_hook_active=True))
        # No count and no word from the engine: every stop would look like the first.
        self.assertIsNone(self.stop(without=("stop_hook_active",)))
        self.assertIsNone(self.stop(session_id=None, without=("stop_hook_active",)))
        self.assertIsNone(self.stop(code=10, waiting="human", without=("stop_hook_active",)))
        self.assertIsNone(self.stop(code=11, waiting="worker", without=("stop_hook_active",)))

    def test_registered_command_is_silent_without_the_distribution(self):
        def run(cwd, code=0):
            return subprocess.run(
                STOP_COMMAND, shell=True, cwd=cwd, capture_output=True, text=True,
                input=json.dumps({"session_id": "session-a", "stop_hook_active": False}),
                env=self.environment(code, "agent"),
            )

        bare = self.temp / "bare"
        bare.mkdir()
        first = run(bare)
        self.assertEqual((first.returncode, first.stdout), (0, ""))
        subprocess.run(["git", "init", "-q", str(bare)], check=True)
        again = run(bare)
        self.assertEqual((again.returncode, again.stdout), (0, ""))
        self.git("init", "-b", "main")
        (self.product / ".git/info/exclude").write_text("/pdh/\n")
        nested = self.product / "src/deep"
        nested.mkdir(parents=True)
        self.assertEqual(json.loads(run(nested).stdout)["decision"], "block")
        self.assertEqual((run(nested, 10).returncode, run(nested, 10).stdout), (0, ""))


class BaseBranchTest(StopHookFixture):
    def setUp(self):
        super().setUp()
        self.git("init", "-b", "stable")
        self.git("config", "user.name", "Stop Hook Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.product / ".ticket-config.yml").write_text("default_branch: 'stable' # product base\n")
        (self.product / "tracked.py").write_text("old\n")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")

    def test_constraint_base_changes_take_priority_and_share_the_agent_turn_limit(self):
        transcript = self.transcript(self.claude("python3 pdh/scripts/pdh.py status"))
        self.assertIn("1/3", self.stop(transcript_path=transcript))
        (self.product / "tracked.py").unlink()
        self.git("add", "-u")
        for number in range(21):
            (self.product / f"untracked-{number:02d}").touch()

        reason = self.stop(transcript_path=transcript, stop_hook_active=True)
        self.assertIn("ベースのブランチ", reason)
        self.assertIn(str(self.product.resolve()), reason)
        self.assertIn("- tracked.py", reason)
        self.assertIn("- untracked-18", reason)
        self.assertNotIn("- untracked-19", reason)
        self.assertIn("ほか 2 件", reason)
        self.assertTrue(reason.endswith(BRANCH_RULE))

        # A recorded request normally lets the human turn stop.
        progress = self.product / "tickets/261201-090000-sample/progress.md"
        progress.parent.mkdir(parents=True)
        progress.write_text("- request | Q3 | open | human | Q3. 本番で実行してよいですか。\n")
        human = {"code": 10, "env": {"FAKE_OUTPUT": STATUS.format(waiting="human") + "\nasked: open\n"},
                 "transcript_path": transcript, "stop_hook_active": True, "last_assistant_message": REQUEST}
        for event in ({"agent_id": "agent-7"}, {"hook_event_name": "SubagentStop"},
                      {"background_tasks": [RUNNING_SUBAGENT]}, {"env": {"PDH_WORKER": "implement-1"}}):
            with self.subTest(event=event):
                self.assertIsNone(self.stop(**event))
        self.assertIn("ベースのブランチ", self.stop(**human))
        self.assertIsNone(self.stop(**human))
        self.assertEqual(self.asked(), ["status"])

    def test_constraint_timeout_or_failed_git_lets_dirty_base_stop(self):
        """制約: Git の合計時間を超えた検査や、途中で失敗した検査では止めない。"""
        from unittest.mock import patch

        hook = self.load_hook()
        (self.product / "tracked.py").write_text("new\n")
        event = {"cwd": str(self.product), "transcript_path": self.transcript(self.said("user", "確認")),
                 "stop_hook_active": False}
        real_run = subprocess.run

        for error in (subprocess.TimeoutExpired("git for-each-ref", 1), subprocess.CalledProcessError(1, "git")):
            with self.subTest(error=error):
                timeouts = []

                def git(*args, **kwargs):
                    timeouts.append(kwargs["timeout"])
                    if args[0][1] == "for-each-ref":
                        raise error
                    return real_run(*args, **kwargs)

                with patch.object(hook.subprocess, "run", side_effect=git), \
                     patch.object(hook.time, "monotonic", side_effect=[100, 100, 102, 104]):
                    self.assertIsNone(hook.decide(event))
                self.assertEqual(timeouts, [5, 3, 1])

    def test_constraint_upstream_or_remote_refs_bound_unpublished_commits(self):
        """制約: upstream が無ければ、リモート参照の範囲内か参照が無い commit は止めない。"""
        self.git("remote", "add", "origin", "unused-origin")
        self.git("update-ref", "refs/remotes/origin/stable", "HEAD")
        self.git("branch", "--set-upstream-to=origin/stable", "stable")
        (self.product / "tracked.py").write_text("unpublished edit\n")
        self.git("commit", "-am", "unpublished product edit")
        sha = self.git("rev-parse", "--short", "HEAD")
        self.git("update-ref", "refs/remotes/backup/stable", "HEAD")
        transcript = self.transcript(self.said("user", "確認"))
        self.assertIn(f"{sha} unpublished product edit", self.stop(transcript_path=transcript))

        self.git("branch", "--unset-upstream")
        self.assertIsNone(self.stop(transcript_path=transcript))
        self.git("update-ref", "-d", "refs/remotes/backup/stable")
        self.assertIn(f"{sha} unpublished product edit", self.stop(transcript_path=transcript))
        self.git("remote", "remove", "origin")
        self.assertIsNone(self.stop(transcript_path=transcript))


    def test_constraint_base_reason_ignores_detached_and_other_branch_worktrees(self):
        """制約: ベース以外のブランチと detached HEAD の変更は調べない。"""
        detached = self.product.with_name("detached")
        self.git("worktree", "add", "--detach", str(detached))
        (detached / "tracked.py").write_text("detached edit\n")
        self.git("switch", "-c", "other")
        (self.product / "tracked.py").write_text("other branch edit\n")
        transcript = self.transcript(self.said("user", "確認"))
        self.assertIsNone(self.stop(transcript_path=transcript))


class CheckoutScopeTest(StopHookFixture):
    X = "261201-090000-sample"
    Y = "261201-090001-other"
    A = "261201-090002-closed"
    STATUS_CMD = "python3 pdh/scripts/pdh.py status"
    JS_QUOTES = {"double": '"', "single": "'", "template": "`"}

    def setUp(self):
        super().setUp()
        # Keep the input spelling (e.g. /var on macOS); Git can print the canonical path.
        self.git("init", "-b", "main")
        self.git("add", "pdh/scripts")
        self.git("-c", "user.name=Stop Hook Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", "fixture")
        self.places = {ticket: self.product.with_name(ticket) for ticket in (self.X, self.Y, self.A)}
        for place in self.places.values():
            self.git("worktree", "add", "--detach", str(place))
            scripts = place / "pdh/scripts"
            (scripts / "pdh.py").write_text(ELSEWHERE)
        self.outside = self.product.with_name("product-copy")
        self.several = {"FAKE_CHOSEN_OUTPUT": STATUS.format(waiting="agent") + "\n", "FAKE_CHOSEN_CODE": "0",
                        "FAKE_OUTPUT": SEVERAL + "".join(
                            f"candidate: tickets/{ticket} worktree={self.places[ticket].resolve()}\n"
                            for ticket in (self.X, self.Y))}

    def recorded_stop(self, *entries, session="session-a", env=None):
        return self.stop(code=13, env={**self.several, **(env or {})}, session_id=session,
                         transcript_path=self.transcript(*entries))

    def assert_held_for_x(self, reason):
        self.assertIn(f"pdh-status: ticket={self.X} ", reason or "")
        self.assertIn("1/3", reason)

    def after_closing_a(self):
        return (self.claude(f"./ticket.sh start {self.A}"),
                self.claude(f"{self.STATUS_CMD} --ticket-dir tickets/{self.A}"),
                self.claude(f"cd {self.places[self.A]} && ./ticket.sh close"))

    def test_commands_only_in_an_outside_checkout_do_not_hold_the_session(self):
        status_x = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        entries = {
            "status": self.claude(f"cd {self.outside} && {status_x}"),
            "write-and-start": self.claude(f"cd {self.outside} && echo x >> tickets/{self.X}/progress.md"
                                          f" && ./ticket.sh start {self.X}"),
            "workdir": {"type": "response_item", "payload": {
                "type": "function_call", "name": "exec_command",
                "arguments": json.dumps({"cmd": status_x, "workdir": str(self.outside)})}},
        }
        for kind, entry in entries.items():
            with self.subTest(kind=kind):
                self.assertIsNone(self.recorded_stop(entry, session=kind))
        self.assertEqual(self.asked(), [])

    def test_closing_a_product_ticket_does_not_choose_one_touched_only_outside(self):
        outside = self.claude(f"cd {self.outside} && echo x >> tickets/{self.X}/progress.md"
                              f" && ./ticket.sh start {self.X}")
        self.assertIsNone(self.recorded_stop(outside, *self.after_closing_a()))
        self.assertEqual(self.asked(), ["status"])

    def test_tickets_touched_inside_the_checkout_or_worktree_are_examined(self):
        status_x = self.claude(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        entries = {
            "worktree": (self.claude(f"cd {self.places[self.X]} && {self.STATUS_CMD}"),),
            "named": (status_x,),
            "write": (self.claude(self.STATUS_CMD),
                      self.claude(f"{self.product}/tickets/{self.X}/progress.md", tool="Write", key="file_path")),
            "both": (self.claude(f"cd {self.outside} && {self.STATUS_CMD} --ticket-dir tickets/{self.X}"), status_x),
        }
        for kind, transcript in entries.items():
            with self.subTest(kind=kind):
                self.assert_held_for_x(self.recorded_stop(*transcript, session=kind))
        self.assertEqual(self.asked(), ["status", "worktree status"] * len(entries))

    def test_absolute_writes_go_by_the_target_and_relative_writes_go_by_cd(self):
        for place in (self.outside, self.product):
            inside = place == self.product
            target = f"{place}/tickets/{self.X}/progress.md"
            cd = self.outside if inside else self.product
            entries = {
                "multi-edit": self.claude(target, tool="MultiEdit", key="file_path"),
                "notebook-edit": self.claude(target, tool="NotebookEdit", key="notebook_path"),
                "patch": {"type": "response_item", "payload": {
                    "type": "custom_tool_call", "name": "apply_patch",
                    "input": f"*** Begin Patch\n*** Update File: {target}\n@@\n+x\n*** End Patch\n"}},
                "tee": self.claude(f"cd {cd} && echo x | tee -a '{target}'"),
                "redirect": self.claude(f"cd {cd} && echo x >> '{target}'"),
                "relative": self.claude(f"cd {place} && echo x >> tickets/{self.X}/progress.md"),
            }
            for kind, entry in entries.items():
                with self.subTest(kind=kind, inside=inside):
                    # A already touched ensures that ignoring an outside write lets the session stop.
                    reason = self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"), entry,
                                                session=f"{kind}-{inside}")
                    if inside:
                        self.assert_held_for_x(reason)
                    else:
                        self.assertIsNone(reason)

    def test_ticket_names_use_the_preceding_absolute_cd(self):
        outside_x = f"cd {self.outside} && {self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        inside_x = f"cd {self.product} && {self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        self.assert_held_for_x(self.recorded_stop(self.claude(f"cd {self.outside} && {inside_x}")))
        self.assertIsNone(self.recorded_stop(self.claude(f"{outside_x} && cd {self.product}"), session="cd-after"))

    def test_shell_apply_patch_relative_targets_use_the_workdir(self):
        patch = f"*** Begin Patch\n*** Update File: tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch\n"
        commands = {"shell": {"command": ["apply_patch", patch]},
                    "exec_command": {"cmd": f"apply_patch <<'EOF'\n{patch}EOF"}}
        for tool, args in commands.items():
            for workdir in (self.outside, self.product):
                with self.subTest(tool=tool, workdir=workdir):
                    entry = {"type": "response_item", "payload": {
                        "type": "function_call", "name": tool,
                        "arguments": json.dumps({**args, "workdir": str(workdir)})}}
                    reason = self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"), entry,
                                                session=f"{tool}-{workdir.name}")
                    if workdir == self.product:
                        self.assert_held_for_x(reason)
                    else:
                        self.assertIsNone(reason)

    def test_shell_apply_patch_absolute_targets_use_the_target_location(self):
        for target_dir, workdir in ((self.product, self.outside), (self.outside, self.product)):
            with self.subTest(target_dir=target_dir):
                patch = (f"cd {workdir} && apply_patch <<'EOF'\n*** Begin Patch\n"
                         f"*** Update File: {target_dir}/tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch\nEOF")
                reason = self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"), self.claude(patch),
                                            session=target_dir.name)
                if target_dir == self.product:
                    self.assert_held_for_x(reason)
                else:
                    self.assertIsNone(reason)

    def test_shell_apply_patch_ignores_cd_in_patch_text(self):
        for workdir, text_dir in ((self.product, self.outside), (self.outside, self.product)):
            with self.subTest(workdir=workdir):
                patch = ("*** Begin Patch\n*** Update File: notes.md\n@@\n"
                         f"+echo x && cd {text_dir} && echo y\n"
                         f"*** Update File: tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch\n")
                entry = {"type": "response_item", "payload": {
                    "type": "function_call", "name": "shell",
                    "arguments": json.dumps({"command": ["apply_patch", patch], "workdir": str(workdir)})}}
                reason = self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"), entry,
                                            session=workdir.name)
                if workdir == self.product:
                    self.assert_held_for_x(reason)
                else:
                    self.assertIsNone(reason)

    def codex_exec_patch(self, patch, quoting, *, prefix="", suffix="", newline=r"\n"):
        quote = self.JS_QUOTES[quoting]
        body = patch.replace("\\", "\\\\").replace(quote, "\\" + quote).replace("\n", newline)
        return {"type": "response_item", "payload": {
            "type": "custom_tool_call", "name": "exec",
            "input": f"{prefix}text(await tools.apply_patch({quote}{body}{quote})){suffix}"}}

    @staticmethod
    def codex_shell_patch(patch):
        return {"type": "response_item", "payload": {
            "type": "function_call", "name": "shell", "arguments": json.dumps({"command": ["apply_patch", patch]})}}

    def test_codex_exec_patch_ignores_cd_in_patch_text(self):
        start = self.claude(f"./ticket.sh start {self.A}")
        for quoting in self.JS_QUOTES:
            for location, text_dir in (("outside", self.outside), ("checkout", self.product)):
                case = f"{quoting}-{location}"
                patch = ("*** Begin Patch\n*** Update File: notes.md\n@@\n"
                         "+literal \\n*** End Patch\n"
                         f"+echo x && cd {text_dir} && echo y\n"
                         f"*** Update File: tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch\n")
                with self.subTest(case=case):
                    self.assert_held_for_x(self.recorded_stop(start, self.codex_exec_patch(patch, quoting),
                                                              session=case))
                    if quoting == "template" and text_dir == self.outside:
                        entry = self.codex_exec_patch(patch, quoting, newline=r"\r\n")
                        self.assert_held_for_x(self.recorded_stop(start, entry, session=f"{case}-crlf"))
        patch = ("*** Begin Patch\n*** Update File: notes.md\n@@\n"
                 f"+echo it's here && cd {self.outside} && echo y\n"
                 f"*** Update File: tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch")
        with self.subTest(case="apostrophes-outside"):
            entry = self.codex_exec_patch(patch, "double", prefix="// user's patch\n")
            self.assert_held_for_x(self.recorded_stop(start, entry, session="apostrophes-outside"))

    def test_codex_exec_patch_absolute_targets_use_the_target_location(self):
        start = self.claude(f"./ticket.sh start {self.A}")
        for case, target_dir in (("checkout", self.product), ("worktree", self.places[self.X]),
                                 ("outside", self.outside)):
            with self.subTest(case=case):
                patch = (f"*** Begin Patch\n*** Update File: {target_dir}/tickets/{self.X}/progress.md\n"
                         "@@\n+x\n*** End Patch")
                reason = self.recorded_stop(start, self.codex_exec_patch(patch, "double"), session=case)
                if case == "outside":
                    self.assertIsNone(reason)
                else:
                    self.assert_held_for_x(reason)

    def test_codex_exec_patch_pdh_text_matches_shell_patch(self):
        start = self.claude(f"./ticket.sh start {self.A}")
        commands = {"status": f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}",
                    "start": f"./ticket.sh start {self.X}",
                    "close": "./ticket.sh close",
                    "worktree": f"git status; cd {self.places[self.X]} && python3 pdh/scripts/pdh.py next"}
        for kind, command in commands.items():
            patch = f"*** Begin Patch\n*** Update File: notes.md\n@@\n+{command}\n*** End Patch\n"
            shell = self.codex_shell_patch(patch)
            shell_reason = self.recorded_stop(start, shell, session=f"shell-{kind}")
            self.assertIsNone(shell_reason)
            for quoting in self.JS_QUOTES:
                case = f"{kind}-{quoting}"
                with self.subTest(case=case):
                    entry = self.codex_exec_patch(patch, quoting)
                    self.assertEqual(self.recorded_stop(start, entry, session=case), shell_reason)
                    if kind == "close":
                        # Without a prior start, counting the patch's PDH text still reaches status,
                        # and treating that text as a real close would let the session stop.
                        undecided = self.recorded_stop(shell, session=f"shell-only-{case}")
                        self.assertIn("決められません", undecided or "")
                        self.assertEqual(self.recorded_stop(entry, session=f"exec-only-{case}"), undecided)

    def test_codex_exec_patch_after_heredoc_opener_matches_shell_patch(self):
        start = self.claude(f"./ticket.sh start {self.A}")
        cmd = json.dumps(f"cat <<'EOF' > {self.outside}/msg.txt\nhi\nEOF")
        prefix = f"await tools.exec_command({{cmd: {cmd}}}); "
        cases = {"close": ("./ticket.sh close", "double"),
                 "ticket-dir": (f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}", "double"),
                 "cd-outside": (f"echo x && cd {self.outside} && echo y\n"
                                f"*** Update File: tickets/{self.X}/progress.md\n@@\n+x", "template")}
        for case, (body, quoting) in cases.items():
            with self.subTest(case=case):
                patch = f"*** Begin Patch\n*** Update File: notes.md\n@@\n+{body}\n*** End Patch\n"
                history = () if case == "close" else (start,)
                shell_reason = self.recorded_stop(*history, self.codex_shell_patch(patch), session=f"shell-{case}")
                if case == "close":
                    self.assertIn("決められません", shell_reason or "")
                elif case == "cd-outside":
                    self.assert_held_for_x(shell_reason)
                else:
                    self.assertIsNone(shell_reason)
                entry = self.codex_exec_patch(patch, quoting, prefix=prefix, suffix='\ntext("done")')
                self.assertEqual(self.recorded_stop(*history, entry, session=f"exec-{case}"), shell_reason)

    def test_codex_exec_patch_keeps_commands_outside_patch_text(self):
        patch = "*** Begin Patch\n*** Update File: notes.md\n@@\n+x\n*** End Patch"
        cmd = json.dumps(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        entry = self.codex_exec_patch(patch, "double", suffix=f"; text(await tools.exec_command({{cmd:{cmd}}}))")
        self.assert_held_for_x(self.recorded_stop(entry))

    def test_codex_exec_template_patch_pdh_text_matches_shell_patch(self):
        start = self.claude(f"./ticket.sh start {self.A}")
        status_x = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        commands = {"status": status_x,
                    "start": f"./ticket.sh start {self.X}",
                    "close": "./ticket.sh close",
                    "worktree": f"git status; cd {self.places[self.X]} && python3 pdh/scripts/pdh.py next",
                    "redirect": f"echo x >> tickets/{self.X}/progress.md",
                    "tee": f"echo x|tee -a tickets/{self.X}/progress.md"}
        for case, command in commands.items():
            with self.subTest(case=case):
                patch = f"*** Begin Patch\n*** Update File: notes.md\n@@\n+{command}\n*** End Patch"
                history = () if case == "close" else (start,)
                shell_reason = self.recorded_stop(*history, self.codex_shell_patch(patch), session=f"shell-{case}")
                if case == "close":
                    self.assertIn("決められません", shell_reason or "")
                else:
                    self.assertIsNone(shell_reason)
                entry = self.codex_exec_patch(patch, "template", newline="\n")
                self.assertEqual(self.recorded_stop(*history, entry, session=f"exec-{case}"), shell_reason)

        with self.subTest(case="suffix"):
            patch = "*** Begin Patch\n*** Update File: notes.md\n@@\n+x\n*** End Patch"
            suffix = f"; text(await tools.exec_command({{cmd:{json.dumps(status_x)}}}))"
            entry = self.codex_exec_patch(patch, "template", suffix=suffix, newline="\n")
            self.assert_held_for_x(self.recorded_stop(start, entry, session="exec-suffix"))

    def test_codex_exec_template_patch_ignores_cd_in_patch_text(self):
        with self.subTest(case="cd-outside"):
            start = self.claude(f"./ticket.sh start {self.A}")
            patch = ("*** Begin Patch\n*** Update File: notes.md\n@@\n"
                     f"+echo x && cd {self.outside} && echo y\n"
                     f"*** Update File: tickets/{self.X}/progress.md\n@@\n+x\n*** End Patch")
            shell_reason = self.recorded_stop(start, self.codex_shell_patch(patch), session="shell-cd-outside")
            self.assert_held_for_x(shell_reason)
            entry = self.codex_exec_patch(patch, "template", newline="\n")
            self.assertEqual(self.recorded_stop(start, entry, session="exec-cd-outside"), shell_reason)

    @staticmethod
    def codex_exec_program(source):
        return {"type": "response_item", "payload": {
            "type": "custom_tool_call", "name": "exec", "input": source}}

    @staticmethod
    def codex_shell_command(**arguments):
        return {"type": "response_item", "payload": {
            "type": "function_call", "name": "exec_command", "arguments": json.dumps(arguments)}}

    def codex_exec_command(self, cmd, workdir=None, *, quoting="double", quoted_keys=False):
        quote = self.JS_QUOTES[quoting]
        body = cmd.replace("\\", "\\\\").replace(quote, "\\" + quote)
        if quoting != "template":
            body = body.replace("\n", r"\n")
        key = json.dumps if quoted_keys else str
        fields = ["max_output_tokens: 4000", f"{key('cmd')}: {quote}{body}{quote}", "yield_time_ms: 1000"]
        if workdir is not None:
            fields.append(f"{key('workdir')}: {json.dumps(workdir)}")
        return "text(await tools.exec_command({" + ", ".join(fields) + "}))"

    def assert_exec_matches_shell(self, case, source, *commands, started=True, expected="pass"):
        history = (self.claude(f"./ticket.sh start {self.A}"),) if started else ()
        shell = [self.codex_shell_command(**command) for command in commands]
        shell_reason = self.recorded_stop(*history, *shell, session=f"shell-{case}")
        if expected == "ticket":
            self.assert_held_for_x(shell_reason)
        elif expected == "ambiguous":
            self.assertIn("決められません", shell_reason or "")
        else:
            self.assertIsNone(shell_reason)
        self.assertEqual(self.recorded_stop(*history, self.codex_exec_program(source), session=f"exec-{case}"),
                         shell_reason, "exec and shell stop decisions differ")

    def test_codex_exec_command_heredoc_matches_shell(self):
        bodies = {"status": f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}",
                  "write": f'echo "x" >> tickets/{self.X}/progress.md',
                  "close": "./ticket.sh close"}
        for case, body in bodies.items():
            with self.subTest(case=case):
                cmd = f"cat >> notes.md <<'EOF'\n{body}\nEOF"
                self.assert_exec_matches_shell(case, self.codex_exec_command(cmd), {"cmd": cmd},
                                               started=case != "close",
                                               expected="ambiguous" if case == "close" else "pass")

    def test_codex_exec_command_cd_matches_shell(self):
        status = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        write = f"echo x >> tickets/{self.X}/progress.md"
        for quoting in self.JS_QUOTES:
            for name, command in (("status", status), ("write", write)):
                case = f"outside-{quoting}-{name}"
                with self.subTest(case=case):
                    cmd = f"cd {self.outside} && {command}"
                    self.assert_exec_matches_shell(case, self.codex_exec_command(cmd, quoting=quoting), {"cmd": cmd})

        with self.subTest(case="outside-escaped-newline"):
            cmd = f"git status\ncd {self.outside} && {write}"
            self.assert_exec_matches_shell("outside-escaped-newline", self.codex_exec_command(cmd), {"cmd": cmd})

        for case, prefix in (("worktree", ""), ("worktree-after-semicolon", "git status; ")):
            with self.subTest(case=case):
                cmd = f"{prefix}cd {self.places[self.X]} && {self.STATUS_CMD}"
                self.assert_exec_matches_shell(case, self.codex_exec_command(cmd), {"cmd": cmd},
                                               started=False, expected="ticket")

        with self.subTest(case="separate-calls"):
            first = f"echo a\ncd {self.outside}\nls"
            source = self.codex_exec_command(first, quoting="template") + "; " + self.codex_exec_command(write)
            self.assert_exec_matches_shell("separate-calls", source, {"cmd": first}, {"cmd": write},
                                           expected="ticket")

    def test_codex_exec_command_workdir_matches_shell(self):
        for name, cmd in (("status", f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"),
                          ("write", f"echo x >> tickets/{self.X}/progress.md")):
            for quoted in (False, True):
                case = f"outside-{name}-{'quoted' if quoted else 'bare'}"
                with self.subTest(case=case):
                    args = {"cmd": cmd, "workdir": str(self.outside)}
                    source = self.codex_exec_command(**args, quoted_keys=quoted)
                    if quoted:
                        # Commas and braces within another option do not delimit cmd/workdir.
                        source = source.replace("4000,", '4000, env: choose({a: ["}", ","]}, /[,}]/),')
                    self.assert_exec_matches_shell(case, source, args)

        with self.subTest(case="worktree"):
            args = {"cmd": self.STATUS_CMD, "workdir": str(self.places[self.X])}
            self.assert_exec_matches_shell("worktree", self.codex_exec_command(**args), args,
                                           started=False, expected="ticket")

    def test_codex_exec_command_after_heredoc_matches_shell(self):
        first = f"cat <<'EOF' > {self.outside}/msg.txt\nhi\nEOF"
        second = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        with self.subTest(case="after-heredoc"):
            source = self.codex_exec_command(first) + "; text(`a\nb`); " + self.codex_exec_command(second)
            self.assert_exec_matches_shell("after-heredoc", source, {"cmd": first}, {"cmd": second},
                                           expected="ticket")

    def test_codex_exec_command_template_substitution_matches_shell(self):
        status = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        cases = {
            "workdir": {"cmd": status, "workdir": str(self.outside)},
            "cd-nested": {"cmd": f"cd {self.outside} && echo x >> tickets/{self.X}/progress.md"},
            "heredoc": {"cmd": f"cat >> notes.md <<'EOF'\n{status}\nEOF"},
        }
        for case, args in cases.items():
            with self.subTest(case=case):
                call = self.codex_exec_command(**args).removeprefix("text(await ").removesuffix(")")
                template = f"`out: ${{(await {call}).output}}`"
                if case == "cd-nested":
                    template = f"`outer: ${{{template}}}`"
                self.assert_exec_matches_shell(case, f"text({template})", args)

        with self.subTest(case="template-text"):
            # Raw text can still name a ticket, but its apparent workdir has no effect.
            call = self.codex_exec_command(**cases["workdir"])
            entry = self.codex_exec_program(f"text(`example: {call}`)")
            start = self.claude(f"./ticket.sh start {self.A}")
            self.assert_held_for_x(self.recorded_stop(start, entry, session="template-text"))

    def test_constraint_codex_exec_command_variable_keeps_heredoc_text(self):
        cmd = f"cat >> notes.md <<'EOF'\n{self.STATUS_CMD} --ticket-dir tickets/{self.X}\nEOF"
        source = f"const c = {json.dumps(cmd)}; text(await tools.exec_command({{cmd: c}}))"
        self.assert_held_for_x(self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"),
                                                self.codex_exec_program(source)))

    def test_codex_exec_ticket_commands_after_js_shift_text(self):
        prefixes = {
            "tight": "const y = x<<shift\n",
            "spaced": "const y = x << shift\n",
            "semicolon": "const y = x<<shift;\n",
            "line-comment": "// a<<shift\n",
            "block-comment": "/* a<<shift\n*/\n",
            "regexp": "const r = /a<<shift/\n",
            "substitution": "const t = `${x<<shift\n}`\n",
        }
        status = json.dumps(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        write = json.dumps(f"echo x >> tickets/{self.X}/progress.md")
        start = self.claude(f"./ticket.sh start {self.A}")
        call = "text(await tools.exec_command({cmd: c}))"
        suffixes = {
            "status": f"const c = {status}; {call}",
            "write": f"const c = {write}; {call}",
            "no-exec-command": f"const c = {status}; text(await tools.other({{cmd: c}}))",
        }
        for kind, suffix in suffixes.items():
            plain = self.recorded_stop(start, self.codex_exec_program(suffix), session=f"{kind}-plain")
            self.assert_held_for_x(plain)
            cases = prefixes if kind == "status" else {"tight": prefixes["tight"]}
            for case, prefix in cases.items():
                with self.subTest(kind=kind, case=case):
                    entry = self.codex_exec_program(prefix + suffix)
                    self.assertEqual(self.recorded_stop(start, entry, session=f"{kind}-{case}"), plain)

    def test_codex_exec_ticket_status_after_regexp_with_quote(self):
        status = json.dumps(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        tail = f"const c = {status}; text(await tools.exec_command({{cmd: c}}))"
        start = self.claude(f"./ticket.sh start {self.A}")
        shift = "const y = x<<shift\n"
        after_for = 'for (const line of lines) /"/.test(line) && quoted.push(line)\n'
        after_of = 'for (const m of /"/g.exec(s) || []) n++\n'
        after_if = "if (ok) /'/.test(s) && n++\n"
        division = 'const z = (a + b) / 2 / "q".length\n'
        cases = {
            "after-for": (after_for, after_for + shift),
            "inside-regexp": ('for (const line of lines) /"/.test(line) && n++\n',
                              'for (const line of lines) /"a<<shift/.test(line) && n++\n'),
            "after-of": (after_of, after_of + shift),
            "after-if": (after_if, after_if + shift),
            "division": (division, division + shift),
        }
        for case, (plain, with_shift) in cases.items():
            with self.subTest(case=case):
                control = self.codex_exec_program(plain + tail)
                expected = self.recorded_stop(start, control, session=f"{case}-plain")
                self.assert_held_for_x(expected)
                entry = self.codex_exec_program(with_shift + tail)
                self.assertEqual(self.recorded_stop(start, entry, session=case), expected)

    def test_codex_exec_ticket_status_after_same_line_regexp_and_shift(self):
        status = json.dumps(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        tail = f'const s = "q"\nconst c = {status}; text(await tools.exec_command({{cmd: c}}))'
        start = self.claude(f"./ticket.sh start {self.A}")
        outside_status = self.codex_exec_command(
            f"{self.STATUS_CMD} --ticket-dir tickets/{self.Y}", workdir=str(self.outside))
        prefixes = {
            "for": 'for (const l of ls) /"/.test(l); ',
            "if": 'if (ok) /"/.test(s); ',
            "while": 'while (i--) /"/.test(s); ',
            "while-nested": 'while (more(i--)) /"/.test(s); ',
            "with": 'with (obj) /"/.test(s); ',
            "of": 'for (const m of /"/g.exec(s) || []) n++; ',
            "of-binding": 'for (const of of /"/g.exec(s) || []) n++; ',
            "in": 'const found = key in /"/; ',
            "instanceof": 'const found = obj instanceof /"/.constructor; ',
            "else": 'if (ok) n++; else /"/.test(s); ',
            "do": 'do /"/.test(s); while (ok); ',
            "await": 'const matched = await /"/.test(s); ',
            "division": 'const z = (a + b) / 2 / "q".length; ',
            "division-with-call": f"const z = (a + b) / {outside_status} / 2; ",
        }
        for case, prefix in prefixes.items():
            with self.subTest(case=case):
                control = self.codex_exec_program(prefix + tail)
                expected = self.recorded_stop(start, control, session=f"{case}-plain")
                self.assert_held_for_x(expected)
                entry = self.codex_exec_program(prefix + "const y = x<<shift; " + tail)
                self.assertEqual(self.recorded_stop(start, entry, session=case), expected)

    def test_codex_exec_template_heredoc_resumes_after_standalone_delimiter(self):
        status = f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}"
        start = self.claude(f"./ticket.sh start {self.A}")
        heredoc = f"const c = `cat >> notes.md <<'EOF'\n{status}\nEOF"
        call = "`; text(await tools.exec_command({cmd: c}))"
        trailing_status = f"\nconst s = {json.dumps(status)}; text(await tools.exec_command({{cmd: s}}))"
        for case, source, held in (
            ("body-only", heredoc + "\n" + call, False),
            ("standalone", heredoc + "\n" + call + trailing_status, True),
            ("closing-backtick", heredoc + call + trailing_status, False),
        ):
            with self.subTest(case=case):
                reason = self.recorded_stop(start, self.codex_exec_program(source), session=case)
                if held:
                    self.assert_held_for_x(reason)
                else:
                    self.assertIsNone(reason)

    def test_redirect_and_tee_recognize_targets_starting_with_pwd_substitution(self):
        for writer in ("echo x >>", "echo x | tee -a"):
            for prefix in ("", f"cd {self.outside} && "):
                with self.subTest(writer=writer, prefix=prefix):
                    write = self.claude(f"{prefix}{writer} $(pwd)/tickets/{self.X}/progress.md")
                    reason = self.recorded_stop(self.claude(f"./ticket.sh start {self.A}"), write,
                                                session=f"{writer}-{bool(prefix)}")
                    if prefix:
                        self.assertIsNone(reason)
                    else:
                        self.assert_held_for_x(reason)

    def test_pdh_in_heredoc_counts_at_the_opening_directory_without_naming_a_ticket(self):
        for body in (f"python3 pdh/scripts/pdh.py next --ticket-dir tickets/{self.Y}",
                     f"./ticket.sh start {self.Y}", "./ticket.sh close"):
            for before, after in (("", ""), (f"cd {self.outside} && ", f" && cd {self.product}")):
                with self.subTest(body=body, before=before):
                    command = f"{before}cat >> tickets/{self.X}/progress.md <<'EOF'{after}\n{body}\nEOF"
                    reason = self.recorded_stop(self.claude(command), session=f"{body}-{bool(before)}")
                    if before:
                        self.assertIsNone(reason)
                    else:
                        self.assert_held_for_x(reason)
        self.assertEqual(self.asked(), ["status", "worktree status"] * 3)

    def test_close_counts_even_outside_the_checkout(self):
        outside = self.claude(f"cd {self.outside} && ./ticket.sh close")
        self.assertIsNone(self.recorded_stop(outside))
        self.assertEqual(self.asked(), ["status"])

    def test_inside_status_with_no_ticket_is_held_once(self):
        status = self.claude(self.STATUS_CMD)
        reason = self.recorded_stop(status)
        self.assertIn("決められません", reason or "")
        self.assertIn(f"candidate: tickets/{self.X}", reason)
        self.assertIsNone(self.recorded_stop(status))
        self.assertEqual(self.asked(), ["status", "status"])

    def test_worktree_listing_timeout_keeps_the_previous_ticket_selection(self):
        slow_git = self.temp / "git"
        slow_git.write_text("#!/bin/sh\nexec sleep 25\n")
        slow_git.chmod(0o755)
        outside = self.claude(f"cd {self.outside} && {self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        start = time.monotonic()
        reason = self.recorded_stop(outside, env={"PATH": f"{self.temp}{os.pathsep}{os.environ['PATH']}"})
        elapsed = time.monotonic() - start
        self.assert_held_for_x(reason)
        self.assertGreaterEqual(elapsed, 5)
        self.assertLess(elapsed, 20)
        self.assertEqual(self.asked(), ["status", "worktree status"])

    def test_constraint_a_close_keeps_a_ticket_touched_earlier_inside(self):
        """制約: 製品の中で先に触ったチケットは別のチケットを閉じたあとも候補になる。"""
        inside = self.claude(f"{self.STATUS_CMD} --ticket-dir tickets/{self.X}")
        self.assert_held_for_x(self.recorded_stop(inside, *self.after_closing_a()))
        self.assertEqual(self.asked(), ["status", "worktree status"])


if __name__ == "__main__":
    unittest.main()
