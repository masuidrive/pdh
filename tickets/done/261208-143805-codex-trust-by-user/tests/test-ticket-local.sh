#!/usr/bin/env bash
# このチケットだけの試験: issue 168 を取り込んだ版で、1行目の note と .codex/hooks.json の note が合わせた出力で
# それぞれの AC のとおりに出ること（test_merged_notes.py）と、UTF-8 でないロケールの利用者の入口（locale-repro.sh）。
# codex を PATH から外し、OPENAI_API_KEY を外して回す。JUnit XML と写しはチケットの tmp/ の下に残す（Git の無視対象）。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$here/../tmp"
path=$(printf '%s' "$PATH" | tr ':' '\n' | while read -r d; do [ -x "$d/codex" ] || printf '%s\n' "$d"; done | paste -sd: -)
cd "$repo"
env -u OPENAI_API_KEY PATH="$path" python3 -B "$here/junit.py" "$here/../tmp/test-ticket-local.xml" "$here/test_merged_notes.py"
out=$(bash "$here/locale-repro.sh")
printf '%s\n' "$out"
[ "$(printf '%s\n' "$out" | grep -c '^== install.py .*: rc=0$')" -eq 3 ]
[ "$(printf '%s\n' "$out" | grep -c '^note	\.codex/hooks\.json:')" -eq 2 ]
