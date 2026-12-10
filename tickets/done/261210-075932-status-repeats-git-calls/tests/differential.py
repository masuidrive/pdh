#!/usr/bin/env python3
"""Compare status stdout, stderr and exit code on the features/ branches of a disposable clone."""

import argparse
import difflib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="local PDH repository with features/ branches")
    parser.add_argument("agreed_main", help="main revision at the time of agreement")
    parser.add_argument("before", help="revision before the change")
    parser.add_argument("after", help="revision after the change")
    parser.add_argument("--branch", action="append", help="features/ branch to check; defaults to all")
    args = parser.parse_args()

    def source_git(*argv):
        return subprocess.check_output(["git", "-C", args.checkout, *argv])

    main_revision = source_git("rev-parse", "--verify", f"{args.agreed_main}^{{commit}}").decode().strip()
    folders = ("scripts", "checks")
    archives = [source_git("archive", rev, *folders) for rev in (args.before, args.after)]
    with tempfile.TemporaryDirectory(prefix="pdh-differential-") as scratch:
        clone = Path(scratch) / "clone"
        subprocess.run(["git", "clone", "-q", "--no-local", args.checkout, clone], check=True)

        def git(*argv, **kwargs):
            return subprocess.run(["git", *argv], cwd=clone, check=True, **kwargs).stdout

        remote = "refs/remotes/origin/"
        branches = args.branch or git("for-each-ref", "--format=%(refname:lstrip=3)", remote + "features/",
                                      capture_output=True, text=True).splitlines()
        if not branches:
            parser.error("no features/ branches")
        # Files absent in an older branch should also be invisible to Git's untracked-file checks.
        with (clone / ".git/info/exclude").open("a") as exclude:
            exclude.write("\n/pdh/scripts/\n/pdh/checks/\n")
        different = 0
        for branch in branches:
            git("checkout", "-q", "-B", branch, remote + branch)
            base = git("merge-base", main_revision, "HEAD", capture_output=True, text=True).strip()
            git("branch", "-f", "main", base)
            paths = git("ls-files", "-z", "--", *(f"pdh/{name}" for name in folders), capture_output=True)
            if paths:
                git("update-index", "-z", "--assume-unchanged", "--stdin", input=paths)
            results = []
            for archive in archives:
                for name in folders:
                    folder = clone / "pdh" / name
                    if folder.exists():
                        shutil.rmtree(folder)
                subprocess.run(["tar", "-xf", "-"], cwd=clone / "pdh", input=archive, check=True)
                if git("status", "--porcelain", capture_output=True):
                    raise RuntimeError(f"{branch}: checkout is dirty after replacing scripts and checks")
                result = subprocess.run([sys.executable, "pdh/scripts/pdh.py", "status", "--ticket-dir",
                                         f"tickets/{branch.removeprefix('features/')}"],
                                        cwd=clone, capture_output=True, check=False)
                results.append((result.returncode, result.stdout, result.stderr))
            if paths:
                git("update-index", "-z", "--no-assume-unchanged", "--stdin", input=paths)
            for name in folders:
                shutil.rmtree(clone / "pdh" / name)
            if paths:
                git("checkout", "--", *(f"pdh/{name}" for name in folders))
            before, after = results
            print(f"{'same' if before == after else 'DIFF'} {branch}", flush=True)
            if before != after:
                different += 1
                # repr keeps stream boundaries, byte values, and trailing newlines visible.
                old, new = ([f"{field}: {value!r}\n" for field, value in zip(("exit", "stdout", "stderr"), entry)]
                            for entry in results)
                sys.stdout.writelines(difflib.unified_diff(old, new, "before", "after"))

        print(f"total={len(branches)} differ={different}")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main())
