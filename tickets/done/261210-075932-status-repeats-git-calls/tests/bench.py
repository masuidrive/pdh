#!/usr/bin/env python3
"""Compare status/next Git counts and median time in the gate fixtures."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="PDH checkout containing the Git count test")
    parser.add_argument("before", help="revision before the change")
    parser.add_argument("after", help="revision after the change")
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")

    with tempfile.TemporaryDirectory(prefix="pdh-bench-") as scratch:
        root = Path(scratch).resolve()
        gate = root / "tests/gate"
        shutil.copytree(args.checkout / "tests/gate", gate)
        sys.path.insert(0, str(gate))
        sys.dont_write_bytecode = True

        results = {}
        for version, revision in (("before", args.before), ("after", args.after)):
            pdh = root / "pdh"
            if pdh.exists():
                shutil.rmtree(pdh)
            pdh.mkdir()
            archive = subprocess.check_output(
                ["git", "-C", args.checkout, "archive", revision, "scripts", "checks"]
            )
            subprocess.run(["tar", "-xf", "-"], cwd=pdh, input=archive, check=True)
            # The gate module reads the staged suite header when imported.
            from test_pdh_git_calls import GitCallsTest

            for count in (0, 11):
                fixture = GitCallsTest()
                try:
                    fixture.setUp()
                    fixture.build_close_ticket(count)
                    for command in ("status", "next"):
                        counts, seconds = fixture.measure(command, args.repeat)
                        print(f"{version} {command} tests={count} git={counts} median={seconds:.3f}s", flush=True)
                        results[version, count, command] = counts
                finally:
                    fixture.doCleanups()

    passed = True
    for count, limit in ((0, 0.6), (11, 0.3)):
        for command in ("status", "next"):
            ratio = max(results["after", count, command]) / min(results["before", count, command])
            print(f"{command} tests={count} ratio={ratio:.1%} limit={limit:.0%}")
            passed &= ratio <= limit
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
