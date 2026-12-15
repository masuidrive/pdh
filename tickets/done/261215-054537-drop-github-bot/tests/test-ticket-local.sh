#!/usr/bin/env bash
set -euo pipefail

if command -v codex >/dev/null 2>&1; then
    echo "Run this test with codex outside PATH." >&2
    exit 1
fi
unset OPENAI_API_KEY

repo=$(git rev-parse --show-toplevel)
baseline=$(git rev-parse --verify '66c5d88e^{commit}')
candidate=$(git rev-parse --verify "${1:-HEAD}^{commit}")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

commit() {
    git -C "$1" -c user.name='PDH test' -c user.email=pdh@example.invalid \
        -c core.hooksPath=/dev/null commit -q --no-gpg-sign -m "$2"
}

archive_release() {
    local revision=$1 release=$2
    mkdir -p "$release"
    git -C "$repo" archive "$revision" | tar -xf - -C "$release"
    # install.py reads the source tree from Git, so commit the extracted snapshot.
    git -C "$release" init -qb main
    git -C "$release" add -f -- .
    commit "$release" "Release snapshot $revision"
}

bot_inventory() {
    local files path
    files=$(find "$product/pdh" -type f) || return
    while IFS= read -r path; do
        case "${path#"$product/pdh/"}" in
            github-bot/* | \
            tools/check-github-bot.sh | tools/smoke-github-bot.sh | tools/test-bot-attachments.sh | \
            tests/scripts/coding_bot_branch_worktree_test.sh | \
            tests/scripts/coding_bot_codex_refresh_test.py | tests/scripts/coding_bot_codex_refresh_test.sh | \
            tests/scripts/pdh_hooks_awaiting_test.sh | tests/scripts/pdh_hooks_gate_test.sh | \
            tests/scripts/pdh_hooks_ticket_lookup_test.sh)
                printf '%s\n' "${path#"$product/"}"
                ;;
        esac
    done <<< "$files"
}

old="$scratch/old"
new="$scratch/new"
product="$scratch/product"
archive_release "$baseline" "$old"
archive_release "$candidate" "$new"
mkdir "$product"
git -C "$product" init -qb main
printf '# Product fixture\n' > "$product/product-brief.md"
git -C "$product" add -- product-brief.md
commit "$product" "Create product fixture"

python3 -B "$old/install.py" --target "$product" > "$scratch/install.log"
git -C "$product" add -- .
commit "$product" "Install baseline PDH"
inventory=$(bot_inventory)
[[ $(printf '%s\n' "$inventory" | wc -l) -eq 54 ]] || {
    printf 'Expected 54 files after baseline installation; found:\n%s\n' "$inventory" >&2
    exit 1
}

mkdir -p "$product/.github/coding-bot" "$product/.github/workflows"
printf '#!/bin/sh\necho Product action\n' > "$product/.github/coding-bot/run-action.sh"
printf 'name: Product workflow\n' > "$product/.github/workflows/coding-bot.yml"
git -C "$product" add -- .github/coding-bot/run-action.sh .github/workflows/coding-bot.yml
commit "$product" "Add product-owned GitHub files"
cp -R "$product/.github" "$scratch/github-before"

python3 -B "$new/install.py" --target "$product" > "$scratch/update.log"
inventory=$(bot_inventory)
if [[ -n $inventory ]]; then
    printf 'Obsolete distribution files remain:\n%s\n' "$inventory" >&2
    exit 1
fi
diff -r "$scratch/github-before" "$product/.github"
git -C "$product" add -- .
commit "$product" "Update PDH"

result=$(python3 -B "$new/install.py" --check --target "$product")
if [[ $result != 'PDH already up to date' ]]; then
    printf 'Unexpected update plan:\n%s\n' "$result" >&2
    exit 1
fi
printf 'ok: 54 files removed, product .github preserved, %s\n' "$result"
