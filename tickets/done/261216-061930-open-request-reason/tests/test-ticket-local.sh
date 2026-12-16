#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
revision=${1:-}

# 外部の CLI を除き、試験の fixture が用意する CLI だけを使う。
IFS=: read -r -a entries <<< "$PATH"
clean_path=
for entry in "${entries[@]}"; do
    entry=$(cd "${entry:-.}" 2>/dev/null && pwd -P) || continue
    if [[ ! -x "$entry/claude" && ! -x "$entry/codex" ]]; then
        clean_path="${clean_path:+$clean_path:}$entry"
    fi
done
export PATH="${clean_path:?claude と codex を除くと PATH が空になる}"

mkdir -p "$here/../tmp"
stage=$(mktemp -d "$here/../tmp/open-request-reason.XXXXXXXX")
ticket_sh=$(cd "$repo" && bash tools/ticket-sh.sh)
mkdir -p "$stage"/{pdh,tickets,tests/gate,scripts}
cp -R "$repo/integration/." "$stage/"
cp "$ticket_sh" "$stage/ticket.sh"
cp -R "$repo/checks" "$repo/skills" "$stage/pdh/"
if [[ -n "$revision" ]]; then
    git -C "$repo" archive "$revision" scripts | tar -x -C "$stage/pdh"
else
    cp -R "$repo/scripts" "$stage/pdh/"
fi
cp "$repo"/tests/gate/test_pdh*.py "$stage/tests/gate/"
ln -s current-ticket "$stage/current_ticket"
printf '/tmp/\n' > "$stage/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$stage/tickets/.gitignore"

# issue の CLI 操作と照合は gate の試験と共有する。
cd "$stage"
export PYTHONPATH="$stage/tests/gate"
python3 -B -m unittest -v test_pdh_status.NextTest.test_open_request_after_failed_suite_at_counterexample
