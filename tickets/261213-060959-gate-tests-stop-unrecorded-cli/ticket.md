---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の worker の試験の後始末は、supervisor が起こしてまだ child-pid.txt に書いていない CLI も止める（GitHub issue 208）"
created_at: "2026-12-13T06:09:59Z"
started_at: 2026-12-13T14:27:30Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の worker の試験の後始末は、supervisor が起こしてまだ child-pid.txt に書いていない CLI も止める

GitHub issue 208（本文は監督が書いたもので、依頼者の言葉ではない）: gate の試験 `tests/gate/test_pdh_worker.py` が、試験用の偽の `claude` ではなく、PATH にある本物の `claude` を起こすことがある。12/12、GitHub issue 187 のチケットの全体試験（suite-1）で1回起き、全体試験が偽の CLI を PATH の先頭に置く見張り（GitHub issue 202）が `test-all: unexpected claude invocation` で止めた。gate の試験を全体試験を通さずに直接回すと見張りはなく、本物の claude が権限の確認なしで起こされる。

依頼者は 12/12 に起票を決め、「いま進んでいる4つのチケット（GitHub issue 185・187・199・203）が閉じたらすぐ見直す」と決めた。4つは 12/13 に閉じ、監督が着手を決めた（監督が渡した依頼者の答え）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、直す範囲は issue の場面に絞り、試験の数や全体試験の時間を増やさない形にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
