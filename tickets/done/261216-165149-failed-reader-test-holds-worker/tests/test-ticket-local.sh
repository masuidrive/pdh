#!/usr/bin/env bash
set -euo pipefail
cd -P "$(dirname "$0")"
cd "$(git rev-parse --show-toplevel)"

# The copied gate must resolve only the fake agents supplied by the fixture.
test_path=
IFS=: read -r -a path_dirs <<< "$PATH"
for dir in "${path_dirs[@]}"; do
    [[ $dir == /* && ! -x $dir/claude && ! -x $dir/codex ]] || continue
    test_path="${test_path:+$test_path:}$dir"
done
export PATH="${test_path:?no usable directories in PATH}"

test_root=$(mktemp -d)
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
cp -R scripts checks skills "$test_root/pdh/"
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

gate="$test_root/tests/gate"
git show 1f351b41:tests/gate/test_pdh_status.py > "$test_root/before.py"
cp tests/gate/test_pdh_status.py "$test_root/candidate.py"
cat > "$gate/failed_reader_delay.py" <<'PY'
import io
import sys
import time
import unittest
from unittest.mock import patch

from test_pdh_status import NextTest


def main(version, attempt):
    environment = NextTest.environment
    next_step = NextTest.next
    elapsed = []
    first_lines = []

    def delayed_environment(self, mode="ok", **extra):
        if mode == "fail":
            extra.setdefault("PDH_NEXT_EARLY_SECONDS", "10")
        return environment(self, mode, **extra)

    def timed_next(self, *args, mode="ok", **extra):
        if mode != "fail":
            return next_step(self, *args, mode=mode, **extra)
        start = time.monotonic()
        result = next_step(self, *args, mode=mode, **extra)
        elapsed.append(time.monotonic() - start)
        first_lines.extend(result[1][:1])
        return result

    log = io.StringIO()
    test = NextTest("test_failed_reader_commits_keep_the_pm_changes")
    with patch.object(NextTest, "environment", delayed_environment), patch.object(NextTest, "next", timed_next):
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(test)

    worker_failed = "waiting=agent reason=worker-failed"
    if version == "before":
        ok = (len(result.failures) == 1 and not result.errors and len(first_lines) == 1
              and worker_failed in first_lines[0] and worker_failed in result.failures[0][1])
        expected = f"failed as expected ({worker_failed})"
    else:
        ok = result.wasSuccessful() and not result.skipped and len(elapsed) == 1 and elapsed[0] >= 10
        expected = "passed"
    seconds = ", ".join(f"{value:.3f}s" for value in elapsed) or "unmeasured"
    outcome = expected if ok else "unexpected result"
    print(f"{version} {attempt}/3: {outcome}, mode=fail next={seconds}", flush=True)
    if not ok:
        sys.stderr.write(log.getvalue())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
PY

cd "$test_root"
status=0
for version in before candidate; do
    cp "$version.py" "$gate/test_pdh_status.py"
    for attempt in 1 2 3; do
        python3 -B "$gate/failed_reader_delay.py" "$version" "$attempt" || status=1
    done
done
exit "$status"
