#!/usr/bin/env python3
"""Reproduce GitHub issues 152 and 153 in a throwaway product, with the PDH of a given checkout.

Usage: python3 parallel_repro.py [--source <PDH の checkout>]

--source defaults to the checkout that holds this ticket. What the commands answered is printed;
nothing is judged here. The product is made under <source>/tmp and removed at the end.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

CRITERION = "利用者が結果を確認できる"


def run(cwd, *args, env=None, check=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        raise SystemExit(f"{' '.join(args)} (in {cwd}) exit {result.returncode}:\n{result.stdout}{result.stderr}")
    return result


def write(cwd, path, text):
    target = cwd / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def commit(cwd, message, *paths):
    run(cwd, "git", "add", *(paths or (".",)))
    run(cwd, "git", "commit", "-qm", message)
    return run(cwd, "git", "rev-parse", "HEAD").stdout.strip()


def make_product(source, place):
    base = place / "product"
    base.mkdir()
    config = (source / ".ticket-config.yaml").read_text(encoding="utf-8")
    branch = re.search(r'^default_branch: "([^"]+)"$', config, re.M)[1]
    run(base, "git", "init", "-qb", branch)
    for key, value in (("user.name", "PDH Repro"), ("user.email", "pdh@example.invalid"), ("commit.gpgsign", "false")):
        run(base, "git", "config", key, value)
    shutil.copy2(source / "integration/ticket.sh", base / "ticket.sh")
    shutil.copytree(source / "scripts", base / "pdh/scripts", ignore=shutil.ignore_patterns("__pycache__", "test-all.sh"))
    shutil.copytree(source / "checks", base / "pdh/checks")
    write(base, ".ticket-config.yaml", config)
    (base / "current_ticket").symlink_to("current-ticket")
    write(base, ".gitignore", "/current-ticket\n/current-ticket.md\n/current-note.md\ntmp/\n")
    write(base, "tickets/.gitignore", "*/tmp/\ndone/*/tmp/\n")
    write(base, "product-brief.md", "# Brief\n")
    header = (source / "scripts/test-all.sh").read_text(encoding="utf-8").splitlines()[1].replace("../scripts", "../pdh/scripts")
    write(base, "scripts/test-all.sh", f"#!/usr/bin/env bash\n{header}\necho suite ran\n")
    (base / "scripts/test-all.sh").chmod(0o755)
    write(base, "app.txt", "one\ntwo\nthree\n")
    write(base, "other.txt", "other before\n")
    commit(base, "Set up the product")
    return base, branch


def agree(base, slug, created):
    run(base, "./ticket.sh", "new", slug, "--created-at", created)
    name = f"{created}-{slug}"
    work = Path("tickets") / name
    write(base, work / "scope.md", f"- {CRITERION}\n")
    write(base, work / "progress.md", f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
          "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
    agreed = commit(base, f"Agree on {name}", str(work))
    with (base / work / "progress.md").open("a", encoding="utf-8") as progress:
        progress.write(f"- first-agreement | {agreed} | Q1=1 この AC で進める\n")
    commit(base, f"Record the agreement of {name}", str(work))
    return name, work, agreed


def start(base, place, name):
    run(base, "./ticket.sh", "start", name)
    return next(path for path in (place / "product.worktrees").iterdir() if path.name == name)


def status(cwd, command="status"):
    result = run(cwd, sys.executable, "-B", "pdh/scripts/pdh.py", command, check=False, env={"PDH_WORKER": ""})
    lines = result.stdout.splitlines()
    return result.returncode, [line for line in lines if line.startswith(("pdh-status:", "pdh-next:", "missing:", "next:"))]


def show(title, *lines):
    print(f"## {title}")
    for line in lines:
        print(f"    {line}")
    print()


def issue_153(source, place):
    base, branch = make_product(source, place)
    name, work, agreed = agree(base, "own-diff", "261208-100000")
    # Another ticket closes between the agreement and the start: its squash lands on the base branch.
    write(base, "other.txt", "other after\n")
    squash = commit(base, "[261208-090000-other] Another ticket's squash merge")
    tree = start(base, place, name)
    write(tree, work / "checklist.md", "- [ ] 一覧を開き、結果の名前を照合する。\n")
    commit(tree, "Plan the test", str(work))
    code, lines = status(tree)
    files = run(tree, "git", "diff", "--name-only", agreed, "HEAD").stdout.split()
    show("153: 初回合意と start のあいだに別のチケットの squash が入った worktree（このチケットの製品の変更はまだ無い）",
         f"初回合意 {agreed}、別のチケットの squash {squash}（other.txt を変えた）",
         f"git diff --name-only <初回合意> HEAD: {' '.join(files)}",
         f"status の終了コード {code}", *lines)
    # The implementation changes app.txt; the reader of the whole diff is given the diff from the agreement.
    write(tree, "app.txt", "one\ntwo (this ticket)\nthree\n")
    commit(tree, "Implement", "app.txt")
    files = run(tree, "git", "diff", "--name-only", agreed, "HEAD").stdout.split()
    show("153: 実装のあと、差分の全体の読み手に渡る差分の起点（scripts/pdh_next.py の diff-full は context['agreed']）",
         f"git diff --name-only <初回合意> HEAD: {' '.join(files)}")


def full_records(tree, work, agreed):
    revision = run(tree, "git", "rev-parse", "HEAD").stdout.strip()
    run(tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "observe", str(work), "一覧の表示", "一覧に結果の名前が表示された")
    write(tree, work / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t一覧の表示\n")
    commit(tree, "Map the observation", str(work))
    run(tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "bind", str(work))
    write(tree, work / "evidence.md",
          f"- {CRITERION} | {revision} | 一覧に結果が表示された\n"
          f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
          f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
    write(tree, work / "checklist.md", "- [x] 一覧を開き、結果の名前を照合する。\n  basis: 名前が一致した。\n")
    commit(tree, "Record the observations", str(work))
    run(tree, "bash", "scripts/test-all.sh")
    write(tree, work / "suite-pass", run(tree, "git", "rev-parse", "HEAD").stdout.strip() + "\n")
    return commit(tree, "Record the suite", str(work))


def issue_152(source, place):
    base, branch = make_product(source, place)
    name, work, agreed = agree(base, "conflict", "261208-110000")
    tree = start(base, place, name)
    write(tree, "app.txt", "one\ntwo (this ticket)\nthree\n")
    commit(tree, "Implement", "app.txt")
    candidate = full_records(tree, work, agreed)
    code, lines = status(tree)
    show("152: ベースのブランチが動く前の候補版", f"status の終了コード {code}", *lines)
    # Another ticket that changed the same line closes first.
    write(base, "app.txt", "one\ntwo (another ticket)\nthree\n")
    squash = commit(base, "[261208-090000-other] Another ticket's squash merge")
    merge = run(tree, "git", "merge-tree", "--write-tree", "--name-only", "--no-messages", branch, "HEAD", check=False)
    code, lines = status(tree)
    lines += status(tree, "next")[1]
    ready = run(tree, sys.executable, "-B", "pdh/scripts/pdh.py", "ready", str(work), agreed, check=False)
    show("152: 同じ行を変えた別のチケットの squash がベースのブランチに入ったあと（候補版は同じ）",
         f"候補版 {candidate}、別のチケットの squash {squash}",
         f"git merge-tree --write-tree --name-only --no-messages {branch} HEAD: exit {merge.returncode}: "
         + " ".join(merge.stdout.split()[1:]),
         f"status の終了コード {code}", *lines,
         f"pdh.py ready の終了コード {ready.returncode}: {' '.join((ready.stdout + ready.stderr).split())}")
    with (tree / work / "progress.md").open("a", encoding="utf-8") as progress:
        progress.write(f"- approval | {candidate} | Q2=1 閉じてよい\n")
    commit(tree, "Record a simulated approval", str(work))
    closed = run(tree, "./ticket.sh", "close", check=False)
    tail = [line for line in (closed.stdout + closed.stderr).splitlines() if line.strip()][-4:]
    show("152: 承認を記録して ./ticket.sh close したとき",
         f"close の終了コード {closed.returncode}", *tail,
         "ベースのブランチの checkout の git status --porcelain: "
         + " / ".join(run(base, "git", "status", "--porcelain").stdout.splitlines()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    source = args.source.resolve()
    (source / "tmp").mkdir(exist_ok=True)
    print(f"PDH の source: {run(source, 'git', 'rev-parse', 'HEAD').stdout.strip()}"
          f"（{run(source, 'git', '--version').stdout.strip()}）\n")
    for scenario in (issue_153, issue_152):
        with tempfile.TemporaryDirectory(prefix="pdh-parallel-", dir=source / "tmp") as place:
            scenario(source, Path(place).resolve())


if __name__ == "__main__":
    main()
