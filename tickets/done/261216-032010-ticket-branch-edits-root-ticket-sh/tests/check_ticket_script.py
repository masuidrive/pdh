"""Check the installation guard after editing the installed ticket.sh on a ticket branch.

--edit skip-pre-close is the GitHub issue 198 edit: the branch's ticket.sh stops calling pre_close_command.
--close then runs that ticket.sh's close directly, to observe the path the guard cannot stop (known-limits).
"""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


TICKET = "261216-032010-ticket-script"
WORK = Path("tickets") / TICKET
CRITERION = "app.txt に after が表示される"
BLOCK = "チケットの枝で PDH が入れたパスが変わった: 'ticket.sh'"
PDH = (sys.executable, "-B", "pdh/scripts/pdh.py")
COVERAGE = (sys.executable, "-B", "pdh/scripts/pdh_coverage.py")


def run(repo, *command, expected=0):
    result = subprocess.run(command, cwd=repo, capture_output=True, text=True)
    if expected is not None and result.returncode != expected:
        raise AssertionError(f"{command}: expected {expected}, got {result.returncode}\n"
                             f"{result.stdout}{result.stderr}")
    return result


def write(repo, name, value):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def commit(repo, message):
    run(repo, "git", "add", ".")
    run(repo, "git", "commit", "-qm", message)
    return run(repo, "git", "rev-parse", "HEAD").stdout.strip()


def start_ticket(repo, source):
    repo.mkdir()
    run(repo, "git", "init", "-qb", "main")
    run(repo, "git", "config", "user.name", "PDH fixture")
    run(repo, "git", "config", "user.email", "pdh@example.invalid")
    run(repo, "git", "config", "commit.gpgsign", "false")
    run(repo, "git", "config", "core.hooksPath", str(repo / ".git/no-hooks"))
    write(repo, "product-brief.md", "# Ticket script fixture\n")
    write(repo, "docs/known-limits.md", "# Known limits\n")
    write(repo, "app.txt", "before\n")
    write(repo, "scripts/test-all.sh", '#!/usr/bin/env bash\ngrep -qx after app.txt\n')
    (repo / "scripts/test-all.sh").chmod(0o755)
    commit(repo, "Create the fixture product")
    run(repo, sys.executable, "-B", source / "install.py", "--target", repo)
    commit(repo, "Install PDH")

    run(repo, "./ticket.sh", "new", "ticket-script", "--created-at", "261216-032010")
    write(repo, WORK / "scope.md", f"- {CRITERION}\n")
    progress = (f"- ac-check | {CRITERION} | app.txt | 変更前は before と表示される\n"
                f"- ac-read | {CRITERION} | 指摘なし | 直しなし\n")
    write(repo, WORK / "progress.md", progress)
    agreed = commit(repo, "Agree on the fixture criterion")
    write(repo, WORK / "progress.md", progress + f"- first-agreement | {agreed} | Q1=1 この AC で進める\n")
    commit(repo, "Record first agreement")
    run(repo, "./ticket.sh", "start", TICKET)
    listing = run(repo, "git", "worktree", "list", "--porcelain").stdout.split("\n\n")
    tree = next(Path(entry.splitlines()[0].removeprefix("worktree ")) for entry in listing
                if f"branch refs/heads/features/{TICKET}" in entry.splitlines())
    return tree, agreed


def record_checks(tree, revision):
    run(tree, "grep", "-qx", "after", "app.txt")
    run(tree, *COVERAGE, "observe", WORK, "app.txt の表示", "after が表示された")
    run(tree, *COVERAGE, "bind", WORK)
    write(tree, WORK / "evidence.md",
          f"- {CRITERION} | {revision} | after が表示された\n"
          f"\n## counterexample\n- ok | {revision} | app.txt を再読込 | before は表示されない | 継続\n"
          f"\n## diff-review\n- ok | {revision} | 差分全体 | 指摘なし | 継続\n")
    tested = commit(tree, "Record observations for this revision")
    # This runs only the disposable product's grep test.
    run(tree, "./scripts/test-all.sh")
    write(tree, WORK / "suite-pass", tested + "\n")
    commit(tree, "Record the fixture suite result")


def check_readiness(tree, agreed, blocked):
    ready = run(tree, *PDH, "ready", WORK, agreed, expected=1 if blocked else 0)
    status = run(tree, *PDH, "status", expected=0 if blocked else 10)
    head = status.stdout.splitlines()[0]
    if blocked:
        if BLOCK not in ready.stderr or f"missing: {BLOCK}" not in status.stdout.splitlines():
            raise AssertionError(ready.stderr + status.stdout)
        if "waiting=agent" not in head or "PDH-close-ticket" in head:
            raise AssertionError(status.stdout)
    elif "step=PDH-close-ticket" not in head:
        raise AssertionError(status.stdout)
    return ready.returncode, head


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="PDH release checkout (installs its HEAD)")
    parser.add_argument("--expect", choices=("blocked", "allowed"), default="blocked",
                        help="use allowed with the first-agreement release e15f342a")
    parser.add_argument("--edit", choices=("comment", "skip-pre-close"), default="comment")
    parser.add_argument("--close", action="store_true", help="afterwards run ./ticket.sh close in the worktree")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pdh-ticket-script-") as temporary:
        tree, agreed = start_ticket(Path(temporary).resolve() / "product", args.source.resolve())
        write(tree, "app.txt", "after\n")
        write(tree, WORK / "tests/coverage.tsv", "ac\tscenario\tkind\ttest\nC1\t結果を表示する\tmanual\tapp.txt の表示\n")
        write(tree, WORK / "checklist.md", "- [x] app.txt を読む。\n  basis: after が表示された。\n")
        record_checks(tree, commit(tree, "Change the fixture product"))
        check_readiness(tree, agreed, blocked=False)

        script = tree / "ticket.sh"
        if args.edit == "comment":
            with script.open("a", encoding="utf-8") as handle:
                handle.write("\n# Comment-only change for the PDH installation guard test.\n")
        else:
            body = script.read_text(encoding="utf-8")
            call = 'pre_close_run "$pre_close_command"'
            if body.count(call) != 2:
                raise AssertionError(f"expected two calls of {call}")
            script.write_text(body.replace(call, 'true "$pre_close_command"'), encoding="utf-8")
        record_checks(tree, commit(tree, f"Edit the installed ticket script ({args.edit})"))
        code, status = check_readiness(tree, agreed, blocked=args.expect == "blocked")
        print(f"Before edit: ready=0 step=PDH-close-ticket\nAfter edit ({args.edit}): ready={code} {status}")
        if args.close:
            product = Path(temporary).resolve() / "product"
            closed = run(tree, "./ticket.sh", "close", expected=None)
            done = (product / "tickets/done" / TICKET).is_dir()
            ran = "Running pre_close_command" in closed.stdout + closed.stderr
            print(f"close: exit={closed.returncode} pre_close_command_ran={ran} "
                  f"moved_to_done_on_main={done} main_head={run(product, 'git', 'log', '-1', '--format=%s', 'main').stdout.strip()}")


if __name__ == "__main__":
    main()
