## Q1 open | human | 2026-12-16T17:03:17Z#human-agreement | Q1. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が、15 秒の時間切れで落ちる件の AC で進めてよいか決めてください。
    Q1. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が、15 秒の時間切れで落ちる件の AC で進めてよいか決めてください。
    
    ## 背景と理由
    
    この依頼が決まれば、`./ticket.sh start` から実装に入れます。AC に人の返事が無いうちは実装を始めません。
    
    ### 依頼者がすでに決めた向き（出典つき）
    - 「バグチケは全部進めて」（依頼者の言葉。監督が渡した）。
    - issue 240 の本文（監督が書いたもので、依頼者の言葉ではない）: 本来、機械の負荷が高くても PDH の変更が無ければ全体試験は通るはず。時間切れで落ちると、PM が自分の変更で壊したのかを調べ直し、全体試験を取り直す（約4〜5分）。
    - 監督の決定（12/17。監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）: 測った内訳を AC の前提に書いて進める。直すのは試験の側だけにし、この試験の `next` の待ちを時間切れなしにする（または十分長い上限にする）。手で起こす全体試験の 15 秒は残す。負荷だけでは再現できていないことも AC に書く。
    
    ### 調べて分かったこと（PM が測った）
    - 15 秒は、試験の部品 `run_with_signal_dispositions` の時間切れ。この試験では、手で起こす `./scripts/test-all.sh` と、INT・QUIT を決めた親から起こす `pdh.py next` の両方を、それぞれ 15 秒で待つ。
    - `pdh.py next` は、負荷が無いときで 1.3〜1.5 秒。git などの子プロセスを順に 62 個起こしており、その合計が 1.3 秒になる。重い負荷（全体試験4本を並べ、busy loop も足した。load 54〜120）では平均 7.7 秒、最大 9.9 秒で、増えた分はほぼ git の起動の遅れ。手で起こす全体試験は、重い負荷でも最大 0.54 秒。
    - 負荷だけでは再現していない。負荷をかけた回は計 274 回で、時間切れは 0 回。これより重い負荷は、ほかの PM の全体試験を揺らすので試さない（監督の判断）。
    - 代わりに git の起動を1回 0.25 秒遅らせると、`next` が 15 秒を超え、issue と同じ所で落ちた。0.4 秒遅らせると、今の試験は2つとも落ちる。写しの中で `next` の待ちだけを時間切れなしにすると、2つとも通った。
    
    ### PM が解釈して足したこと
    - 同じ形の2つの試験（INT・QUIT を無視する親から起こすものと、既定のままの親から起こすもの）は、同じ部品で `next` を待つ。片方だけ直しても残りが同じように落ちるので、2つとも対象にした。
    - 「時間切れなし」は、この suite で `self.next()` を通る多くの `next` の呼び出しと同じ待ち方。`next` が止まったら試験が終わらずに待ち続けるが、これは `self.next()` の呼び出しで今もある振る舞いで、このチケットで新しく生まれるものではない。
    
    ## AC（全文）
    1. `tests/gate/test_pdh_status.py` の `NextTest.test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them` と `NextTest.test_suite_worker_starts_with_default_int_and_quit` は、git の起動が遅く、INT・QUIT を決めた親から起こす `pdh.py next` が 15 秒を超えても、`next` を待つ所の時間切れで落ちない（`next` の待ちは、`self.next()` を通る呼び出しと同じく時間切れなしにする）。負荷だけでは落ちる場面を作れていない（12/17、計 274 回で 0 回）ので、git の起動を遅らせて確かめる。手元の macOS で、チケットの試験が `tools/test-shared-gate.sh` と同じ並べ方の写しを作り、試験を起こすプロセスの PATH の先頭に「0.4 秒待ってから本物の git を exec する」git を置いて（試験が PATH の前に足す偽の bin には git が無い）、2つの試験をそれぞれ3回、直す前（1f351b41 の `tests/gate/test_pdh_status.py`）と直したあとで回す。直す前は6回とも `pdh.py next` を待つ所で `TimeoutExpired`（15 秒）になって落ち、直したあとは6回とも通る。直す前で落ちない回があれば、遅らせ方が効いていないので失敗とする
    2. 手で起こす全体試験（`./scripts/test-all.sh`）を待つ 15 秒の時間切れは変わらない（`test_manual_suite_starts_with_default_int_and_quit`、`run_manual_signal_suite` と、上の2つの試験の手で起こす回）。上の2つの試験が確かめる中身（`next` の終了値と1行目、worker の終了値と stdout が手で起こした回と同じこと、`worker wait` の DONE、`suite-pass` の版）は変わらない
    3. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_status.py` だけ。製品のコード（`scripts/`、`checks/`）と、この repo に入れた写しの `pdh/` は変わらない
    4. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 製品のコード（`next` が起こす git の数を減らすなど）は変えない。
    - 固定の時間切れで `pdh` を待つほかの試験は直さない。AC を読んだ読み手が、`test_next_waits_to_start_suite_with_or_without_readers`（`next` を 12 秒で待つ）も同じ遅らせ方で落ちることを見つけた。PM 共通の指示に従い、起票するかは監督が決める（監督に報告済み）。
    - 負荷で揺れる別の試験 `test_failed_reader_commits_keep_the_pm_changes` は、監督が別の issue に起票して別の PM に渡す。
    - Linux・CI での確かめは AC に入れない。変えるのは試験の待ち方だけで、OS によらない。
    
    ## 確かめられなかった前提
    - 12/16 に落ちたときの出力は残っていない。落ちたのが「遅かった」のか「止まった」のかは、記録からは分からない。負荷の中で測った `next` に止まりは無く、時間は git の起動の積み上げだった。
    
    ## PM が決まりで選んだこと
    - AC を読んだ読み手の指摘のうち、AC 1 の「ほかの `next` と同じ」という比べる先と、遅らせた git の置き方の書き方を直した（`progress.md` の `ac-read` の行）。
    - 読み手が挙げた、AC の外の場面の扱い: 同じ仕組みのほかの試験は監督に報告した（起票は監督が決める）。CI と load 70〜80 の全体試験そのものは AC に入れない。
    
    ## 依頼と返し方
    - `Q1=1`（推奨）: この AC 1〜4 で進める。`next` の待ちは時間切れなしにする。理由: issue の困り事は、PDH の変更が無いのに負荷で全体試験が落ち、PM が調べ直しと取り直しをすること。上限を残すと、負荷がさらに重くなったときに同じ困り事が戻る。`self.next()` を通るほかの `next` の待ち方とも揃う。
    - `Q1=2`: AC 1 の括弧の中を「`next` の待ちに 120 秒の上限を置く」に替えて進める。`next` が止まっても試験は 120 秒で終わる。その代わり、今の最大 9.9 秒の約 12 倍より遅くなると、同じように落ちる。
    - `Q1=3`: AC を直す（直したい点を書いてください）。
    
    返事を受けたら、初回合意として記録し、`./ticket.sh start` から実装に進みます。

## Q1 closed | human | 2026-12-16T17:04:16Z@51093ea052c9dd66f6c20296445aed24eccfae61 | Q1. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が、15 秒の時間切れで落ちる件の AC で進めてよいか決めてください。
    Q1=1（会話の Q1210=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜4 で進め、next の待ちは時間切れなしにする。理由（監督）: self.next() を通るほかの next と同じ待ち方にそろい、新しい上限の値を決めずに済む。next が止まると試験が終わらないのは self.next() で今もある動き。AC は試験のファイルだけを変え、確かめる中身と手で起こす全体試験の 15 秒は変えない。固定の時間切れで pdh を待つほかの試験（5936・5939 行の 12 秒など）は監督が別の issue に起票し、このチケットに入れない）

## Q2 open | human | 2026-12-16T18:04:48Z#approval | Q2. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が 15 秒の時間切れで落ちる件を直しました。候補版 e3d72df0 を閉じてよいか決めてください。
    Q2. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が 15 秒の時間切れで落ちる件を直しました。候補版 e3d72df0 を閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    
    - 対象の利用者: PDH の配布元で `bash scripts/test-all.sh` を回す PM（agent）。並行して全体試験を回し、機械の負荷が高いときに当たる。
    - できるようになったこと: `tests/gate/test_pdh_status.py` の2つの試験（`NextTest.test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them` と `NextTest.test_suite_worker_starts_with_default_int_and_quit`）は、git の起動が遅く `pdh.py next` が 15 秒を超えても、時間切れでは落ちなくなった。PDH の変更が無いのに落ちて、PM が調べ直したり全体試験を取り直したり（約4〜5分）することが、この試験では起きなくなる。
    - 変えたもの: 試験の部品 `run_with_signal_dispositions` に既定 15 秒の `timeout` の引数を足し、2つの試験が INT・QUIT を決めた親から `pdh.py next` を起こす呼び出しにだけ `timeout=None` を渡した（3行）。`self.next()` を通るほかの `next` の呼び出しと同じ待ち方になる。手で起こす全体試験を待つ 15 秒、試験の assert、製品のコード、`pdh/` の写しは変えていない。
    - 結果を左右した条件: 負荷だけでは、もとの落ち方を再現できていない（12/17、計 274 回で 0 回。重い負荷でも `next` は最大 9.9 秒）。そこで、git の起動を1回ずつ遅らせる仕掛けで代わりに確かめた。
    
    ### 利用者が確かめる方法
    - 開始場所: このチケットの worktree（閉じたあとは main）。準備: `claude`・`codex` を PATH から外す。
    - 操作: `./pdh/scripts/test-ticket-local.sh`（約9分）。
    - 成功の見え方: 終了値0。出力に、`before` の6行がどれも `result=next-timeout`、`after` の6行がどれも `result=pass` と出る。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. 遅い git でも、2つの試験が `next` を待つ所の時間切れで落ちない: main を取り込んだ版 69434385 で PM がチケットの試験を回した。git を 0.4 秒遅らせると、直す前（1f351b41）は6回とも `next` を待つ所で 15 秒の `TimeoutExpired`（1回 27〜35 秒）、直したあとは6回とも通った（1回 64〜69 秒）。取り込む前の 14e9153d でも同じ結果。
    2. 手で起こす全体試験の 15 秒と、試験が確かめる中身は変わらない: 69434385 で差分を読んだ。手で起こす3か所は 15 秒のまま。差分に assert の行は無い。
    3. `tickets/` の外で変わるのは `tests/gate/test_pdh_status.py` だけ: 69434385 で `git diff --stat main...HEAD -- . ':!tickets'` を見た。
    4. macOS で `bash scripts/test-all.sh` が終了値0: `next` が起こした全体試験 suite-1（01a1976e、main を取り込んだ版）が終了値0。共有の gate は 384 tests・0 skipped。
    
    読み手:
    - 反例の読み手 review-1 が選んだ場面（直したあとの回で `next` が本当に 15 秒を超えたか）を、PM が main を取り込んだ版 f17faf01 で試した。`next` は 26.6 秒と 26.5 秒かかり、試験は通った。判定は ok。
    - 差分の読み手 review-2 は指摘なし。判定は ok。
    
    ## 承認の前に知っておいてほしいこと
    
    - 負荷だけでの再現はできていない。12/16 に落ちたときの出力は残っておらず、落ちたのが「遅かった」のか「止まった」のかは記録からは分からない。負荷の中で測った `next` に止まりは無く、時間は git の起動の積み上げだった。もし止まりだったなら、直したあとは落ちる代わりに、試験が終わらずに待つ。これは `self.next()` を通るほかの呼び出しで今もある振る舞い。再調査の条件: 全体試験がこの試験で止まって終わらないことが起きたら見直す。
    - 範囲外として監督に報告したもの（このチケットでは直していない。起票は監督が決める）:
      - 固定の時間切れで `pdh` を待つほかの試験。`test_next_waits_to_start_suite_with_or_without_readers`（12 秒）は、同じ遅らせ方で落ちる。2313 行（12 秒）などは試していない。監督が別の issue に起票し、このチケットのあとに同じ PM に渡す見込み。
      - 負荷で揺れる `test_failed_reader_commits_keep_the_pm_changes`。監督が別の issue に起票し、別の PM に渡す。
    - このチケットで起票した issue は無い。
    
    ## 依頼と返し方
    
    候補版は e3d72df0f96b2766f2a1e68db3b0398ed7837329（このチケットの worktree の HEAD）。
    
    - `Q2=1`: 候補版 e3d72df0 で閉じてよい。
    - `Q2=2`: 閉じない（直してほしい点を書いてください。理由に合わせて実装か合意に戻ります）。
    
    返事を受けたら承認として記録します。close は、監督が番を渡してから打ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e3d72df0f96b2766f2a1e68db3b0398ed7837329`。初回合意の版 `1f329e82f728eef69d9c47f0d4dcf55c3fd4f097`。
    - 全体試験を通した版（`suite-pass`）`01a1976eaa1ab3154151f1bf4a590614fd08acd6`。その版から候補版までに変わったファイルは `tickets/261216-164950-signal-test-next-timeout-under-load/checklist.md`、`tickets/261216-164950-signal-test-next-timeout-under-load/coverage-results.json`、`tickets/261216-164950-signal-test-next-timeout-under-load/evidence.md`、`tickets/261216-164950-signal-test-next-timeout-under-load/suite-pass`、`tickets/261216-164950-signal-test-next-timeout-under-load/tests/coverage.tsv`、`tickets/261216-164950-signal-test-next-timeout-under-load/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T18:15:00Z@c67e6222db3ef3797cdc185b111f4df006a6a3de | Q2. pdh（GitHub issue 240）: 負荷が高いとき、INT・QUIT を無視する親から全体試験の worker を起こす試験が 15 秒の時間切れで落ちる件を直しました。候補版 e3d72df0 を閉じてよいか決めてください。
    Q2=1（会話の Q1211=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 e3d72df0f96b2766f2a1e68db3b0398ed7837329 で閉じてよい。監督の確認: merge-base からの差分は tests/gate/test_pdh_status.py の3行、main と merge-tree でぶつかりなし、first-agreement から scope.md と product-brief.md は変わっていない、suite-pass の版 01a1976e と候補版は tickets の外で差が無い、監督の clone で tests/test-ticket-local.sh が rc=0）

