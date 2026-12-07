#!/usr/bin/env bash
# Reproduce GitHub issue 143 (1): an AC that opens its range with "など" goes to the human's agreement unnoticed.
# Usage: repro-open-ac.sh <pdh source checkout> <commit of the source> <output dir (new)>
set -eu
src=$1 rev=$2 out=$3
mkdir "$out"
cd "$out"
git init -q
git config user.name 'PDH test'; git config user.email 'pdh@example.invalid'; git config commit.gpgsign false
mkdir -p pdh tickets
for d in scripts checks skills; do git -C "$src" archive "$rev" "$d" | tar -x -C pdh; done
printf '/current-ticket\n' > .gitignore
printf '*/tmp/\n' > tickets/.gitignore
printf '# Brief\n\n- 使う人: 製品の人\n' > product-brief.md
mkdir -p docs scripts
printf '# 現在の制約\n' > docs/known-limits.md
printf '#!/usr/bin/env bash\nexit 0\n' > scripts/test-all.sh
git add -A; git commit -qm 'Install PDH'
T=tickets/261208-000000-open-ac
mkdir -p "$T"
cat > "$T/ticket.md" <<'EOF'
---
priority: 2
description: ""
created_at: "2026-12-08T00:00:00Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)
EOF
# The AC line of the agreed scope of the GitHub issue 138/139 ticket (c2e516c), shortened to its open part.
ac='このチケットの版の PDH を入れた製品で、`scripts/test-all.sh` の先頭の行が bash か sh を指し（`#!/bin/bash`、`#!/bin/sh`、`#!/usr/bin/env -S bash` など）、オプションを渡しているとき、`pdh.py next` が起こした全体試験は、先頭の行のオプションをすべて付けて bash で回したときと同じ終了コードで終わる。'
printf -- '- %s\n' "$ac" > "$T/scope.md"
printf -- '- ac-check | %s | scripts/pdh.py の suite_entry | 確かめた\n' "$ac" > "$T/progress.md"
printf -- '- ac-read | 製品の人の全体試験が先頭の行のオプションで回る | 指摘なし | 直しなし\n' >> "$T/progress.md"
git add -A; git commit -qm 'File the ticket, check and read the AC'
set +e
python3 pdh/scripts/pdh.py status --ticket-dir "$T"; echo "status rc=$?"
python3 pdh/scripts/pdh.py next --ticket-dir "$T"; echo "next rc=$?"
