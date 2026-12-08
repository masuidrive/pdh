"""Check approval marks with real lock contention and measure parallel status runs."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import os
import re
import subprocess
import sys
from threading import Barrier, Event
import time

from test_pdh_status import Fixture, HUMAN, WORK


class ConcurrentApprovalTest(Fixture):
    def test_approval_waits_for_another_process_to_release_the_directory_lock(self):
        self.build("approval")
        self.assert_approval_turn()
        lock = os.open(self.repo / WORK, os.O_RDONLY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            request = subprocess.Popen([sys.executable, "pdh/scripts/pdh.py", "request", "open", "閉じてよいですか。"],
                                       cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            time.sleep(3)
        finally:
            os.close(lock)
        stdout, stderr = request.communicate(timeout=15)
        self.assertEqual(request.returncode, 0, stdout + stderr)
        self.assert_approval_turn()
        record = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        self.assertRegex(record, r"(?m)^## Q1 open \| human \| [^#|]+#approval \| ")

    def test_twelve_approval_requests_during_concurrent_status(self):
        self.build("approval")
        self.assert_approval_turn()
        stop = Event()
        start = Barrier(3, timeout=10)

        def poll_status():
            start.wait()
            runs = 0
            while not stop.is_set():
                self.pdh("status")
                runs += 1
            return runs

        with ThreadPoolExecutor(max_workers=2) as pool:
            polls = [pool.submit(poll_status) for _ in range(2)]
            started = time.monotonic()
            start.wait()
            others, waits = [], []
            try:
                for number in range(1, 13):
                    opened = time.monotonic()
                    code, lines, output = self.request("open", "--to", "human", "この版を閉じてよいですか。")
                    waits.append(time.monotonic() - opened)
                    self.assertEqual(code, 0, output)
                    if not lines[0].endswith(" for=approval"):
                        # Keep what open said (the note: gives the reason) for the failure message.
                        others.append(f"Q{number} {waits[-1]:.1f}s: {output}")
                    code, _, output = self.request("cancel", f"Q{number}", "次の依頼を試す")
                    self.assertEqual(code, 0, output)
            finally:
                stop.set()
            runs = [poll.result() for poll in polls]
        elapsed = time.monotonic() - started
        self.assert_approval_turn()
        records = (self.repo / WORK / "requests.md").read_text(encoding="utf-8")
        marks = re.findall(r"(?m)^## Q\d+ open \| human \| [^#|]+#([a-z-]+) \| ", records)
        print(f"opens={len(marks)} approvals={marks.count('approval')} status={runs} elapsed={elapsed:.2f}s "
              f"longest-open={max(waits):.1f}s", flush=True)
        self.assertTrue(all(runs), runs)
        self.assertEqual(marks, ["approval"] * 12, "\n".join(others))

    def assert_approval_turn(self):
        status = self.pdh("status")
        self.assertEqual(status.returncode, HUMAN, status.stdout + status.stderr)
        self.assertRegex(status.stdout.splitlines()[0], r"step=PDH-close-ticket waiting=human")
