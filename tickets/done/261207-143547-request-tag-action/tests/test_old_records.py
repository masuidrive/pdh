"""8つ目の AC: PDH を入れ替える前の版（main 8c30a87）の `pdh.py request` が書いた requests.md を、今の版は前の版と同じに読む。

gate-junit.sh から回す（試験の土台は候補の tests/gate/test_pdh_status.py の Fixture）。8c30a87 の scripts/ は、
チケットの tmp/scripts-8c30a87 に無ければこの repo から展開する（OLD_SCRIPTS で別の場所を渡せる）。pdh.py は自分の置き場所から製品のルートを
決めるので、前の版も今の版も製品の pdh/scripts に置いて動かす。置き換えは git に見せない（skip-worktree）ので、
どちらの版で読むときも HEAD と git status は同じ。
"""
import os
import shutil
import subprocess
from pathlib import Path

from test_pdh_status import ASKED, NAME, Fixture

TICKET = Path(__file__).resolve().parents[1]
OLD = Path(os.environ.get("OLD_SCRIPTS") or TICKET / "tmp/scripts-8c30a87")
OLD_COMMIT = "8c30a87bcbf028436ad79cdfe9a7a9b25b196566"  # main before this ticket: #137 and #135 closed, pdh/ replaced
SCRIPTS = ("pdh.py", "pdh_relabel.py", "pdh_status.py", "pdh_worker.py", "pdh_next.py", "pdh_request.py", "pdh-stop-hook.py")
PLAIN = "状況は次のとおりです。"
TO_AGENT = '<request id="Q2" to="browser-agent">\nQ2. 一覧の先頭の時刻を返してください。\n</request>'


def setUpModule():
    if not (OLD / "pdh_request.py").is_file():
        OLD.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", str(TICKET.parents[1]), "archive", OLD_COMMIT, "scripts"],
                                 capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(OLD), "--strip-components=1"], input=archive, check=True)


class OldRecordsTest(Fixture):
    def setUp(self):
        super().setUp()
        # A cached module of one version must not be run as the other.
        previous = os.environ.get("PYTHONDONTWRITEBYTECODE")
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
        self.addCleanup(lambda: os.environ.pop("PYTHONDONTWRITEBYTECODE") if previous is None
                        else os.environ.__setitem__("PYTHONDONTWRITEBYTECODE", previous))
        self.old = OLD
        self.new = self.repo.parent / f"{self.repo.name}-new"
        self.new.mkdir()
        self.addCleanup(shutil.rmtree, self.new, ignore_errors=True)
        for name in SCRIPTS:
            shutil.copyfile(self.repo / "pdh/scripts" / name, self.new / name)
        self.git("update-index", "--skip-worktree", *(f"pdh/scripts/{name}" for name in SCRIPTS))

    def use(self, scripts):
        for name in SCRIPTS:
            shutil.copyfile(scripts / name, self.repo / "pdh/scripts" / name)

    def reads(self, numbers, replies):
        """What status, next, show and the Stop hook say of the records, with the scripts now in place."""
        state = (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"))
        status = self.pdh("status")
        advanced = self.pdh("next")
        seen = {"status": (status.returncode, status.stdout), "next": (advanced.returncode, advanced.stdout),
                "show": self.request("show")[2]}
        for number in numbers:
            seen[f"show {number}"] = self.request("show", number)[2]
        for index, reply in enumerate(replies):
            seen[f"stop {index}"] = self.stop(session_id=f"session-{index}", last_assistant_message=reply)
        # Reading changes nothing: the next version reads the same state.
        self.assertEqual((self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")), state)
        return seen

    def compare(self, numbers, replies):
        self.use(self.old)
        before = self.reads(numbers, replies)
        self.use(self.new)
        after = self.reads(numbers, replies)
        for key in before:
            with self.subTest(read=key):
                self.assertEqual(after[key], before[key])
        return after

    def test_requests_written_by_the_old_version_are_read_as_the_old_version_reads_them(self):
        self.build("agreement")
        self.use(self.old)
        code, lines, output = self.request("open", "進めてよいですか。")
        self.assertEqual((code, lines[0]), (0, f"pdh-request: ticket={NAME} id=Q1 state=open to=human"), output)
        self.assertIn('<request id="Q1">', output)  # written by the old version
        records = (self.repo / f"tickets/{NAME}/requests.md").read_text(encoding="utf-8")
        self.assertRegex(records, r"(?m)^## Q1 open \| human \| [^|]*#human-agreement \| ")
        # Open: the human's turn, asked.
        seen = self.compare(["Q1"], [ASKED, PLAIN])
        self.assertIn("waiting=human", seen["status"][1].splitlines()[0])
        self.assertIn("\nasked: open Q1\n", seen["status"][1])
        self.assertIsNone(seen["stop 0"])

        self.use(self.old)
        code, _, output = self.request("close", "Q1", "Q1=1 この AC で進める")
        self.assertEqual(code, 0, output)
        self.assertIn('<request-close id="Q1">', output)
        records = (self.repo / f"tickets/{NAME}/requests.md").read_text(encoding="utf-8")
        self.assertRegex(records, r"(?m)^## Q1 closed \| human \| [^|]*@[0-9a-f]{40} \| ")
        # Closed with nothing else changed: the agent's turn to reflect the answer.
        seen = self.compare(["Q1"], [ASKED, PLAIN])
        self.assertIn("waiting=agent", seen["status"][1].splitlines()[0])
        self.assertIn("人の返事（Q1", seen["status"][1])

        self.use(self.old)
        code, _, output = self.request("open", "一覧の先頭の時刻を返してください。", "--to", "browser-agent")
        self.assertEqual(code, 0, output)
        # Open to another recipient: the turn does not change, and the hook lets the old and the new tag through.
        seen = self.compare(["Q1", "Q2"], [TO_AGENT, TO_AGENT.replace('id="Q2"', 'id="Q2" action="open"'), PLAIN])
        self.assertIsNone(seen["stop 0"])
        self.assertIsNone(seen["stop 1"])
        self.assertIn("Q2", seen["show"])
