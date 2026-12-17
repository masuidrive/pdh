"""Exercise capture, revision pinning and migration using disposable Git repositories."""
import json
import os
import shutil
import subprocess
import sys
import unittest

import test_pdh as fixture
import test_pdh_status as status_fixture


class CoverageTest(unittest.TestCase):
    git = fixture.GateTest.git
    write = fixture.GateTest.write
    commit = fixture.GateTest.commit
    record_progress = fixture.GateTest.record_progress
    record_agreement = fixture.GateTest.record_agreement
    agree = fixture.GateTest.agree

    def setUp(self):
        fixture.GateTest.setUp(self)
        self.matrix = self.ticket + "/tests/coverage.tsv"
        self.result = self.repo / self.ticket / "coverage-results.json"
        self.header = "ac\tscenario\tkind\ttest\n"
        self.rows = self.header + "C1\topen\tauto\tcase\nC1\trefresh\tmanual\treader\n"
        for rel in ["pdh/scripts/pdh_coverage.py", "pdh/checks/verify-coverage.sh"]:
            shutil.copyfile(fixture.ROOT / rel, self.repo / rel)
        # Isolated report generator exercises the boundary to heterogeneous JUnit runners.
        self.source = self.ticket + "/tests/runner.py"
        self.write(self.source, """import os, sys
from pathlib import Path
case = os.environ.get("CASE_XML", '<testcase name="case"/>')
Path(sys.argv[1]).write_text("<testsuite>" + case + "</testsuite>")
sys.exit(int(os.environ.get("EXIT", 0)))
""")
        self.commit("Install coverage gate")

    def cli(self, *args, ok=True, env=None):
        proc = subprocess.run([sys.executable, "-B", "pdh/scripts/pdh_coverage.py", *args],
                              cwd=self.repo, capture_output=True, text=True,
                              env={**os.environ, **(env or {})})
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        return proc.stderr

    def prepare(self):
        self.write(self.matrix, self.rows)
        self.commit("Map agreed criterion")
        self.collect()
        self.cli("observe", self.ticket, "reader", "two messages appeared after refresh")
        self.cli("bind", self.ticket)
        self.commit("Record both results")

    def verify(self, **kw):
        return self.cli("verify", self.ticket, self.agreed, **kw)

    def test_capture_and_version(self):
        self.prepare()
        self.verify()
        self.write("app.py", "changed = True\n")
        self.commit("Change product")
        self.assertIn("differ", self.verify(ok=False))

    def test_legacy_prose_only_ticket_requires_fresh_coverage(self):
        document = "docs/known-limits.md"
        self.write("pdh/scripts/pdh-prose.txt", document + "\n")
        self.write(document, "# 現在の制約\n")
        self.agree("Agree with the prose list in place")
        self.write(self.matrix, self.header + "C1\trefresh\tmanual\treader\n")
        self.write(document, "# 現在の制約\n- 確認済みの制約\n")
        observed = self.commit("Document a limit and map its check")
        self.cli("observe", self.ticket, "reader", "確認済みの制約が読める")
        self.cli("bind", self.ticket)
        self.commit("Record coverage of the first document")
        self.verify()

        self.write(document, "# 現在の制約\n- 修正した制約\n")
        self.commit("Revise only the document")
        stale = f"validated files differ since {observed}: {document!r}"
        with self.subTest(command="verify"):
            self.assertIn(stale, self.verify(ok=False))
        with self.subTest(command="bind"):
            self.assertIn(stale, self.cli("bind", self.ticket, ok=False))

        self.cli("observe", self.ticket, "reader", "修正した制約が読める")
        self.cli("bind", self.ticket)
        self.commit("Record coverage of the revised document")
        self.verify()

    def test_binding_and_verifying_keep_results_after_ticket_metadata_changes(self):
        (self.repo / "tickets").mkdir()
        self.git("mv", self.ticket, fixture.TICKET)
        self.ticket = fixture.TICKET
        self.matrix = f"{self.ticket}/tests/coverage.tsv"
        self.result = self.repo / self.ticket / "coverage-results.json"
        self.source = f"{self.ticket}/tests/runner.py"
        self.commit("Move the ticket to tickets")
        self.prepare()
        original = self.result.read_bytes()
        base = self.git("rev-parse", "HEAD")
        for path in (self.ticket + "/demo/capture.txt", "tickets/261130-000000-other/progress.md",
                     "tickets/done/261130-000000-old/evidence.md"):
            self.git("reset", "--hard", base)
            self.write(path, "recorded separately\n")
            self.commit("Add ticket metadata")
            with self.subTest(path=path, command="verify"):
                self.verify()
            with self.subTest(path=path, command="bind"):
                self.cli("bind", self.ticket)
                self.assertEqual(self.result.read_bytes(), original)

    @unittest.skipUnless(shutil.which("node"), "Node required for native JUnit integration")
    def test_native_runner_executes_committed_test(self):
        source = self.ticket + "/tests/name.test.mjs"
        self.write(source, 'import {test} from "node:test";\n'
                           'import assert from "node:assert/strict";\n'
                           'test("adds", () => assert.equal(1 + 2, 3));\n')
        self.write(self.matrix, self.header + "C1\taddition\tauto\ttest::adds\n")
        sha = self.commit("Add native Node test")
        self.cli("collect", self.ticket, "--source", source, "--", "node", "--test",
                 "--test-reporter", "junit", "--test-reporter-destination", "{junit}", source)
        self.cli("bind", self.ticket)
        row, = json.loads(self.result.read_text())["rows"]
        self.assertEqual((row["test"], row["sha"], row["sources"]), ("test::adds", sha, [source]))
        self.commit("Save native observations")
        self.verify()

    def collect(self, *options, **kw):
        return self.cli("collect", self.ticket, "--source", self.source, "--", sys.executable,
                        self.source, "{junit}", *options, **kw)

    def test_collect_refuses_uncommitted_copies_before_recommending_a_commit(self):
        self.write(".ticket-config.yaml", "worktree_copy_files: [.env.local]\n")
        self.commit("Configure copied files")
        (self.repo / ".env.local").touch()
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    self.git("add", ".env.local")
                output = self.collect(ok=False)
                for text in (".env.local", "commit しない", ".git/info/exclude", "Git に無視させる"):
                    self.assertIn(text, output)
                for line in output.splitlines():
                    if "commit inputs before capture" in line:
                        self.assertNotIn(".env.local", line)
                if staged:
                    self.assertIn("index から外す", output)

    def test_collect_accepts_ignored_and_preexisting_tracked_copies(self):
        self.write(".gitignore", "/ignored.local\n/.ticket-config.yaml\n")
        (self.repo / "tracked.local").touch()
        self.commit("Track one file and ignore the other")
        (self.repo / "ignored.local").touch()
        self.assertEqual(self.collect(), "")
        with (self.repo / ".ticket-config.yaml").open("a", encoding="utf-8") as config:
            config.write("worktree_copy_files: [tracked.local, ignored.local]\n")
        self.commit("List the tracked and the ignored file as copies")
        self.assertEqual(self.collect(), "")

    def test_vitest_runner_must_disable_retry(self):
        refused = "add --retry=0"
        self.assertIn(refused, self.cli("collect", self.ticket, "--source", self.source, "--", "node_modules/.bin/vitest", "run",
                                        "--outputFile={junit}", ok=False))
        for flag in (["--retry=0"], ["--retry", "0"]):
            self.assertNotIn(refused, self.cli("collect", self.ticket, "--source", self.source, "--", "node_modules/.bin/vitest", "run",
                                               *flag, "--outputFile={junit}", ok=False))

    def test_run_before_mapping_then_add_only_missing_probe(self):
        self.write(self.matrix, self.header)
        self.write(self.ticket + "/tests/helper.feature", "Feature: refresh\n")
        first = self.commit("Agree and implement use case first")
        self.collect()
        self.cli("observe", self.ticket, "reader", "reader saw two messages after refresh")
        self.assertFalse(self.result.exists())
        self.write(self.matrix, self.rows + "C1\tresume\tauto\tresume\n")
        self.commit("Map existing tests and identify a gap")
        self.assertIn("resume", self.cli("bind", self.ticket, ok=False))
        self.assertEqual([r["sha"] for r in json.loads(self.result.read_text())["rows"]], [first, first])
        self.write(self.ticket + "/tests/extra.py", (self.repo / self.source).read_text())
        self.commit("Add only the missing probe")
        self.cli("collect", self.ticket, "--source", self.ticket + "/tests/extra.py",
                 "--", sys.executable, self.ticket + "/tests/extra.py", "{junit}",
                 env={"CASE_XML": '<testcase name="resume"/>'})
        self.cli("bind", self.ticket)
        self.commit("Bind use cases to observed revisions")
        self.verify()
        self.write(self.ticket + "/tests/helper.feature", "Feature: changed dependency\n")
        self.commit("Change existing helper")
        self.assertIn("helper.feature", self.cli("bind", self.ticket, ok=False))

    def test_partial_failure_and_filtered_rerun(self):
        self.write(self.matrix, self.rows.replace("manual", "auto"))
        self.commit("Map two executions")
        failed = '<testcase name="reader"><failure/></testcase>'
        self.collect(env={"CASE_XML": '<testcase name="case"/>' + failed, "EXIT": "1"}, ok=False)
        self.assertIn("reader", self.cli("bind", self.ticket, ok=False))
        rows = json.loads(self.result.read_text())["rows"]
        self.assertEqual([row["test"] for row in rows], ["case"])
        self.collect("only-reader", env={"CASE_XML": '<testcase name="reader"/>'})
        self.cli("bind", self.ticket)
        self.commit("Record full coverage")
        self.verify()
        self.collect("only-reader", env={"CASE_XML": '<testcase name="reader"><skipped/></testcase>'})
        self.git("restore", "--", str(self.result))
        self.assertIn("latest execution", self.verify(ok=False))
        self.assertIn("reader", self.cli("bind", self.ticket, ok=False))

    def test_source_added_after_capture_is_not_evidence(self):
        self.prepare()
        added = self.ticket + "/tests/later.robot"
        self.write(added, "*** Test Cases ***\n")
        self.commit("Add unrelated later test")
        results = json.loads(self.result.read_text())
        results["rows"][0]["sources"] = [added]
        self.write(self.result, json.dumps(results))
        self.commit("Reference later test in older observation")
        self.assertIn(added, self.verify(ok=False))

    def test_expected_skipped_failed_missing_and_duplicate(self):
        self.prepare()
        for xml in ('<testcase name="case"><skipped/></testcase>',
                    '<testcase name="case"><error/></testcase>',
                    '<testcase name="case"><failure/></testcase>',
                    '<testcase name="case"><flakyFailure/></testcase>',
                    '<testcase name="case"><rerunFailure/></testcase>',
                    '<testcase name="case" status="notrun"/>',
                    '<testcase name="case"/><testcase name="case"/>',
                    '<testcase name="case-longer"/>'):
            with self.subTest(xml=xml):
                self.collect()
                self.collect(env={"CASE_XML": xml})
                self.cli("bind", self.ticket, ok=False)
                saved = json.loads(self.result.read_text())["rows"]
                self.assertEqual([r["test"] for r in saved], ["reader"])
                self.verify(ok=False)
        self.collect()
        self.collect(ok=False, env={"EXIT": "1"})
        self.commit("Record failed rerun")
        self.assertIn("missing", self.verify(ok=False))

    def test_matrix_change_deletion_and_opt_in(self):
        self.verify()  # Preexisting agreement without the table.
        self.prepare()
        self.write(self.matrix, self.rows.replace("refresh", "reopen"))
        self.commit("Change scenario")
        self.verify(ok=False)
        (self.repo / self.matrix).unlink()
        self.commit("Delete matrix after opting in")
        self.assertIn(self.matrix, self.verify(ok=False))

    def test_new_agreement_requires_matrix(self):
        self.agreed = self.git("rev-parse", "HEAD")
        self.assertIn(self.matrix, self.verify(ok=False))

    def test_agreement_with_legacy_check_path_requires_coverage_after_move(self):
        check = "pdh/checks/verify-coverage.sh"
        legacy = "scripts/pdh-checks/verify-coverage.sh"
        (self.repo / legacy).parent.mkdir()
        self.git("mv", check, legacy)
        self.agree("Agree while coverage lives at the pre-migration path")
        self.git("mv", legacy, check)
        self.commit("Move the coverage check into the current namespace")
        self.assertIn(self.matrix, self.verify(ok=False))

        (self.repo / check).unlink()
        self.commit("Delete the coverage check")
        self.assertIn("agreed coverage check is missing",
                      fixture.GateTest.gate(self, "ready", success=False))

    def test_unmapped_and_duplicate_results(self):
        self.prepare()
        saved = json.loads(self.result.read_text())
        saved["rows"].append(saved["rows"][0])
        self.write(self.result, json.dumps(saved))
        self.commit("Duplicate result")
        self.assertIn("duplicate", self.verify(ok=False))
        self.write(self.matrix, self.header)
        self.commit("Leave criterion unmapped")
        self.assertIn("missing scenarios for C1", self.verify(ok=False))


