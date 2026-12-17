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

