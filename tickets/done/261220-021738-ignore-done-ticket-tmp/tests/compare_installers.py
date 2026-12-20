"""Compare the released installer and the committed candidate for issue 263."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASELINE = "c01eb7e75568e41ea50c168018b35de02a8304c6"
ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / ".git").exists())
OUTPUT = "tmp/workers/ac-read-1/output.txt"
DONE_RULE = b"/tickets/done/*/tmp/"
BLOCKED = "Main repo has uncommitted changes"
ENV = {key: value for key, value in os.environ.items()
       if not key.startswith("GIT_") and key not in ("PDH_WORKER", "PDH_TICKET_SH")}
ENV.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
ENV["PATH"] = os.pathsep.join(
    directory for directory in os.get_exec_path()
    if directory and not any((Path(directory) / cli).exists() for cli in ("claude", "codex"))
)


def run(repo, *args, check=True, **kwargs):
    result = subprocess.run(args, cwd=repo, env=ENV, text=True, capture_output=True, **kwargs)
    if check and result.returncode:
        raise RuntimeError(f"{repo.name}: {args!r} exited {result.returncode}: "
                           f"{result.stdout}{result.stderr}")
    return result


def git(repo, *args):
    return run(repo, "git", *args).stdout.strip()


def install(release, product, *args):
    return run(release, sys.executable, str(release / "install.py"), "--target", str(product), *args).stdout


def product(scratch, name, release, *, ignore="local-generated.txt\n"):
    repo = scratch / name
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "t")
    git(repo, "config", "user.email", "t@example.invalid")
    (repo / ".gitignore").write_text(ignore)
    commit(repo, "Initial product", ".gitignore")
    install(release, repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "Install PDH")
    return repo


def commit(repo, message, path):
    git(repo, "add", "--", path)
    git(repo, "commit", "-qm", message)


def configure(repo, *, worktree=True, restore=None):
    path = repo / ".ticket-config.yaml"
    original = path.read_text()
    config = original.replace('pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"',
                              "pre_close_command: true")
    if config == original and restore is None:
        raise RuntimeError("Expected the installed pre_close_command")
    if not worktree:
        if "worktree_mode: true" not in config:
            raise RuntimeError("Expected the installed worktree mode")
        config = config.replace("worktree_mode: true", "worktree_mode: false")
    path.write_text(restore if restore is not None else config)
    commit(repo, "Configure ticket test", path.name)
    return original


def operate(repo, number, command, *, worktree=True):
    stamp = f"261220-12000{number}"
    slug = f"probe-{number}"
    name = f"{stamp}-{slug}"
    ticket = f"tickets/{name}"
    run(repo, "./ticket.sh", "new", slug, "--created-at", stamp)
    commit(repo, "File ticket", ticket)
    output = repo / ticket / OUTPUT
    output.parent.mkdir(parents=True)
    output.write_text("Example reader output\n")
    run(repo, "./ticket.sh", "start", name)
    checkout = repo.with_name(repo.name + ".worktrees") / name if worktree else repo
    if command == "close":
        (checkout / f"{slug}.txt").write_text("Example product change\n")
        commit(checkout, "Change product", f"{slug}.txt")
    return name, run(checkout, "./ticket.sh", command, check=False, input="")


def successful(result, message):
    return result.returncode == 0 and message in result.stdout and BLOCKED not in result.stderr + result.stdout


def outcome(result):
    output = (result.stdout + result.stderr).strip()
    summary = [line for line in output.splitlines()
               if line.startswith(("Ticket completed:", "Ticket canceled:", "Error:"))]
    return f"rc={result.returncode}, output={('; '.join(summary) or output)!r}"


def tmp_paths(paths):
    return [path for path in paths.splitlines()
            if path.startswith("tickets/done/") and "/tmp/" in path]


def report(label, passed, observation, *, expected=True, reproduced=False):
    print(f"{'ok' if passed else 'fail'} {label}: {observation}", flush=True)
    return passed if expected else not passed and reproduced


def compare(scratch, before, release, label, *, fixed):
    fresh = product(scratch, f"{label}-close", release)
    codes = [run(fresh, "git", "check-ignore", "--no-index", "--", path, check=False).returncode
             for path in ("tickets/x/tmp/f", "tickets/done/x/tmp/f")]
    yield report(f"{label} AC1", codes == [0, 0], f"check-ignore active/done={codes}",
                 expected=fixed, reproduced=codes == [0, 1])

    extensionless = product(scratch, f"{label}-extensionless", release, ignore="*\n!*/\n!*.*\n")
    codes = [run(extensionless, "git", "check-ignore", "--no-index", "--", path, check=False).returncode
             for path in ("tickets/x/tmp/result.md", "tickets/done/x/tmp/result.md")]
    yield report(f"{label} AC1 extensionless ignore rules", codes == [0, 0],
                 f"check-ignore active/done result.md={codes}", expected=fixed, reproduced=codes == [1, 1])

    configure(fresh)
    first_name, first = operate(fresh, 1, "close")
    status = git(fresh, "status", "--porcelain")
    tracked = tmp_paths(git(fresh, "ls-files"))
    _, second = operate(fresh, 2, "close")
    first_ok = successful(first, "Ticket completed") and not tracked
    yield report(f"{label} AC2 worktree", first_ok and not status and successful(second, "Ticket completed"),
                 f"first close {outcome(first)}, status={status!r}, tracked tmp={tracked!r}, "
                 f"second close {outcome(second)}", expected=fixed,
                 reproduced=first_ok and status == f"?? tickets/done/{first_name}/tmp/"
                 and second.returncode != 0 and BLOCKED in second.stdout + second.stderr)

    in_place = product(scratch, f"{label}-close-in-place", release)
    configure(in_place, worktree=False)
    first_name, first = operate(in_place, 1, "close", worktree=False)
    status = git(in_place, "status", "--porcelain")
    tracked = tmp_paths(git(in_place, "ls-files"))
    first_ok = successful(first, "Ticket completed") and not tracked
    yield report(f"{label} AC2 branch", first_ok and not status,
                 f"close {outcome(first)}, status={status!r}, tracked tmp={tracked!r}", expected=fixed,
                 reproduced=first_ok and status == f"?? tickets/done/{first_name}/tmp/")

    for mode, worktree in (("worktree", True), ("branch", False)):
        canceled = product(scratch, f"{label}-cancel-{mode}", release)
        configure(canceled, worktree=worktree)
        name, result = operate(canceled, 1, "cancel", worktree=worktree)
        tracked = tmp_paths(git(canceled, "show", "--format=", "--name-only", "HEAD"))
        status = git(canceled, "status", "--porcelain")
        cancel_ok = successful(result, "Ticket canceled") and not status
        day, time, slug = name.split("-", 2)
        output = f"tickets/done/{day}-{time}-CANCELED-{slug}/{OUTPUT}"
        yield report(f"{label} AC3 {mode}", cancel_ok and not tracked,
                     f"cancel {outcome(result)}, committed tmp={tracked!r}, status={status!r}", expected=fixed,
                     reproduced=cancel_ok and tracked == [output])

    upgraded = product(scratch, f"{label}-upgrade", before)
    original = configure(upgraded)
    first_name, first = operate(upgraded, 1, "close")
    configure(upgraded, restore=original)
    old_status = git(upgraded, "status", "--porcelain")
    leftover = upgraded / f"tickets/done/{first_name}/{OUTPUT}"
    ignore = upgraded / ".gitignore"
    old_rules = ignore.read_bytes()
    install(release, upgraded)
    new_rules = ignore.read_bytes()
    if fixed:
        git(upgraded, "add", "-A")
        git(upgraded, "commit", "-qm", "Update PDH")
    status = git(upgraded, "status", "--porcelain")
    preserved = leftover.is_file() and leftover.read_text() == "Example reader output\n"
    checked = install(release, upgraded, "--check")
    added = new_rules[len(old_rules):].splitlines()
    added_one = (new_rules.startswith(old_rules)
                 and [line for line in added if line and not line.startswith(b"#")] == [DONE_RULE])
    configure(upgraded)
    _, second = operate(upgraded, 2, "close")
    setup_ok = successful(first, "Ticket completed") and old_status == f"?? tickets/done/{first_name}/tmp/"
    current = checked == "PDH already up to date\n"
    yield report(f"{label} AC4", setup_ok and added_one and not status and preserved
                 and current and successful(second, "Ticket completed"),
                 f"before={old_status!r}, one rule appended={added_one}, after={status!r}, "
                 f"output preserved={preserved}, --check={checked.strip()!r}, second close {outcome(second)}",
                 expected=fixed, reproduced=setup_ok and new_rules == old_rules and status == old_status
                 and preserved and current and second.returncode != 0 and BLOCKED in second.stdout + second.stderr)


def snapshot(scratch, name, revision):
    release = scratch / name
    release.mkdir()
    # Keep the actual release commit for the installer's asset and lock lookups.
    git(release, "init", "-q")
    git(release, "fetch", "-q", "--no-tags", str(ROOT), revision)
    git(release, "reset", "-q", "--mixed", "FETCH_HEAD")
    archive = subprocess.check_output(["git", "archive", revision], cwd=ROOT, env=ENV)
    subprocess.run(["tar", "-xf", "-"], cwd=release, env=ENV, input=archive, check=True)
    return release


def main():
    tmp = ROOT / "tmp"
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="issue-263-", dir=tmp) as directory:
        scratch = Path(directory)
        revision = git(ROOT, "rev-parse", "HEAD")
        before = snapshot(scratch, "old-release", BASELINE)
        candidate = snapshot(scratch, "candidate-release", revision)
        print(f"old={BASELINE} candidate={revision}", flush=True)
        old_results = list(compare(scratch, before, before, "old", fixed=False))
        new_results = list(compare(scratch, before, candidate, "candidate", fixed=True))
        passed = all(old_results + new_results)
        print(f"{'ok' if passed else 'fail'} comparison: old failures must match the reproduced defects")
        return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