class ExternalSourceCoverageTest(status_fixture.Fixture):
    runner = f"{status_fixture.WORK}/tests/runner.py"
    results = f"{status_fixture.WORK}/coverage-results.json"
    other_ticket_source = "tickets/261201-000001-other/tests/helper.py"

    def setUp(self):
        super().setUp()
        self.install_coverage_check()
        self.build("suite", "approval")
        self.write(f"{status_fixture.WORK}/tests/coverage.tsv",
                   "ac\tscenario\tkind\ttest\nC1\t一覧\tauto\tlist\nC1\t再読込\tmanual\trefresh\n")
        self.write(self.runner, """from pathlib import Path
import sys

assert Path(sys.argv[1]).read_text()
Path(sys.argv[2]).write_text('<testsuite><testcase name="list"/></testsuite>')
""")
        self.commit("Map automatic and manual coverage")

    def collect_source(self, source):
        self.coverage("collect", "--source", self.runner, "--source", source, "--",
                      sys.executable, self.runner, source, "{junit}")

    def change_source_after_binding(self, source):
        self.write(source, "Initial test input\n", append=True)
        self.commit("Add an input for the automatic test")
        self.collect_source(source)
        self.coverage("observe", "refresh", "再読込しても結果が表示された")
        self.coverage("bind")
        self.commit("Record both coverage results")

        self.write(source, "Updated test input\n", append=True)
        return self.commit("Change only the automatic test input")

    def bound_rows(self):
        return json.loads((self.repo / self.results).read_text())["rows"]

    def test_bind_rejects_changed_external_auto_sources(self):
        for source in (self.other_ticket_source, f"{status_fixture.WORK}/demo/helper.py",
                       "docs/known-limits.md"):
            with self.subTest(source=source):
                self.change_source_after_binding(source)
                auto, manual = self.bound_rows()
                self.assertEqual([auto["test"], manual["test"]], ["list", "refresh"])
                reason = f"list: {source} differs from the observed revision"
                self.assertEqual(self.coverage("verify", self.agreed, ok=False), f"coverage: {reason}\n")
                self.assertIn(reason, self.coverage("bind", ok=False))
                self.assertEqual(self.bound_rows(), [manual])

    def test_recollecting_changed_external_source_restores_readiness(self):
        work = status_fixture.WORK
        source = self.other_ticket_source
        revised = self.change_source_after_binding(source)
        self.assertIn(f"{source} differs from the observed revision",
                      self.coverage("verify", self.agreed, ok=False))

        self.collect_source(source)
        self.coverage("bind")
        results_revision = self.commit("Record recollected coverage")
        auto, _ = self.bound_rows()
        self.assertEqual((auto["test"], auto["sha"]), ("list", revised))

        self.evidence((), revised)
        self.write(f"{work}/suite-pass", results_revision + "\n")
        self.commit("Supply the remaining readiness records")
        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, status_fixture.HUMAN, output)
                self.assertIn("step=PDH-close-ticket ", result.stdout.splitlines()[0], output)
        ready = self.pdh("ready", work, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)


