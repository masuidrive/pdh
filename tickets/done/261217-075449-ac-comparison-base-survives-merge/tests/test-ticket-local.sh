#!/usr/bin/env bash
set -euo pipefail
unset OPENAI_API_KEY

ticket_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
before=1a1aabb7d7fbc5372e18c119c006051e7efb6ac5
after=$(git rev-parse HEAD)
mkdir -p "$ticket_dir/tmp"
trial_dir=$(mktemp -d "$ticket_dir/tmp/comparison-base.XXXXXX")

# Match tools/test-shared-gate.sh with the candidate tests and integration files in both copies.
stage_gate() {
    local root=$1 revision=$2
    mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
    git archive "$after:integration" | tar -xf - -C "$root"
    git archive "$revision" scripts checks skills | tar -xf - -C "$root/pdh"
    git archive "$after" 'tests/gate/test_pdh*.py' | tar -xf - -C "$root"
    ln -s current-ticket "$root/current_ticket"
    printf '/tmp/\n' > "$root/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
}
stage_gate "$trial_dir/before" "$before"
stage_gate "$trial_dir/after" "$after"

filtered_path=
IFS=: read -r -a path_dirs <<< "$PATH"
for directory in "${path_dirs[@]}"; do
    [[ -n $directory && ! -e $directory/claude && ! -L $directory/claude \
        && ! -e $directory/codex && ! -L $directory/codex ]] || continue
    filtered_path="${filtered_path:+$filtered_path:}$directory"
done

positive=test_pdh_status.StatusTest.test_comparison_base_is_told_where_criteria_records_are_asked
negative=test_pdh_status.StatusTest.test_comparison_base_is_not_told_elsewhere
run_trial() (
    cd "$trial_dir/$1"
    export PATH="$filtered_path" PYTHONPATH=tests/gate NO_COLOR=1 PYTHON_COLORS=0
    if command -v claude >/dev/null || command -v codex >/dev/null; then
        printf 'Claude or Codex remains on PATH\n' >&2
        exit 1
    fi
    python3 -B -m unittest -v "$positive" "$negative"
)

printf 'before=%s\nafter=%s\nlogs=%s/{before,after}.log\n' "$before" "$after" "${trial_dir#"$PWD"/}"
before_status=0
after_status=0
run_trial before > "$trial_dir/before.log" 2>&1 || before_status=$?
run_trial after > "$trial_dir/after.log" 2>&1 || after_status=$?

python3 -B - "$trial_dir" "$before_status" "$after_status" "$positive" "$negative" <<'PYTHON'
import re
import sys
from pathlib import Path

directory, before_status, after_status, positive, negative = sys.argv[1:]
before_log = (Path(directory) / "before.log").read_text(encoding="utf-8")
after_log = (Path(directory) / "after.log").read_text(encoding="utf-8")


def passed(log, name):
    method = name.rsplit(".", 1)[1]
    return f"{method} ({name}) ... ok" in log.splitlines()


def ran_both(log):
    return re.search(r"^Ran 2 tests in ", log, re.MULTILINE) is not None


failures = re.split(r"^FAIL: ", before_log, flags=re.MULTILINE)[1:]
before_expected = (
    before_status == "1" and ran_both(before_log) and passed(before_log, negative)
    and not passed(before_log, positive) and bool(failures)
    and before_log.rstrip().endswith(f"FAILED (failures={len(failures)})")
    and all(f"({positive}) (" in failure.splitlines()[0]
            and re.search(r"^AssertionError: 'needs: AC で比べる起点は、[^\n]+?' not found in \[",
                          failure, re.MULTILINE) for failure in failures)
)
after_expected = (after_status == "0" and ran_both(after_log) and passed(after_log, positive)
                  and passed(after_log, negative) and after_log.rstrip().endswith("\nOK"))

if before_expected:
    print(f"before: AC 1 FAIL ({len(failures)} cases), AC 2 OK, skip 0")
    print("before: AssertionError: `needs: AC で比べる起点は、…` not found in the needs lines")
else:
    print(f"before: unexpected results (exit {before_status})\n{before_log}")
if after_expected:
    print("after: AC 1 OK, AC 2 OK, skip 0")
else:
    print(f"after: unexpected results (exit {after_status})\n{after_log}")
sys.exit(not (before_expected and after_expected))
PYTHON
