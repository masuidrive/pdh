"""指定版に照らして監査の表と報告を検査する。"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET

REV = "e0b90573"
TICKET = Path(__file__).resolve().parents[1]
FILES = (
    "skills/pdh/SKILL.md",
    "skills/pdh/references/brief.md",
    "skills/pdh/references/implementation.md",
    "skills/pdh/references/methods.md",
    "skills/pdh-file-issue/SKILL.md",
    "skills/pdh-update/SKILL.md",
    "AGENTS.md",
    "PRINCIPLES.md",
    "scripts/README.md",
    "USAGE.md",
    "INSTALL.md",
    "checks/check-headers.sh",
    "checks/closed-with-acceptance.sh",
    "checks/ticket-name.sh",
    "checks/verify-checklist.sh",
    "checks/verify-coverage.sh",
    "scripts/pdh_worker.py",
    "scripts/report-prompt.txt",
)
FIELDS = "file start end excerpt kind brief_quote failure cost verdict commit basis user_decided".split()
KINDS = set("rule check step record explanation heading code".split())
COSTS = set("human agent-step record check text none".split())
CANDIDATES = ("delete-candidate", "merge-candidate", "cheaper-candidate", "unsure")


@lru_cache(maxsize=1)
def repository():
    return Path(subprocess.check_output(
        ["git", "-C", str(TICKET), "rev-parse", "--show-toplevel"], text=True, encoding="utf-8",
    ).strip())


def git(*args, check=True):
    return subprocess.run(
        ["git", "-C", str(repository()), *args], capture_output=True, text=True,
        encoding="utf-8", check=check,
    )


@lru_cache(maxsize=None)
def source(path):
    return git("show", f"{REV}:{path}").stdout.splitlines()


@lru_cache(maxsize=None)
def file_history(path):
    return set(git("log", "--follow", "--format=%H", REV, "--", path).stdout.splitlines())


def targets(path):
    return {
        number for number, line in enumerate(source(path), 1)
        if (51 <= number <= 69 if path == "scripts/pdh_worker.py" else bool(line.strip()))
    }


def rows():
    header, *data = OPTIONS.audit.read_text(encoding="utf-8").splitlines()
    if header.split("\t") != FIELDS:
        raise ValueError("audit.tsv の見出しが違います")
    for number, line in enumerate(data, 2):
        values = line.split("\t")
        if len(values) != len(FIELDS):
            raise ValueError(f"audit.tsv:{number}: 欄の数が違います")
        yield number, dict(zip(FIELDS, values))


class AuditTest(unittest.TestCase):
    def test_coverage(self):
        covered = defaultdict(set)
        for _, row in rows():
            covered[row["file"]].update(range(int(row["start"]), int(row["end"]) + 1))
        missing = [
            f"{path}:{number}" for path in FILES
            for number in sorted(targets(path) - covered[path])
        ]
        print(f"対象 {sum(len(targets(path)) for path in FILES)} 行、未収録 {len(missing)} 行", flush=True)
        self.assertFalse(missing, "未収録: " + ", ".join(missing))

    def test_fields_and_quotes(self):
        brief = re.sub(r"\s+", "", "".join(source("product-brief.md")))
        for number, row in rows():
            with self.subTest(line=number):
                path = row["file"]
                self.assertIn(path, FILES)
                start, end = int(row["start"]), int(row["end"])
                self.assertTrue(1 <= start <= end <= len(source(path)), "範囲が不正です")
                if path == "scripts/pdh_worker.py":
                    self.assertTrue(51 <= start <= end <= 69, "対象外の worker の行です")
                excerpt = row["excerpt"]
                self.assertGreaterEqual(len(excerpt), 10)
                self.assertIn(excerpt, "".join(source(path)[start - 1:end]), "抜き書きが一致しません")
                quote = row["brief_quote"]
                if quote != "NONE":
                    self.assertGreaterEqual(len(quote.strip()), 6)
                    self.assertIn(re.sub(r"\s+", "", quote), brief, "Brief の引用が一致しません")
                self.assertIn(row["kind"], KINDS)
                self.assertIn(row["verdict"], ("keep", *CANDIDATES))
                costs = row["cost"].split(",")
                self.assertTrue(set(costs) <= COSTS and len(set(costs)) == len(costs))
                self.assertTrue("none" not in costs or costs == ["none"])
                self.assertTrue(row["failure"].strip(), "失敗の場面が空です")

    def test_candidate_history(self):
        for number, row in rows():
            with self.subTest(line=number, file=row["file"]):
                sha = row["commit"]
                if row["verdict"] == "keep":
                    self.assertEqual(sha, "-")
                    continue
                self.assertRegex(sha, r"^[0-9a-f]{7,64}$")
                self.assertEqual(git("merge-base", "--is-ancestor", sha, REV, check=False).returncode, 0,
                                 f"{sha} は {REV} の祖先ではありません")
                full_sha = git("rev-parse", "--verify", f"{sha}^{{commit}}").stdout.strip()
                self.assertTrue(full_sha in file_history(row["file"]),
                                f"{sha} は {row['file']} の履歴にありません（移動前のパスを含む）")
                self.assertTrue(row["basis"].strip(), "候補の根拠が空です")
                self.assertRegex(row["user_decided"], r"^(?:no|yes \S+ \S.*)$")

    def test_required_rules(self):
        for number, row in rows():
            path = row["file"]
            start, end = int(row["start"]), int(row["end"])
            excerpt = row["excerpt"]
            protected = (
                path == "skills/pdh/SKILL.md" and (
                    (start <= 43 and end >= 18)
                    or excerpt.startswith(("## PDH-", "**目的**", "**成果物**", "**次へ**"))
                )
                or path == "AGENTS.md" and start <= 16 and end >= 13
                or any(label in excerpt for label in ("ac-check", "ac-read", "diff-review"))
            )
            if protected:
                with self.subTest(line=number, file=path, start=start):
                    self.assertEqual(row["verdict"], "keep", "残すと決めた行です")

    def test_report_counts(self):
        expected = Counter(row["verdict"] for _, row in rows())
        counts = Counter()
        headings = Counter()
        section = ""
        for line in (TICKET / "report.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                section = line[3:]
                headings[section] += 1
            if section in CANDIDATES and line.startswith("- "):
                counts[section] += 1
        for verdict in CANDIDATES:
            with self.subTest(verdict=verdict):
                self.assertEqual(headings[verdict], 1, "報告の見出しが違います")
                self.assertEqual(counts[verdict], expected[verdict], "報告の件数が表と違います")

    def test_ticket_only_diff(self):
        if git("show-ref", "--verify", "--quiet", "refs/heads/main", check=False).returncode == 1:
            self.skipTest("手元に main がありません")
        prefix = TICKET.relative_to(repository()).as_posix() + "/"
        changed = git("diff", "--name-only", "-z", "main...HEAD").stdout.split("\0")
        outside = [path for path in changed if path and not path.startswith(prefix)]
        self.assertFalse(outside, "チケット外の変更: " + ", ".join(outside))


class JUnitResult(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        self.case = ET.SubElement(self.report, "testcase", classname="test_audit.AuditTest",
                                  name=test.id().rsplit(".", 1)[-1])

    def addFailure(self, test, err):
        super().addFailure(test, err)
        ET.SubElement(self.case, "failure").text = self._exc_info_to_string(err, test)

    def addError(self, test, err):
        super().addError(test, err)
        ET.SubElement(self.case, "error").text = self._exc_info_to_string(err, test)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            kind = "failure" if issubclass(err[0], test.failureException) else "error"
            ET.SubElement(self.case, kind, message=str(subtest)).text = self._exc_info_to_string(err, test)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        ET.SubElement(self.case, "skipped", message=reason)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=TICKET / "audit.tsv")
    parser.add_argument("--junit", type=Path)
    OPTIONS = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AuditTest)
    JUnitResult.report = ET.Element("testsuite", name="audit", tests=str(suite.countTestCases()))
    result = unittest.TextTestRunner(verbosity=2, resultclass=JUnitResult).run(suite)
    if OPTIONS.junit:
        ET.ElementTree(JUnitResult.report).write(OPTIONS.junit, encoding="utf-8", xml_declaration=True)
    raise SystemExit(0 if result.wasSuccessful() else 1)
