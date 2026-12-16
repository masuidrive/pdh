#!/bin/bash
# Usage: test-ticket-local.sh [--linux] [revision (default: HEAD)]
set -euo pipefail

require_no_cli() {
    local cli
    for cli in claude codex; do
        if command -v "$cli" >/dev/null; then
            echo "Refusing to run: $cli is already on PATH" >&2
            exit 2
        fi
    done
}

run_probe() {
    local platform=$1 revision=$2
    export PATH=/usr/bin:/bin:/usr/sbin:/sbin
    require_no_cli
    command -v python3 >/dev/null || { echo 'python3 is required' >&2; return 2; }
    mkdir home bin
    cat > bin/claude <<'PY'
#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess

capture = Path(os.environ["PDH_PROBE_OUTPUT"])
capture.with_suffix(".env").write_text(
    "".join(f"{name}={value}\n" for name, value in sorted(os.environ.items()))
)
result = subprocess.run(
    ["bash", "-c", 'printf "%s\\n" "$-"; printf "%s\\n" "$PDH_PROBE_UNDEFINED"'],
    capture_output=True,
    text=True,
)
capture.with_suffix(".json").write_text(json.dumps({
    "stdout": result.stdout,
    "stderr": result.stderr,
    "rc": result.returncode,
}))
PY
    chmod +x bin/claude

    local base=braceexpand:hashall:interactive-comments
    local scenario options version out
    local -a clean_env
    echo "Revision $revision ($platform)"
    for scenario in unset comments pipefail pipefail-monitor nounset; do
        clean_env=("PATH=$PWD/bin:$PATH" "HOME=$PWD/home" "PDH_PROBE_OUTPUT=$PWD/capture")
        case $scenario in
            unset) options= ;;
            comments) options=$base ;;
            pipefail) options=$base:pipefail ;;
            pipefail-monitor) options=$base:pipefail:monitor ;;
            nounset) options=$base:nounset ;;
        esac
        if [[ -n $options ]]; then clean_env+=("SHELLOPTS=$options"); fi

        for version in before after; do
            out="$PWD/$scenario-$version"
            if ! env -i "${clean_env[@]}" bash "$version/scripts/spawn-worker.sh" "$out" -- claude >/dev/null ||
               ! bash "$version/scripts/spawn-worker.sh" --wait "$out" 10 >/dev/null ||
               [[ $(cat "$out/rc.txt") != 0 || ! -f capture.env || ! -f capture.json ]]; then
                echo "Probe worker failed: $version $scenario" >&2
                if [[ -f $out/stderr.txt ]]; then cat "$out/stderr.txt" >&2; fi
                return 1
            fi
            mv capture.env "$out/cli.env"
            mv capture.json "$out/bash.json"
        done
    done

    python3 - <<'PY'
import json
from pathlib import Path
import sys

failed = False
for scenario in ("unset", "comments", "pipefail", "pipefail-monitor", "nounset"):
    environments = {}
    results = {}
    for version in ("before", "after"):
        directory = Path(f"{scenario}-{version}")
        environments[version] = dict(
            line.split("=", 1) for line in (directory / "cli.env").read_text().splitlines()
        )
        results[version] = json.loads((directory / "bash.json").read_text())

    before, after = environments["before"], environments["after"]
    expected = before.copy()
    errors = []
    if scenario == "unset":
        if "SHELLOPTS" in before or "SHELLOPTS" in after:
            errors.append("expected SHELLOPTS to be absent from both versions")
    else:
        words = before.get("SHELLOPTS", "").split(":")
        if words.count("nounset") == 1:
            words.remove("nounset")
            expected["SHELLOPTS"] = ":".join(words)
        else:
            errors.append("expected one nounset word in the baseline SHELLOPTS")

    changed = sorted(name for name in before.keys() | after.keys()
                     if before.get(name) != after.get(name))
    if before == after:
        summary = "identical"
    elif after == expected and changed == ["SHELLOPTS"]:
        summary = "SHELLOPTS lost nounset only"
    else:
        summary = f"unexpected changes to {', '.join(changed)}"
    if after != expected:
        errors.append("CLI environment differs from the expected environment")

    for version, result in results.items():
        flags = result["stdout"].partition("\n")[0]
        rc = result["rc"]
        print(f"{version} {scenario} $-={flags or '<missing>'} rc={rc} diff={summary}")
        if version == "after" and scenario != "unset" and (not flags or "u" in flags or rc != 0):
            errors.append("expected the fixed bash to read an undefined variable successfully")
        if version == "before" and scenario in ("comments", "pipefail") and ("u" not in flags or rc == 0):
            errors.append("expected the baseline bash to fail on an undefined variable with nounset")
        if scenario == "pipefail-monitor":
            words = environments[version].get("SHELLOPTS", "").split(":")
            if "pipefail" not in words or "monitor" in words:
                errors.append(f"expected {version} SHELLOPTS to contain pipefail and omit monitor")
    for error in errors:
        print(f"FAIL {scenario}: {error}", file=sys.stderr)
    failed |= bool(errors)

sys.exit(int(failed))
PY
}

if [[ ${1:-} == --run ]]; then
    run_probe "$2" "$3"
    exit
fi
require_no_cli

platform=macos
if [[ ${1:-} == --linux ]]; then
    platform=linux
    shift
fi
if [[ $# -gt 1 || ( $platform == macos && $(uname -s) != Darwin ) ]]; then
    echo "Usage: $0 [--linux] [revision (default: HEAD)]" >&2
    exit 2
fi
if [[ $platform == linux ]]; then docker=$(command -v docker); fi
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
require_no_cli

script="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
cd "$(git -C "$(dirname "$script")" rev-parse --show-toplevel)"
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
baseline=15de5d8534f8f104c19027e6b29d921535095e47
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
scratch=$(cd "$scratch" && pwd -P)
mkdir "$scratch/before" "$scratch/after"
git archive "$baseline" scripts/spawn-worker.sh | tar -xf - -C "$scratch/before"
git archive "$revision" scripts/spawn-worker.sh | tar -xf - -C "$scratch/after"
cp "$script" "$scratch/run-probe.sh"

if [[ $platform == linux ]]; then
    COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C "$scratch" . |
        "$docker" run --rm -i --pull never --network none --user 65534:65534 \
            --entrypoint /bin/bash pdh144-ubuntu-py:local -c '
                set -eu
                cd "$(mktemp -d /tmp/worker-nounset.XXXXXX)"
                tar -xf -
                exec env -i /bin/bash run-probe.sh --run linux "$1"
            ' bash "$revision"
else
    cd "$scratch"
    /usr/bin/env -i /bin/bash run-probe.sh --run macos "$revision"
fi
