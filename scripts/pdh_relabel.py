"""Rewrite the labels that earlier releases wrote in Japanese into the ASCII labels PDH reads now.

The one table of the former labels. `pdh.py relabel` and the installer's migration rewrite the records
with it once; the gate reads an agreement made under a release without this file through it.
Nothing else reads the former labels. Running it twice changes nothing more.
"""
from pathlib import Path
import re
import sys

PROGRESS = {"初回合意": "first-agreement", "再合意": "re-agreement", "完了承認": "approval",
            "AC確認": "ac-check", "AC通読": "ac-read"}
SECTIONS = {"差分レビュー": "diff-review", "反例確認": "counterexample"}
VERDICTS = {"問題なし": "ok", "許容": "accepted", "要修正": "needs-fix", "約束変更": "rescope", "未確認": "unverified"}
ALLOWED = ("impact", "workaround", "revisit")
STATES = {"開": "open", "閉": "closed"}
BY_MERGE = ("PR の Merge で受ける", "pr-merge")
BASIS = ("  根拠:", "  basis:")
INDEPENDENT = ("## 独立検収", "## independent-acceptance")
HEADERS = (("# 検査:", "# check:"), ("# 理由:", "# why:"))
# The fields `evidence-lines` left to be written were `（…を書く…）`; they begin with `TODO: ` now.
UNWRITTEN = re.compile(r"^（(.*を書く.*)）$")


def progress(text):
    def label(match):
        line = match[1] + PROGRESS[match[2]] + match[3]
        if match[2] == "完了承認":
            fields = line.split(" | ")
            if len(fields) > 1 and fields[1].strip() == BY_MERGE[0]:
                fields[1] = fields[1].replace(BY_MERGE[0], BY_MERGE[1])
            line = " | ".join(fields)
        return line

    text = re.sub(rf"^(-\s+)({'|'.join(map(re.escape, PROGRESS))})((?=\s*\||\s*$).*)$", label, text, flags=re.M)
    return re.sub(r"^(- 依頼 \| Q[0-9]+ \| )(開|閉)( \|)",
                  lambda match: "- request" + match[1][len("- 依頼"):] + STATES[match[2]] + match[3], text, flags=re.M)


def verdict(line):
    fields = line.split(" | ", 4)
    if len(fields) != 5 or fields[0][2:].strip() not in VERDICTS:
        return line
    old = fields[0][2:].strip()
    fields[0] = "- " + VERDICTS[old]
    parts = fields[4].split(" / ")
    if old == "許容" and len(parts) == 3:
        fields[4] = " / ".join(part if part.lstrip().startswith(f"{name}:") else f"{name}: {part.strip()}"
                               for name, part in zip(ALLOWED, parts))
    return " | ".join(fields)


def evidence(text):
    lines, section = text.split("\n"), False
    for index, line in enumerate(lines):
        if line.startswith("- "):
            fields = line[2:].split(" | ")
            line = "- " + " | ".join(UNWRITTEN.sub(r"TODO: \1", field.strip()) if UNWRITTEN.match(field.strip()) else field
                                     for field in fields)
            lines[index] = line
        heading = re.fullmatch(rf"(#{{1,6}}\s+)({'|'.join(SECTIONS)}|{'|'.join(SECTIONS.values())})(\s*#*\s*)", line)
        if heading:
            lines[index] = heading[1] + SECTIONS.get(heading[2], heading[2]) + heading[3]
            section = True
        elif line.startswith("#"):
            section = False
        elif section and line.startswith("- "):
            lines[index] = verdict(line)
    return "\n".join(lines)


def requests(text):
    return re.sub(r"^(## Q[1-9][0-9]* )(開|閉)( \| )", lambda match: match[1] + STATES[match[2]] + match[3], text, flags=re.M)


def checklist(text):
    return re.sub(rf"^{BASIS[0]}", BASIS[1], text, flags=re.M)


def scope(text):
    return re.sub(rf"^{INDEPENDENT[0]}[ \t]*$", INDEPENDENT[1], text, flags=re.M)


def check_header(text):
    """Only the two header lines that check-headers.sh reads: after a shebang, the first two lines."""
    lines = text.split("\n")
    start = 1 if lines and lines[0].startswith("#!") else 0
    for index, (old, new) in zip(range(start, start + 2), HEADERS):
        if index < len(lines) and lines[index].startswith(old):
            lines[index] = new + lines[index][len(old):]
    return "\n".join(lines)


TICKET_FILES = {"progress.md": progress, "evidence.md": evidence, "requests.md": requests, "checklist.md": checklist}


def planned(root, skip=()):
    """{repository-relative path: new text} for each record or check script whose labels change."""
    root = Path(root)
    found = {}
    tickets = root / "tickets"
    directories = []
    for parent in (tickets, tickets / "done"):
        if parent.is_dir() and not parent.is_symlink():
            directories += [(entry, parent.name == "done") for entry in sorted(parent.iterdir())
                            if entry.is_dir() and not entry.is_symlink() and entry.name != "done"]
    candidates = []
    for directory, done in directories:
        candidates += [(directory / name, convert) for name, convert in TICKET_FILES.items()]
        if done:
            candidates.append((directory / "scope.md", scope))
    checks = root / "pdh/checks"
    if checks.is_dir() and not checks.is_symlink():
        candidates += [(path, check_header) for path in sorted(checks.glob("*.sh"))]
    for path, convert in candidates:
        name = path.relative_to(root).as_posix()
        if name in skip or path.is_symlink() or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
        new = convert(text)
        if new != text:
            found[name] = new
    return found


def stale(root, work):
    """The records of one ticket that still carry a former label: what `status` and `ready` name in a hint."""
    return sorted(name for name in planned(root) if name.startswith(f"{work}/"))


HINT = "python3 pdh/scripts/pdh.py relabel を実行して commit する"


def main(argv):
    import argparse
    parser = argparse.ArgumentParser(prog="pdh.py relabel", description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="書き換える予定だけを出す")
    args = parser.parse_args(argv)
    import pdh
    changes = planned(pdh.ROOT)
    for name, text in changes.items():
        if not args.check:
            (pdh.ROOT / name).write_text(text, encoding="utf-8")
        print(f"update\t{name}")
    if not changes:
        print("pdh-relabel: 書き換える記録は無い")
    elif not args.check:
        print("pdh-relabel: 書き換えた。中身を確かめて commit する")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
