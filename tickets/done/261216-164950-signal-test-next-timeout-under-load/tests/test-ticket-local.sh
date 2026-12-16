#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
before=1f351b41
after=$(git rev-parse HEAD)
test_file=tests/gate/test_pdh_status.py
ticket_sh=$(bash tools/ticket-sh.sh)
real_git=$(command -v git)

mkdir -p "$ticket_dir/tmp"
trial_dir=$(mktemp -d "$ticket_dir/tmp/signal-next.XXXXXX")

# Stage the same files in the same layout as tools/test-shared-gate.sh.
stage_gate() {
    local root=$1 revision=$2
    mkdir -p "$root/pdh" "$root/tickets" "$root/tests/gate" "$root/scripts"
    cp -R integration/. "$root/"
    cp "$ticket_sh" "$root/ticket.sh"
    cp -R scripts checks skills "$root/pdh/"
    cp tests/gate/test_pdh*.py "$root/tests/gate/"
    ln -s current-ticket "$root/current_ticket"
    printf '/tmp/\n' > "$root/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$root/tickets/.gitignore"
    git show "$revision:$test_file" > "$root/$test_file"
}
stage_gate "$trial_dir/before" "$before"
stage_gate "$trial_dir/after" "$after"

mkdir "$trial_dir/bin"
cat > "$trial_dir/bin/git" <<'SH'
#!/bin/bash
/bin/sleep 0.4
exec "$PDH_SIGNAL_TEST_REAL_GIT" "$@"
SH
chmod +x "$trial_dir/bin/git"

filtered_path="$trial_dir/bin"
IFS=: read -r -a path_dirs <<< "$PATH"
for directory in "${path_dirs[@]}"; do
    [[ -n $directory && ! -e $directory/claude && ! -e $directory/codex ]] || continue
    filtered_path="$filtered_path:$directory"
done
export PDH_SIGNAL_TEST_REAL_GIT="$real_git"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

run_trials() {
    local version test_name attempt started rc output outcome expected failed=0
    local test_names=(
        test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them
        test_suite_worker_starts_with_default_int_and_quit
    )
    printf 'before=%s after=%s git_delay=0.4s\n' "$before" "$after"
    for version in before after; do
        expected=pass
        if [[ $version == before ]]; then
            expected=next-timeout
        fi
        for test_name in "${test_names[@]}"; do
            for attempt in 1 2 3; do
                started=$SECONDS
                rc=0
                output=$(cd "$trial_dir/$version" &&
                    PATH="$filtered_path" PYTHONPATH=tests/gate NO_COLOR=1 python3 -B -m unittest \
                        "test_pdh_status.NextTest.$test_name" 2>&1) || rc=$?

                outcome=unexpected
                if [[ $rc == 0 ]] && grep -qx 'OK' <<< "$output" &&
                    grep -q '^Ran 1 test in ' <<< "$output"; then
                    outcome=pass
                elif [[ $rc == 1 ]] &&
                    grep -qxF '    started = self.run_with_signal_dispositions(' <<< "$output" &&
                    grep -qE "^subprocess\.TimeoutExpired: .*pdh/scripts/pdh\.py.*'next'.*timed out after 15 seconds$" <<< "$output"; then
                    outcome=next-timeout
                fi

                printf '%s NextTest.%s run=%d elapsed=%ss result=%s exit=%d\n' \
                    "$version" "$test_name" "$attempt" "$((SECONDS - started))" "$outcome" "$rc"
                if [[ $outcome == next-timeout ]]; then
                    printf '  TimeoutExpired (15s) at started = self.run_with_signal_dispositions(\n'
                elif [[ $outcome == unexpected ]]; then
                    # Record traceback locations without machine-specific paths or exception arguments.
                    sed -nE 's|^  File "([^"]*/)?([^/"]+)", line ([0-9]+), in (.+)$|  \2:\3 in \4|p' <<< "$output"
                    sed -nE '/^(OK|FAILED)( \([a-z]+=[0-9]+\))?$/p' <<< "$output"
                fi
                if [[ $outcome != "$expected" ]]; then
                    printf '  expected=%s\n' "$expected"
                    failed=1
                fi
            done
        done
    done
    return "$failed"
}

printf 'results=%s/results.log\n' "${trial_dir#"$PWD"/}"
run_trials | tee "$trial_dir/results.log"
