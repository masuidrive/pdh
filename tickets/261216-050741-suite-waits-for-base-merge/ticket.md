---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "ベースのブランチが進んで ready が merge を求める状態なら、next は全体試験を起こさずに先に merge を求める（GitHub issue 225）"
created_at: "2026-12-16T05:07:41Z"
started_at: 2026-12-16T05:14:47Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# ベースのブランチが進んでいるときは、全体試験を起こす前に merge を求める

GitHub issue 225（本文は監督が書いたもので、依頼者の言葉ではない）: PM が提出の準備（PDH-check-readiness）で `pdh.py next` を呼ぶと、ベースのブランチ（main）がチケットの枝より先へ進んでいても、`next` はそのことを知らせずに全体試験を起こす。全体試験が通ったあと、`ready` は「ベースのブランチを合わせた版で HEAD と異なるファイル」を挙げて `git merge main` を求めて止まり、merge したあと証拠と全体試験を取り直すことになる。全体試験 1 回分（その製品では 25〜50 分）の待ちが無駄になる。12/16 に別の製品のチケットで1回起きた。

今の main（544ac1ff）の scripts でも起きる。使い捨ての repo で、ベースに別のファイルの commit を足してから `next` を呼ぶと、全体試験だけの番でも、読み手と同時に起こす番でも全体試験を起こし、通ったあとの `next` が `ready` の理由で止まった。`next` が全体試験を起こす前の検査（`ticket_validation("test")`）は、`ready` だけが行うベースとの照合（`BaseComparison.check_merge`）を行わないため。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。`next` の1行目の reason（GitHub issue 220）はこのチケットでは扱わない（監督の指示）。

[完了条件](scope.md)
