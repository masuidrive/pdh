## Q1 open | human | 2026-12-17T06:51:34Z#human-agreement | Q1. PDH（配布元）: GitHub issue 246 の直し方と AC に合意してください（会話の Q1300）
    Q1. PDH（配布元）: GitHub issue 246 の直し方と AC に合意してください（会話の Q1300）
    
    ## 誰が何をできるようになるか
    
    PDH を直す人と、`pdh.py next` が起こす全体試験の worker は、配布元で `bash scripts/test-all.sh` を回したとき、git の起動が遅い（1回 0.25〜0.5 秒）だけでは、読み手と全体試験を同時に起こす shared gate の試験（`test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work`）で落ちなくなります。チケットを閉じるときに、この空振りの失敗を調べ直したり回し直したりしなくてよくなります。製品の `next` の動きは変わらず、PDH を入れた製品の人から見える動きも変わりません。
    
    ## 確かめたこと（合意の前）
    
    - `next` が待つ読み手を選ぶ順: 製品の `scripts/pdh_status.py` の `recorded_workers` は、worker の記録を記録の並び（起こした順）に読み、実行中の worker があれば、その最初の1つを待つよう言います。実行中が無ければ、終わったが受け取っていない worker の最初の1つを受け取るよう言います。終わった順は使いません。同じ記録と同じ状態なら、毎回同じ相手を選びます。
    - 試験の前提: 試験の偽の読み手（偽の `claude`）は 30 秒で終わります。試験は、読み手を起こしたあと `status` と `next` を4回ほど打つあいだ、review-1 と review-2 がずっと実行中だと決めつけています。
    - 再現: issue 244 と同じ遅い git で、この試験1つを回しました。遅らせないと通り、0.1 秒でも通ります。0.25 秒では、issue と同じく `next` が review-2 を待つよう言って落ちます（2回）。0.5 秒では、その前の `status` で実行中の読み手が無くなって落ちます。
    - 時間を測りました。0.25 秒のとき、読み手を起こす `next` が 26.6 秒かかり、review-1 は review-2 より4秒早く起きます。review-1 が 30 秒で終わり、review-2 がまだ動いている4秒の間に試験が `next` を打つと、製品は実行中の最初の worker として review-2 を選びます。
    - 偽の読み手を 300 秒眠らせると、0.25 秒でも通りました。落ちるのは製品の選び方のせいではなく、偽の読み手が試験の途中で終わるためです。
    
    ## 直し方の案
    
    - 案 1（推奨）: 試験の側だけを直す。この試験の中で、偽の `claude` を「試験の終わりまで実行中のまま」にする。同じファイルの別の試験がすでに使っている形（印のファイルができるまで待つ）です。
      - pros: 決まった時間に頼らないので、git がもっと遅くても読み手は終わらない。写しで試すと、遅らせなくても、0.25 秒（132 秒）でも、0.5 秒（227 秒）でも通った。変わるのは1つの試験の中の数行。製品は変わらない。
      - cons: 偽の engine の定義（`tests/gate/test_pdh_worker.py`）は 30 秒のまま。ほかの試験は今のまま。
    - 案 2: 偽の読み手を眠らせる時間を延ばす（例: 300 秒）。
      - pros: 変更がもっと小さい。
      - cons: また決まった時間に頼る。偽の engine の定義を変えると、`mode="sleep"` を使うほかの7つの試験の振る舞いも変わる。
    - 製品の振る舞いを変える案は、この失敗を直しません。例えば `next` が、終わった読み手を実行中の読み手より先に受け取るよう言う形に変えても、試験の期待（review-1 が実行中で、それを待つよう言う）はやはり崩れます。製品の今の選び方は記録の並びと状態どおりに決まっていて、毎回同じ相手を選ぶので、変える理由がありません。
    
    ## 依頼者がすでに決めた向き
    
    - 依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。issue 246 の本文は監督が書いたもので、依頼者の言葉ではありません。
    
    ## PM が解釈して足したこと
    
    - 直す前の版で落ちることは、0.5 秒で確かめます。0.25 秒で落ちるかは、4秒ほどの間に `next` が当たるかで決まり、揺れるためです。直す前は、`status` か `next` が実行中の読み手を期待どおりに挙げない所で落ちることを条件にしました（AC を読んだ読み手の指摘）。
    - 直したあとは、0.25 秒と 0.5 秒の両方で通ることを確かめます。
    - 試験のあとに読み手のプロセスが残らないことは、試験の後始末（`stop_workers`、終わっていない worker を止める）で保ちます。
    
    ## AC（scope.md の全文）
    
    1. git の起動が1回あたり 0.25 秒遅くても 0.5 秒遅くても、shared gate の `test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work` は通る。負荷だけでは確かめず、git の起動を遅らせて確かめる。手元の macOS で、チケットの試験は、`tools/test-shared-gate.sh` と同じ並べ方で試験を置いた写しを、直す前（main と分かれた所の版）と直したあと（閉じる版）の2つ作り、試験を起こすプロセスの PATH の先頭に「決めた秒数だけ待ってから本物の git を exec する」`#!/bin/sh` の git を置いて、この試験を `tests/gate` を import の先に足した `python3 -m unittest` で回す。直す前は 0.5 秒遅らせて1回回し、`status` か `next` が実行中の読み手を試験の期待どおりに挙げない所（`status` の `missing:` に `review-1, review-2, suite-1` が無いか、`next` の1行目の待つ読み手が `review-1` でない）の AssertionError で落ちる。直したあとは 0.25 秒と 0.5 秒で1回ずつ回し、どちらも通る（skip は通ったに数えない）。直す前で通るか、ほかの所で落ちるなら、遅らせ方が効いていないので失敗とする
    2. この試験が起こす偽の読み手（偽の `claude`）は、決まった時間で終わらず、試験の終わりまで実行中のままでいる。試験の後始末のあとに、偽の読み手のプロセスは残らない。この試験が確かめること（`next`・`status` の1行目と待つ読み手、worker の記録、手で起こした `worker start` の拒否、全体試験の worker の終わり）は変えない
    3. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_status.py` だけで、変わる所は `test_readers_and_suite_start_together_and_block_all_new_work` の中だけ。製品のコード（`scripts/`、`checks/`）、偽の engine（`tests/gate/test_pdh_worker.py` の `CLAUDE`・`CODEX`）、`docs/known-limits.md`、この repo に入れた写しの `pdh/` は変わらない
    4. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 製品の `next` が待つ読み手を選ぶ決まりを変えること。
    - 偽の engine の定義と、`mode="sleep"` を使うほかの試験を変えること。
    - GitHub の CI（Linux）や、git 以外の遅さで確かめること。変えるのは1つの試験の偽の読み手の終わり方だけで、OS にも遅さの種類にも依らないためです（issue 244・245 と同じ）。
    
    ## 起票と known-limits（AC を読んだ読み手の指摘の処置）
    
    - 30 秒で終わる偽の読み手に頼るほかの7つの試験を、PM が遅い git（0.25 秒と 0.5 秒）で回し、どれも通りました。今の版で正しく動く場面なので、起票も known-limits への記入もしません。
    - 新しく起票したものも、known-limits に足したものもありません。
    
    ## 確かめていない前提
    
    - 無し（直す前の 0.5 秒での落ち方、直した形の 0.25 秒・0.5 秒での通り方、ほかの7つの試験は、合意の前に写しで確かめました）。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）: 案 1。AC 1〜4 で進める。理由: 落ちるのは試験の偽の読み手が決まった時間で終わるからで、製品の選び方は正しく決まっているためです。
    - Q1=2: 案 2（偽の読み手を眠らせる時間を延ばす）。AC を作り直して聞き直します。
    - Q1=3: 直してほしい点を書く。

## Q1 closed | human | 2026-12-17T06:52:18Z@a9484bf1be0acd463c8160cb23908f4630eeb416 | Q1. PDH（配布元）: GitHub issue 246 の直し方と AC に合意してください（会話の Q1300）
    Q1=1（会話の Q1300=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 1: 試験だけを直す。AC 1〜4 で進める。決まり（監督）: 依頼者の「バグチケは全部進めて」。案 2 は決まった時間に頼り直し、ほかの 7 つの試験も変える。製品を変える案は失敗を直さない。案 1 は同じファイルの release-reader の形と同じで変わる所が最も小さい。issue 245（Q1280=1）と同じく試験だけを直す扱い）

## Q2 open | human | 2026-12-17T07:38:18Z#approval | Q2. PDH（配布元）: GitHub issue 246 のチケットを、候補版 7fce066444a9acf63de2370e7b02b4f35c87172e で閉じてよいですか（会話の Q1301）
    Q2. PDH（配布元）: GitHub issue 246 のチケットを、候補版 7fce066444a9acf63de2370e7b02b4f35c87172e で閉じてよいですか（会話の Q1301）
    
    ## このチケットで達成したこと
    
    - 対象: PDH を直す人と、`pdh.py next` が起こす全体試験の worker。手元の macOS で確かめた。
    - できるようになったこと: git の起動が遅くても（1回あたり 0.25 秒と 0.5 秒遅らせて確かめた）、読み手と全体試験を同時に起こす shared gate の試験 `test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work` が、実際の不具合なしに落ちなくなった。直す前は、試験の偽の読み手が 30 秒で終わるので、試験の途中で review-1 が終わり、`next` が review-2 を待つよう言うか、`status` に実行中の読み手が無くなって落ちていた。
    - 製品の `next` の選び方（記録の並びで最初の実行中の worker を待つ）は変えていない（Q1300=1 の案 1）。
    - 変えたのは `tests/gate/test_pdh_status.py` のこの試験の先頭の2行だけ（偽の `claude` を、印のファイルができるまで待つ形に書き換える）。
    
    ## AC ごとの結果（証拠は evidence.md）
    
    1. 遅い git でこの試験が通る: チケットの試験で、直す前の版（main と分かれた所 ebe78092）を git 1回 0.5 秒遅らせると、`status` の `missing:` が `worker の終了（実行中: review-2, suite-1）` で `review-1, review-2, suite-1` が無い所で落ちた（125.7 秒）。閉じる版は 0.25 秒（104.9 秒）と 0.5 秒（199.4 秒）で通った（skip 無し）。
       - 確かめ方: チケットの worktree で、claude・codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を起こす。終了値0で、直す前の FAILED、直したあとの OK 2つ、`Remaining fake claude processes: 0` が2つ出れば成功（約 4 分）。
    2. 偽の読み手は試験の終わりまで実行中のまま、後始末のあとにプロセスは残らない、確かめることは変えない: 差分は偽の `claude` を書き換える2行だけで、assert は変わらない。チケットの試験の閉じる版の2回の後、偽の `claude` のプロセスは 0（後始末の `stop_workers` が止める）。
       - 確かめ方: `git diff main...7fce0664 -- tests/gate` を読む。
    3. 差分の範囲: `git diff --stat main...HEAD -- . ':!tickets'` は `tests/gate/test_pdh_status.py`（2 行足す）だけで、hunk はこの試験の中の1つ。製品のコード、偽の engine の定義、known-limits、`pdh/` は変わらない。
    4. 全体試験: `pdh.py next` が起こした suite-3（6ca011cc。候補版と tickets/ の外は同じ）の `bash scripts/test-all.sh` が終了値0（共有の gate 393 tests、0 skipped）。
    
    ## 読み手の指摘と処置
    
    - 反例（review-1）: 反例を選べなかった（ok）。AC の外の場面として、直したあとの版で試験を Ctrl-C で止めると、unittest の後始末が走らず、印のファイルを待つ偽の読み手が残る見込みを挙げた（未確認）。同じ形（印のファイルを待つ偽の `claude`）は、直す前から同じファイルの `test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader` にある。試験を途中で止めたときの手元の後始末の話で、起票するかは監督が決める。
    - 差分レビュー（review-2、全体の差分）: 指摘 0 件。
    - 起票したものも、known-limits に足したものもない。
    
    ## 途中で変わったこと
    
    - main を2回取り込んだ（issue 235 を閉じた版と、その `pdh/` の入れ替え。どちらもぶつかり無し）。そのたびに、チケットの試験と全体試験を取り直した。
    - 合意を聞いた版（deeb6c1e）から、scope.md と product-brief.md は変えていない。
    
    ## 依頼と返し方
    
    - Q2=1（推奨）: 候補版 7fce0664 で閉じてよい。
    - Q2=2: 直してほしい点を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `7fce066444a9acf63de2370e7b02b4f35c87172e`。初回合意の版 `deeb6c1e6ac08d0487ff1a7f7b891d2e64895c9d`。
    - 全体試験を通した版（`suite-pass`）`6ca011cc5d1c0fe8d988bd2dc6b2dec4c3fa3601`。その版から候補版までに変わったファイルは `tickets/261217-062807-gate-readers-held-until-released/checklist.md`、`tickets/261217-062807-gate-readers-held-until-released/coverage-results.json`、`tickets/261217-062807-gate-readers-held-until-released/evidence.md`、`tickets/261217-062807-gate-readers-held-until-released/suite-pass`、`tickets/261217-062807-gate-readers-held-until-released/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T07:43:09Z@a62da44ee64e79c19d609cf44adcab0d7a12b338 | Q2. PDH（配布元）: GitHub issue 246 のチケットを、候補版 7fce066444a9acf63de2370e7b02b4f35c87172e で閉じてよいですか（会話の Q1301）
    Q2=1（会話の Q1301=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 7fce0664 で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」と「#246直す」）

