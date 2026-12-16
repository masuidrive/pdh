#!/usr/bin/env bash
set -euo pipefail

python=$(python3 -c 'import sys; print(sys.executable)')
export PATH=/usr/bin:/bin
unset OPENAI_API_KEY
for engine in claude codex; do
  if command -v "$engine" >/dev/null; then
    echo "Unexpected CLI on test PATH: $engine" >&2
    exit 1
  fi
done

repo=$(git rev-parse --show-toplevel)
# The ticket's tmp/ is ignored by Git; each run leaves its copies in a new directory there.
mkdir -p "$repo/tickets/261216-000541-stop-hook-js-string-patch/tmp"
scratch=$(mktemp -d "$repo/tickets/261216-000541-stop-hook-js-string-patch/tmp/ticket-test.XXXXXXXX")
head="$scratch/head"
before="$scratch/before"
mkdir "$head"
git -C "$repo" archive HEAD migration.py scripts/pdh_relabel.py scripts/pdh-stop-hook.py \
  tests/test_stop_hook.py | tar -xf - -C "$head"
cp -R "$head" "$before"
git -C "$repo" show ad1c616b7b7b9f7385064971dcd6306441d05276:scripts/pdh-stop-hook.py \
  > "$before/scripts/pdh-stop-hook.py"

run_cases() {
  "$python" -I -B - "$1" "$2" <<'PY'
import io
from pathlib import Path
import sys
import unittest

tree, version = sys.argv[1:]
sys.path[:0] = [tree, str(Path(tree) / "tests")]
from test_stop_hook import CheckoutScopeTest

cd_test = "test_codex_exec_patch_ignores_cd_in_patch_text"
pdh_test = "test_codex_exec_patch_pdh_text_matches_shell_patch"
heredoc_test = "test_codex_exec_patch_after_heredoc_opener_matches_shell_patch"
method_names = (cd_test, pdh_test, "test_codex_exec_patch_absolute_targets_use_the_target_location",
                "test_codex_exec_patch_keeps_commands_outside_patch_text", heredoc_test)
suite = unittest.TestSuite(CheckoutScopeTest(name) for name in method_names)
report = io.StringIO()
result = unittest.TextTestRunner(stream=report).run(suite)

expected = set()
if version == "before":
    expected = {(cd_test, "template-outside"), (cd_test, "apostrophes-outside"), (pdh_test, "worktree-template")}
    expected.update((pdh_test, f"{command}-{quote}")
                    for command in ("status", "start", "close") for quote in ("double", "single", "template"))
    expected.update((heredoc_test, case) for case in ("close", "ticket-dir", "cd-outside"))

prefix = "test_stop_hook.CheckoutScopeTest."
expected_ids = {f"{prefix}{method} (case={case!r})" for method, case in expected}
failed_ids = {test.id() for test, _ in result.failures}
if (failed_ids != expected_ids or len(result.failures) != len(expected_ids) or result.errors or result.skipped
        or result.expectedFailures or result.unexpectedSuccesses or result.testsRun != len(method_names)):
    print(report.getvalue(), file=sys.stderr)
    for name in sorted(expected_ids - failed_ids):
        print(f"Missing expected failure: {name}", file=sys.stderr)
    raise SystemExit(1)

print(f"{version}: {result.testsRun} tests, {len(failed_ids)} expected subTest failures")
for name in sorted(failed_ids):
    print(f"  {name.removeprefix(prefix)}")
PY
}

run_cases "$head" HEAD
run_cases "$before" before
