---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "人宛ての依頼が開いているあいだに落ちた全体試験を受け取ると、next の1行目が waiting=human reason=test-failed になり、人の番の理由と試験の失敗が混ざる（GitHub issue 220）"
created_at: "2026-12-16T06:19:30Z"
started_at: 2026-12-16T06:28:54Z # Do not modify manually
closed_at: 2026-12-16T09:06:29Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 人宛ての依頼が開いているときの next の1行目の reason

GitHub issue 220（本文は監督が書いたもので、依頼者の言葉ではない）: PM が `pdh.py next` の1行目で次の番を判断するとき、依頼者への質問を開いた直後に落ちた全体試験の結果を `next` で受け取ると、1行目が `waiting=human reason=test-failed` になる。人の番になったのは開いていた質問のためで、全体試験の失敗は agent が回し直せば済む。SKILL は「止まるのは `waiting=human` を返した所だけ」と書いているので、PM が「全体試験が落ちたので人の判断を待つ」と読んで回し直さずに止まりうる。1回の損失は、依頼者が答えるまで全体試験の回し直しが遅れること（その製品では全体試験1回 25〜50 分）。12/16 に別の製品で1回起きた。

今の main（8a762cc0、scripts は 0a94a7ee と同じ）でも起きる。gate の試験と同じ使い捨ての repo で、落ちた全体試験を `worker wait` で受け取ったあと `request open` で人宛ての依頼を開いて `next` を呼ぶと、`PDH-check-readiness` の番でも `PDH-review-counterexample` の番でも、1行目が `did=ran-test waiting=human reason=test-failed next=write-record`（終了コード 10）だった。`--to browser-agent` の依頼だけなら `waiting=agent reason=test-failed`（終了コード 0）。`scripts/pdh_next.py` の `main` が、人宛ての開いている依頼があると `waiting=` だけを `human` に替え、`reason=` には agent の番の理由をそのまま出すため。同じ所を通るので、`test-failed` に限らず agent の番の理由（既存の試験が見ている `needs-request` など）でも同じ形になる。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。issue が報告している製品の repo は読まず触らず、再現は使い捨ての repo で行う（監督の指示）。

## 結果

- 合意（Q1=1。会話の Q1100=1、監督の Claude が依頼者に代わって選んだ。依頼者の答えではない）: 候補 1。人の番であること（`waiting=human`、終了コード 10）は変えず、1行目の reason だけを分ける。
- `scripts/pdh_next.py` の `main` で、人宛ての依頼が開いているために `waiting=` が `agent` から `human` に替わる回だけ、1行目を `reason=open-request` にし、agent の番の理由は `needs:` の「返事を待つあいだに進められる作業（reason=<理由>）」の行に添える。理由が無い回は括弧を付けない。`did=`・`next=`・終了コードと、それ以外の回（人宛ての依頼が無い、別の宛先や古い完了承認の依頼だけ、受け取っていない worker の結果、AGENT_BLOCKERS、もともと人の番、`waiting=worker`）は今と同じ。`status` は変えていない。
- `scripts/README.md` の依頼の段落に、その回の `reason=` の値が `test-failed`・`needs-request` などから `open-request` に変わることと、理由の出る行を書いた（監督の指示）。
- `tests/gate/test_pdh_status.py` に4つの試験を足し、既存の1つの期待を `reason=open-request` に替え、既存の2つに依頼を開く行を足した。チケットの試験は issue の場面（`PDH-review-counterexample` の番）を通す。直す前の scripts では新しい3つと書き換えた1つ、チケットの試験が落ちる。
- 読み手は反例・差分とも指摘なし。全体試験は負荷の高いとき2回、この差分が触れない試験だけで落ち（issue 224 の形と、試験の helper が空の `rc.txt` を読む形）、作業中に main を3回取り込んだ（ぶつからず、`scripts/` と `tests/gate/test_pdh_status.py` は取り込みで変わらない）。最後の版で全体試験 suite-4 が通った。

[完了条件](scope.md)
