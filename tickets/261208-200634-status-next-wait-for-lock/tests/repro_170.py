"""Reproduce GitHub issue 170: status/next/ready do not wait for another validation of the same ticket.

Usage: build the shared-gate layout of a PDH source tree with `bash layout.sh <source> <new dir>`, then in
<new dir> run `python3 -B <this file> <new dir>` (ROUNDS sets the rounds of the parallel case).
test_4 shows a different race that this ticket leaves alone: a commit that lands while ready runs.
"""
import collections
import fcntl
import os
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

PDH = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(PDH / "tests/gate"))
from test_pdh_status import Fixture, WORK  # noqa: E402


def first(result):
    lines = (result.stdout or "").splitlines()
    detail = next((line for line in lines if line.startswith(("detail:", "missing:", "needs:"))), "")
    err = result.stderr.strip().splitlines()[-1:] if result.stderr.strip() else ""
    return f"rc={result.returncode} {lines[0] if lines else ''} | {detail[:160]} | stderr-last={err}"


class Repro(Fixture):
    def held(self, seconds):
        lock = os.open(self.repo / WORK, os.O_RDONLY)
        fcntl.flock(lock, fcntl.LOCK_EX)
        threading.Timer(seconds, os.close, (lock,)).start()

    def test_1_held_lock_approval_turn(self):
        self.build("approval")
        s = time.monotonic(); r = self.pdh("status"); print("\n[alone] status:", first(r), f"({time.monotonic() - s:.2f}s)")
        s = time.monotonic(); r = self.pdh("next"); print("[alone] next:  ", first(r), f"({time.monotonic() - s:.2f}s)")
        s = time.monotonic(); r = self.pdh("ready", WORK, self.agreed); print("[alone] ready: ", first(r), f"({time.monotonic() - s:.2f}s)")
        self.held(20)
        started = time.monotonic()
        print("[lock held 20s] status:", first(self.pdh("status")), f"({time.monotonic() - started:.2f}s)")
        print("[lock held 20s] next:  ", first(self.pdh("next")), f"({time.monotonic() - started:.2f}s)")
        print("[lock held 20s] ready: ", first(self.pdh("ready", WORK, self.agreed)), f"({time.monotonic() - started:.2f}s)")
        time.sleep(max(0, 20.5 - (time.monotonic() - started)))
        print("[after release] status:", first(self.pdh("status")))

    def test_2_held_lock_suite_turn(self):
        self.build("suite", "approval")
        self.held(10)
        started = time.monotonic()
        print("\n[suite turn, lock held 10s] next:", first(self.pdh("next")), f"({time.monotonic() - started:.2f}s)")
        time.sleep(8)

    def test_3_parallel_status_and_next(self):
        self.build("approval")
        seen = collections.Counter()
        timing = []
        for _ in range(int(os.environ.get("ROUNDS", "20"))):
            results = {}

            def run(kind):
                results[kind] = self.pdh(kind)

            threads = [threading.Thread(target=run, args=(kind,)) for kind in ("status", "next")]
            started = time.monotonic()
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            timing.append(time.monotonic() - started)
            for kind, result in results.items():
                line = result.stdout.splitlines()[0]
                key = line.split(" next=")[0].split(" did=")[0]
                if "error=" in line or "PDH-check-readiness" in line:
                    key += " | " + next((x for x in result.stdout.splitlines() if x.startswith(("detail:", "missing:"))), "")[:120]
                seen[(kind, key)] += 1
        print("\n[parallel status+next]")
        for (kind, key), count in sorted(seen.items()):
            print(f"  {count:3d} {kind}: {key}")
        print(f"  pair wall time max={max(timing):.2f}s")


    def test_4_commit_during_status(self):
        self.build("approval")
        stop = threading.Event()

        def committer():
            number = 0
            while not stop.is_set():
                number += 1
                self.write(f"{WORK}/progress.md", f"作業の経緯 {number}。\n", append=True)
                self.commit(f"note {number}")
                time.sleep(0.3)

        thread = threading.Thread(target=committer)
        thread.start()
        seen = collections.Counter()
        try:
            for _ in range(15):
                lines = self.pdh("status").stdout.splitlines()
                key = lines[0].split(" next=")[0]
                if "check-readiness" in key or "error=" in key:
                    key += " | " + lines[1][:140]
                seen[key] += 1
        finally:
            stop.set()
            thread.join()
        print("\n[status while committing every 0.3s]")
        for key, count in seen.items():
            print(f"  {count:3d} {key}")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
