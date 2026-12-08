"""反例 review-1 の場面: scripts/test-all.sh が、実行権限と #! のある別のファイルへの symlink の製品。

`./scripts/test-all.sh` として起こした全体試験が 0 以外で終わったとき、`next` の案内に出る1行目が、
symlink の向き先のパスではなく、OS が読んだファイルの1行目であることを確かめる。
gate-junit.sh・gate-linux.sh の配置で、このファイルのパスを渡して回す。
"""
import os

from test_pdh_status import AGENT, WORK, NextTest


class SymlinkSuite(NextTest):
    def test_symlinked_suite_reports_the_first_line_of_the_file_it_runs(self):
        self.build("suite", "approval")
        (self.repo / "ci").mkdir(exist_ok=True)
        self.write("ci/run-tests.sh", "#!/pdh-test-interpreter-does-not-exist -e -u\necho body\nexit 3\n")
        (self.repo / "ci/run-tests.sh").chmod(0o755)
        suite = self.repo / "scripts/test-all.sh"
        suite.unlink(missing_ok=True)
        os.symlink("../ci/run-tests.sh", suite)
        revision = self.commit("Make the suite a symlink")
        self.evidence((), revision)
        self.commit("Record the observations of the new suite")
        self.start_suite("suite-1")
        run = self.ended("suite-1", ".git/pdh-workers/workers.json")
        self.assertNotEqual(int((run / "rc.txt").read_text()), 0)
        output = self.advance(AGENT, "step=PDH-check-readiness did=ran-test waiting=agent "
                              "reason=test-failed next=write-record")
        did = next(line for line in output.splitlines() if line.startswith("did: "))
        self.assertIn("scripts/test-all.sh の1行目は `#!/pdh-test-interpreter-does-not-exist -e -u`", did)
        self.assertNotIn("../ci/run-tests.sh", did)
        self.assertFalse((self.repo / WORK / "suite-pass").exists())


def load_tests(loader, tests, pattern):
    # SymlinkSuite inherits NextTest's tests; run only this one.
    return loader.loadTestsFromName("test_symlinked_suite_reports_the_first_line_of_the_file_it_runs", SymlinkSuite)
