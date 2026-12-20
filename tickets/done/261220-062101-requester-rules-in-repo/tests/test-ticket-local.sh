#!/usr/bin/env bash
set -euo pipefail

P=$(printf %s "$PATH" | tr : '\n' | while read -r d; do
  [ -e "$d/claude" ] || [ -e "$d/codex" ] || printf '%s:' "$d"
done)
export PATH="${P%:}"
unset PDH_WORKER
export PYTHONDONTWRITEBYTECODE=1

repo=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
base=c23fd38be732ddd462a397fb17ffe71d3012254a
head=$(git -C "$repo" rev-parse HEAD)
scratch=$(mktemp -d)
export TMPDIR="$scratch"

rules=tickets/product-rules.md
stop_reason='ベースのブランチに変更があります'

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

install_pdh() {
  env -u OPENAI_API_KEY python3 "$1/install.py" --target "$2"
}

prepare_product() (
  product=$1
  git init --quiet --bare "$product-origin.git"
  git init --quiet --initial-branch=main "$product"
  cd "$product"
  git config user.name 'PDH Test'
  git config user.email 'test@example.invalid'
  git remote add origin "$product-origin.git"
  git commit --quiet --allow-empty -m 'Initialize product'
  git push --quiet -u origin main
  install_pdh "$scratch/base" "$product"
  # This repo is a disposable fixture. Stage any installed files, including dotfiles.
  git add .
  git commit --quiet -m 'Install baseline PDH'
  git push --quiet
  mkdir -p tickets
  printf '# Product rules\n' > "$rules"
  git add "$rules"
  git commit --quiet -m 'Add product rules' -- "$rules"
  printf '\nKeep this edit during the update.\n' >> "$rules"
)

stop_output() (
  cd "$1"
  python3 -c 'import json, sys
print(json.dumps({
    "session_id": "product-rules-test",
    "cwd": sys.argv[1],
    "hook_event_name": "Stop",
    "stop_hook_active": False,
    "last_assistant_message": "Done.",
}))' "$1" | env -u OPENAI_API_KEY python3 pdh/scripts/pdh-stop-hook.py
)

sha256() {
  python3 -c 'from hashlib import sha256; from pathlib import Path; import sys
print(sha256(Path(sys.argv[1]).read_bytes()).hexdigest())' "$1"
}

git clone --quiet --no-checkout "$repo" "$scratch/base"
git -C "$scratch/base" checkout --quiet --detach "$base"
git clone --quiet --no-checkout "$repo" "$scratch/head"
git -C "$scratch/head" checkout --quiet --detach "$head"
git -C "$scratch/head" ls-files --error-unmatch -- "$rules" >/dev/null

env -u OPENAI_API_KEY python3 - "$scratch/head/$rules" <<'PY'
import os
from pathlib import Path
import sys

content = Path(sys.argv[1]).read_text(encoding="utf-8")
if any(prefix in content for prefix in ("/Users/", "/private/", "/home/", "/tmp/")):
    sys.exit("AC 4: local absolute path found in product rules")
patterns = [line for line in os.environ.get("PDH_PRIVATE_PATTERNS", "").splitlines() if line]
if not patterns:
    print("AC 4: private-pattern check skipped (no PDH_PRIVATE_PATTERNS supplied)")
elif any(pattern in content for pattern in patterns):
    sys.exit("AC 4: private pattern found in product rules")
print("AC 4: product rules passed the supplied checks")
PY

product="$scratch/product"
control="$scratch/control"
prepare_product "$product"
prepare_product "$control"

output=$(stop_output "$product")
[[ "$output" != *"$stop_reason"* ]] || fail 'AC 2: product rules triggered the base branch check'
printf 'Unrelated change\n' > "$control/other.txt"
output=$(stop_output "$control")
[[ "$output" == *"$stop_reason"* ]] || fail 'AC 2: the base branch check missed other.txt'

listing=$(cd "$product" && env -u OPENAI_API_KEY ./ticket.sh list)
[[ "$listing" != *product-rules* ]] || fail 'AC 2: ticket.sh list treated product rules as a ticket'
status_exit=0
status=$(cd "$product" && env -u OPENAI_API_KEY python3 pdh/scripts/pdh.py status) || status_exit=$?
[[ "$status_exit" == 12 && "${status%%$'\n'*}" == 'pdh-status: ticket=none'* ]] ||
  fail 'AC 2: pdh.py status did not report the no-ticket state'

before=$(sha256 "$product/$rules")
install_pdh "$scratch/head" "$product"
after=$(sha256 "$product/$rules")
[[ "$before" == "$after" ]] || fail 'AC 2: reinstall changed the product rules'
for path in pdh/product-rules.md pdh/tickets; do
  [[ ! -e "$product/$path" && ! -L "$product/$path" ]] ||
    fail "AC 2: reinstall added $path"
done
printf 'AC 2: Stop hook and control, ticket listing, status, and reinstall passed\n'