class SourceModeCoverageTest(status_fixture.Fixture):
    work = status_fixture.WORK
    external_source = "tickets/261201-000001-other/tests/check.sh"
    runner = f"{work}/tests/runner.sh"

    def setUp(self):
        super().setUp()
        self.install_coverage_check()
        self.git("config", "core.fileMode", "true")

    def collect_source(self, source, *, direct=False):
        if direct:
            self.coverage("collect", "--source", source, "--", source, "{junit}")
        else:
            self.coverage("collect", "--source", self.runner, "--source", source, "--",
                          "sh", self.runner, source, "{junit}")

    def bind_then_change_mode(self, source, mode, *, direct=False, auto_ac="C1"):
        self.write(f"{self.work}/tests/coverage.tsv", "ac\tscenario\tkind\ttest\n"
                   f"{auto_ac}\t一覧\tauto\tlist\nC1\t再読込\tmanual\trefresh\n")
        if not direct:
            self.write(self.runner, '#!/bin/sh\nexec sh "$@"\n')
        self.write(source, f"#!/bin/sh\n# Initial mode: {mode:o}\n"
                   """printf '%s\\n' '<testsuite><testcase name="list"/></testsuite>' > "$1"\n""")
        (self.repo / source).chmod(mode)
        self.commit("Map coverage to the shell test")
        self.collect_source(source, direct=direct)
        self.coverage("observe", "refresh", "再読込しても結果が表示された")
        self.coverage("bind")
        self.commit("Record both coverage results")

        new_mode = mode ^ 0o111
        (self.repo / source).chmod(new_mode)
        revised = self.commit("Change only the source executable bit")
        self.assertEqual(self.git("diff", "HEAD^", "HEAD", "--", source),
                         f"diff --git a/{source} b/{source}\nold mode {0o100000 | mode:o}\n"
                         f"new mode {0o100000 | new_mode:o}")
        return revised

    def supply_readiness_records(self, revision):
        self.evidence((), revision)
        self.write(f"{self.work}/suite-pass", revision + "\n")
        self.commit("Record the evidence and suite for this revision")

    def bound_rows(self):
        return json.loads((self.repo / self.work / "coverage-results.json").read_text())["rows"]

    def expect_mode_rejection(self, source, *, agreed=True, check_readiness=False):
        auto, manual = self.bound_rows()
        self.assertEqual([auto["test"], manual["test"]], ["list", "refresh"])
        reason = f"list: {source} differs from the observed revision"
        if agreed:
            # Check the committed results before bind rewrites the working copy.
            with self.subTest(command="verify-coverage.sh"):
                verified = subprocess.run(
                    ["bash", "pdh/checks/verify-coverage.sh", self.work, self.agreed],
                    cwd=self.repo, capture_output=True, text=True)
                self.assertEqual(verified.returncode, 1, verified.stdout + verified.stderr)
                self.assertEqual(verified.stderr, f"coverage: {reason}\n")
        if check_readiness:
            for command in ("status", "next"):
                with self.subTest(command=command):
                    result = self.pdh(command)
                    output = result.stdout + result.stderr
                    self.assertEqual(result.returncode, status_fixture.AGENT, output)
                    self.assertIn("step=PDH-verify-behavior ", result.stdout.splitlines()[0], output)
                    missing, = [line for line in result.stdout.splitlines() if line.startswith("missing: ")]
                    self.assertIn(f"coverage: {reason}", missing)
            with self.subTest(command="ready"):
                ready = self.pdh("ready", self.work, self.agreed)
                output = ready.stdout + ready.stderr
                self.assertEqual(ready.returncode, 1, output)
                self.assertIn(f"coverage: {reason}", output)
        with self.subTest(command="bind"):
            self.assertIn(reason, self.coverage("bind", ok=False))
            self.assertEqual(self.bound_rows(), [manual])

    def test_mode_changes_invalidate_external_auto_coverage(self):
        self.build("suite", "approval")
        sources = (self.external_source, f"{self.work}/demo/check.sh", "docs/known-limits.md")
        cases = [(source, mode, False) for source in sources for mode in (0o755, 0o644)]
        cases.append((self.external_source, 0o755, True))
        for source, mode, direct in cases:
            with self.subTest(source=source, mode=oct(mode), direct=direct):
                revision = self.bind_then_change_mode(source, mode, direct=direct)
                self.supply_readiness_records(revision)
                self.expect_mode_rejection(source, check_readiness=True)

    def test_mode_change_invalidates_deliverables_only_coverage(self):
        self.build("product", "suite", "approval")
        self.write(f"{self.work}/report.md", "Findings\n")
        self.bind_then_change_mode(self.external_source, 0o755)
        self.expect_mode_rejection(self.external_source)

    def test_bind_rejects_mode_change_before_agreement(self):
        self.build("agreement", "product", "suite", "approval")
        self.bind_then_change_mode(self.external_source, 0o755)
        self.expect_mode_rejection(self.external_source, agreed=False)

    def test_recollecting_after_mode_change_restores_readiness(self):
        self.build("suite", "approval")
        source = self.external_source
        revision = self.bind_then_change_mode(source, 0o755)
        self.collect_source(source)
        self.coverage("bind")
        results_revision = self.commit("Record recollected coverage")
        auto, _ = self.bound_rows()
        self.assertEqual((auto["test"], auto["sha"]), ("list", revision))
        self.supply_readiness_records(results_revision)

        for command in ("status", "next"):
            with self.subTest(command=command):
                result = self.pdh(command)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, status_fixture.HUMAN, output)
                self.assertIn("step=PDH-close-ticket ", result.stdout.splitlines()[0], output)
        ready = self.pdh("ready", self.work, self.agreed)
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)

    def test_bind_omits_deferred_auto_result_after_mode_change(self):
        costly = "利用者が API の応答を確認できる"
        self.build("suite", "approval", extra_criterion=costly)
        self.evidence((), self.candidate,
                      extra=f"- {costly} | {self.agreed} | deferred: {status_fixture.DEFERRED_COST}\n")
        self.bind_then_change_mode(self.external_source, 0o644, auto_ac="C2")
        auto, manual = self.bound_rows()
        self.assertEqual([auto["test"], manual["test"]], ["list", "refresh"])
        self.coverage("bind")
        self.assertEqual(self.bound_rows(), [manual])
