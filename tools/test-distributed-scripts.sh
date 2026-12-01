#!/usr/bin/env bash
# Run the installed bot contracts in a disposable copy of its consuming layout.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
target=$(mktemp -d)
trap 'rm -rf "$target"' EXIT
cp -R "$root/github-bot/.github" "$target/.github"
cp "$root/github-bot/"{pdh-hooks.sh,_pdh.md} "$target/.github/coding-bot/"
cp "$(bash "$root/tools/ticket-sh.sh")" "$target/ticket.sh"
mkdir -p "$target/tests" "$target/pdh/scripts"
cp "$root/scripts/spawn-worker.sh" "$target/pdh/scripts/"
cp -R "$root/tests/scripts" "$target/tests/"
export PDH_TEST_ROOT="$target" PYTHONDONTWRITEBYTECODE=1
for test in "$target/tests/scripts/"*_test.sh; do
  (cd "$target" && bash "$test")
done
