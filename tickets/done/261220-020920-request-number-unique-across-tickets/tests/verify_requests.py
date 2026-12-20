"""Check issue 261 against the full archive and real Git worktrees in a disposable clone."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile
from threading import Barrier
from time import perf_counter

SOURCE = Path.cwd()
BASELINE = "26234411"
ENTRY = (sys.executable, "-B", "pdh/scripts/pdh.py")
HEADING = re.compile(rb"(?m)^## (Q[1-9][0-9]*) (?:open|updated|closed|cancelled) \|")


def run(root, *command, check=True):
    return subprocess.run(command, cwd=root, capture_output=True, check=check, timeout=120)


def git(root, *args):
    return run(root, "git", *args).stdout.decode().strip()


def baseline(repo):
    git(repo, "restore", "--source", BASELINE, "--worktree", "--", "pdh")


def candidate(repo):
    for name in ("scripts", "checks", "skills"):
        shutil.copytree(SOURCE / name, repo / "pdh" / name, dirs_exist_ok=True)


def commit(repo, subject):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", subject)


def file_ticket(repo, slug):
    old = set((repo / "tickets").glob(f"*-{slug}"))
    run(repo, "./ticket.sh", "new", slug)
    [ticket] = set((repo / "tickets").glob(f"*-{slug}")) - old
    return ticket.relative_to(repo)


def open_request(repo, *options):
    result = run(repo, *ENTRY, "request", "open", "確認です。{Q}=1", *options, check=False)
    output = result.stdout.decode()
    assert result.returncode == 0, (output, result.stderr)
    match = re.search(r"^pdh-request: .* id=Q([0-9]+) state=open ", output)
    assert match, output
    number = int(match[1])
    assert f'<request id="Q{number}" action="open"' in output, output
    return number


def benchmark(repo, scratch):
    baseline(repo)
    ticket = file_ticket(repo, "request-benchmark")
    (repo / ticket / "scope.md").write_text("- 一覧が表示される\n", encoding="utf-8")
    (repo / ticket / "progress.md").write_text(
        "- ac-check | 一覧が表示される | 一覧を開く | 開いた\n"
        "- ac-read | 一覧を表示できる | 指摘なし | 継続\n", encoding="utf-8")
    commit(repo, "Prepare a question for agreement")
    before = git(repo, "rev-parse", "HEAD")
    for index in range(116):
        tree = scratch / f"worktree-{index}"
        git(repo, "worktree", "add", "-q", "--detach", "--no-checkout", str(tree), before)
        # open only reads tickets in the other worktrees. Clone the files on APFS.
        run(repo, "cp", "-cR", str(repo / "tickets"), str(tree / "tickets"))
    candidate(repo)
    commit(repo, "Install the candidate")
    after = git(repo, "rev-parse", "HEAD")
    times = {before: [], after: []}
    for _ in range(5):
        for version in (before, after):
            git(repo, "reset", "--hard", version)
            started = perf_counter()
            open_request(repo, "--ticket-dir", str(ticket))
            times[version].append(perf_counter() - started)
    worktrees = len(git(repo, "worktree", "list").splitlines())
    archives = len(list((repo / "tickets/done").glob("*/ticket.md")))
    difference = median(times[after]) - median(times[before])
    print(f"AC2 worktrees={worktrees} archived-tickets-per-worktree={archives}")
    for label, version in (("baseline", before), ("candidate", after)):
        samples = " ".join(f"{value:.3f}" for value in times[version])
        print(f"{label}: {samples} s, median {median(times[version]):.3f} s")
    print(f"median difference: {difference:+.3f} s")
    assert difference <= 2, difference


def compatibility(repo):
    tickets = sorted(path.parent for path in (repo / "tickets/done").glob("*/ticket.md"))
    commands = []
    for ticket in tickets:
        show = (*ENTRY, "request", "show", "--ticket-dir", str(ticket.relative_to(repo)))
        commands.append(show)
        log = ticket / "requests.md"
        if log.exists():
            numbers = sorted(set(HEADING.findall(log.read_bytes())))
            commands.extend((*show, number.decode()) for number in numbers)
    commands.extend([(*ENTRY, "relabel", "--check"), ("bash", "pdh/checks/closed-with-acceptance.sh")])

    def observe(command):
        result = run(repo, *command, check=False)
        return result.returncode, result.stdout, result.stderr

    with ThreadPoolExecutor(max_workers=4) as pool:
        baseline(repo)
        before = list(pool.map(observe, commands))
        candidate(repo)
        after = list(pool.map(observe, commands))
    for command, old, new in zip(commands, before, after):
        assert old == new, (command, old, new)
    print(f"AC6 archived tickets={len(tickets)}, compared show calls={len(commands) - 2}, "
          f"relabel={after[-2][0]}, closed-with-acceptance={after[-1][0]}")


def worktrees(repo):
    baseline(repo)
    first = file_ticket(repo, "request-first")
    second = file_ticket(repo, "request-second")
    commit(repo, "File two tickets")
    assert open_request(repo, "--ticket-dir", str(first)) == 1
    assert open_request(repo, "--ticket-dir", str(first)) == 2
    assert open_request(repo, "--ticket-dir", str(second)) == 1
    run(repo, *ENTRY, "request", "close", "Q1", "他方に渡した返事", "--ticket-dir", str(second))

    candidate(repo)
    commit(repo, "Install the candidate")
    maximum = max(int(number[1:]) for log in (repo / "tickets").glob("**/requests.md")
                  for number in HEADING.findall(log.read_bytes()))
    assert open_request(repo, "--ticket-dir", str(first)) == maximum + 1

    places = []
    for ticket in (first, second):
        run(repo, "./ticket.sh", "start", ticket.name)
        branch = f"refs/heads/features/{ticket.name}"
        records = git(repo, "worktree", "list", "--porcelain").split("\n\n")
        [place] = [record.splitlines()[0][len("worktree "):] for record in records
                   if f"branch {branch}" in record.splitlines()]
        places.append(Path(place))

    seen = set()
    with ThreadPoolExecutor(max_workers=2) as pool:
        for _ in range(20):
            start = Barrier(2)

            def ask(place):
                start.wait(timeout=10)
                return open_request(place, "--to", "browser-agent")

            numbers = set(pool.map(ask, places))
            assert len(numbers) == 2 and not seen.intersection(numbers), (numbers, seen)
            seen.update(numbers)

    assert open_request(places[1], "--to", "browser-agent", "--id", "Q1491") == 1491
    other_log = places[1] / second / "requests.md"
    other_log.chmod(0)
    try:
        # What stays readable: the main tree and places[0] with its archive, and the tickets of places[1] but its log.
        readable = [log for root in (repo, *places) for log in root.glob("tickets/*/requests.md") if log != other_log]
        readable += list(places[0].glob("tickets/done/*/requests.md"))
        expected = max(int(number[1:]) for log in readable for number in HEADING.findall(log.read_bytes())) + 1
        assert expected <= 1491, expected
        assert open_request(places[0], "--to", "browser-agent") == expected
    finally:
        other_log.chmod(0o644)
    own_log = places[0] / first / "requests.md"
    own_log.chmod(0)
    try:
        command = (*ENTRY, "request", "open", "質問", "--to", "browser-agent")
        new = run(places[0], *command, check=False)
        baseline(places[0])
        old = run(places[0], *command, check=False)
        assert (new.returncode, new.stdout, new.stderr) == (old.returncode, old.stdout, old.stderr)
        assert new.returncode == 2 and b"error=internal" in new.stdout, new.stdout
    finally:
        own_log.chmod(0o644)
    print("AC1 unreadable request logs, including the same refusal as baseline for the target")
    print(f"AC3 20 concurrent pairs, {len(seen)} distinct numbers; AC6 old Q1/Q2 followed by Q{maximum + 1}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("benchmark", "compatibility", "worktrees"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pdh-issue-261-") as directory:
        scratch = Path(directory).resolve()
        repo = scratch / "repo"
        git(SOURCE, "clone", "-q", "--shared", "--single-branch", "--no-tags", str(SOURCE), str(repo))
        git(repo, "branch", "-M", "main")
        git(repo, "config", "user.name", "PDH Test")
        git(repo, "config", "user.email", "pdh@example.invalid")
        git(repo, "config", "commit.gpgsign", "false")
        try:
            if args.scenario == "benchmark":
                benchmark(repo, scratch)
            elif args.scenario == "compatibility":
                compatibility(repo)
            else:
                worktrees(repo)
        except subprocess.CalledProcessError as error:
            sys.stderr.buffer.write(error.stdout)
            sys.stderr.buffer.write(error.stderr)
            raise


if __name__ == "__main__":
    main()
