---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate で読み手と全体試験を同時に起こす試験が、git の起動が遅いと、偽の読み手が 30 秒で終わるので、next の待つ読み手が review-2 になって落ちる（GitHub issue 246）"
created_at: "2026-12-17T06:28:07Z"
started_at: 2026-12-17T06:52:19Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# git の起動が遅いと、読み手と全体試験を同時に起こす shared gate の試験が落ちる

GitHub issue 246（本文は監督が書いたもので、依頼者の言葉ではない）: shared gate の `test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work` は、git の起動が遅いと、`next` が待つように言う読み手が試験の期待する `review-1` ではなく `review-2` になり、1行目の比較で落ちる。issue 244 のチケットで shared gate 全体を git の起動を1回 0.25 秒遅らせて回したときに落ちた。issue は、`next` が待つ読み手を選ぶ順（起こした順・終わった順・記録の並び）と、製品の `next` が毎回同じ相手を選ばないのか、試験が順を決めつけているのかを確かめていないと書いている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。

## 調べたこと（12/17、合意の前）

- `next` が待つ読み手を選ぶ決まり（製品のコード）: `scripts/pdh_status.py` の `recorded_workers` が、チケットの `workers.json` とチェックアウトの記録を、記録の並び（worker を起こした順）に読み、状態が `RUNNING` の worker が1つでもあれば、その最初の1つを待つよう言う（`worker wait <名前>`、`waiting=worker reason=worker-running`）。`RUNNING` が無ければ、終わったが受け取っていない（`UNRECEIVED`）か消えた（`LOST`）worker の最初の1つを受け取るよう言う（`waiting=agent`）。終わった順は使わない。同じ記録と同じ状態なら毎回同じ相手を選ぶ。
- 試験の偽の読み手: 試験は `mode="sleep"` で読み手を起こす。偽の `claude`（`tests/gate/test_pdh_worker.py` の `CLAUDE`）は、`sleep` のとき1行出してから `exec sleep 30` で 30 秒後に終わる。試験は、読み手を起こした `next` のあと、`status` と `next` を3回、手で `worker start` を1回打ち、そのあいだずっと review-1 と review-2 が実行中であることを前提に、`next=...worker wait review-1` を確かめる。
- 再現: issue 244 と同じ遅い git（PATH の先頭に「待ってから本物の git を exec する」sh の git を置く）で、`tools/test-shared-gate.sh` と同じ並べ方の写し（main 8649f970）でこの試験1つを回した。遅らせないと通る（約 20 秒）。0.1 秒でも通る（46 秒）。0.25 秒では issue と同じく、3回の `next` の1回目で `worker wait review-2` になって落ちる（2回とも）。0.5 秒では、その前の `status` で、実行中の worker が suite-1 だけになって落ちる（review-1 も review-2 も終わっていた）。
- 時間の測り: 0.25 秒のとき、読み手を起こす `next` は 26.6 秒かかり、review-1 は review-2 より4秒早く起きた。`next` が返ってから3回の `next` の1回目を打つまでに 14 秒かかった。review-1 は起きてから 30 秒で終わり、review-2 はその4秒後に終わるので、その間に打った `next` は、実行中の最初の worker として review-2 を選ぶ。
- 偽の読み手を 300 秒眠らせた写しでは、0.25 秒でもこの試験は通った（125 秒）。落ちたのは、偽の読み手が試験の途中で終わるからで、製品の `next` の選び方は、記録の並びと状態どおりに動いている。
- 直し方の試し（合意の前、写しの中）: この試験の中だけで、偽の `claude` の先頭に「試験の `FAKE_DIR` に `release-reader` ができるまで待つ」行を足し（同じファイルの `test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader` と同じ形）、試験の後始末で `release-reader` を作る。読み手は試験が放すまで終わらない。こうすると、この試験は遅らせない条件（約 20 秒）、0.25 秒（132 秒）、0.5 秒（227 秒）で通った。後始末の `stop_workers` は、もともと終わっていない worker を止めている。
- ほかに `mode="sleep"` を使う試験（`tests/gate/test_pdh_status.py` の 6 か所、7 つの試験）は、issue 244 で shared gate 全体を 0.25 秒で回したときに落ちていない。AC を読んだ読み手の指摘を受けて、main 8649f970 の写しでこの 7 つを 0.25 秒と 0.5 秒で回し、どれも通った（553 秒、1002 秒）。依頼はこの試験1つなので触らない。

[完了条件](scope.md)
