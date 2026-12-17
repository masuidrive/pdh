#!/usr/bin/env bash
# GitHub issue 232: the Stop hook does not read a JavaScript << in Codex exec code as a here-document.
set -euo pipefail

if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "Run with claude and codex off PATH." >&2
    exit 1
fi

ticket=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git rev-parse --show-toplevel)
cd "$repo"
mkdir -p "$ticket/tmp"
scratch=$(mktemp -d "$ticket/tmp/issue-232.XXXXXX")
agreed=57e0126a7d5d338fc21399fb41cdf28f8e83afd1
new_tests=(test_stop_hook.CheckoutScopeTest.test_codex_exec_ticket_commands_after_js_shift_text
           test_stop_hook.CheckoutScopeTest.test_codex_exec_ticket_status_after_regexp_with_quote
           test_stop_hook.CheckoutScopeTest.test_codex_exec_ticket_status_after_same_line_regexp_and_shift
           test_stop_hook.CheckoutScopeTest.test_codex_exec_template_heredoc_resumes_after_standalone_delimiter)

# Two copies of the committed tree: the candidate, and the same tree with the agreed hook.
stage() {
    mkdir -p "$1"
    git archive HEAD | tar -x -C "$1"
}
stage "$scratch/candidate"
stage "$scratch/agreed"
git show "$agreed:scripts/pdh-stop-hook.py" > "$scratch/agreed/scripts/pdh-stop-hook.py"

run_tests() (
    cd "$1"
    shift
    PYTHONPATH=tests:scripts python3 -B -m unittest -v "$@" 2>&1
)

# AC 1: the shift tests fail on the agreed hook, which passes the stop without examining X.
for test in "${new_tests[@]:0:3}"; do
    name=${test##*.}
    log="$scratch/agreed-$name.log"
    rc=0
    run_tests "$scratch/agreed" "$test" > "$log" 2>&1 || rc=$?
    if [[ $rc == 0 ]] || ! grep -Fq "FAIL: $name" "$log"; then
        cat "$log"
        echo "Expected $test to fail on $agreed" >&2
        exit 1
    fi
    printf 'Expected failure on %s: %s (%s failed subtests)\n' "${agreed:0:8}" "$name" "$(grep -c "FAIL: $name" "$log")"
done

# AC 2: the template here-document keeps today's reading on both hooks.
run_tests "$scratch/agreed" "${new_tests[3]}"

# AC 1-3: the candidate passes the new tests and every Stop hook test.
run_tests "$scratch/candidate" test_stop_hook

# AC 3: this ticket leaves the existing test functions unchanged. Compare with the base the branch
# merged last, so that changes merged from main are not counted as this ticket's.
python3 - "$(git merge-base HEAD main)" <<'PY'
import ast, subprocess, sys
base = sys.argv[1]
path = "tests/test_stop_hook.py"

def bodies(source):
    return {f"{cls.name}.{node.name}": ast.dump(node) for cls in ast.parse(source).body if isinstance(cls, ast.ClassDef)
            for node in cls.body if isinstance(node, ast.FunctionDef)}

before = bodies(subprocess.run(["git", "show", f"{base}:{path}"], check=True, capture_output=True, text=True).stdout)
after = bodies(open(path, encoding="utf-8").read())
changed = sorted(name for name in before if after.get(name) != before[name])
if changed:
    sys.exit(f"{path}: changed since {base}: {changed}")
print(f"Unchanged since {base[:8]}: {len(before)} functions in {path}")
PY
echo "issue 232 ticket checks passed"
