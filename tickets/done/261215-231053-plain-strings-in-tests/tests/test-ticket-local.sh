#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
scratch=tickets/261215-231053-plain-strings-in-tests/tmp
mkdir -p "$scratch"
run=$(mktemp -d "$scratch/plain-strings.XXXXXX")
run="$PWD/$run"

P=$(printf %s "$PATH" | tr : '\n' | while IFS= read -r d || [[ -n "$d" ]]; do
    [[ -z "$d" || -e "$d/claude" || -e "$d/codex" ]] || printf '%s:' "$d"
done)
export PATH="${P%:}"
export TMPDIR="$run"

stop_test=tests.test_stop_hook.StopHookTest.test_constraint_removed_stop_hook_switch_is_ignored
approval_test=test_pdh_status.StatusTest.test_approval_line_without_a_revision_does_not_lead_to_close

fail() {
    printf 'fail: %s\n' "$1" >&2
    if [[ $# -gt 1 ]]; then
        cat "$2" >&2
    fi
    exit 1
}

prepare_approval() (
    cd "$1"
    gate="$PWD/gate"
    mkdir -p "$gate/pdh" "$gate/tickets" "$gate/tests/gate" "$gate/scripts"
    cp -R integration/. "$gate/"
    ticket_sh=$(bash tools/ticket-sh.sh)
    cp "$ticket_sh" "$gate/ticket.sh"
    cp -R scripts checks skills "$gate/pdh/"
    cp tests/gate/test_pdh*.py "$gate/tests/gate/"
    ln -s current-ticket "$gate/current_ticket"
    printf '/tmp/\n' > "$gate/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$gate/tickets/.gitignore"
)

require_result() {
    local label=$1 log=$2 status=$3 failures=$4
    if [[ "$failures" == 0 ]]; then
        if [[ "$status" != 0 ]] || ! grep -Fxq 'OK' "$log"; then
            fail "$label: expected OK (exit $status)" "$log"
        fi
    elif [[ "$status" != 1 ]] || ! grep -Fxq "FAILED (failures=$failures)" "$log"; then
        fail "$label: expected $failures unittest failures (exit $status)" "$log"
    fi
}

has_failure() {
    local log=$1 test=$2 suffix=${3:-}
    # unittest versions differ on whether the parenthesized name includes the method.
    grep -Fxq -e "FAIL: ${test##*.} ($test)$suffix" \
        -e "FAIL: ${test##*.} (${test%.*})$suffix" "$log"
}

head=$(git rev-parse HEAD)
# The comparison with the old scripts runs on the fixed base d939965c: main changes scripts/ over
# time, and the old pdh_status.py does not run with a newer pdh.py. "head-replaced" is d939965c
# with this ticket's changes to the two tests applied (AC 3 as rewritten after Q3).
ticket_patch="$run/ticket-tests.patch"
git diff "$(git merge-base main HEAD)" HEAD -- tests/test_stop_hook.py tests/gate/test_pdh_status.py > "$ticket_patch"
[[ -s "$ticket_patch" ]] || fail "no change to the two tests between the merge base and HEAD"
for version in head before; do
    for variant in original replaced; do
        revision=d939965c
        if [[ "$version" == head && "$variant" == original ]]; then
            revision=$head
        fi
        copy="$run/$version-$variant"
        mkdir "$copy"
        git archive "$revision" | tar -xf - -C "$copy"
        if [[ "$version" == head && "$variant" == replaced ]]; then
            (cd "$copy" && patch -p1 -s < "$ticket_patch") || fail "the ticket's test changes do not apply to d939965c"
        fi
        if [[ "$variant" == replaced ]]; then
            for path in scripts/pdh-stop-hook.py scripts/pdh_status.py; do
                git show "66c5d88e:$path" > "$copy/$path"
            done
        fi

        stop_log="$copy/stop.log"
        approval_log="$copy/approval.log"
        stop_status=0
        (cd "$copy" && env -u OPENAI_API_KEY python3 -B -m unittest "$stop_test") > "$stop_log" 2>&1 || stop_status=$?
        prepare_approval "$copy"
        approval_status=0
        (
            cd "$copy/gate" || exit
            export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
            export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
            PYTHONPATH=tests/gate env -u OPENAI_API_KEY python3 -B -m unittest "$approval_test"
        ) > "$approval_log" 2>&1 || approval_status=$?

        if [[ "$variant" == original ]]; then
            require_result "$version Stop hook" "$stop_log" "$stop_status" 0
            require_result "$version approval" "$approval_log" "$approval_status" 0
            continue
        fi

        require_result "$version replaced Stop hook" "$stop_log" "$stop_status" 3
        require_result "$version replaced approval" "$approval_log" "$approval_status" 1
        for waiting in human agent worker; do
            if ! has_failure "$stop_log" "$stop_test" " (waiting='$waiting')"; then
                fail "$version replaced Stop hook: expected a failure for waiting='$waiting'" "$stop_log"
            fi
        done
        if ! has_failure "$approval_log" "$approval_test" ||
           ! grep -Fq "AssertionError: '完全な commit SHA であること（今の値: pr-merge）' not found" "$approval_log"; then
            fail "$version replaced approval: expected the missing SHA diagnostic for pr-merge" "$approval_log"
        fi
    done
done

for test in stop approval; do
    for version in head before; do
        log="$run/$version-replaced/$test.log"
        grep -E '^(FAIL|AssertionError):' "$log" | LC_ALL=C sort -u > "$log.failures"
    done
    if ! diff -u "$run/before-replaced/$test.log.failures" "$run/head-replaced/$test.log.failures"; then
        fail "$test: failure lines differ between d939965c with and without the ticket test changes, with replaced scripts"
    fi
done

printf 'ok: both tests pass on HEAD and d939965c; with the 66c5d88e scripts, d939965c plus the ticket test changes fails like d939965c\n'
