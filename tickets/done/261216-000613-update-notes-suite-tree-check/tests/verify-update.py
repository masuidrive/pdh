"""Compare installer notes and run the small product suite from the checklist."""

from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests import test_install_minimal as installer_tests


class UpdateChecklist(unittest.TestCase):
    def fixture(self):
        fixture = installer_tests.InstallerTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        return fixture

    def test_note_lines_match_baseline_when_no_warning_is_due(self):
        for scenario in ("already checks the tree", "fresh install", "no helper"):
            with self.subTest(scenario=scenario):
                fixture = self.fixture()
                if scenario == "already checks the tree":
                    fixture.install()
                    fixture.commit(fixture.project, "Install PDH")
                elif scenario == "no helper":
                    fixture.write(fixture.project / "scripts/test-all.sh",
                                  "#!/bin/bash\n# " + installer_tests.SUITE_HEADER + "\nexit 0\n", 0o755)
                    fixture.commit(fixture.project, "Use a suite without the helper")
                    fixture.install_former(revision=installer_tests.PRE_SUITE_TREE_CHECK_RELEASE)

                baseline = fixture.work / "baseline-release"
                baseline.mkdir()
                archive = subprocess.check_output(["git", "-C", str(ROOT), "archive", "c347d311"])
                subprocess.run(["tar", "-xf", "-"], cwd=baseline, input=archive, check=True)
                fixture.init_repo(baseline)
                fixture.commit(baseline, "Baseline release")
                baseline_project = fixture.work / "baseline-product"
                shutil.copytree(fixture.project, baseline_project, symlinks=True)
                for flags in (("--check",), ()):
                    with self.subTest(flags=flags):
                        with patch.multiple(fixture, project=baseline_project, release=baseline):
                            before = fixture.install(*flags).stdout
                        after = fixture.install(*flags).stdout
                        self.assertEqual(re.findall(r"^note\t.*", before, re.M),
                                         re.findall(r"^note\t.*", after, re.M))

    def test_warning_matches_the_change_in_the_product_suite(self):
        fixture = self.fixture()
        suite = fixture.project / "scripts/test-all.sh"
        fixture.write(suite, "#!/usr/bin/env bash\n" + installer_tests.SUITE_HEADER + "\ntouch generated.txt\n", 0o755)
        fixture.commit(fixture.project, "Add a suite that generates an unignored file")
        fixture.install_former(revision=installer_tests.PRE_SUITE_TREE_CHECK_RELEASE)
        old_run = subprocess.run([str(suite)], cwd=fixture.project, capture_output=True, text=True)
        self.assertEqual(old_run.returncode, 0, old_run.stderr)
        (fixture.project / "generated.txt").unlink()

        scope = Path(__file__).resolve().parents[1] / "scope.md"
        note = "note\t" + re.search(r"`note<TAB>([^`]+)`", scope.read_text(encoding="utf-8")).group(1)
        for flags in (("--check",), ()):
            self.assertEqual(fixture.install(*flags).stdout.splitlines().count(note), 1)
        fixture.commit(fixture.project, "Update PDH")
        self.assertNotIn(note, fixture.install("--check").stdout.splitlines())

        installed_pdh = fixture.project / "pdh/scripts/pdh.py"
        marker = runpy.run_path(str(installed_pdh))["SUITE_TREE_CHANGED"]
        self.assertEqual(runpy.run_path(str(ROOT / "install.py"))["SUITE_TREE_CHECK_MARKER"],
                         marker.encode("ascii"))
        results = fixture.project / ".git/pdh-suite"
        previous_results = set(results.glob("*.txt"))
        new_run = subprocess.run([str(suite)], cwd=fixture.project, capture_output=True, text=True)
        self.assertEqual(new_run.returncode, 1, new_run.stderr)
        self.assertIn(marker + " 試験のあいだに tickets/ の外が変わった（'generated.txt'）", new_run.stderr)
        self.assertEqual(set(results.glob("*.txt")), previous_results)


if __name__ == "__main__":
    unittest.main()
