"""Probes of the candidate PDH that the gate tests do not make: run with the gate tests' NextTest fixture.

Usage: bash gate-junit.sh <JUnit の出力先> candidate_probes.py   (loads only the probes below)
  or, from a disposable product set up like tools/test-shared-gate.sh with this file copied to tests/gate/:
  python3 -B -m unittest -v candidate_probes.Probe.test_pytest_does_not_collect_reader_checkouts
  PDH_PROBE_REAL_CLI=1 python3 -B -m unittest -v candidate_probes.Probe.test_real_claude_readers_start_together

The first needs `pytest` on PATH. The second runs the real `claude` CLI twice (readers at effort low) and
costs money: it is skipped unless PDH_PROBE_REAL_CLI=1.
"""
import json
import os
import subprocess
import time
import unittest

from test_pdh_status import NextTest, WORK

WAIT = "python3 pdh/scripts/pdh.py worker wait "


class Probe(NextTest):
    def pytest(self):
        run = subprocess.run(["pytest", "-q", "-p", "no:cacheprovider"], cwd=self.repo, text=True,
                             capture_output=True, timeout=120)
        return run.returncode, (run.stdout.strip().splitlines() or [""])[-1]

    def test_pytest_does_not_collect_reader_checkouts(self):
        self.write("test_sample.py", "def test_ok():\n    assert True\n")
        self.commit("A product test that pytest collects")
        self.build("review", "counterexample", "suite", "approval")
        output = self.advance(11, f"step=PDH-review-counterexample did=started-worker waiting=worker next={WAIT}review-1",
                              mode="sleep")
        print("\n" + "\n".join(line for line in output.splitlines() if line.startswith(("did:",))))
        trees = [worker["tree"] for worker in self.workers()]
        print(f"reader checkouts: {trees} / exist: {[(self.repo / tree).is_dir() for tree in trees]}")
        self.assertEqual(trees, [f"{WORK}/tmp/workers/review-1/.tree", f"{WORK}/tmp/workers/review-2/.tree"])
        self.assertTrue(all((self.repo / tree / "test_sample.py").is_file() for tree in trees))
        while_reading = self.pytest()
        print(f"pytest while the readers run (checkouts in .tree): rc, last line = {while_reading}")
        self.assertEqual(while_reading[0], 0)
        self.assertRegex(while_reading[1], r"^1 passed")
        control = f"{WORK}/tmp/workers/control/tree"
        subprocess.run(["git", "worktree", "add", "--quiet", "--detach", control, "HEAD"], cwd=self.repo, check=True)
        earlier_place = self.pytest()
        print(f"pytest with one more checkout at {control} (the earlier place): rc, last line = {earlier_place}")
        self.assertNotEqual(earlier_place[0], 0)

    def show(self, title, output):
        print(f"--- {title}\n" + "\n".join(line for line in output.splitlines()
                                            if line.startswith(("pdh-next:", "did:")) or "HEAD が変わった" in line))

    def test_unreceived_suite_of_an_earlier_version_does_not_hold_the_readers(self):
        """反例（review-1 が選んだ場面）: 前の版の全体試験を受け取らずに直した版の最初の next。"""
        self.build("review", "counterexample", "suite", "approval")
        self.advance(11, f"step=PDH-review-counterexample did=started-worker waiting=worker next={WAIT}review-1")
        self.receive("review-1")
        self.receive("review-2")
        self.wait_suite("suite-1", 0, "DONE", 0)
        request = f"{WORK}/tmp/request.md"
        self.write(request, "読み手の指摘を直す。\n")
        self.advance(11, f"step=PDH-review-counterexample did=started-worker waiting=worker next={WAIT}implement-1",
                     "--request", request)
        self.receive("implement-1")
        self.write("app.txt", "fixed after the diff review\n")
        fixed = self.commit("Fix what the diff reader found")
        self.evidence(("review", "counterexample"), fixed)
        self.commit("Refresh AC evidence on the fixed version")
        code, lines, output = self.next()
        self.show(f"plain next on the fixed version (exit {code})", output)
        print("workers:", [(w["name"], w.get("kind"), w.get("state")) for w in self.workers()],
              [(w["name"], w.get("state")) for w in self.workers(".git/pdh-workers/workers.json")])
        self.assertEqual(code, 11, output)
        self.assertIn("did=started-worker", lines[0])
        self.assertIn("reason=head-changed", lines[0])
        self.assertIn("HEAD が変わった", output)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())
        self.assertEqual([(w["name"], w["kind"]) for w in self.workers()][-1], ("review-3", "diff-fix"))
        self.assertEqual([w["name"] for w in self.workers(".git/pdh-workers/workers.json")], ["suite-1", "suite-2"])

    def test_unreceived_suite_does_not_hold_the_readers_that_failed(self):
        """同じ型: 読み手が落ち、全体試験は通ったが受け取っていない版の next。"""
        self.build("review", "counterexample", "suite", "approval")
        head = self.git("rev-parse", "HEAD")
        self.advance(11, f"step=PDH-review-counterexample did=started-worker waiting=worker next={WAIT}review-1",
                     mode="fail")
        for name in ("review-1", "review-2"):
            self.ended(name)
            self.pdh("worker", "wait", name, "--seconds", "0", env=self.environment())
        self.wait_suite("suite-1", 0, "DONE", 0)
        code, lines, output = self.next(mode="sleep")
        self.show(f"plain next after the readers failed (exit {code})", output)
        self.assertEqual(code, 11, output)
        self.assertIn("did=started-worker", lines[0])
        self.assertEqual((self.repo / WORK / "suite-pass").read_text(), head + "\n")
        self.assertIn(f"{WORK}/suite-pass を commit", output)
        self.assertEqual([(w["name"], w["kind"]) for w in self.workers()][-2:],
                         [("review-3", "counterexample"), ("review-4", "diff-full")])
        self.assertEqual([w["name"] for w in self.workers(".git/pdh-workers/workers.json")], ["suite-1"])

    @unittest.skipUnless(os.environ.get("PDH_PROBE_REAL_CLI") == "1", "runs the real claude CLI")
    def test_real_claude_readers_start_together(self):
        self.write(".pdh-config.json", json.dumps({"workers": {"review": {"engine": "claude", "effort": "low"}}}))
        self.commit("Readers at effort low")
        self.build("review", "counterexample", "suite", "approval")
        real = {key: value for key, value in os.environ.items() if key != "OPENAI_API_KEY"}
        real.update(PDH_WORKER="", PDH_PM_ENGINE="claude", PDH_NEXT_EARLY_SECONDS="10")
        started = time.monotonic()
        result = self.pdh("next", env=real)
        print("\n" + "\n".join(line for line in result.stdout.splitlines()
                                if line.startswith(("pdh-next:", "did:")) or (line.startswith("needs:") and WAIT in line)))
        print(f"exit {result.returncode}; workers: {[(w['name'], w.get('kind'), w['engine']) for w in self.workers()]}")
        trees = {worker["name"]: self.repo / worker["tree"] for worker in self.workers()}
        print(f"checkouts right after next: {[(name, tree.name, tree.is_dir()) for name, tree in trees.items()]}")
        for name in trees:
            deadline = time.monotonic() + 900
            while True:
                waited = self.pdh("worker", "wait", name, "--seconds", "150", env=real)
                first = (waited.stdout.splitlines() or [""])[0]
                if not first.startswith("RUNNING") or time.monotonic() > deadline:
                    break
            run = self.repo / next(w["dir"] for w in self.workers() if w["name"] == name)
            result_md = run / "result.md"
            size = result_md.stat().st_size if result_md.is_file() else None
            print(f"{name}: {first} / result.md bytes={size} / checkout still there={trees[name].exists()} "
                  f"/ elapsed {time.monotonic() - started:.0f}s")
        for worker in self.workers():
            print(f"record: {worker['name']} state={worker.get('state')} started_at={worker.get('started_at')} "
                  f"ended_at={worker.get('ended_at')}")


def load_tests(loader, standard_tests, pattern):
    # Only the probes: not the NextTest tests that Probe inherits or that the import brings into this module.
    return unittest.TestSuite(Probe(name) for name in sorted(vars(Probe)) if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
