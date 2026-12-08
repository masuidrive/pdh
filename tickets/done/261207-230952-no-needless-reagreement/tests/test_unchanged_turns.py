"""AC が「今のまま」とする場面と、変えてはいけない場面で、直す前の版と候補の `status`・`next` の出力を比べる。

GitHub issue 142 のチケットの試験（ticket test）。`gate-junit.sh` から .py のパスで渡して回す。
直す前の版は、このチケットの直しを含まない main の commit（PDH_OLD_REVISION、既定 0be9a05）の `scripts/` を、
このファイルのある repo（PDH_SOURCE_REPO で替えられる）から `git archive` で取り出し、使い捨ての製品の `pdh/scripts/` に上書きする。
候補は `gate-junit.sh` が置いた `pdh/scripts/`。`next` は test_pdh_status の NextTest と同じ代わりの claude・codex で回す。
出力の commit SHA（40桁）と使い捨ての repo の場所は、比べる前に置き換える。
0be9a05 は、初回合意の 0b6beee の scripts に GitHub issue 143 の直し（AC の「など」の検査）が入った版で、
このチケットはそれを取り込んだ。0b6beee と比べるときは PDH_OLD_REVISION に渡す。
"""
import io
import json
import os
import re
import shutil
import signal
import subprocess
import tarfile
import unittest
from pathlib import Path

import test_pdh_status as base
from test_pdh_status import AGENT, CRITERION, HUMAN, WORK, WORKER

OLD = os.environ.get("PDH_OLD_REVISION", "0be9a056113fe6111e08116d66f69ff8058ae3c1")
SOURCE = os.environ.get("PDH_SOURCE_REPO") or str(Path(__file__).resolve().parents[3])
WORDS = ("at the agreement", "合意した版", "再合意")


