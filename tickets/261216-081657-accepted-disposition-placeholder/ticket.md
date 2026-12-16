---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "accepted の処置の欄の値が雛形の … のままの行を、status と ready が受け入れた制約として数えないようにする（GitHub issue 230）"
created_at: "2026-12-16T08:16:57Z"
started_at: 2026-12-16T08:44:26Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# accepted の処置の欄の値が雛形の … のままの行を通さない

GitHub issue 230（本文は監督が書いたもので、依頼者の言葉ではない）: `evidence.md` の `## counterexample`（`## diff-review` も同じ検査）の判定の行で、判定を `accepted` にし、処置の欄を雛形の値のまま `impact: … / workaround: … / revisit: …` と書くと、`status` も `ready` もその行を受け入れた制約の記録として数える。`…` は雛形が入れた「ここに書く」の印で、影響・回避・見直す条件のどれも書いていない。`scripts/pdh.py` の `valid_accepted_disposition`（main では `check_counterexample` の中の同じ検査）は、各欄が名前で始まり、名前のあとが空でないことだけを見ている。

GitHub issue 221 のチケット（261216-042855-accepted-preamble-told。承認済みで close の順番待ち）が同じ検査を変えている。その直しで、判定だけ `accepted` にして処置の欄が雛形のまま（`TODO: 処置を書く。accepted なら impact: … / workaround: … / revisit: …`）の行に「前置きの文を除き、欄の先頭から書く」という案内が出るようになり、案内のとおりに前置きだけを消すと `…` のままの行が通る。このチケットは issue 221 の直しの上に重ねて直す（issue 221 が main に入ってから実装に入る）。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない。

[完了条件](scope.md)
