"""Exercise the Stop hook against a stand-in for `pdh.py status`."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from migration import STOP_COMMAND

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts/pdh-stop-hook.py"
STATUS = "pdh-status: ticket=261201-090000-sample step=PDH-implement waiting={waiting}\nmissing: suite-pass\nnext: python3 pdh/scripts/pdh.py test"
# Stands in for the `status` subcommand: the agreed first line and exit codes only.
FAKE = """import os, sys, time
with open(os.environ["FAKE_CALLS"], "a") as calls:
    calls.write(" ".join(sys.argv[1:]) + "\\n")
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
sys.stdout.write(os.environ.get("FAKE_OUTPUT", ""))
raise SystemExit(int(os.environ["FAKE_CODE"]))
"""
# A release from before `status` existed rejects the subcommand.
FORMER = """import argparse
parser = argparse.ArgumentParser()
parser.add_subparsers(dest="command", required=True).add_parser("ready")
parser.parse_args()
"""
REQUEST = '確認をお願いします。\n\n<request id="Q3">\nQ3. 本番で実行してよいですか。\n</request>\n'
ANSWERED = REQUEST + '\n<request-close id="Q3">\nQ3=1 を受け取った。\n</request-close>\n'


class StopHookTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.product = Path(scratch.name) / "product"
        scripts = self.product / "pdh/scripts"
        scripts.mkdir(parents=True)
        shutil.copyfile(HOOK, scripts / HOOK.name)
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

    def stop(self, code=0, waiting="agent", raw=None, env=None, **event):
        event = {"session_id": "session-a", "cwd": str(self.product), "hook_event_name": "Stop",
                 "stop_hook_active": False, "last_assistant_message": "状況は次のとおりです。", **event}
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

    def asked(self):
        return self.calls.read_text().splitlines()

    def test_subagent_stops_without_asking_for_the_status(self):
        self.assertIsNone(self.stop(agent_id="agent-7", agent_type="Explore"))
        self.assertIsNone(self.stop(hook_event_name="SubagentStop"))
        self.assertEqual(self.asked(), [])

    def test_worker_started_by_the_entry_stops_without_asking_for_the_status(self):
        # A worker is the same CLI in the same product; held, it would wait for its own end.
        self.assertIsNone(self.stop(code=11, waiting="worker", env={"PDH_WORKER": "review-1"}))
        self.assertEqual(self.asked(), [])
        self.assertIn("waiting=worker", self.stop(code=11, waiting="worker"))

    def test_reply_waiting_for_an_answer_stops(self):
        self.assertIsNone(self.stop(last_assistant_message=REQUEST))
        self.assertIsNone(self.stop(last_assistant_message=ANSWERED + '<request id="Q4" to="browser-agent">\nQ4. 開いてください。\n</request>'))
        self.assertIsNone(self.stop(last_assistant_message="<request>\n番号のない依頼\n</request>"))
        self.assertEqual(self.asked(), [])
        # A request that already has its answer is not a reason to stop.
        self.assertIn("PDH-implement", self.stop(last_assistant_message=ANSWERED))
        self.assertIn("PDH-implement", self.stop(
            session_id="session-b", last_assistant_message='<request-close id="Q3">\n不要になった。\n</request-close>'))

    def test_human_turn_and_no_ticket_stop(self):
        self.assertIsNone(self.stop(code=10, waiting="human"))
        self.assertIsNone(self.stop(code=12, waiting="none"))
        self.assertEqual(self.asked(), ["status", "status"])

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
        spec = importlib.util.spec_from_file_location("pdh_stop_hook", self.product / "pdh/scripts" / HOOK.name)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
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
        calls = len(self.asked())
        self.assertIsNone(self.stop(stop_hook_active=True))
        self.assertEqual(len(self.asked()), calls)
        self.assertIn("2/3", self.stop(session_id="session-b", stop_hook_active=True))
        # The next prompt starts a new chain.
        self.assertIn("1/3", self.stop())
        # A stop for another reason ends the chain as well.
        self.assertIsNone(self.stop(code=10, waiting="human", stop_hook_active=True))
        self.assertIsNone(self.stop(stop_hook_active=True))

    def test_chain_that_cannot_be_counted_is_held_once(self):
        self.assertIn("1/3", self.stop(session_id=None))
        self.assertIsNone(self.stop(session_id=None, stop_hook_active=True))
        # Somebody else's hook continued the turn: there is no count of ours to rely on.
        self.assertIsNone(self.stop(session_id="session-c", stop_hook_active=True))
        # The count has no place to live.
        shutil.rmtree(self.temp / f"pdh-stop-hook-{os.getuid()}")
        (self.temp / f"pdh-stop-hook-{os.getuid()}").write_text("")
        self.assertIn("1/3", self.stop())
        self.assertIsNone(self.stop(stop_hook_active=True))

    def test_registered_command_is_silent_without_the_distribution(self):
        def run(cwd, code=0):
            return subprocess.run(
                STOP_COMMAND, shell=True, cwd=cwd, capture_output=True, text=True,
                input=json.dumps({"session_id": "session-a", "stop_hook_active": False}),
                env=self.environment(code, "agent"),
            )

        bare = self.temp / "bare"
        bare.mkdir()
        self.assertEqual((run(bare).returncode, run(bare).stdout), (0, ""))
        subprocess.run(["git", "init", "-q", str(bare)], check=True)
        self.assertEqual((run(bare).returncode, run(bare).stdout), (0, ""))
        subprocess.run(["git", "init", "-q", str(self.product)], check=True)
        nested = self.product / "src/deep"
        nested.mkdir(parents=True)
        self.assertEqual(json.loads(run(nested).stdout)["decision"], "block")
        self.assertEqual((run(nested, 10).returncode, run(nested, 10).stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
