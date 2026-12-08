#!/usr/bin/env python3
"""Observe the two places where AC1 and AC3 fall back, in a throwaway product, with the PDH of a given checkout.

Usage: python3 base_exceptions.py [--source <PDH の checkout>]

1. A product without the ticket.sh config whose local main conflicts with HEAD: what `ready` and `status` answer.
2. A product whose ticket is worked on directly on the base branch (no start): what `status` answers once the
   product changed after the agreement.
What the commands answered is printed; nothing is judged here. The product is made under <source>/tmp.
"""
import argparse
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parallel_repro import CRITERION, agree, commit, make_product, run, show, start, status, write  # noqa: E402


def records(tree, work, observation):
    """Records that cover HEAD as it is: an observation, the coverage, the evidence and the suite."""
    revision = run(tree, "git", "rev-parse", "HEAD").stdout.strip()
    run(tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "observe", str(work), observation, "一覧に結果の名前が表示された")
    write(tree, work / "tests/coverage.tsv", f"ac\tscenario\tkind\ttest\nC1\t一覧を開く\tmanual\t{observation}\n")
    commit(tree, f"Map {observation}", str(work))
    run(tree, sys.executable, "-B", "pdh/scripts/pdh_coverage.py", "bind", str(work))
    write(tree, work / "evidence.md",
          f"- {CRITERION} | {revision} | 一覧に結果が表示された\n"
          f"\n## counterexample\n- ok | {revision} | 再読込 | 結果が残った | 継続\n"
          f"\n## diff-review\n- ok | {revision} | 合意からの差分全体 | 指摘なし | 継続\n")
    write(tree, work / "checklist.md", "- [x] 一覧を開き、結果の名前を照合する。\n  basis: 名前が一致した。\n")
    commit(tree, f"Record {observation}", str(work))
    write(tree, work / "suite-pass", run(tree, "git", "rev-parse", "HEAD").stdout.strip() + "\n")
    return commit(tree, "Record the suite", str(work))


def without_config(source, place):
    base, branch = make_product(source, place)
    name, work, agreed = agree(base, "no-config", "261208-120000")
    tree = start(base, place, name)
    write(tree, "app.txt", "one\ntwo (this ticket)\nthree\n")
    run(tree, "git", "rm", "-q", ".ticket-config.yaml")
    commit(tree, "Implement and drop the ticket.sh config")
    records(tree, work, "設定の無い版")
    write(base, "app.txt", "one\ntwo (another ticket)\nthree\n")
    squash = commit(base, "[261208-090000-other] Another ticket's squash merge")
    merge = run(tree, "git", "merge-tree", "--write-tree", "--name-only", "--no-messages", branch, "HEAD", check=False)
    ready = run(tree, sys.executable, "-B", "pdh/scripts/pdh.py", "ready", str(work), agreed, check=False)
    code, lines = status(tree)
    show("AC1: ticket.sh の設定ファイルが無い製品で、手元の main が HEAD とぶつかるとき",
         f"設定ファイル: {', '.join(p.name for p in tree.glob('.ticket-config.y*')) or '無し'}、別のチケットの squash {squash}",
         f"git merge-tree --write-tree --name-only --no-messages {branch} HEAD: exit {merge.returncode}: "
         + " ".join(merge.stdout.split()[1:]),
         f"pdh.py ready の終了コード {ready.returncode}: {' '.join((ready.stdout + ready.stderr).split())}",
         f"status の終了コード {code}", *lines)


def on_the_base_branch(source, place):
    base, branch = make_product(source, place)
    name, work, agreed = agree(base, "on-base", "261208-130000")
    head_branch = run(base, "git", "symbolic-ref", "--short", "HEAD").stdout.strip()
    # Opened without start, as a product whose tickets are worked on the base branch: only the link says which.
    (base / "current-ticket").symlink_to(work)
    write(base, work / "checklist.md", "- [ ] 一覧を開き、結果の名前を照合する。\n")
    commit(base, "Plan the test", str(work))
    code, before = status(base)
    write(base, "app.txt", "one\ntwo (this ticket, on the base branch)\nthree\n")
    revision = commit(base, "Implement on the base branch", "app.txt")
    code_after, after = status(base)
    show("AC3: HEAD の branch がベースのブランチそのもの（start せず main の上で進めた）",
         f"ベースのブランチ {branch}、HEAD の branch {head_branch}、初回合意 {agreed}、実装の commit {revision}",
         f"実装の前の status の終了コード {code}", *before,
         f"実装の後の status の終了コード {code_after}", *after)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    source = args.source.resolve()
    (source / "tmp").mkdir(exist_ok=True)
    print(f"PDH の source: {run(source, 'git', 'rev-parse', 'HEAD').stdout.strip()}"
          f"（{run(source, 'git', '--version').stdout.strip()}）\n")
    for scenario in (without_config, on_the_base_branch):
        with tempfile.TemporaryDirectory(prefix="pdh-base-", dir=source / "tmp") as place:
            scenario(source, Path(place).resolve())


if __name__ == "__main__":
    main()
