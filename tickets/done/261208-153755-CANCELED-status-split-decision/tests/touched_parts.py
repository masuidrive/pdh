"""For each commit that changed scripts/pdh_status.py, list the top-level names whose lines it changed,
and which of the issue's three parts (records / judgment / output) they belong to.

Usage: python3 touched_parts.py <repo> <commit>...
"""
import ast
import re
import subprocess
import sys

FILE = "scripts/pdh_status.py"

# The issue's three parts: 記録の読み取り (R), ステップの判定 (J), 出力の組み立て (O).
# Names that are shared helpers or the module's constants are U (any part may own them).
R = {"known_limits_paths", "material_kind", "moment", "requests", "brief_diff_lines", "frontmatter", "blank", "begun",
     "not_started", "tickets", "waiting_tickets", "worktrees", "started_tickets", "progress_lines", "labelled",
     "initial_agreement", "agreement_sha_problem", "evidence_entries", "recorded", "settled"}
J = {"Unmet", "reread_limit", "REREADS", "FIX_MARK", "failing_workers", "FAILURES", "human_turn", "Located", "locate",
     "run_check", "run_ready", "check_suite_revision", "check_suite_pass", "inspect", "recorded_workers", "examine",
     "judge", "NEEDS_ROLE", "stopped_implementation", "STOPPED", "READERS"}
O = {"coverage_forms", "known_limits_place", "evidence_lines", "UNOBSERVED", "UNWRITTEN", "VERDICTS", "MIDDLE",
     "DISPOSAL", "REFLECT", "forms", "approval_sections", "approval_needs", "unlocated", "elsewhere", "move",
     "wait_command", "main", "reader_note", "unreflected_note", "uncommitted_work", "stopped_work", "implementer_note",
     "SAME_ENGINE", "BRIEF_GUIDE", "APPROVAL", "INITIAL"}


def part(name):
    return "R" if name in R else "J" if name in J else "O" if name in O else "U"


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


def spans(source):
    """(start, end, name) of each top-level statement, by line."""
    found = []
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            name = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        else:
            name = "<module>"
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        found.append((start, node.end_lineno, name))
    return found


def names_at(source, lines):
    table = spans(source)
    hit = set()
    for line in lines:
        for start, end, name in table:
            if start <= line <= end:
                hit.add(name)
    return hit


def main(repo, commits):
    for commit in commits:
        before = git(repo, "show", f"{commit}^:{FILE}")
        after = git(repo, "show", f"{commit}:{FILE}")
        old, new = [], []
        for hunk in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", git(repo, "diff", "-U0", f"{commit}^", commit, "--", FILE), re.M):
            a, b = int(hunk[1]), int(hunk[2] if hunk[2] is not None else 1)
            c, d = int(hunk[3]), int(hunk[4] if hunk[4] is not None else 1)
            old += range(a, a + b)
            new += range(c, c + d)
        touched = names_at(before, old) | names_at(after, new)
        parts = sorted({part(name) for name in touched} - {"U"})
        others = sorted(path for path in git(repo, "show", "--name-only", "--format=", commit).split()
                        if path.startswith("scripts/") and path != FILE)
        print(f"{commit}\tparts={''.join(parts)}\t{len(parts)}\t" + ",".join(sorted(touched)) + "\tother=" + ",".join(others))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
