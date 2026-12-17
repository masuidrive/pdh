## Q1 open | human | 2026-12-17T11:30:01Z#human-agreement | pdh（GitHub issue 255）: shared gate の試験を Ctrl-C で途中で止めると偽の読み手が手元に残る件を、下の AC で直してよいか、SIGTERM で止める場面を範囲に入れるかを決めてください（AC を聞いた版 e5120e49）。会話の問いの番号は Q1420。
    Q1. pdh（GitHub issue 255）: shared gate の試験を Ctrl-C で途中で止めると偽の読み手が手元に残る件を、下の AC で直してよいか、SIGTERM で止める場面を範囲に入れるかを決めてください（AC を聞いた版 e5120e49）。会話の問いの番号は Q1420。
    
    ## 背景と理由
    
    依頼は依頼者の「バグチケは全部進めて」。issue 255 は「見込み」としていたので、12/17 に main 35501c6b で再現を確かめた。
    
    ### 依頼者の言葉から写した向き（出典: GitHub issue 255 の本文）
    
    - 配布元の shared gate の試験を手元で回している途中で Ctrl-C で止めても、試験が起こしたプロセスは残らないはず。
    - 当てはまる試験は `NextTest.test_readers_and_suite_start_together_and_block_all_new_work` と `NextTest.test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader`。
    
    ### PM が解釈して足した部分
    
    - 入口を 2 つにした: 試験を 1 つずつ unittest で回すとき（AC 1）と、ふだん回す `scripts/test-all.sh` 全体（AC 2。ほかの試験の偽の worker も、そのとき動いているものはすべて数える）。
    - 数え方は、command line か作業ディレクトリに試験の木のパスを含むプロセス（AC の読み手の指摘）。
    - 直す所は試験の仕組み（`tests/gate/` と `tools/` の 3 つ）に限り、製品の `scripts/` は変えない（AC 4）。issue 257（後始末の最中に fork された子）と 258（製品の全体試験の時間切れ）は範囲の外。
    
    ### 確かめたこと（main 35501c6b）
    
    - 試験を 1 つずつ回して SIGINT: 前の試験で偽の読み手 2 つと `spawn-worker.sh` 2 つ、後の試験で 1 つずつが残り、11 分後も残っていた。最後まで回すと 0。
    - `bash tools/test-shared-gate.sh` を回して SIGINT: 試験の木は trap で消えるが、偽の読み手 2 つと `spawn-worker.sh` 4 つが残り、64 秒後も 5 つ残っていた。
    - 原因: unittest は KeyboardInterrupt で抜けるとき addCleanup（`stop_unended_workers` を呼ぶ後始末）を走らせない（Python 3.14 の `testPartExecutor`）。`spawn-worker.sh` は worker を別の process group に出すので、Ctrl-C は worker に届かない。
    - `scripts/test-all.sh` の入口は、コードで同じ process group に Ctrl-C が届くことを確かめた（その入口からの再現は回していない）。
    
    ## AC（scope.md の全文）
    
    1. 配布元の手元の macOS で、`tools/test-shared-gate.sh` と同じく写した木の `tests/gate` から `python3 -B -m unittest` で `test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work` と `test_pdh_status.NextTest.test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader` をそれぞれ1つずつ回し、偽の読み手（試験が置いた `-fake/bin/claude`）が動いている間に、その unittest のプロセスグループへ SIGINT（端末の Ctrl-C と同じ）を送ると、unittest は 60 秒以内に 0 以外の終了値で終わり、終わってから 10 秒後に、command line か作業ディレクトリに写した木のパスを含む（部分一致。macOS では `/private` が前に付く）プロセスが 1 つも残らない。直す前の main 35501c6b では、前の試験で偽の読み手 2 つと `spawn-worker.sh` 2 つ、後の試験で 1 つずつが残る
    2. 配布元の手元の macOS で `PDH_SUITE_RERUN=1 bash scripts/test-all.sh` を回し、shared gate の試験の偽の読み手が 3 秒以上動いている間に、そのプロセスグループへ SIGINT を送ると、`scripts/test-all.sh` は 180 秒以内に 0 以外の終了値で終わり、終わってから 10 秒後に、command line か作業ディレクトリにその回の shared gate の試験の木（`tools/test-shared-gate.sh` が `mktemp -d` で作った場所）のパスを含むプロセスが 1 つも残らない。直す前の main 35501c6b で `bash tools/test-shared-gate.sh` を同じく止めると、偽の読み手 2 つと `spawn-worker.sh` 4 つが残る
    3. SIGINT を送らずに最後まで回すと、1 つ目の AC の 2 つの試験は main 35501c6b と同じく通り、終わってから 10 秒後に、command line か作業ディレクトリに写した木のパスを含むプロセスは残らない
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`tests/gate/` の下のファイル、`tools/test-shared-gate.sh`・`tools/run-shared-gate.py`・`tools/test-all.sh`、`docs/known-limits.md`（このチケットで受け入れる制約の行を足すときだけ）に収まる。`scripts/`・`checks/`・`skills/`・この repo に入れた写しの `pdh/` は変わらない（製品の全体試験の時間切れの止め方、GitHub issue 258 は扱わない）
    5. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - SIGTERM・SIGKILL で止める場面（下の Q1420 の選択）。
    - issue 257・258。
    - repo の中で `tests/gate` を直に回して止めたときに、git が無視する `tmp/` に残るディレクトリ（ファイルだけで、プロセスではない）。
    
    ## 確かめられなかった前提
    
    - `scripts/test-all.sh` の入口からの再現（コードで確かめただけ）。
    - SIGTERM を受けたときに同じく残るか（試していない）。
    - issue 257 の直しが入る前は、後始末が走っても fork された子がまれに残りうる。AC 2 の確かめは 257 が main に入ってから行い、`tests/gate/test_pdh_worker.py` を触るときも 257 を取り込んでから実装する。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手が挙げた場面のうち、ふだん回す `scripts/test-all.sh` 全体を止める場面は依頼を果たすのに要るので AC 2 に入れた。名前を挙げた 2 つ以外の試験は AC 2 で覆う。
    - SIGTERM で止める場面（Linux の CI、agent の shell の時間切れ）は依頼の Ctrl-C の外なので AC に入れていない。今の版でも同じく残る見込み（未確認）のため、入れるかを下で聞く。
    - tmp/ に残るディレクトリは、依頼の入口（shared gate）では trap が木ごと消すので起きず、AC に入れない。直に回したときの件は監督への報告に書く（起票は監督が決める）。
    
    ## 依頼と返し方
    
    - **Q1420=1（推奨）** AC 1〜5 のまま Ctrl-C（SIGINT）だけを直す。SIGTERM の場面は起票の候補として監督に任せる。理由: issue 255 が書く場面は手元の Ctrl-C で、AC に要る以上のコードを書かない（Brief の許せない失敗）。SIGTERM は止め方も確かめ方も別で、起きる場面（CI・agent の時間切れ）の頻度と損失を別に見積もるほうがよい。
    - **Q1420=2** SIGTERM で止める場面も AC に入れる（AC 1・2 に SIGTERM の場合を足す）。直す所は同じ試験の仕組みに収まる見込みだが、SIGTERM の場合の再現はまだしていない。
    - 別の案や AC の文の直しは、自由に書いてください。
    
    返事を受けたら、その番号と内容を `first-agreement` に記録して `./ticket.sh start` へ進みます。実装の worker は、`tests/gate/test_pdh_worker.py` を触るなら issue 257 のチケットが main に入って取り込んでから起こします。

