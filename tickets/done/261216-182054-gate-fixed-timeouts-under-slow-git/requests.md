## Q1 open | human | 2026-12-16T21:23:49Z#human-agreement | Q1. pdh（GitHub issue 244）: git の起動が遅いと、pdh を固定の時間切れで待つ shared gate の試験が落ちる件を、この AC で進めてよいか決めてください。
    Q1. pdh（GitHub issue 244）: git の起動が遅いと、pdh を固定の時間切れで待つ shared gate の試験が落ちる件を、この AC で進めてよいか決めてください。
    
    ## 背景と理由
    
    この依頼が決まれば、`./ticket.sh start` から実装に入れます。AC に人の返事が無いうちは実装を始めません。
    
    ### 依頼者がすでに決めた向き（出典つき）
    - 「バグチケは全部進めて」（依頼者の言葉。監督が渡した）。
    - issue 244 の本文（監督が書いたもので、依頼者の言葉ではない）: 本来、機械の負荷が高くても PDH の変更が無ければ全体試験は通るはず。試験が落ちると、全体試験の取り直し（約4〜5分）と、PM が自分の変更で壊したかを調べる手間がかかる。確かめていないこととして、該当する試験の一覧と、issue 240 と同じ直し方（`next` の待ちを、`self.next()` を通る呼び出しと同じく時間切れなしにする）で足りるかを挙げている。
    - issue 240 の合意（会話の Q1210=1。監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）: pdh を待つ時間切れは、`self.next()` と同じく時間切れなしにする。`next` が止まると試験が終わらないのは、`self.next()` で今もある動き。
    
    ### 調べて分かったこと（PM が測った）
    - shared gate 全体を、git の起動を遅らせて回した。PATH の先頭に「待ってから本物の git を exec する」sh の git を置いた。どれくらい遅らせるかは、issue 240 の測りから決めた。重い負荷での git 1回は中央値 0.094 秒・p90 0.161 秒で、issue 240 の試験は 0.25 秒遅らせると落ちた。
    - 1回 0.1 秒遅らせると、落ちたのは3つ。
      - `test_ticket_worktree_restore_and_normal_close`: `next` を 10 秒で待つ
      - `test_suite_lock_timeout`、`test_approval_and_ready_lock_timeout`: lock の待ち 1.5 秒で busy を返すまでの所要が、上限の 5.5 秒を超えた（5.7〜6.2 秒）
    - 1回 0.25 秒遅らせると、落ちたのは 10。
      - 上の3つに加え、試験が pdh を 8〜16.5 秒の時間切れで待つ5つ。この8つが AC の対象。
      - 試験の時間切れではない2つ。製品の Stop hook が `pdh.py status` を待つ 20 秒を超えたものと、読み手が起きた順が入れ替わったもの。この2つは AC に入れない。
    - 時間切れが固定されていても、0.25 秒で落ちなかった所（30 秒、75 秒など）は変えない。
    - 写しの中で直した形を試した。8つは 0.25 秒遅らせても全部通り（612 秒）、遅らせない条件でも通った（49 秒）。
    
    ### PM が解釈して足したこと
    - 落ちた理由は2種類ある。そこで直し方も2つに分けた。
      - pdh を待つだけの時間切れ（5か所）は外す。issue 240 と同じ直し方。
      - 所要の上限で製品の振る舞いを確かめている所（3つの試験）は、上限そのものを外すと何も確かめなくなる。そこで、製品が lock を既定の 60 秒待つ退行とは区別できる、30 秒の上限に替える。今の 8 秒の時間切れで確かめている試験は、所要の assert に替える。
    - 時間切れを外した所で pdh が止まると、試験は終わらない。ただし、lock を待つ試験では、製品が自分の lock の待ちで終わるので、止まらずに busy で落ちる。
    
    ## AC（全文）
    1. git の起動が1回あたり 0.25 秒遅くても、次の8つの試験は、試験が pdh を待つ時間切れや所要の上限で落ちない: `test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close`、`test_pdh_status.NextTest.test_next_waits_to_start_suite_with_or_without_readers`、`test_pdh_status.NextTest.test_suite_lock_timeout_keeps_started_reader_results`、`test_pdh_status.NextTest.test_suite_lock_uses_the_time_left_after_locating_the_ticket`、`test_pdh_status.NextTest.test_suite_lock_timeout`、`test_pdh_status.ValidationLockTest.test_status_holds_the_lock_at_ready_launch`、`test_pdh_status.ValidationLockTest.test_status_next_and_ready_wait_for_the_lock`、`test_pdh_status.ValidationLockTest.test_approval_and_ready_lock_timeout`。負荷だけでは確かめず、git の起動を遅らせて確かめる。手元の macOS で、チケットの試験が `tools/test-shared-gate.sh` と同じ並べ方の写しを、直す前（7570966e の `tests/gate/`）と直したあとの2つ作り、試験を起こすプロセスの PATH の先頭に「0.25 秒待ってから本物の git を exec する」`#!/bin/sh` の git を置いて、8つの試験をそれぞれ1回ずつ回す。直す前は8つとも落ち、その落ち方は、6つが試験の時間切れの `TimeoutExpired`、`test_suite_lock_timeout` と `test_approval_and_ready_lock_timeout` が所要の上限の assert。直したあとは8つとも通る（skip は通ったに数えない）。直す前で通るか別の所で落ちる試験があれば、遅らせ方が効いていないので失敗とする
    2. 8つの試験のうち、pdh を待つだけの時間切れ（`test_ticket_worktree_restore_and_normal_close` の 10 秒、`test_next_waits_to_start_suite_with_or_without_readers`・`test_status_holds_the_lock_at_ready_launch`・`check_validation_lock_wait` の 12 秒、`pdh_with_short_lock_wait` の「待ち + 15 秒」）は外し、`self.pdh` と同じく時間切れなしで待つ。所要の上限で製品の振る舞いを確かめる所は、製品の lock の既定の待ち（60 秒）と区別できる上限を残す。lock の待ちを短くして busy を見る `test_suite_lock_timeout` と `test_approval_and_ready_lock_timeout` は、所要が「待ち」以上で「待ち + 30 秒」未満であることを assert で確かめる。`test_suite_lock_uses_the_time_left_after_locating_the_ticket` は、今の 8 秒の時間切れに替えて、所要が 30 秒未満であることを assert で確かめる。8つの試験が確かめるほかの中身（終了値、1行目、busy の文、worker の記録、所要の下限）は変わらない
    3. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_status.py` と `tests/gate/test_pdh_ticket.py` だけで、変わる所は上の8つの試験と、それが使う部品（`pdh_with_short_lock_wait`、`assert_lock_timeout`、`check_validation_lock_wait`）の中だけ。製品のコード（`scripts/`、`checks/`）と、この repo に入れた写しの `pdh/` は変わらない
    4. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 製品のコード（git の数、Stop hook の 20 秒、lock の 60 秒）は変えない。
    - 0.25 秒で落ちなかった、ほかの固定の時間切れは変えない。
    - 0.25 秒で落ちた、試験の時間切れではない2つ（`test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`: 製品の Stop hook の 20 秒。`test_readers_and_suite_start_together_and_block_all_new_work`: 読み手が起きた順）は直さない。PM 共通の指示に従い、起票するかは監督が決める（監督に報告する）。
    - Linux・CI での確かめは AC に入れない。変えるのは試験の待ち方だけで、OS によらない。
    
    ## 確かめられなかった前提
    - 負荷だけでこれらの試験が落ちた記録は無い。issue 244 の見込みで、遅い git の仕掛けで落ちることだけを確かめた。
    - 30 秒の上限で落ち始める遅さは、AC を読んだ読み手の推測で、1回あたり約 0.55 秒（測っていない）。
    
    ## PM が決まりで選んだこと
    - AC を読んだ読み手の指摘で、AC 1 の書き出しを確かめる条件（0.25 秒）に合わせ、AC 2 で直し方を試験ごとに書き分けた（`progress.md` の `ac-read` の行）。
    - 0.25 秒で落ちない所は変えない（PDH 原則 3: AC に要る以上のコードを書かない）。
    
    ## 依頼と返し方
    - `Q1=1`（推奨）: この AC 1〜4 で進める。理由: issue の困り事は、PDH の変更が無いのに負荷で全体試験が落ち、PM が調べ直しと取り直しをすること。issue 240 の試験が落ちた遅さ（0.25 秒）で落ちる8つをまとめて直す。所要で振る舞いを見る試験は、上限を残して退行を見張る。
    - `Q1=2`: AC 2 の前半を「pdh を待つだけの時間切れは、共通の長い上限（120 秒）に替える」にして進める。pdh が止まっても試験は 120 秒で終わる。その代わり、issue 240 と待ち方が揃わない。
    - `Q1=3`: 1回 0.1 秒の遅さ（重い負荷で測った git に近い）で落ちる3つだけを直す。直す所は減るが、issue 240 の試験が落ちた遅さで落ちる残り5つは残る。
    - `Q1=4`: AC を直す（直したい点を書いてください）。
    
    返事を受けたら、初回合意として記録し、`./ticket.sh start` から実装に進みます。

## Q1 closed | human | 2026-12-16T21:24:47Z@202106d21bc413f1f663ea6d8aef5d33cd3179e3 | Q1. pdh（GitHub issue 244）: git の起動が遅いと、pdh を固定の時間切れで待つ shared gate の試験が落ちる件を、この AC で進めてよいか決めてください。
    Q1=1（会話の Q1260=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜4 で進める。理由（監督）: issue 244 の確かめていないことの2点（一覧と遅い git で落ちるか、issue 240 と同じ形で足りるか）に、測った8つと issue 240 と同じ待ち方で答えている。案 2 は issue 240 と待ち方が分かれ新しい上限の数を足す。案 3 は 0.25 秒で落ちる5つを残す。所要で振る舞いを見る試験は製品の既定の待ち 60 秒と区別できる 30 秒の上限を残す。範囲の外の2つ（Stop hook の 20 秒、読み手の順の入れ替わり）は監督が起票し、このチケットでは直さない）

## Q2 open | human | 2026-12-17T01:52:45Z#approval | Q2. pdh（GitHub issue 244）: 候補版 cbb6869234659f0444850f24ce3e0ed1c287cd91 で、このチケットを閉じてよいか決めてください。
    Q2. pdh（GitHub issue 244）: 候補版 cbb6869234659f0444850f24ce3e0ed1c287cd91 で、このチケットを閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    - 対象: PDH を直す PM が、手元の macOS で shared gate（`bash scripts/test-all.sh` の中の試験）を回す場面。負荷が高く git の起動が遅いとき。
    - できるようになったこと: git の起動が1回あたり 0.25 秒遅くても、次の8つの試験は、試験の側が pdh を待つ時間切れや所要の上限では落ちない。PDH の変更が無いのに落ちて、調べ直しや全体試験の取り直しをすることが減る。
      - `test_ticket_worktree_restore_and_normal_close`、`test_next_waits_to_start_suite_with_or_without_readers`、`test_suite_lock_timeout_keeps_started_reader_results`、`test_suite_lock_uses_the_time_left_after_locating_the_ticket`、`test_suite_lock_timeout`、`test_status_holds_the_lock_at_ready_launch`、`test_status_next_and_ready_wait_for_the_lock`、`test_approval_and_ready_lock_timeout`
    - 直し方: 試験のファイル2つだけを変えた（`tests/gate/test_pdh_status.py` 10行の追加・7行の削除、`tests/gate/test_pdh_ticket.py` 1行）。pdh を待つだけの時間切れ（10 秒、12 秒、「待ち + 15 秒」）は外し、`self.pdh` と同じく時間切れなしで待つ。lock の待ちを短くして busy を見る2つの試験の上限は「待ち + 4 秒」から「待ち + 30 秒」に、`test_suite_lock_uses_the_time_left_after_locating_the_ticket` は 8 秒の時間切れを「所要 30 秒未満」の assert に替えた。どちらも製品の既定の待ち 60 秒と区別できる。製品のコード（`scripts/`・`checks/`）と `pdh/` は変わらない。
    - 結果を左右した条件: 負荷そのものではなく、PATH の先頭に「0.25 秒待ってから本物の git を exec する」`#!/bin/sh` の git を置いて遅さを作った（bash で書くと `BASH_ENV` を読み、別の試験を仕掛けのせいで落とすため sh にした）。claude・codex を PATH から外して回した。
    
    ## 利用者が確かめる方法
    - チケットの worktree で、claude・codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を起こす（約 15 分）。直す前（7570966e の tests/gate）と候補版の tests/gate を入れた2つの写しで8つを1回ずつ回し、終了値0なら成功。結果はチケットの `tmp/slow-git.*/results.log` に、各試験の `before …` と `after … result=pass` の行で出る。
    - 全体試験は `bash scripts/test-all.sh` が `test-all: all checks passed` と `shared gate: 8 processes, 384 tests, 0 skipped` を出せば成功。
    
    ## AC ごとの確かめ
    1. 0.25 秒遅い git で8つが落ちない: evidence.md の AC 1 の行（94a8ea91、PM がチケットの試験を回した）。直す前は6つが TimeoutExpired、2つが上限の assertLess（5.5 秒に対し 13.5〜14.3 秒）で落ち、候補版の tests/gate では8つとも pass・skip 無し。実装の worker（fa6f2f16）と差分の読み手（8bd27a4e）の回も同じ結果。tests/gate は 94a8ea91 から候補版まで変わっていない。
    2. 時間切れを外し、上限は待ち + 30 秒と 30 秒未満、ほかの assert は残る: evidence.md の AC 2 の行（94a8ea91、差分を読んだ）。差分の読み手 review-2（8bd27a4e）も指摘なし。
    3. tickets/ の外で変わるのは2ファイルの8つの試験と3つの部品だけ: evidence.md の AC 3 の行（94a8ea91）。main はその後チケットの記録だけが進み、製品のファイルは変わっていない。
    4. `bash scripts/test-all.sh` が終了値0: evidence.md の AC 4 の行。next が起こした suite-1（8bd27a4e）が終了値0、384 tests・0 skipped。8bd27a4e から候補版までに変わったのはチケットの記録だけ。
    
    反例の読み手 review-3 は反例を見つけられず、近い候補3つを調べた。PM はそのうち2つ（残る `worker wait suite-1 --seconds 10` と、新しい上限までの余裕）を、候補版の tests/gate の写しと 0.25 秒遅い git で4つの試験を回して確かめ、4つとも通った（計 420 秒）。上限を持つ所の所要は読み手の計測で 13.5〜14.6 秒、上限 30〜31.5 秒の半分ほど。
    
    ## 承認の前に知っておいてほしいこと
    - `test_suite_lock_timeout_keeps_started_reader_results` は「待ち + 15 秒」の時間切れが外れ、所要の上限を持たなくなった。AC 2 が上限を求めるのは2つの試験だけなので、合意どおり。pdh が止まると試験も終わらないのは、`self.pdh` を通るほかの試験と同じ動き。
    - 確かめたのは 0.25 秒の遅さで、各試験1回ずつ。もっと遅い git や、全体試験のように並べて回すときの余裕は測っていない。
    - 範囲の外で残る2つ（Stop hook の 20 秒で落ちる `test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`、読み手の順で落ちる `test_readers_and_suite_start_together_and_block_all_new_work`）は、このチケットでは直していない（監督が起票する）。
    - 読み手の worker の作業の中で起きたことが2つある。1つめ: 反例の読み手 review-1 はログインの期限切れで起動できず、ログインし直したあと review-3 として起こし直した。2つめ: review-3 は、自分の checkout の中に作った一時ディレクトリを削除のコマンドで消した。そのため、その一時ディレクトリを見張る背景のループが終わらず、worker が終わらなかった。PM がそのループのプロセスを止めて結果を受け取った。PM の worktree の記録やファイルは消えていない。
    
    ## 決めてほしいこと
    候補版 cbb6869234659f0444850f24ce3e0ed1c287cd91 で、このチケットを閉じてよいか。
    1. 閉じてよい（推奨）。AC 1〜4 を候補版の記録で確かめた。
    2. 閉じない。直してほしい点を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `cbb6869234659f0444850f24ce3e0ed1c287cd91`。初回合意の版 `202106d21bc413f1f663ea6d8aef5d33cd3179e3`。
    - 全体試験を通した版（`suite-pass`）`8bd27a4e8e68fca324c1def3d5f95e44de107831`。その版から候補版までに変わったファイルは `tickets/261216-182054-gate-fixed-timeouts-under-slow-git/checklist.md`、`tickets/261216-182054-gate-fixed-timeouts-under-slow-git/coverage-results.json`、`tickets/261216-182054-gate-fixed-timeouts-under-slow-git/evidence.md`、`tickets/261216-182054-gate-fixed-timeouts-under-slow-git/suite-pass`、`tickets/261216-182054-gate-fixed-timeouts-under-slow-git/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T03:10:21Z@a534b82223bc9c2c35f37bc5509a0b40d37d47b0 | Q2. pdh（GitHub issue 244）: 候補版 cbb6869234659f0444850f24ce3e0ed1c287cd91 で、このチケットを閉じてよいか決めてください。
    Q2=1（会話の Q1261=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 cbb6869234659f0444850f24ce3e0ed1c287cd91 で閉じてよい。監督が確かめたこと: merge-base からの差分は tests/gate の2ファイルだけで AC 2 の形どおり、main と merge-tree でぶつからない、初回合意から scope.md と product-brief.md は変わっていない、suite-pass の版 8bd27a4e と候補版は tickets の外で差が無い、監督の clone でチケットの試験が rc=0（直す前は時間切れ6と上限の assert 2で落ち、直したあとは8つとも通った））

