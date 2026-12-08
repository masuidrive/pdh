#!/usr/bin/env bash
# Build the shared-gate layout (as tools/test-shared-gate.sh does) from a PDH source tree into a new directory.
# usage: layout.sh <pdh source tree> <new directory>
set -eu
src=$(cd "$1" && pwd)
dest=$2
mkdir "$dest"
cp -R "$src/integration/." "$dest/"
cp "$(cd "$src" && bash tools/ticket-sh.sh)" "$dest/ticket.sh"
mkdir -p "$dest/pdh" "$dest/tickets" "$dest/tests/gate" "$dest/scripts"
cp -R "$src/scripts" "$src/checks" "$src/skills" "$dest/pdh/"
cp "$src"/tests/gate/test_pdh*.py "$dest/tests/gate/"
ln -sf current-ticket "$dest/current_ticket"
echo '/tmp/' > "$dest/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$dest/tickets/.gitignore"
echo "$dest"
