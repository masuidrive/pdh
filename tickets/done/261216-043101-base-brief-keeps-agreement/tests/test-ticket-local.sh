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
scratch=$(mktemp -d "$here/../tmp/brief-gate.XXXXXXXX")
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

prefix = "test_pdh_status.NextTest."
coverage_case = "test_base_brief_merge_keeps_agreement_with_refreshed_coverage"
accepts = {
    "test_base_brief_merge_keeps_agreement": ("status", "next", "ready"),
    coverage_case: ("status", "next", "ready"),
    "test_base_brief_merge_combines_agreed_edits": ("status", "next", "ready"),
    "test_base_brief_merge_keeps_reagreement": ("status",),
}
rejects = (
    "test_base_brief_edited_after_merge_needs_reagreement",
    "test_base_brief_conflict_resolution_needs_reagreement",
    "test_constraint_base_brief_without_local_base_or_config_needs_reagreement",
)
suite = unittest.defaultTestLoader.loadTestsFromNames([prefix + name for name in (*accepts, *rejects)])
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
expected = set()
if sys.argv[1] == "before":
    expected = {
        f"{prefix}{name} (command={command!r})"
        for name, commands in accepts.items()
        for command in commands
    }
    expected.update(
        f"{prefix}{coverage_case} (command={command!r}, coverage='stale')"
        for command in accepts[coverage_case]
    )
observed = {
    test.id() for test, reason in result.failures if "product-brief.md differs from the agreement" in reason
}
if result.errors or result.skipped or len(result.failures) != len(expected) or observed != expected:
    print(log.getvalue(), file=sys.stderr, end="")
    sys.exit("Unexpected gate results. Missing failures: " + ", ".join(sorted(expected - observed)))
print(f"{sys.argv[1]}: {result.testsRun} tests, {len(observed)} expected Brief failures")
PY
)

run_gate after
run_gate before