## Q1 closed | human | 2026-12-17T11:30:31Z@7fac14b3ab779c3ce3e673c082f6744472c65bf5 | pdh（GitHub issue 255）: shared gate の試験を Ctrl-C で途中で止めると偽の読み手が手元に残る件を、下の AC で直してよいか、SIGTERM で止める場面を範囲に入れるかを決めてください（AC を聞いた版 e5120e49）。会話の問いの番号は Q1420。
    Q1=1（会話の Q1420=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。Ctrl-C（SIGINT）だけを直す。AC 1〜5 を版 e5120e49 のとおり合意。決まり: 依頼者の「バグチケは全部進めて」。issue 255 の場面は Ctrl-C で、案 2 は再現していない場面まで範囲を広げる（範囲を広げるのは依頼者の判断が要る）。tests/gate/test_pdh_worker.py を触るなら issue 257 が main に入ってから取り込んで実装の worker を起こす）

## Q2 open | human | 2026-12-17T12:31:04Z#question | pdh（GitHub issue 255）: AC 2 の「偽の読み手が 3 秒以上」を変えてよいか（会話の Q1421）
    pdh（GitHub issue 255）: AC 2 の「偽の読み手が 3 秒以上動いている間に」は、今の版では 3 秒動く読み手が出ないので確かめられません。この条件を変えてよいかを決めてください（会話の問いの番号は Q1421）。
    
    ## 起きたこと
    
    - 反例の読み手が AC 1 の違反を見つけた（試験の後始末が1つ目の読み手を止め、2つ目をまだ止めていない瞬間に SIGINT が届くと、2つ目が残る）。PM が3回とも再現し、実装を直した（後始末が終わるまで SIGINT を保留する）。直した版では、この場面もふくめて AC 1 と AC 3 の試験は通る。
    - 直しで `tools/run-shared-gate.py` も変わったので、AC 2 を今の版で確かめ直した。3 回回して 3 回とも、`scripts/test-all.sh` の shared gate で 3 秒以上動く偽の読み手は出ず、SIGINT を送らないまま全体が通った（見た読み手の最長は 2.46 秒と 2.34 秒。1 回目は測っていない）。
    - 前の版 512bed8f の1回では、3.00 秒動いた読み手を見て SIGINT を送れた（終了値 -2、0.29 秒で終わり、10 秒後に残るプロセス 0）。読み手の寿命は 3 秒前後で揺れている。
    - 3 秒は、もうすぐ自分で終わる読み手で送って「残らない」と誤って見えるのを避けるために PM が置いた数（main での再現で1回あった）。後始末の途中で送る場面は、AC 1 の試験（cleanup の回）が確かめている。
    
    ## 選択肢
    
    1. AC 2 の「3 秒以上」を「1 秒以上」に変えて再合意する（ほかの文は変えない）。今の版で見た読み手は 2.3〜2.5 秒動くので、毎回送れる見込み。
    2. AC を変えず、機械に負荷をかける（CPU を使う別のプロセスを並べる）などして、3 秒以上動く読み手が出るまで回す。全体を何度も回すことになり、時間がかかる。
    3. AC 2 を外し、AC 1 の確かめで足りるとする。shared gate の入口（run-shared-gate.py の shard）での確かめが無くなる。
    
    推奨は 1。AC の意図（偽の読み手が動いている間に Ctrl-C を押しても残らない）はそのままで、確かめられる形になる。

