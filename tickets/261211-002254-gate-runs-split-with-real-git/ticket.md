---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験は macOS で xcrun の中継を通さず git の本体を使い、gate の試験を複数の process に分けて同時に回し、偽の claude と codex を PATH の先頭に置く（GitHub issue 202）"
created_at: "2026-12-11T00:22:54Z"
started_at: 2026-12-11T01:04:30Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験は macOS で xcrun の中継を通さず git の本体を使い、gate の試験を複数の process に分けて同時に回し、偽の claude と codex を PATH の先頭に置く

GitHub issue 202（本文は監督が書いたもので、依頼者の言葉ではない）: macOS で全体試験（`bash scripts/test-all.sh`）を回すと、gate の試験の部分だけで 15〜30 分かかる。時間の大半は試験が呼ぶ `pdh.py` が起こす git で、macOS の `/usr/bin/git` は本体を探して呼ぶ中継（xcrun）なので1回ごとに遅い。gate の試験は1本の process で順に回している。あわせて、gate には偽の `claude`・`codex` を PATH に置かずに `pdh.py next` を呼ぶ関数があり、試験を直して worker を起こすステップまで進むと本物の CLI に届く。

依頼者は 12/11 に会話で Q772=1・Q773=1 と答えて、次を決めた（監督が渡した依頼者の答え）: (1) macOS で xcrun の中継を通さず git の本体を使う直しと、gate の試験を 4〜8 本の process に分けて同時に回す直しを、1枚のチケットで進める。(2) 全体試験を始めるスクリプトが、呼ばれたら名前を出して失敗する偽の claude・codex を PATH の先頭に置く直しも、このチケットに含める。(3) 場面の前半を写す案は GitHub issue 200 が入ったあとに別に決める。status が ready を子の process で起こす件は GitHub issue 203 に起票済みで、このチケットでは扱わない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
