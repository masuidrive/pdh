#!/usr/bin/env bash
# Replace the ticket.sh that PDH ships with ticket.sh of an upstream commit, and record that commit.
# Usage: bash tools/update-ticket-sh.sh [commit]  (a commit, tag, or branch of masuidrive/ticket.sh; default main)
# It only rewrites integration/ticket.sh and integration/ticket.sh.upstream and commits nothing:
# run bash scripts/test-all.sh, then commit both files.
set -euo pipefail
repository=masuidrive/ticket.sh
if (($# > 1)); then
  echo 'usage: bash tools/update-ticket-sh.sh [commit]' >&2
  exit 2
fi
ref=${1:-main}
integration=$(cd "$(dirname "$0")/../integration" && pwd)
commit=$(curl -fsSL -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$repository/commits/$ref")
if [[ ! $commit =~ ^[0-9a-f]{40}$ ]]; then
  echo "update-ticket-sh: $ref did not name a commit of $repository" >&2
  exit 1
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
curl -fsSL "https://raw.githubusercontent.com/$repository/$commit/ticket.sh" -o "$work/ticket.sh"
# The installer applies the same test to a ticket.sh it is handed.
if [[ $(head -c 2 "$work/ticket.sh") != '#!' ]] || ! grep -q '^cmd_close() {' "$work/ticket.sh"; then
  echo "update-ticket-sh: ticket.sh of $repository@$commit is not the script PDH runs" >&2
  exit 1
fi
chmod 755 "$work/ticket.sh"
sha256=$(python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$work/ticket.sh")
cat > "$work/ticket.sh.upstream" <<EOF
# integration/ticket.sh is ticket.sh of this upstream commit, unchanged.
# tools/update-ticket-sh.sh rewrites both files; run scripts/test-all.sh before committing them.
repository: $repository
commit: $commit
sha256: $sha256
EOF
mv "$work/ticket.sh" "$integration/ticket.sh"
mv "$work/ticket.sh.upstream" "$integration/ticket.sh.upstream"
echo "integration/ticket.sh: $repository@$commit"
echo 'Run bash scripts/test-all.sh, then commit integration/ticket.sh and integration/ticket.sh.upstream.'
