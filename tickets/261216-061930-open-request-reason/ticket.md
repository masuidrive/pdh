---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "人宛ての依頼が開いているあいだに落ちた全体試験を受け取ると、next の1行目が waiting=human reason=test-failed になり、人の番の理由と試験の失敗が混ざる（GitHub issue 220）"
created_at: "2026-12-16T06:19:30Z"
started_at: 2026-12-16T06:28:54Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 人宛ての依頼が開いているときの next の1行目の reason

GitHub issue 220（本文は監督が書いたもので、依頼者の言葉ではない）: PM が `pdh.py next` の1行目で次の番を判断するとき、依頼者への質問を開いた直後に落ちた全体試験の結果を `next` で受け取ると、1行目が `waiting=human reason=test-failed` になる。人の番になったのは開いていた質問のためで、全体試験の失敗は agent が回し直せば済む。SKILL は「止まるのは `waiting=human` を返した所だけ」と書いているので、PM が「全体試験が落ちたので人の判断を待つ」と読んで回し直さずに止まりうる。1回の損失は、依頼者が答えるまで全体試験の回し直しが遅れること（その製品では全体試験1回 25〜50 分）。12/16 に別の製品で1回起きた。

今の main（8a762cc0、scripts は 0a94a7ee と同じ）でも起きる。gate の試験と同じ使い捨ての repo で、落ちた全体試験を `worker wait` で受け取ったあと `request open` で人宛ての依頼を開いて `next` を呼ぶと、`PDH-check-readiness` の番でも `PDH-review-counterexample` の番でも、1行目が `did=ran-test waiting=human reason=test-failed next=write-record`（終了コード 10）だった。`--to browser-agent` の依頼だけなら `waiting=agent reason=test-failed`（終了コード 0）。`scripts/pdh_next.py` の `main` が、人宛ての開いている依頼があると `waiting=` だけを `human` に替え、`reason=` には agent の番の理由をそのまま出すため。同じ所を通るので、`test-failed` に限らず agent の番の理由（既存の試験が見ている `needs-request` など）でも同じ形になる。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。issue が報告している製品の repo は読まず触らず、再現は使い捨ての repo で行う（監督の指示）。

[完了条件](scope.md)
