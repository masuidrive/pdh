#!/usr/bin/env bash
set -euo pipefail
unset OPENAI_API_KEY

filtered_path=
IFS=: read -r -a path_dirs <<< "$PATH"
for directory in "${path_dirs[@]}"; do
    [[ -n $directory && ! -e $directory/claude && ! -L $directory/claude \
        && ! -e $directory/codex && ! -L $directory/codex ]] || continue
    filtered_path="${filtered_path:+$filtered_path:}$directory"
done
export PATH="$filtered_path"
if command -v claude >/dev/null || command -v codex >/dev/null; then
    printf 'Claude or Codex remains on PATH\n' >&2
    exit 1
fi
if ! command -v docker >/dev/null || ! docker info >/dev/null; then
    printf 'Docker is required to run the Linux checks\n' >&2
    exit 1
fi
if [[ $(uname -s) != Darwin ]]; then
    printf 'macOS is required to reproduce the before/after fork race\n' >&2
    exit 1
fi

ticket_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
before=57003bd2f2208811c2cc86052eaca99a6130522f
after=$(git rev-parse HEAD)
gate=tests/gate/test_pdh_worker.py
mkdir -p "$ticket_dir/tmp"
trial_dir=$(mktemp -d "$ticket_dir/tmp/worker-cleanup.XXXXXX")
mkdir -p "$trial_dir/after/tests/gate" "$trial_dir/before-runs" "$trial_dir/after-runs"
git show "$before:$gate" > "$trial_dir/before.py"
git show "$after:$gate" > "$trial_dir/after/$gate"
printf 'before=%s\nafter=%s\ntrials=%s\n' "$before" "$after" "${trial_dir#"$PWD"/}"

python3 -B - "$trial_dir" <<'PYTHON'
import runpy
import sys
from pathlib import Path

root = Path(sys.argv[1])
before = runpy.run_path(str(root / "before.py"))
after = runpy.run_path(str(root / "after/tests/gate/test_pdh_worker.py"))
count = after["count_forked_worker_survivors"]
before_survivors = count(root / "before-runs", before["stop_unended_workers"], 100)
after_survivors = count(root / "after-runs", after["stop_unended_workers"], 100)
print(f"macOS before: {before_survivors}/100 runs left a child", flush=True)
print(f"macOS after: {after_survivors}/100 runs left a child", flush=True)
if before_survivors == 0:
    sys.exit("The before trial did not reproduce the fork race")
if after_survivors != 0:
    sys.exit("The after trial left forked children")
PYTHON

docker run --rm --init -i --mount "type=bind,source=$trial_dir/after,target=/trial" \
    --workdir /trial/tests/gate python:3.12-slim python3 -B - <<'PYTHON'
import sys
import unittest

from test_pdh_worker import StopUnendedWorkersTest

suite = unittest.TestSuite([
    StopUnendedWorkersTest("test_children_forked_while_stopping_do_not_survive"),
    StopUnendedWorkersTest("test_zombie_only_group_returns_without_waiting"),
])
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not (result.wasSuccessful() and result.testsRun == 2 and not result.skipped))
PYTHON

printf 'Linux with hidepid=noaccess (uid 1000)\n'
docker run --rm --init -i --cap-add SYS_ADMIN --security-opt apparmor=unconfined \
    --mount "type=bind,source=$trial_dir/after/tests/gate,target=/trial/tests/gate,readonly" \
    --workdir /trial/tests/gate python:3.12-slim bash -euc '
        mount -o remount,hidepid=noaccess /proc
        mkdir -m 1777 /trial/tmp
        exec setpriv --reuid=1000 --regid=1000 --clear-groups python3 -B -
    ' <<'PYTHON'
import sys
import unittest

from test_pdh_worker import StopUnendedWorkersTest

suite = unittest.defaultTestLoader.loadTestsFromTestCase(StopUnendedWorkersTest)
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not (result.wasSuccessful() and result.testsRun == 3 and not result.skipped))
PYTHON
