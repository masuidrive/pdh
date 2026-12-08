"""旧版との比較と配布物の確認。候補は CANDIDATE で指定できる（既定は HEAD）。"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[3]
BEFORE = "6375771"
AGREEMENT = "c4e28fd"
GUIDE = "skills/pdh/references/brief.md"
OLD_RULE = "- Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。"
NEW_RULE = "- Brief を作るときは許せない失敗・許せる失敗・費用・外部制約も書く。"


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def archive(revision, destination, *paths):
    destination.mkdir()
    subprocess.run(["tar", "-xf", "-", "-C", str(destination)],
                   input=git("archive", revision, *paths), check=True)
    return destination


def checkout(revision, destination):
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(destination)], check=True)
    subprocess.run(["git", "-C", str(destination), "checkout", "-q", "--detach", revision], check=True)
    return destination


class TicketTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(prefix="pdh-ac-range-")
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name)
        cls.revision = git("rev-parse", os.environ.get("CANDIDATE", "HEAD")).decode().strip()
        cls.candidate = checkout(cls.revision, cls.root / "candidate")
        cls.former = checkout(BEFORE, cls.root / "former")
        for release in (cls.candidate, cls.former):
            # Fixture expects the distribution layout used by tools/test-shared-gate.sh.
            gate_root = cls.root / f"gate-{release.name}"
            (gate_root / "pdh").mkdir(parents=True)
            for directory in ("scripts", "checks", "skills"):
                (gate_root / "pdh" / directory).symlink_to(release / directory)
        tests = cls.root / "gate-candidate/tests/gate"
        shutil.copytree(cls.candidate / "tests/gate", tests)
        sys.path.insert(0, str(tests))
        cls.addClassCleanup(sys.path.pop, 0)
        import test_pdh_status
        cls.gate = test_pdh_status

    def gate_root(self, release):
        return self.root / f"gate-{release.name}"

    def fixture(self, release):
        fixture = self.gate.NextTest()
        self.addCleanup(fixture.doCleanups)
        with patch.object(self.gate, "ROOT", self.gate_root(release)):
            fixture.setUp()
        return fixture

    def first_lines(self, release, records, criterion):
        fixture = self.fixture(release)
        work = self.gate.WORK
        fixture.ticket()
        fixture.write(f"{work}/scope.md", f"- {criterion}\n")
        if records >= 1:
            fixture.write(f"{work}/progress.md", f"- ac-check | {criterion} | 一覧画面 | 表示できる\n")
        if records == 2:
            fixture.record_brief_ac_read()
        else:
            fixture.commit("File the ticket")
        results = [fixture.status(), fixture.next()]
        if results[1][0] == self.gate.WORKER:
            fixture.receive("ac-read-1")
        return [(code, lines[0]) for code, lines, _ in results]

    def test_closed_ac_keeps_the_first_lines_from_the_former_version(self):
        for records in range(3):
            with self.subTest(records=records):
                for criterion in (self.gate.CRITERION, "`名前など` と出る"):
                    self.assertEqual(self.first_lines(self.candidate, records, criterion),
                                     self.first_lines(self.former, records, criterion))

    def test_former_version_reproduces_the_open_ac_failure(self):
        method = "test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked"
        with patch.object(self.gate, "ROOT", self.gate_root(self.former)):
            result = self.gate.NextTest(method).run()
        self.assertFalse(result.errors, result.errors)
        self.assertIn("waiting=human", "\n".join(trace for _, trace in result.failures))
        for code, first in self.first_lines(self.former, 2, "名前などが出る"):
            self.assertEqual(code, self.gate.HUMAN, first)
            self.assertIn("waiting=human", first)

    def test_agreement_made_with_the_former_version_keeps_status_next_and_ready(self):
        fixture = self.fixture(self.former)
        work = self.gate.WORK
        with patch.object(self.gate, "CRITERION", "名前などが出る"):
            fixture.build("approval", "product", "evidence", "counterexample", "review", "suite")
            fixture.write("app.txt", "after\n")
            for script in (fixture.repo / "pdh/scripts").iterdir():
                shutil.copyfile(self.candidate / "scripts" / script.name, script)
            revision = fixture.commit("Update PDH and change the product after the former agreement")
            fixture.evidence((), revision)
            fixture.write(f"{work}/suite-pass", revision + "\n")
            fixture.commit("Record the observations and the suite")

        # Both commands see the same product and agreement. The comparison scripts stay outside Git.
        previous = fixture.repo / ".previous"
        archive(BEFORE, previous, "scripts")
        with (fixture.repo / ".git/info/exclude").open("a", encoding="utf-8") as excludes:
            excludes.write("\n/.previous/\n")
        for command in (("status",), ("next",), ("ready", work, fixture.agreed)):
            with self.subTest(command=command[0]):
                current = fixture.pdh(*command)
                former = subprocess.run([sys.executable, ".previous/scripts/pdh.py", *command],
                                        cwd=fixture.repo, text=True, capture_output=True)
                self.assertEqual((current.returncode, current.stdout.splitlines()[0]),
                                 (former.returncode, former.stdout.splitlines()[0]))
                if command[0] == "ready":
                    self.assertEqual(current.returncode, 0, current.stdout + current.stderr)

    def test_brief_changes_only_the_agreed_line(self):
        before = git("show", f"{AGREEMENT}:{GUIDE}").decode().splitlines(keepends=True)
        self.assertEqual(before[8], OLD_RULE + "\n")
        before[8] = NEW_RULE + "\n"
        self.assertEqual((self.candidate / GUIDE).read_bytes(), "".join(before).encode())
        self.assertEqual(git("diff", "--name-only", AGREEMENT, self.revision, "--",
                             "product-brief.md", "skills/pdh/SKILL.md", "pdh/"), b"")

    def install(self, release, product, *options):
        path = os.pathsep.join(directory for directory in os.environ["PATH"].split(os.pathsep)
                               if directory and not shutil.which("codex", path=directory))
        result = subprocess.run(["env", "-u", "OPENAI_API_KEY", sys.executable, str(release / "install.py"),
                                 "--target", str(product), *options],
                                capture_output=True, text=True, env={**os.environ, "PATH": path})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def commit_install(self, product):
        subprocess.run(["git", "-C", str(product), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(product), "-c", "user.name=PDH Test", "-c", "user.email=pdh@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "Record the product files"], check=True)

    def test_install_and_update_deliver_the_new_brief_guide(self):
        for update in (False, True):
            with self.subTest(update=update):
                product = self.root / ("updated" if update else "fresh")
                product.mkdir()
                subprocess.run(["git", "init", "-q", str(product)], check=True)
                (product / "product-brief.md").write_text("# My product\n", encoding="utf-8")
                self.commit_install(product)
                if update:
                    self.install(self.former, product)
                    self.assertIn(OLD_RULE, (product / "pdh" / GUIDE).read_text(encoding="utf-8"))
                    self.commit_install(product)
                self.install(self.candidate, product)
                for directory in ("pdh", ".claude", ".agents"):
                    rules = (product / directory / GUIDE).read_text(encoding="utf-8").splitlines()
                    self.assertEqual(rules[8], NEW_RULE)
                    self.assertNotIn(OLD_RULE, rules)
                self.commit_install(product)
                self.assertEqual(self.install(self.candidate, product, "--check"), "PDH already up to date\n")


if __name__ == "__main__":
    unittest.main()
