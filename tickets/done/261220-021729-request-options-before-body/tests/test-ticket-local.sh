#!/usr/bin/env bash
# Ticket test for GitHub issue 262 (AC1, AC2): run `pdh.py request` in many argument orders with the
# version before the change and the candidate, on Python 3.14 (this machine) and on 3.11.18, 3.12.3,
# 3.12.6 and 3.13.0 (docker), then compare them with tests/compare.py.
#
# Usage: tests/test-ticket-local.sh [<out-dir>]   (default: the ticket's tmp/orders-<HEAD>)
# Needs docker and the images below. Containers are named pdh262-tt-* and are left in place.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
ticket=$(dirname "$here")
cd "$(git -C "$here" rev-parse --show-toplevel)"

OLD=9bce801b61508aa9574bfcac5d7cbfb05cfd3ee4
NEW=$(git rev-parse HEAD)
out=${1:-$ticket/tmp/orders-${NEW:0:12}}
mkdir -p "$out"
images=(pdh262-py311:local pdh103-ubuntu:local pdh262-py3126:local pdh262-py3130:local)

# Without claude and codex on PATH, as the suite runs.
P=$(printf %s "$PATH" | tr : '\n' | while read -r d; do [ -e "$d/claude" ] || [ -e "$d/codex" ] || printf '%s:' "$d"; done)
P=${P%:}

stamp=$(date +%H%M%S)
for version in old new; do
    sha=$OLD; [[ $version == new ]] && sha=$NEW
    mkdir -p "$out/$version"
    git archive "$sha" | tar -x -C "$out/$version"
    mkdir -p "$out/work-$version-local"
    PATH=$P python3 "$here/orders.py" "$out/$version" "$out/work-$version-local" > "$out/run-$version-local.json"
    for image in "${images[@]}"; do
        tag=${image%%:*}
        docker run --name "pdh262-tt-$tag-$version-$stamp" -v "$out/$version:/tree:ro" -v "$here:/t:ro" "$image" \
            bash -c 'mkdir -p /tmp/w && python3 /t/orders.py /tree /tmp/w' > "$out/run-$version-$tag.json"
    done
done
mkdir -p "$out/by-python"
for run in "$out"/run-*.json; do
    version=$(basename "$run" | cut -d- -f2)
    python=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["python"])' "$run")
    cp "$run" "$out/by-python/$version-$python.json"
done
echo "old=$OLD new=$NEW out=$out"
python3 "$here/compare.py" "$out/by-python"
