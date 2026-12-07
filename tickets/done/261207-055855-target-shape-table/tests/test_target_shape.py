"""指定版のソースと取得済みの issue 一覧を、目指す形の表に照らす。"""
import ast
from datetime import datetime
from html import unescape
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import unittest


HERE = Path(__file__).resolve().parent
TICKET = "261207-055855-target-shape-table"
BASE = "53a13ca540ba832f9735e71fce57d522ebcd5eb8"
SKILL = "skills/pdh/SKILL.md"
INTRO = "最初の ## より前"
WAITING_TO_CLOSE = "手元の main で済み、push と issue を閉じるのを待つ"
TABLES = {
    "pdh の AC": ("ID", "Brief の行", "AC", "満たす部品", "まとめない理由"),
    "部品": ("行", "種類", "部品", "どこにあるか", "満たす AC", "案", "残りで満たす行", "メモ"),
    "コスト": ("数えるもの", "数え方", "今の形", "目指す形"),
    "issue": ("issue", "題", "当たる行", "扱い"),
}


def git(cwd, *args):
    return subprocess.check_output(["git", *args], cwd=cwd, encoding="utf-8")


def table_cells(line):
    return [cell.strip().replace(r"\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def prose_lines(markdown):
    lines = markdown.splitlines()
    if lines and lines[0] == "---":
        lines = lines[lines.index("---", 1) + 1:]
    in_fence = False
    for line in lines:
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            yield line


def skill_sections(markdown):
    counts = {INTRO: 0}
    section = INTRO
    for line in prose_lines(markdown):
        if line.startswith("## "):
            section = line
            counts[section] = 0
        counts[section] += line.count("。")
    return counts


def literal(module, name):
    for node in module.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} の代入が見つからない")


def gate_checks(module):
    functions = {node.name: node for node in module.body if isinstance(node, ast.FunctionDef)}
    callees = {
        node.func.id
        for caller in ("ready", "ticket_validation")
        for node in ast.walk(functions[caller])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    # 主処理のラッパー、パス・AC・除外対象を得る補助、エラー表示は検査に数えない。
    helpers = {"ticket_validation", "repo_path", "read_scope", "agreed_with", "ticket_tests_prefix"}
    return (callees & functions.keys()) - helpers


class TargetShapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(git(HERE, "rev-parse", "--show-toplevel").strip())
        path = Path(os.environ.get("TARGET_SHAPE", cls.root / "docs/target-shape.md"))
        document = path.read_text(encoding="utf-8")
        intro, *sections = re.split(r"^## ", document, flags=re.M)
        names = [section.splitlines()[0] for section in sections]
        if names != list(TABLES):
            raise AssertionError(f"表の見出しが一致しない: {names}")
        cls.intro = intro
        cls.sections = dict(zip(names, sections))
        match = re.search(r"(?m)^集計元のコミットは `([0-9a-f]{40})` です。$", cls.sections["コスト"])
        if not match:
            raise AssertionError("コストに集計元の完全 SHA がない")
        cls.commit = match[1]
        cls.acs = cls.table("pdh の AC")
        cls.parts = cls.table("部品")
        cls.p_ids = {row["ID"] for row in cls.acs} - {"なし"}
        cls.r_ids = {row["行"] for row in cls.parts}
        cls.by_id = {row["行"]: row for row in cls.parts}
        cls.skill = cls.source(SKILL)
        diagram = re.search(r"(?ms)^```mermaid\n(.*?)^```$", cls.skill)
        if not diagram:
            raise AssertionError("流れ図が見つからない")
        cls.steps = set(re.findall(r"\bPDH-[a-z]+(?:-[a-z]+)+\b", diagram[1]))
        cls.gate = ast.parse(cls.source("scripts/pdh.py"))
        cls.workflow = ast.parse(cls.source("scripts/pdh_next.py"))
        cls.roles = literal(cls.workflow, "ROLE")

    @classmethod
    def table(cls, title):
        columns = TABLES[title]
        rows = [table_cells(line) for line in cls.sections[title].splitlines() if line.startswith("|")]
        if not rows or tuple(rows[0]) != columns:
            raise AssertionError(f"{title}の列名が一致しない")
        if len(rows) < 2 or len(rows[1]) != len(columns) or not all(
            re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]
        ):
            raise AssertionError(f"{title}の区切り行が不正")
        if any(len(row) != len(columns) for row in rows[2:]):
            raise AssertionError(f"{title}に列数が不正な行がある")
        return [dict(zip(columns, row)) for row in rows[2:]]

    @classmethod
    def source(cls, path):
        return git(cls.root, "show", f"{cls.commit}:{path}")

    def paths_under(self, directory):
        return git(self.root, "ls-tree", "-r", "--name-only", self.commit, "--", directory).splitlines()

    def test_ac1_brief_lines(self):
        brief = self.source("product-brief.md").splitlines()
        expected = [str(n) for n, line in enumerate(brief[2:13], 3) if line.strip()]
        self.assertEqual(len(expected), 11)
        self.assertEqual({row["Brief の行"] for row in self.acs}, set(expected))
        p_rows = [row for row in self.acs if row["ID"] != "なし"]
        self.assertTrue(p_rows)
        self.assertEqual([row["ID"] for row in p_rows], [f"P{n}" for n in range(1, len(p_rows) + 1)])
        for row in self.acs:
            with self.subTest(id=row["ID"], brief=row["Brief の行"]):
                if row["ID"] == "なし":
                    self.assertRegex(row["AC"], r"^取らない理由: .+")
                else:
                    self.assertRegex(row["AC"], r"^[^。]+。$")
        forbidden = self.steps | self.roles.keys() | {
            name for row in self.parts for name in re.findall(r"`([^`]+)`", row["どこにあるか"])
        }
        for row in p_rows:
            with self.subTest(id=row["ID"]):
                self.assertEqual(sorted(name for name in forbidden if name in row["AC"]), [])

    def test_ac2_parts(self):
        relabel = ast.parse(self.source("scripts/pdh_relabel.py"))
        labels = set(literal(relabel, "PROGRESS").values())
        request_marker = re.search(r'progress\.md", f"- ([a-z-]+) \|', self.source("scripts/pdh_request.py"))
        self.assertIsNotNone(request_marker)
        labels.add(request_marker[1])
        sections = literal(self.gate, "SECTIONS")
        records = set(literal(self.gate, "RECORDS"))
        records.update(labels)
        records.update(f"## {section}" for section in sections)
        records.update({"tests/coverage.tsv", "evidence.md の AC ごとの行", "checklist.md の行"})

        readme = self.source("scripts/README.md")
        waiting = re.search(r"(?m)^\| 10 \| 人間の番。(.*?)、のどれか \|$", readme)
        self.assertIsNotNone(waiting)
        checks = gate_checks(self.gate)
        checks.update(path for path in self.paths_under("checks/") if PurePosixPath(path).match("checks/*.sh"))
        checks.update(f"人の番: {condition}" for condition in waiting[1].split("、"))
        checks.update(f"ONCE: {role}" for role in literal(self.workflow, "ONCE"))
        checks.update({"scripts/pdh-stop-hook.py", "修正の差分の読み直しの上限"})

        expected = {
            "ステップ": self.steps,
            "記録": records,
            "検査": checks,
            "読み手と worker": set(self.roles) | {"全体試験"},
            "SKILL.md の節": set(skill_sections(self.skill)),
        }
        actual = [(row["種類"], row["部品"]) for row in self.parts]
        self.assertCountEqual(actual, [(kind, name) for kind, names in expected.items() for name in names])
        self.assertEqual([row["行"] for row in self.parts], [f"R{n}" for n in range(1, len(self.parts) + 1)])
        for row in self.parts:
            with self.subTest(part=row["行"]):
                self.assertRegex(row["どこにあるか"], r"^`[^`]+\.[^`]+` の .+")
                supported = row["満たす AC"].split(", ")
                self.assertTrue(supported == ["なし"] or set(supported) <= self.p_ids)
                self.assertEqual(len(supported), len(set(supported)))

    def test_ac3_proposals(self):
        for row in self.parts:
            with self.subTest(part=row["行"]):
                proposal, target = row["案"], row["残りで満たす行"]
                self.assertIn(proposal, {"残す", "無くす", "まとめる"})
                supported = row["満たす AC"].split(", ")
                if supported == ["なし"] and "AGENTS.md が残すと決めている" not in row["メモ"]:
                    self.assertEqual(proposal, "無くす")
                if proposal == "まとめる":
                    self.assertIn(target, self.r_ids)
                    self.assertEqual(self.by_id[target]["案"], "残す")
                if proposal == "無くす":
                    links = [] if not target else target.split(", ")
                    mappings = []
                    for link in links:
                        self.assertRegex(link, r"^P[1-9][0-9]*→R[1-9][0-9]*$")
                        ac, part_id = link.split("→")
                        mappings.append(ac)
                        self.assertIn(part_id, self.r_ids)
                        self.assertEqual(self.by_id[part_id]["案"], "残す")
                        self.assertIn(ac, self.by_id[part_id]["満たす AC"].split(", "))
                    self.assertCountEqual(mappings, [] if supported == ["なし"] else supported)
        for row in self.acs:
            ac = row["ID"]
            if ac == "なし":
                continue
            with self.subTest(ac=ac):
                related = [part for part in self.parts if ac in part["満たす AC"].split(", ")]
                if related:
                    self.assertCountEqual(row["満たす部品"].split(", "), [part["行"] for part in related])
                else:
                    self.assertRegex(row["満たす部品"], r"^(?:無い|表の外: \S.*)$")
                if sum(part["案"] == "残す" for part in related) >= 2:
                    self.assertTrue(row["まとめない理由"], "残す行をまとめない理由がない")

    def test_ac4_costs(self):
        self.assertEqual(self.commit, BASE)
        self.assertTrue(git(self.root, "show", "-s", "--format=%B", self.commit).startswith(f"[start] features/{TICKET}"))
        self.assertIn(self.commit, self.intro)
        expected = {}
        for kind in ("ステップ", "記録", "検査", "読み手と worker", "SKILL.md の節"):
            rows = [row for row in self.parts if row["種類"] == kind]
            expected[kind] = len(rows), sum(row["案"] == "残す" for row in rows)
        sections = skill_sections(self.skill)
        removed = sum(sections.get(row["部品"], 0) for row in self.parts
                      if row["種類"] == "SKILL.md の節" and row["案"] == "無くす")
        total = sum(sections.values())
        expected["SKILL.md の文"] = total, total - removed
        references = sum(line.count("。") for path in self.paths_under("skills/pdh/references/")
                         if PurePosixPath(path).match("skills/pdh/references/*.md")
                         for line in prose_lines(self.source(path)))
        expected["skills/pdh/references/*.md の文"] = references, references
        rows = self.table("コスト")
        self.assertCountEqual([row["数えるもの"] for row in rows], expected.keys())
        for row in rows:
            with self.subTest(cost=row["数えるもの"]):
                current, target = expected[row["数えるもの"]]
                self.assertTrue(row["数え方"])
                self.assertEqual((row["今の形"], row["目指す形"]), (str(current), str(target)))

    def test_ac5_issues(self):
        snapshot = json.loads((HERE / "open-issues.json").read_text(encoding="utf-8"))
        fetched = snapshot["fetched_at"]
        self.assertRegex(fetched, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        datetime.strptime(fetched, "%Y-%m-%dT%H:%M:%SZ")
        timestamp = re.search(r"GitHub の issue は `([^`]+)` に取得", self.intro)
        self.assertIsNotNone(timestamp)
        self.assertEqual(timestamp[1], fetched)
        issues = sorted(snapshot["issues"], key=lambda issue: issue["number"], reverse=True)
        self.assertEqual(len({issue["number"] for issue in issues}), len(issues))
        rows = self.table("issue")
        self.assertEqual([row["issue"] for row in rows], [f'#{issue["number"]}' for issue in issues])
        for row, issue in zip(rows, issues):
            with self.subTest(issue=row["issue"]):
                self.assertEqual(unescape(row["題"]), issue["title"])
                refs = row["当たる行"]
                self.assertTrue(refs == "閉じる候補" or set(refs.split(", ")) <= self.p_ids | self.r_ids)
                self.assertTrue(row["扱い"])
                if issue["number"] in {120, 129, 113, 109, 115, 123, 122}:
                    self.assertIn(WAITING_TO_CLOSE, row["扱い"])

    def test_ac6_agents_md(self):
        parts = {(row["種類"], row["部品"]): row for row in self.parts}
        required = {
            ("SKILL.md の節", INTRO),
            ("記録", "ac-check"), ("記録", "ac-read"), ("記録", "## diff-review"),
            ("検査", "check_ac_confirmations"), ("検査", "check_evidence"), ("検査", "unread_product"),
            ("読み手と worker", "ac-read"), ("読み手と worker", "diff-full"),
        }
        steps_and_sections = {(kind, prefix + step)
                              for kind, prefix in (("ステップ", ""), ("SKILL.md の節", "## "))
                              for step in self.steps}
        for key in required | steps_and_sections:
            with self.subTest(part=key):
                self.assertIn(key, parts)
                self.assertIn("AGENTS.md が残すと決めている", parts[key]["メモ"])
                self.assertTrue(set(parts[key]["満たす AC"].split(", ")) <= self.p_ids)
                if key in required:
                    self.assertEqual(parts[key]["案"], "残す")
        for step in self.steps:
            with self.subTest(step=step):
                keys = ("ステップ", step), ("SKILL.md の節", f"## {step}")
                for key in keys:
                    self.assertIn(key, parts)
                self.assertEqual(parts[keys[0]]["案"], parts[keys[1]]["案"])
