#!/usr/bin/env bash
# Check tracked and unignored shell scripts from the repository root.
set -euo pipefail
exec python3 -B - <<'PY'
import errno
import os
import subprocess
import sys

listing = subprocess.run(
    ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.sh"],
    stdout=subprocess.PIPE,
)
if listing.returncode:
    sys.exit(listing.returncode)

for script in os.fsdecode(listing.stdout).split("\0")[:-1]:
    try:
        os.lstat(script)
    except OSError as error:
        # Skip absent paths still in the index. Let Bash report other errors.
        if error.errno in (errno.ENOENT, errno.ENOTDIR):
            continue
    result = subprocess.run(["bash", "-n", script])
    if result.returncode:
        sys.exit(result.returncode)
PY
