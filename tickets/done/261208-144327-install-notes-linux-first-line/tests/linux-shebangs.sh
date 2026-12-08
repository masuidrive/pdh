#!/usr/bin/env bash
# note が「Linux では本体の前で止まる」と書く1行目と、note の直し方で直した1行目を、実行権限のあるファイルにしてパスで起こし、
# 本体（echo BODY）まで進むかを出す。Linux の container と macOS の両方で回す。
# 使い方: bash linux-shebangs.sh   （container では: docker run --rm -v <このディレクトリ>:/t:ro <image> bash /t/linux-shebangs.sh）
set -u
dir=$(mktemp -d)
i=0
status=0
while IFS='|' read -r expect line body; do
  [ -n "$line" ] || continue
  i=$((i + 1))
  f="$dir/t$i.sh"
  printf '%b\n%s\necho BODY\n' "$line" "$body" > "$f"
  chmod +x "$f"
  out=$("$f" 2>"$dir/err"); rc=$?
  if [ "$out" = BODY ]; then reached=body; else reached=stopped; fi
  printf '%s\t%s\t%s\trc=%s\t%s\n' "$reached" "$line" "$body" "$rc" "$(head -1 "$dir/err" | tr '\t' ' ' | cut -c1-70)"
  if [ "$(uname)" = Linux ] && [ "$reached" != "$expect" ]; then status=1; fi
done <<'L'
stopped|#!/bin/bash -e -u|:
stopped|#!/bin/bash -euo pipefail|:
stopped|#!/bin/bash -o errexit|:
stopped|#!/usr/bin/env bash -eu|:
stopped|#!/bin/sh -e -u|:
stopped|#!/bin/dash -e -u|:
stopped|#!/bin/zsh -e -u|:
stopped|#!/bin/bash -e\t-u|:
stopped|#!/usr/bin/env -i bash|:
body|#!/bin/bash|set -euo pipefail
body|#!/bin/bash -eu|set -o pipefail
body|#!/usr/bin/env bash|set -euo pipefail
body|#!/bin/sh|set -eu
body|#!/bin/zsh|set -euo pipefail
body|#!/usr/bin/env -S bash -e -u|:
L
exit $status
