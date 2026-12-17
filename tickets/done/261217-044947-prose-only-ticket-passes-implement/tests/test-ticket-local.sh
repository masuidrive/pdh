#!/usr/bin/env bash
# GitHub issue 248: a ticket whose product change is only the prose documents passes the implementation gate.
set -euo pipefail

if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "Run with claude and codex off PATH." >&2
    exit 1
fi

ticket=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git rev-parse --show-toplevel)
cd "$repo"
mkdir -p "$ticket/tmp"
scratch=$(mktemp -d "$ticket/tmp/issue-248.XXXXXX")
agreed=5ae18be75e6eb2e5b82e18df2651d230aee9f935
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

# AC 1-3 and 6: the same tests fail on the agreed scripts, at the implementation gate.
for test in test_pdh_status.NextTest.test_prose_only_ticket_reaches_verification \
            test_pdh_status.NextTest.test_prose_only_ticket_refreshes_records_and_reaches_close \
            test_pdh_status.NextTest.test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate; do
    log="$scratch/${test##*.}.agreed.log"
    rc=0
    gate_tests "$scratch/gate-agreed" "$test" > "$log" 2>&1 || rc=$?
    if [[ $rc == 0 ]] || ! grep -Fq 'PDH-implement-change' "$log" || ! grep -Fq '製品の差分' "$log"; then
        cat "$log"
        echo "Expected $test to fail at PDH-implement-change on $agreed" >&2
        exit 1
    fi
    printf 'Expected failure on %s: %s\n' "${agreed:0:8}" "$test"
done

# AC 2: coverage of a ticket in the old work/ layout follows the prose documents too (the counterexample of review-1).
legacy=test_pdh_coverage.CoverageTest.test_legacy_prose_only_ticket_requires_fresh_coverage
log="$scratch/${legacy##*.}.agreed.log"
rc=0
gate_tests "$scratch/gate-agreed" "$legacy" > "$log" 2>&1 || rc=$?
if [[ $rc == 0 ]] || ! grep -Fq 'FAIL: test_legacy_prose_only_ticket_requires_fresh_coverage' "$log"; then
    cat "$log"
    echo "Expected $legacy to fail on $agreed" >&2
    exit 1
fi
printf 'Expected failure on %s: %s\n' "${agreed:0:8}" "$legacy"

# AC 1-7: the new tests and the unchanged guards pass on the candidate.
gate_tests "$scratch/gate-candidate" \
    test_pdh_status.NextTest.test_prose_only_ticket_reaches_verification \
    test_pdh_status.NextTest.test_prose_only_ticket_refreshes_records_and_reaches_close \
    test_pdh_status.NextTest.test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate \
    "$legacy" \
    test_pdh_status.StatusTest.test_evidence_still_depends_on_existing_ticket_tests_and_product \
    test_pdh_status.StatusTest.test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval \
    test_pdh_coverage.CoverageTest.test_binding_and_verifying_keep_results_after_ticket_metadata_changes \
    test_pdh_status.StatusTest.test_ticket_deliverable_changes_invalidate_bound_coverage \
    test_pdh_status.NextTest.test_ticket_deliverables_reach_verification \
    test_pdh_status.NextTest.test_ticket_deliverables_follow_review_and_close \
    test_pdh_status.StatusTest.test_no_product_change_since_the_agreement \
    test_pdh_status.SkillTest.test_skill_describes_parallel_readers_and_suite

# AC 4, 5 and 7: the guard tests are unchanged since the agreement.
python3 - "$agreed" <<'PY'
import ast, subprocess, sys
agreed = sys.argv[1]
guards = {
    "tests/gate/test_pdh_status.py": ["test_evidence_still_depends_on_existing_ticket_tests_and_product",
                                      "test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval",
                                      "test_ticket_deliverable_changes_invalidate_bound_coverage",
                                      "test_ticket_deliverables_reach_verification",
                                      "test_ticket_deliverables_follow_review_and_close",
                                      "test_no_product_change_since_the_agreement",
                                      "test_skill_describes_parallel_readers_and_suite"],
    "tests/gate/test_pdh_coverage.py": ["test_binding_and_verifying_keep_results_after_ticket_metadata_changes"],
}

def bodies(source):
    return {node.name: ast.dump(node) for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)}

for path, names in guards.items():
    before = bodies(subprocess.run(["git", "show", f"{agreed}:{path}"], check=True, capture_output=True, text=True).stdout)
    after = bodies(open(path, encoding="utf-8").read())
    for name in names:
        if before[name] != after[name]:
            sys.exit(f"{path}: {name} changed since {agreed}")
        print(f"Unchanged since {agreed[:8]}: {name}")
PY
echo "issue 248 ticket checks passed"
