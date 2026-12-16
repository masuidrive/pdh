#!/usr/bin/env bash
# Run the worker wait test in a disposable copy of its consuming layout.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
target=$(mktemp -d)
trap 'rm -rf "$target"' EXIT
mkdir -p "$target/pdh/scripts"
cp "$root/scripts/spawn-worker.sh" "$target/pdh/scripts/"
cd "$target"
PDH_TEST_ROOT="$target" bash "$root/tests/scripts/spawn_worker_wait_test.sh"
