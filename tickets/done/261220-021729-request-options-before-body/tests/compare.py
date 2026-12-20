"""Compare what orders.py saw for the old and the new version on each Python.

Usage: python3 compare.py <dir>
<dir> holds old-<python>.json and new-<python>.json. The reference is old-3.14.2.json.

AC1: every new-<py> case returns the reference's exit code, and when that is 0, the same stdout, records,
     commit subject and tree state (times and SHAs are masked by orders.py).
AC2: every case that old-<py> runs with exit code 0 gives the same result in new-<py>.
`help` is compared by exit code and by stdout starting with "usage:" (argparse words it by version).
Prints one line per check and exits 1 when anything differs.
"""
import json
import sys
from pathlib import Path

FIELDS = ("stdout", "requests", "progress", "committed", "subject", "dirty")
BETWEEN = [name for name in ("close-between-ticket-dir", "close-between-ticket-dir-eq", "close-between-file",
                             "close-before-and-between", "close-between-dashdash", "update-between-ticket-dir",
                             "update-between-subject", "update-between-file", "update-before-and-between",
                             "cancel-between-ticket-dir", "cancel-between-ticket-dir-eq", "cancel-between-file")]

folder = Path(sys.argv[1])
runs = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))}
reference = runs["old-3.14.2"]["cases"]
failures = 0


def same(case, expected):
    if case["rc"] != expected["rc"]:
        return f"rc {case['rc']} != {expected['rc']} ({case['stderr_last']})"
    if case["rc"] != 0:
        return None
    if case["args"][-1:] == ["--help"]:
        return None if case["stdout"].startswith("usage:") else "help does not start with usage:"
    for field in FIELDS:
        if case[field] != expected[field]:
            return f"{field} differs"
    return None


pythons = sorted({name.split("-", 1)[1] for name in runs}, key=lambda v: tuple(int(x) for x in v.split(".")))
for python in pythons:
    new, old = runs.get(f"new-{python}"), runs.get(f"old-{python}")
    if new is None or old is None:
        print(f"MISSING python={python} new={new is not None} old={old is not None}")
        failures += 1
        continue
    rejected = [name for name in BETWEEN
                if old["cases"][name]["rc"] == 2 and "unrecognized arguments" in old["cases"][name]["stderr_last"]]
    print(f"old python={python} between-orders rejected={len(rejected)}/{len(BETWEEN)}")
    bad1 = [(name, why) for name, case in new["cases"].items() if (why := same(case, reference[name]))]
    print(f"{'FAIL' if bad1 else 'ok'} AC1 python={python} new-vs-old@3.14.2 cases={len(new['cases'])} differ={len(bad1)}")
    for name, why in bad1:
        print(f"  {name}: {why}")
    passing = [name for name, case in old["cases"].items() if case["rc"] == 0]
    bad2 = [(name, why) for name in passing if (why := same(new["cases"][name], old["cases"][name]))]
    print(f"{'FAIL' if bad2 else 'ok'} AC2 python={python} new-vs-old@{python} passing-before={len(passing)} differ={len(bad2)}")
    for name, why in bad2:
        print(f"  {name}: {why}")
    failures += len(bad1) + len(bad2)
sys.exit(1 if failures else 0)
