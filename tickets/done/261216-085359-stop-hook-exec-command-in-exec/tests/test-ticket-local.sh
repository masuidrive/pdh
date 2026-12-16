#!/usr/bin/env bash
set -euo pipefail

P=$(printf '%s\n' "$PATH" | tr : '\n' | while IFS= read -r dir; do
  if [ -n "$dir" ] && [ ! -e "$dir/claude" ] && [ ! -e "$dir/codex" ]; then
    printf '%s:' "$dir"
  fi
done)
export PATH="${P%:}"
unset OPENAI_API_KEY
for engine in claude codex; do
  if command -v "$engine" >/dev/null; then
    echo "Unexpected CLI on test PATH: $engine" >&2
    exit 1
  fi
done

repo=$(git rev-parse --show-toplevel)
ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
# Leave each isolated checkout under the ticket's ignored tmp/.
mkdir -p "$ticket_dir/tmp"
scratch=$(mktemp -d "$ticket_dir/tmp/ticket-test.XXXXXXXX")
head="$scratch/head"
before="$scratch/before"
mkdir "$head"
git -C "$repo" archive HEAD migration.py scripts/pdh_relabel.py scripts/pdh-stop-hook.py \
  tests/test_stop_hook.py | tar -xf - -C "$head"
cp -R "$head" "$before"
git -C "$repo" show 36fcac03:scripts/pdh-stop-hook.py > "$before/scripts/pdh-stop-hook.py"

run_cases() {
  python3 -I -B - "$1" "$2" <<'PY'
import io
from pathlib import Path
import sys
import unittest

tree, version = sys.argv[1:]
sys.path[:0] = [tree, str(Path(tree) / "tests")]
from test_stop_hook import CheckoutScopeTest

cases = {
    "heredoc": ("status", "write", "close"),
    "cd": (
        "outside-double-status", "outside-double-write",
        "outside-single-status", "outside-single-write",
        "outside-template-status", "outside-template-write", "outside-escaped-newline",
        "worktree", "worktree-after-semicolon", "separate-calls",
    ),
    "workdir": ("outside-status-bare", "outside-status-quoted", "outside-write-bare",
                "outside-write-quoted", "worktree"),
    "after_heredoc": ("after-heredoc",),
    "template_substitution": ("workdir", "cd-nested", "heredoc"),
}
methods = {f"test_codex_exec_command_{name}_matches_shell": labels for name, labels in cases.items()}
constraint = "test_constraint_codex_exec_command_variable_keeps_heredoc_text"
suite = unittest.TestSuite(CheckoutScopeTest(name) for name in (*methods, constraint))
report = io.StringIO()
result = unittest.TextTestRunner(stream=report).run(suite)

prefix = "test_stop_hook.CheckoutScopeTest."
expected = set()
if version == "before":
    expected = {f"{prefix}{method} (case={case!r})" for method, labels in methods.items() for case in labels}
failed = {test.id() for test, message in result.failures
          if "exec and shell stop decisions differ" in message}
if (failed != expected or len(result.failures) != len(expected) or result.errors or result.skipped
        or result.expectedFailures or result.unexpectedSuccesses or result.testsRun != len(methods) + 1):
    print(report.getvalue(), file=sys.stderr)
    for name in sorted(expected - failed):
        print(f"Missing expected decision mismatch: {name}", file=sys.stderr)
    raise SystemExit(1)

print(f"{version}: {result.testsRun} tests, {len(failed)} expected decision mismatches")
for name in sorted(failed):
    print(f"  {name.removeprefix(prefix)}")
PY
}

run_cases "$head" HEAD
run_cases "$before" before
