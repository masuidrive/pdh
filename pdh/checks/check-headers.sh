#!/usr/bin/env bash
# check: 登録された各 .sh の冒頭に、空でない `# check:` と `# why:` のコメントがこの順にあるか。
# why: 何を守るための検査か分からないまま、チケットの提出を止める規則が残るのを防ぐ。
set -euo pipefail
cd "$(dirname "$0")/../.."

git ls-tree --name-only -z HEAD:pdh/checks | while IFS= read -r -d '' name; do
    path="pdh/checks/$name"
    [[ $name == *.sh ]] || continue
    if [[ -L $path ]]; then
        echo "$path: expected a regular check script" >&2
        exit 1
    fi
    [[ -f $path ]] || continue
    {
        IFS= read -r rule || :
        if [[ $rule == '#!'* ]]; then
            IFS= read -r rule || :
        fi
        IFS= read -r reason || :
    } < "$path"

    if [[ ! $rule =~ ^'# check:'[[:space:]]*[^[:space:]] || ! $reason =~ ^'# why:'[[:space:]]*[^[:space:]] ]]; then
        echo "$path: 冒頭に「# check: 何を違反とするか」「# why: なぜ止めるか」をこの順で書いてください。" >&2
        exit 1
    fi
done
