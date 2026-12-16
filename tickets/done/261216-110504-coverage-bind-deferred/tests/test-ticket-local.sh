#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
before=13844d79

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
scratch=$(mktemp -d "$here/../tmp/coverage-gate.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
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
import sys
import unittest

status = "test_pdh_status.StatusTest."
next_test = "test_pdh_status.NextTest."
scenarios = {
    "test_deferred_coverage_only_allows_omitting_the_deferred_mapping": {
        "(command='bind', case='unmapped')": "missing scenarios for C2",
        "(command='bind', case='pending')": "suite-run: no passing execution or matching observation",
        "(command='status', case='pending')": "missing or unexpected tests ['suite-run']",
        "(command='next', case='pending')": "missing or unexpected tests ['suite-run']",
        "(command='bind', case='stale')": "suite-run: validated files differ",
        "(command='status', case='stale')": "missing or unexpected tests ['suite-run']",
        "(command='next', case='stale')": "missing or unexpected tests ['suite-run']",
    },
    "test_deferred_coverage_still_requires_ordinary_mappings_and_results": {
        "(command='status', case='mapping')": "後回しにした AC の証拠",
        "(command='next', case='mapping')": "後回しにした AC の証拠",
    },
    "test_deferred_coverage_bind_reports_ordinary_gaps_and_saves_other_results": {},
    "test_deferred_coverage_bind_keeps_current_deferred_result": {
        "(check='guidance')": "bind did not report deferred C2",
    },
    "test_deferred_coverage_bind_omits_result_with_changed_external_source": {
        "(check='saved')": "bind retained a stale deferred result",
        "(command='status')": "differs from the observed revision",
        "(command='next')": "differs from the observed revision",
    },
    "test_deferred_coverage_bind_omits_invalid_and_wrong_kind_results": {
        "": "invalid: no passing execution or matching observation",
    },
    "test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks": {},
}
ordering = next_test + "test_constraint_deferred_evidence_is_requested_after_reviews_and_suite"
names = [status + name for name in scenarios] + [ordering]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
expected = {}
if sys.argv[1] == "before":
    expected = {
        status + name + (f" {case}" if case else ""): reason
        for name, failures in scenarios.items() for case, reason in failures.items()
    }
    expected[ordering] = "missing scenarios for C2"
observed = {
    test.id() for test, reason in result.failures if test.id() in expected and expected[test.id()] in reason
}
if (result.errors or result.skipped or result.testsRun != len(names)
        or len(result.failures) != len(expected) or observed != expected.keys()):
    print(log.getvalue(), file=sys.stderr, end="")
    sys.exit("Unexpected gate results. Missing failures: " + ", ".join(sorted(expected.keys() - observed)))
print(f"{sys.argv[1]}: {result.testsRun} tests, {len(observed)} expected coverage failures")
PY
)

run_gate after
run_gate before