class UnchangedTurnsTest(base.Fixture):
    environment = base.NextTest.environment

    def setUp(self):
        super().setUp()
        self.fake = self.repo.parent / f"{self.repo.name}-fake"
        (self.fake / "bin").mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.fake, ignore_errors=True)
        for name, body in (("claude", base.CLAUDE), ("codex", base.CODEX)):
            (self.fake / "bin" / name).write_text(body, encoding="utf-8")
            (self.fake / "bin" / name).chmod(0o755)

    def use_old_scripts(self):
        archive = subprocess.run(["git", "-C", SOURCE, "archive", OLD, "scripts"],
                                 capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                target = self.repo / "pdh" / member.name
                if member.isfile() and target.is_file():
                    target.write_bytes(tar.extractfile(member).read())
        if self.git("status", "--porcelain"):  # nothing to commit when the scripts under test are those of the first agreement
            self.commit("Use the scripts of the first agreement")

    def reader(self, name, role, **files):
        """Leave the record of a worker of the given role, as `worker` in test_pdh_status does for implement."""
        path = self.repo / WORK / "workers.json"
        workers = json.loads(path.read_text())["workers"] if path.exists() else []
        workers = [worker for worker in workers if worker["name"] != name]
        workers.append({"name": name, "role": role, "kind": role, "engine": "claude", "ticket": WORK, "source": "next",
                        "dir": f"{WORK}/tmp/workers/{name}", "exit_code": files.pop("exit_code", None),
                        "state": files.pop("state", "RUNNING")})
        self.write(str(path.relative_to(self.repo)), json.dumps({"version": 1, "workers": workers}))
        shutil.rmtree(self.repo / WORK / "tmp/workers" / name, ignore_errors=True)
        for file, contents in files.items():
            self.write(f"{WORK}/tmp/workers/{name}/{file.replace('_', '.')}", f"{contents}\n")

    def shown(self, *commands):
        result = {}
        for command in commands:
            ran = self.pdh(command, env=self.environment() if command == "next" else None)
            lines = [re.sub(r"[0-9a-f]{40}", "<SHA>", line.replace(str(self.repo), "<REPO>"))
                     for line in ran.stdout.splitlines() if line.startswith(("pdh-", "missing: ", "next: ", "needs: "))]
            result[command] = (ran.returncode, lines)
        return result

    def both(self, scene, *commands):
        """Run the scene on the candidate and on the scripts of the first agreement: (candidate, before)."""
        outputs = []
        for old in (False, True):
            self.setUp()
            if old:
                self.use_old_scripts()
            scene()
            outputs.append(self.shown(*commands))
            self.stop_started_workers()
        return outputs

    def stop_started_workers(self):
        """Stop what `next` started, as NextTest.stop_workers does, but never the test itself (the stand-in pid)."""
        record = self.repo / WORK / "workers.json"
        for worker in json.loads(record.read_text(encoding="utf-8"))["workers"] if record.exists() else []:
            run = self.repo / worker["dir"]
            for file in ("pid.txt", "child-pid.txt"):
                if not (run / "rc.txt").exists() and (run / file).exists():
                    pid = int((run / file).read_text().strip() or 0)
                    if pid and pid != os.getpid():
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass

    @staticmethod
    def missing(lines):
        found, = [line for line in lines if line.startswith("missing: ")]
        return found

    # 1つ目の AC: 合意の前

    def before_agreement(self, ac_check=True):
        self.ticket()
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        if ac_check:
            self.write(f"{WORK}/progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n")
        self.commit("Write the AC")

    def test_before_agreement_worker_turns_are_unchanged(self):
        # The reader of the AC runs, or has ended without its result received: missing: names the worker.
        for state, files, code, word in (("running", {"pid_txt": os.getpid()}, WORKER, "worker の終了（実行中: ac-read-1）"),
                                         ("unreceived", {"pid_txt": os.getpid(), "rc_txt": 0}, AGENT,
                                          "worker の結果を受け取った記録（")):
            def scene():
                self.before_agreement()
                self.reader("ac-read-1", "ac-read", **files)
            candidate, before = self.both(scene, "status", "next")
            for command in ("status", "next"):
                with self.subTest(state=state, command=command):
                    self.assertEqual(candidate[command], before[command])
                    self.assertEqual(candidate[command][0], code)
                    self.assertIn(word, self.missing(candidate[command][1]))

    def test_before_agreement_stuck_reader_is_unchanged(self):
        # Two readers of the AC in a row ended with a failure: the human's turn, with the cause.
        def scene():
            self.before_agreement()
            for name in ("ac-read-1", "ac-read-2"):
                self.reader(name, "ac-read", state="FAILED", exit_code=1, rc_txt=1)
        candidate, before = self.both(scene, "status", "next")
        # status: missing: names the worker that can be started; everything is as before.
        self.assertEqual(candidate["status"], before["status"])
        self.assertEqual(candidate["status"][0], HUMAN)
        self.assertIn("起こせる worker（ac-read の worker が続けて 2 回", self.missing(candidate["status"][1]))
        # next starts another reader, as before; its missing: is the record and says no agreement.
        self.assertEqual(candidate["next"][0], before["next"][0])
        self.assertEqual(candidate["next"][1][0], before["next"][1][0])
        self.assertIn("did=started-worker", candidate["next"][1][0])
        self.assertEqual([line for line in candidate["next"][1] if line.startswith("needs: ")],
                         [line for line in before["next"][1] if line.startswith("needs: ")])
        missing = self.missing(candidate["next"][1])
        self.assertIn("ac-read の行が無い", missing)
        for word in WORDS:
            self.assertNotIn(word, missing)

    def test_before_agreement_open_request_is_unchanged_in_status_and_plain_in_next(self):
        def scene():
            self.before_agreement(ac_check=False)
            code, _, output = self.request("open", "AC の件で進めてよいですか。")
            self.assertEqual(code, 0, output)
        candidate, before = self.both(scene, "status", "next")
        # status: the human's turn, missing: is the human's answer, the guidance is as before.
        self.assertEqual(candidate["status"], before["status"])
        self.assertEqual(candidate["status"][0], HUMAN)
        self.assertIn("人間（依頼者）の返事（開いている依頼: Q1", self.missing(candidate["status"][1]))
        # next: the turn and the guidance are as before; missing: is the record and says no agreement.
        self.assertEqual(candidate["next"][0], before["next"][0])
        self.assertEqual(candidate["next"][1][0], before["next"][1][0])
        self.assertEqual([line for line in candidate["next"][1] if line.startswith("needs: ")],
                         [line for line in before["next"][1] if line.startswith("needs: ")])
        missing = self.missing(candidate["next"][1])
        self.assertIn(f"ac-check の行が無い AC: {CRITERION}", missing)
        for word in WORDS:
            self.assertNotIn(word, missing)

    # 2つ目の AC: 合意の行の SHA が commit を指さない

    def bad_sha(self):
        self.build("checklist", "product", "suite", "approval")
        progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
        typo = self.agreed[:-1] + ("0" if self.agreed[-1] != "0" else "1")
        self.write(f"{WORK}/progress.md", progress.replace(self.agreed, typo))
        self.commit("Record an agreement SHA with a typo")
        return typo

    def test_bad_sha_worker_turns_are_unchanged(self):
        for state, files, code, word in (("running", {"pid_txt": os.getpid()}, WORKER, "worker の終了（実行中: implement-1）"),
                                         ("unreceived", {"pid_txt": os.getpid(), "rc_txt": 0}, AGENT,
                                          "worker の結果を受け取った記録（")):
            def scene():
                self.bad_sha()
                self.reader("implement-1", "implement", **files)
            candidate, before = self.both(scene, "status", "next")
            for command in ("status", "next"):
                with self.subTest(state=state, command=command):
                    self.assertEqual(candidate[command], before[command])
                    self.assertEqual(candidate[command][0], code)
                    self.assertIn(word, self.missing(candidate[command][1]))

    def test_bad_sha_with_an_open_request_keeps_the_human_turn_and_tells_to_repair_the_sha(self):
        def scene():
            self.bad_sha()
            code, _, output = self.request("open", "この SHA の件で進めてよいですか。")
            self.assertEqual(code, 0, output)
        candidate, before = self.both(scene, "status", "next")
        for command in ("status", "next"):
            with self.subTest(command=command):
                # The turn is the human's, as before, and the first line is the same.
                self.assertEqual(candidate[command][0], HUMAN)
                self.assertEqual(candidate[command][0], before[command][0])
                self.assertEqual(candidate[command][1][0], before[command][1][0])
                guidance = "\n".join(line for line in candidate[command][1] if line.startswith(("next: ", "needs: ")))
                self.assertIn("first-agreement の行の SHA を、合意を聞いた版の完全な SHA に直して commit する", guidance)
                self.assertNotIn("re-agreement", guidance)
                self.assertNotIn("変更を選んでもら", guidance)
        # status: missing: is the human's answer, as before; the repair is what can go on meanwhile.
        self.assertEqual(self.missing(candidate["status"][1]), self.missing(before["status"][1]))
        self.assertIn("人間（依頼者）の返事（開いている依頼: Q1", self.missing(candidate["status"][1]))
        self.assertIn(f"needs: 返事を待つあいだに進められる作業: {WORK}/progress.md の first-agreement の行の SHA を、"
                      "合意を聞いた版の完全な SHA に直して commit する", candidate["status"][1])
        # next: missing: names the SHA and the first form it falls into.
        missing = self.missing(candidate["next"][1])
        self.assertIn("first-agreement の SHA <SHA>（この repo の commit を指していない）", missing)

    # 変えてはいけない所: SHA が正しいとき、SHA の形が違うとき、ready

    def test_records_of_a_valid_or_malformed_agreement_sha_are_told_as_before(self):
        def scope_changed():
            self.build()
            self.write(f"{WORK}/scope.md", "- 別の条件\n")
            self.commit("Change the scope without asking")

        def empty_answer_before_reading():
            self.build("ac-reading", "answer", "checklist", "product", "suite", "approval")
            self.write(f"{WORK}/progress.md", "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n", append=True)
            self.commit("Record the reading after the empty-answer line")

        def upper_case():
            self.build("checklist", "product", "suite", "approval")
            progress = (self.repo / WORK / "progress.md").read_text(encoding="utf-8")
            self.write(f"{WORK}/progress.md", progress.replace(self.agreed, self.agreed.upper()))
            self.commit("Record the agreement SHA in capitals")

        for name, scene, word in (
                ("scope changed after the agreement", scope_changed, "re-agreement"),
                ("no ac-check line at the agreement", lambda: self.build("ac-check", "checklist", "product", "suite", "approval"),
                 "re-agreement"),
                ("no ac-read line at the agreement", lambda: self.build("ac-reading", "checklist", "product", "suite", "approval"),
                 "re-agreement"),
                ("empty-answer line before the ac-read line", empty_answer_before_reading, "re-agreement"),
                ("agreement SHA in capitals", upper_case, "完全な commit SHA を書いて commit する")):
            candidate, before = self.both(scene, "status", "next")
            for command in ("status", "next"):
                with self.subTest(scene=name, command=command):
                    self.assertEqual(candidate[command], before[command])
                    self.assertEqual(candidate[command][0], AGENT)
                    self.assertIn(word, "\n".join(candidate[command][1]))

    def test_ready_tells_a_missing_ac_check_line_at_the_agreement_as_before(self):
        results = []
        for old in (False, True):
            self.setUp()
            if old:
                self.use_old_scripts()
            self.build("ac-check")
            ran = self.pdh("ready", WORK, self.agreed)
            results.append((ran.returncode, re.sub(r"[0-9a-f]{40}", "<SHA>", ran.stderr)))
        self.assertEqual(results[0], results[1])
        self.assertNotEqual(results[0][0], 0)
        self.assertIn("has no ac-check line for:", results[0][1])
        self.assertIn("後から足すには再合意が要る", results[0][1])


if __name__ == "__main__":
    unittest.main()
