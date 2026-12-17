#!/usr/bin/env bash
# GitHub issue 250: bind and verify compare the executable bit of automatic test sources.
set -euo pipefail

if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "Run with claude and codex off PATH." >&2
    exit 1
fi

ticket=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git rev-parse --show-toplevel)
cd "$repo"
mkdir -p "$ticket/tmp"
scratch=$(mktemp -d "$ticket/tmp/issue-250.XXXXXX")
agreed=bdb8ce4cc672ad7f1916603dc2d77cd57f09b727
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

copy_agreed() {
    local destination=$1 mode kind object path
    shift
    git ls-tree -r "$agreed" -- "$@" |
        while IFS=$' \t' read -r mode kind object path; do
            mkdir -p "$destination/${path%/*}"
            git show "$agreed:$path" > "$destination/$path"
            if [[ $mode == 100755 ]]; then
                chmod +x "$destination/$path"
            fi
        done
}

stage_gate() {
    local gate=$1 version=$2
    mkdir -p "$gate"/{pdh,tickets,tests/gate,scripts}
    cp -R integration/. "$gate/"
    cp "$(bash tools/ticket-sh.sh)" "$gate/ticket.sh"
    if [[ $version == agreed ]]; then
        copy_agreed "$gate/pdh" scripts checks skills
    else
        cp -R scripts checks skills "$gate/pdh/"
    fi
    cp tests/gate/test_pdh*.py "$gate/tests/gate/"
    ln -s current-ticket "$gate/current_ticket"
    printf '/tmp/\n' > "$gate/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$gate/tickets/.gitignore"
}

gate_tests() (
    cd "$1"
    shift
    PYTHONPATH=tests/gate python3 -B -m unittest -v "$@" 2>&1
)

stage_gate "$scratch/gate-agreed" agreed
stage_gate "$scratch/gate-candidate" candidate

# AC 1 and 3: the new tests fail on the agreed scripts, where bind and verify pass with a changed mode.
for name in test_mode_changes_invalidate_external_auto_coverage test_mode_change_invalidates_deliverables_only_coverage \
        test_bind_rejects_mode_change_before_agreement test_bind_omits_deferred_auto_result_after_mode_change; do
    test=test_pdh_coverage.SourceModeCoverageTest.$name
    log="$scratch/$name.agreed.log"
    rc=0
    gate_tests "$scratch/gate-agreed" "$test" > "$log" 2>&1 || rc=$?
    if [[ $rc == 0 ]] || ! grep -Fq "FAIL: $name" "$log"; then
        cat "$log"
        echo "Expected $test to fail on $agreed" >&2
        exit 1
    fi
    printf 'Expected failure on %s: %s (%s failed subtests or cases)\n' "${agreed:0:8}" "$name" "$(grep -c "FAIL: $name" "$log")"
done

# AC 2: re-collecting restores readiness on both versions.
gate_tests "$scratch/gate-agreed" \
    test_pdh_coverage.SourceModeCoverageTest.test_recollecting_after_mode_change_restores_readiness

# AC 1-4: the candidate passes the new tests, every coverage test and the coverage tests of status.
gate_tests "$scratch/gate-candidate" test_pdh_coverage
gate_tests "$scratch/gate-candidate" -k coverage test_pdh_status

# AC 4: this ticket leaves the existing test functions unchanged. Compare with the base the branch
# merged last, so that changes merged from main are not counted as this ticket's.
python3 - "$(git merge-base HEAD main)" <<'PY'
import ast, subprocess, sys
agreed = sys.argv[1]

def bodies(source):
    return {f"{cls.name}.{node.name}": ast.dump(node) for cls in ast.parse(source).body if isinstance(cls, ast.ClassDef)
            for node in cls.body if isinstance(node, ast.FunctionDef)}

for path in ("tests/gate/test_pdh_coverage.py", "tests/gate/test_pdh_status.py"):
    before = bodies(subprocess.run(["git", "show", f"{agreed}:{path}"], check=True, capture_output=True, text=True).stdout)
    after = bodies(open(path, encoding="utf-8").read())
    changed = sorted(name for name in before if after.get(name) != before[name])
    if changed:
        sys.exit(f"{path}: changed since {agreed}: {changed}")
    print(f"Unchanged since {agreed[:8]}: {len(before)} functions in {path}")
PY
echo "issue 250 ticket checks passed"
