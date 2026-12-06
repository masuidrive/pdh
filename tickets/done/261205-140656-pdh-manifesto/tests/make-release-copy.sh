#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
revision=$(git -C "$repo" rev-parse "${1:-HEAD}^{commit}")
mkdir -p "$ticket_dir/tmp"
release=$(mktemp -d "$ticket_dir/tmp/release.XXXXXXXX")

# 候補版の Git の木を使う。作業ツリーにだけあるファイルは写さない。
git -C "$release" init -q
git -C "$release" fetch -q --no-tags "$repo" "$revision"
git -C "$release" read-tree FETCH_HEAD
git -C "$release" rm --cached -r -q --ignore-unmatch -- \
    pdh tickets .agents .claude .codex .pdh-install.lock .ticket-config.yaml \
    current_ticket ticket.sh scripts/test-all.sh
ignore=$(git -C "$release" rev-parse '19cce4c:.gitignore')
git -C "$release" update-index --cacheinfo "100644,$ignore,.gitignore"
tree=$(git -C "$release" write-tree)

# 同じ木を同じ配布版として扱えるよう、親を持たない commit の情報を固定する。
commit=$(GIT_AUTHOR_NAME='PDH Test' GIT_AUTHOR_EMAIL='pdh@example.invalid' \
    GIT_COMMITTER_NAME='PDH Test' GIT_COMMITTER_EMAIL='pdh@example.invalid' \
    GIT_AUTHOR_DATE='2026-12-06T00:00:00Z' GIT_COMMITTER_DATE='2026-12-06T00:00:00Z' \
    git -C "$release" -c commit.gpgSign=false commit-tree "$tree" -m 'PDH release copy')
git -C "$release" reset -q --hard "$commit"
printf '%s\n' "$release"
