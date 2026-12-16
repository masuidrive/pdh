---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意のあとにベースのブランチを取り込んで入った Brief の変更を、合意した版との違いに数えない（GitHub issue 186）"
created_at: "2026-12-16T04:31:01Z"
started_at: 2026-12-16T04:38:45Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意のあとにベースのブランチから取り込んだ Brief の変更で、再合意を求めない

GitHub issue 186（本文は監督が書いたもので、依頼者の言葉ではない）: 初回合意を済ませたチケットの PM が、ベースのブランチとのぶつかりを直すためなどに main を取り込むと、そのあいだにほかのチケットが Brief を変えて main に入っていた場合、`pdh.py status`・`pdh.py next` は Brief が合意した版と違うとして再合意の番（`step=PDH-agree-scope`、`missing: 合意した版の Brief・scope・ac-check（…）`）を返す。依頼者がその Brief の変更をほかのチケットで選んで合意していても同じで、PM は同じ答えをもう一度求めることになる（Brief の費用の行「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」）。12/09 にチケット 261208-204204-unagreed-done-and-limit-links で1回起きた。

今の main（5b7f16c2）の scripts でも起きる。`scripts/pdh.py` の `check_tree` が HEAD の Brief を合意した版の Brief とそのまま比べるため。ベースから取り込んだ変更を差し引く仕組み（`BaseComparison`）は、証拠の照合と PDH が入れたパスの検査では既に使っている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
