#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
before=$(git -C "$repo" merge-base main HEAD)

# 外部の CLI を起こさない。相対パスは作業場所を変える前に解決する。
IFS=: read -r -a entries <<< "$PATH"
clean_path=
for entry in "${entries[@]}"; do
    entry=$(cd "${entry:-.}" 2>/dev/null && pwd -P) || continue
    if [[ ! -x "$entry/claude" && ! -x "$entry/codex" ]]; then
        clean_path="${clean_path:+$clean_path:}$entry"
    fi
done
export PATH="${clean_path:?claude と codex を除くと PATH が空になる}"
unset OPENAI_API_KEY
if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "claude または codex が PATH に残っている" >&2
    exit 1
fi

mkdir -p "$here/../tmp"
scratch=$(mktemp -d "$here/../tmp/suite-base-gate.XXXXXXXX")
ticket_sh=$(cd "$repo" && bash tools/ticket-sh.sh)

run_gate() (
    version=$1
    stage="$scratch/$version"
    mkdir -p "$stage"/{pdh,tickets,tests/gate,scripts,tmp}
    cp -R "$repo/integration/." "$stage/"
    cp "$ticket_sh" "$stage/ticket.sh"
    cp -R "$repo/checks" "$repo/skills" "$stage/pdh/"
    if [[ $version == before ]]; then
        git -C "$repo" archive "$before" scripts | tar -x -C "$stage/pdh"
    else
        cp -R "$repo/scripts" "$stage/pdh/"
    fi
    cp "$repo"/tests/gate/test_pdh*.py "$stage/tests/gate/"
    ln -s current-ticket "$stage/current_ticket"
    printf '/tmp/\n' > "$stage/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$stage/tickets/.gitignore"
    cd "$stage"
    export GIT_CEILING_DIRECTORIES="$scratch" TMPDIR="$stage/tmp"
    export PDH_TICKET_SH="$ticket_sh" PDH_WORKER=test-all PYTHONPATH="$stage/tests/gate"
    export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
    export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
    python3 -B - "$version" <<'PY'
import io
from pathlib import Path
import sys
import unittest

prefix = "test_pdh_status.NextTest."
blocked = {
    "test_suite_waits_for_base_merge_then_runs_once": "の全体試験を worker suite-1 で起こした",
    "test_suite_waits_for_base_merge_even_with_a_cached_pass": "の全体試験の記録を使用した",
    "test_reader_starts_while_suite_waits_for_base_merge": "の全体試験を worker suite-1 で起こした",
    "test_reader_starts_while_suite_waits_for_conflicting_base": "の全体試験を worker suite-1 で起こした",
}
allowed = (
    "test_suite_starts_when_advanced_base_only_changes_excluded_paths",
    "test_suite_starts_without_a_local_base",
)
suite = unittest.defaultTestLoader.loadTestsFromNames([prefix + name for name in (*blocked, *allowed)])
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
Path("gate.log").write_text(log.getvalue(), encoding="utf-8")
expected = {prefix + name: message for name, message in blocked.items()} if sys.argv[1] == "before" else {}
observed = {test.id(): reason for test, reason in result.failures}
if (result.errors or result.skipped or observed.keys() != expected.keys()
        or any(message not in observed[test] for test, message in expected.items())):
    print(log.getvalue(), file=sys.stderr, end="")
    sys.exit("Unexpected gate results")
print(f"{sys.argv[1]}: {result.testsRun} tests, {len(observed)} expected failures")
PY
)

printf 'Gate logs: %s\n' "$scratch"
run_gate after
run_gate before