## Q2 closed | human | 2026-12-17T12:34:37Z@dba891a8cefc93446482fca0865489d8cd8ee3f6 | pdh（GitHub issue 255）: AC 2 の「偽の読み手が 3 秒以上」を変えてよいか（会話の Q1421）
    Q2=1（会話の Q1421=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない））。AC 2 の「3 秒以上」を「1 秒以上」に変えて再合意し、ほかの文は変えない。決めた理由（監督）: 3 秒は PM が置いた数で依頼者が決めた数ではない。2 は全体を何度も回す手間が大きく、3 は shared gate の入口での確かめを無くす。1 は AC の狙い（全体試験を Ctrl-C で止めても残らない）を変えない。条件: 1 秒でも、もうすぐ自分で終わる読み手で送って残らないと誤って見えることが起きないことを、直す前の版（#257 を取り込んだ main の tests/gate と tools/）で AC 2 の確かめ方を1回回し、読み手が残る（AC 2 が落ちる）ことで示し、evidence に残す。残らなければ止めて報告する。

## Q3 open | human | 2026-12-17T12:44:39Z#approval@ee4ba781d5d09125789d9ef8286b46f0c1f15875 | pdh（GitHub issue 255）: Ctrl-C で止めても偽の読み手が残らない直しを候補版 ee4ba781 で閉じてよいか（会話の Q1422）
    pdh（GitHub issue 255）: shared gate の試験を Ctrl-C で途中で止めても偽の読み手が残らない直しを、候補版 ee4ba781 で閉じてよいかを決めてください（会話の問いの番号は Q1422）。
    
    ## このチケットで達成したこと
    
    配布元で PDH を直す人や agent が、手元の macOS で shared gate の試験を Ctrl-C で途中で止めても、試験が起こした偽の読み手（試験用の偽の `claude`）と `spawn-worker.sh` が残らなくなった。試験を1つずつ `python3 -m unittest` で回すときも、`bash scripts/test-all.sh` で全体を回すときも同じ。試験の後始末の最中に Ctrl-C が届いた場合も残らない。止めたときの終了値は 0 以外のままで、最後まで回したときの動きは変わらない。
    
    直し方: 試験の後始末（addCleanup）を Ctrl-C でも最後まで走らせる。後始末の最中に届いた Ctrl-C は保留し、後始末が終わってから送り直す。変えたのは試験の仕組みだけで、`tests/gate/test_pdh_cleanup.py`（新規）、`tests/gate/test_pdh_status.py`、`tools/run-shared-gate.py` の 3 つ。製品の `scripts/`・`checks/`・`skills/` は変えていない。
    
    ## AC ごとの確かめ
    
    1. 試験を1つずつ回して Ctrl-C: 候補版 3768b4c9 でチケットの試験 `tests/test-ticket-local.sh` が ok。2 つの試験とも、偽の読み手を見てから SIGINT を送ると -2 で終わり、10 秒後に残り 0。反例の読み手が選んだ場面（後始末が1つ目の読み手を止め、2つ目をまだ止めていない瞬間）も残り 0。初回合意の版の試験の仕組みでは 9 件と 5 件が残る。
    2. `scripts/test-all.sh` を Ctrl-C（再合意で「1 秒以上動いた読み手」）: 3768b4c9 で、1.10 秒動いた読み手で送ると 0.25 秒後に -2 で終わり、10 秒後に残り 0。直す前の main 3091a782 では、1.06 秒の読み手で送って 7 つ残った（Q1421 の条件。1 秒でも直す前と後を見分けられる）。
    3. Ctrl-C なしで最後まで: 3768b4c9 で 2 つの試験とも OK で、残り 0。
    4. 変えたファイル: `git diff main...HEAD` の tickets/ の外は上の 3 つだけ。
    5. 全体試験: 32e1ed57 で `bash scripts/test-all.sh` が終了値 0（shared gate 408 件）。32e1ed57 から候補版までに変わったのは tickets/ の下の記録だけ。
    
    ## 利用者が確かめる方法
    
    配布元の worktree で、claude と codex を PATH から外して `bash tickets/261217-105916-ctrl-c-leaves-fake-reader/tests/test-ticket-local.sh` を回す（約 2 分）。5 行とも `ok` で終了値 0 なら AC 1・3 を満たす。AC 2 は `python3 -I tickets/261217-105916-ctrl-c-leaves-fake-reader/tests/interrupt_shared_gate.py "$PWD" <新しいディレクトリ>` を回し、最後の行が「Processes naming the test root after 10s: 0」で終了値 0 なら満たす（全体試験の途中まで回るので数分かかる）。
    
    ## 未確認・懸念・引き継ぎ
    
    - Linux では試していない。確かめたのは macOS（Python 3.14）だけ。
    - SIGTERM で止めたときに残る件は範囲の外で、GitHub issue 259 に起票した。
    - shared gate の中で `Fixture` を継がない試験を後始末の最中に止める場面は、読んで判断しただけで回していない（差分の読み手 review-3 も同じ）。
    - 反例の読み手の注意点: チケットの試験の cleanup の回は、待ちが 120 秒で切れても送る。この試験の読み手は後始末でしか終わらないので、判定は崩れない。
    - 試験の木（/var/folders の下）が1つ、再現の途中で SIGTERM で止めたために残っている（監督の指示でそのまま）。
    
    候補版 ee4ba781d5d09125789d9ef8286b46f0c1f15875 で閉じてよいなら Q3=1、直すことがあれば Q3=2 と内容を返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `ee4ba781d5d09125789d9ef8286b46f0c1f15875`。初回合意の版 `e5120e491c9ad17eb7c3777e266353b2521f9f3f`。再合意で改訂した版 `861df32c41c56dc0f54a02e1af7ebf52c5c214d6`。
    - 全体試験を通した版（`suite-pass`）`32e1ed574af426fe3781716f814e47d406985899`。その版から候補版までに変わったファイルは `tickets/261217-105916-ctrl-c-leaves-fake-reader/checklist.md`、`tickets/261217-105916-ctrl-c-leaves-fake-reader/coverage-results.json`、`tickets/261217-105916-ctrl-c-leaves-fake-reader/evidence.md`、`tickets/261217-105916-ctrl-c-leaves-fake-reader/suite-pass`、`tickets/261217-105916-ctrl-c-leaves-fake-reader/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-17T12:46:30Z@109c2be7c641b534e98378dd85be4c828ba4e423 | pdh（GitHub issue 255）: Ctrl-C で止めても偽の読み手が残らない直しを候補版 ee4ba781 で閉じてよいか（会話の Q1422）
    Q3=1（会話の Q1422=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。根拠: 依頼者の「バグチケは全部進めて」。候補版 ee4ba781d5d09125789d9ef8286b46f0c1f15875 で閉じてよい）

