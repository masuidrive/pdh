#!/usr/bin/env bash
# Run the release's shared workflow, installer, and installed GitHub bot contracts.
set -euo pipefail
cd "$(dirname "$0")/.."

# scripts/test-all.sh has already used this flag for the outer run.
# Nested suites exercise their own cache behavior.
unset PDH_SUITE_RERUN

suite_root=$(mktemp -d)
finish_suite() {
    local status=$?
    if [[ -s $suite_root/cli-calls ]]; then
        cat "$suite_root/cli-calls" >&2
        status=1
    fi
    rm -rf -- "$suite_root" || status=1
    if [[ $status == 0 && $suite_complete == 1 ]]; then
        echo 'test-all: all checks passed'
    fi
    exit "$status"
}
suite_complete=0
trap finish_suite EXIT

mkdir "$suite_root/cli-bin"
cat > "$suite_root/cli-bin/claude" <<'SH'
#!/bin/bash
printf -v call 'test-all: unexpected %s invocation cwd=%q args=' "${0##*/}" "$PWD"
for argument; do
    printf -v quoted ' %q' "$argument"
    call+=$quoted
done
printf '%s\n' "$call" >> "${0%/*}/../cli-calls"
printf '%s\n' "$call" >&2
exit 1
SH
cp "$suite_root/cli-bin/claude" "$suite_root/cli-bin/codex"
chmod +x "$suite_root/cli-bin/claude" "$suite_root/cli-bin/codex"

# The path override is for testing the /etc/gitconfig condition without editing /etc.
git_path_prefix=
if [[ $(uname -s) == Darwin && $(command -v git) == /usr/bin/git &&
      ! -e ${PDH_TEST_ETC_GITCONFIG:-/etc/gitconfig} &&
      -z ${GIT_EXEC_PATH+x} && -z ${GIT_TEMPLATE_DIR+x} && -z ${GIT_CONFIG_SYSTEM+x} ]] &&
   real_git=$(xcrun --find git) && [[ -f $real_git && -x $real_git ]] &&
   # Git exits 1 with no output when the key is absent. An empty value still counts as configured.
   { template_dir=$(/usr/bin/git config --get init.templateDir); [[ $? == 1 && -z $template_dir ]]; }; then
    mkdir "$suite_root/git-bin"
    ln -s "$real_git" "$suite_root/git-bin/git"
    # Git resolves its support files relative to the link when launched this way.
    git_support=${real_git%/*/*}/share/git-core
    GIT_EXEC_PATH=$("$real_git" --exec-path)
    export GIT_EXEC_PATH
    export GIT_TEMPLATE_DIR="$git_support/templates" GIT_CONFIG_SYSTEM="$git_support/gitconfig"
    git_path_prefix="$suite_root/git-bin:"
fi
export PATH="${git_path_prefix}$suite_root/cli-bin:$PATH"

python3 -B -c 'from pathlib import Path; from install import check_suite_commands; check_suite_commands(Path("."))'
# Every test runs the ticket.sh that PDH ships (integration/ticket.sh), the one the installer puts in products,
# unless PDH_TICKET_SH already names another file.
PDH_TICKET_SH=$(bash tools/ticket-sh.sh)
export PDH_TICKET_SH
# Readers and implementers run this suite inside a worker, which carries PDH_WORKER; run it so here too,
# so that a test that leans on the variable being absent fails here and not only inside a worker.
export PDH_WORKER=test-all
bash tools/test-shared-gate.sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
bash tools/fast-checks.sh
FORCE_COLOR=3 bash tools/fast-checks.sh
python3 tools/check-links.py
bash tools/check-github-bot.sh
bash tools/test-bot-attachments.sh
bash tools/test-distributed-scripts.sh
bash tests/spawn-worker/test-spawn-worker-resume.sh
bash tools/check-shell-syntax.sh
suite_complete=1
