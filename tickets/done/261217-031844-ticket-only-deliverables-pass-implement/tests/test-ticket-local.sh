#!/usr/bin/env bash
set -euo pipefail

if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "Run with claude and codex off PATH." >&2
    exit 1
fi

ticket=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git rev-parse --show-toplevel)
cd "$repo"
mkdir -p "$ticket/tmp"
scratch=$(mktemp -d "$ticket/tmp/issue-247.XXXXXX")
agreed=573f1a30
audit=261216-160931-rule-reason-audit
main=$(git rev-parse refs/heads/main)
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
    PYTHONPATH=tests/gate python3 -B -m unittest -v "$@" 2>&1 |
        python3 -u -c 'import sys
for line in sys.stdin:
    print(line.replace(sys.argv[1] + "/", ""), end="")' "$repo"
)

expect_old_failure() {
    local test=$1 reason=$2 log
    log="$scratch/${test##*.}.old.log"
    local rc=0
    gate_tests "$scratch/gate-agreed" "$test" > "$log" 2>&1 || rc=$?
    if [[ $rc != 1 ]] || ! grep -Fxq 'FAILED (failures=1)' "$log" || ! grep -Fq -- "$reason" "$log"; then
        cat "$log"
        return 1
    fi
    printf 'Expected failure on %s: %s\n' "$agreed" "$test"
    grep -F -- "$reason" "$log"
}

audit_status() {
    local version=$1 step=$2 clone="$scratch/audit-$1" log="$scratch/audit-$1.log"
    git clone -q --branch "features/$audit" -- "$repo" "$clone"
    git -C "$clone" branch main "$main"
    mkdir -p "$clone/tmp"
    if [[ $version == agreed ]]; then
        copy_agreed "$clone/tmp" scripts
    else
        cp -R scripts "$clone/tmp/"
    fi
    local rc=0
    (cd "$clone" && python3 -B tmp/scripts/pdh.py status --ticket-dir "tickets/$audit") > "$log" 2>&1 || rc=$?
    if [[ $rc != 0 ]] || ! head -n 1 "$log" | grep -F "step=$step "; then
        cat "$log"
        return 1
    fi
    if [[ $version == agreed ]]; then
        grep -E '^missing: .*製品の差分$' "$log"
    fi
}

run_checks() {
    local status=test_pdh_status.StatusTest next=test_pdh_status.NextTest
    local verification="$next.test_ticket_deliverables_reach_verification"
    local review="$next.test_ticket_deliverables_follow_review_and_close"
    local coverage="$status.test_ticket_deliverable_changes_invalidate_bound_coverage"
    stage_gate "$scratch/gate-agreed" agreed
    stage_gate "$scratch/gate-candidate" candidate

    expect_old_failure "$verification" '製品の差分'
    expect_old_failure "$review" '製品の差分'
    expect_old_failure "$coverage" 'AssertionError: 0 != 1'
    gate_tests "$scratch/gate-candidate" "$verification" "$review" "$coverage" \
        "$next.test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate" \
        "$status.test_no_product_change_since_the_agreement" \
        "$status.test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval" \
        test_pdh_coverage.CoverageTest.test_binding_and_verifying_keep_results_after_ticket_metadata_changes \
        test_pdh_status.SkillTest.test_skill_describes_parallel_readers_and_suite

    audit_status agreed PDH-implement-change
    audit_status candidate PDH-verify-behavior
}

run_checks 2>&1 | tee "$scratch/results.log"
