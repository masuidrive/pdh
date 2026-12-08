"""Reproduce GitHub issue 150: a request opened at the approval turn gets #question.

Run with tests/run-gate.sh:
  bash tests/run-gate.sh <pdh checkout> tests/repro_150.py
The Fixture copies pdh/scripts of the throwaway root into a throwaway product.
"""
import fcntl
import os
import re
import subprocess
import sys
import threading
import time
import unittest

sys.path.insert(0, os.getcwd())
from test_pdh_status import Fixture, WORK, NAME  # noqa: E402


def marks(repo):
    text = (repo / WORK / "requests.md").read_text(encoding="utf-8")
    return re.findall(r"^## (Q[0-9]+) open \| human \| [^#|]*#([a-z-]+)", text, re.M)


class Repro(Fixture):
    def test_held_lock(self):
        self.build("approval")
        status = self.pdh("status").stdout.splitlines()[0]
        print("status before:", status)
        fd = os.open(self.repo / WORK, os.O_RDONLY | os.O_DIRECTORY)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            code, lines, output = self.request("open", "閉じてよいですか。")
        finally:
            os.close(fd)
        print("open output:\n" + output)
        print("marks:", marks(self.repo))
        print("status after:", self.pdh("status").stdout.splitlines()[0])

    def test_concurrent_status(self):
        self.build("approval")
        stop = threading.Event()

        def loop():
            while not stop.is_set():
                self.pdh("status")

        threads = [threading.Thread(target=loop) for _ in range(2)]
        for thread in threads:
            thread.start()
        try:
            for index in range(12):
                code, lines, output = self.request("open", f"閉じてよいですか（{index}）。")
                if code != 0:
                    print("open failed:", output)
                self.request("cancel", f"Q{index + 1}", "数えるために取り下げる")
        finally:
            stop.set()
            for thread in threads:
                thread.join()
        found = marks(self.repo)
        print("marks:", found)
        print("question:", sum(1 for _, mark in found if mark == "question"), "of", len(found))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
