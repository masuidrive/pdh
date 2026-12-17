## Q1 open | human | 2026-12-17T13:02:51Z#human-agreement@47808b2e8e47a65bd1fd58cdd23f7b9c5d8d3af4 | pdh（GitHub issue 259）: SIGTERM で止めると偽の読み手が残る件を下の AC で直してよいか（会話の Q1450）
    pdh（GitHub issue 259）: shared gate の試験を SIGTERM で途中で止めると偽の読み手が手元に残る件を、下の AC で直してよいかを決めてください（AC を聞いた版 47808b2e）。会話の問いの番号は Q1450。
    
    ## 背景と理由
    
    依頼は依頼者の「バグチケは全部進めて」。issue 259 は #255（Ctrl-C）の作業中に PM が見つけて起票したもの。12/17 に、#255 の直しが入った main be7f56d8 で再現を確かめた。
    
    ### 依頼者の言葉から写した向き（出典: GitHub issue 259 の本文、監督の指示）
    
    - 試験を途中で SIGTERM で止めても、試験が起こしたプロセスは残らないはず（issue 259）。SIGTERM は CI がジョブを止めるときや agent の shell の時間切れで送られる。
    - SIGKILL は扱えないので範囲に入れない。Linux（Docker）でも確かめられるなら AC に入れてよい（監督の指示）。
    
    ### PM が解釈して足した部分
    
    - 止め方を 3 つに分けた（AC 1）: 読み手が見えた直後に group へ、後始末の最中に group へ（#255 の反例と同じ場面）、unittest のプロセスだけへ（agent の shell の時間切れが一番上のプロセスにだけ送る場面）。
    - 全体を止める場面（AC 2）、Linux で1つの試験を止める場面（AC 3）、#255 の Ctrl-C の振る舞いを保つこと（AC 4）を入れた。
    - 直す所は試験の仕組み（tests/gate/ と tools/ の 3 つ）に限り、製品の scripts/ は変えない（AC 5）。
    
    ### 確かめたこと（main be7f56d8）
    
    - 試験を1つずつ回して SIGTERM: group へ送ると 6 個と 2 個、後始末の最中に送ると 5 個、unittest のプロセスだけへ送ると 14 個と 5 個が残った（偽の読み手と spawn-worker.sh を含む）。
    - PDH_SUITE_RERUN=1 bash scripts/test-all.sh を 1.06 秒動いた読み手で止めると、10 個が残った。
    - Docker の Ubuntu 24.04（Python 3.12）でも、前の試験で 3 個が残った。
    - 原因の見立て: 試験の後始末は Ctrl-C なら #255 の直しで走るが、SIGTERM では Python が後始末をせずに終わる。偽の読み手は spawn-worker.sh が別の session・group に出すので、SIGTERM は届かない。
    
    ## AC（scope.md の全文）
    
    1. 配布元の手元の macOS で、`tools/test-shared-gate.sh` と同じく写した木の `tests/gate` から `python3 -B -m unittest` で試験を1つずつ回し、次の 3 つの場面で SIGTERM を送ると、どの場面でも unittest は 60 秒以内に 0 以外の終了値で終わり、終わってから 10 秒後に、command line か作業ディレクトリに写した木のパスを含む（部分一致。macOS では `/private` が前に付く）プロセスが 1 つも残らない。(a) `test_pdh_status.NextTest.test_readers_and_suite_start_together_and_block_all_new_work` と `test_pdh_status.NextTest.test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader` のそれぞれで、偽の読み手（試験が置いた `-fake/bin/claude`）が見えた直後に、unittest のプロセスグループへ送る。(b) 前の試験で、試験の後始末が2つの偽の読み手の1つ目を止めた瞬間（読み手を起こした `spawn-worker.sh` の1つが終わった瞬間）に、プロセスグループへ送る。(c) 2つの試験のそれぞれで、偽の読み手が見えた直後に、unittest のプロセスだけへ送る。直す前の main be7f56d8 では、(a) で 6 個と 2 個、(b) で 5 個、(c) で 14 個と 5 個が残る（どれも偽の読み手と `spawn-worker.sh` を含む）
    2. 配布元の手元の macOS で `PDH_SUITE_RERUN=1 bash scripts/test-all.sh` を新しいプロセスグループで起こし、shared gate の試験の偽の読み手が 1 秒以上動いている間に、その `scripts/test-all.sh` を起こしたプロセスグループへ SIGTERM を送ると、`scripts/test-all.sh` は 180 秒以内に 0 以外の終了値で終わり、終わってから 10 秒後に、command line か作業ディレクトリにその回の shared gate の試験の木（`tools/test-shared-gate.sh` が `mktemp -d` で作った場所）のパスを含むプロセスが 1 つも残らない。直す前の main be7f56d8 では 10 個が残る
    3. Linux（Docker の Ubuntu 24.04 に python3・git・ps・lsof を入れたコンテナ。repo を読み取り専用で入れる）で、1 つ目の AC の (a) を前の試験で回すと、unittest は 60 秒以内に 0 以外の終了値で終わり、終わってから 10 秒後に、コンテナの中で数えて、command line か作業ディレクトリに写した木のパスを含むプロセスが 1 つも残らない。コンテナの PID 1 は数える側のスクリプトを起こす shell で、数え終わるまで残り、数えないのはその shell と数える側のスクリプトだけ。直す前の main be7f56d8 では、偽の読み手と `spawn-worker.sh` を含む 3 個が残る
    4. Ctrl-C（SIGINT）で止めたときと最後まで回したときに残らないことは、閉じる版でも GitHub issue 255 と同じに保たれる。repo のルートで `bash tickets/done/261217-105916-ctrl-c-leaves-fake-reader/tests/test-ticket-local.sh "$PWD"` が 5 行とも ok で終了値 0 になり、`python3 -I tickets/done/261217-105916-ctrl-c-leaves-fake-reader/tests/interrupt_shared_gate.py "$PWD" <新しいディレクトリ>`（`scripts/test-all.sh` を 1 秒以上動いた偽の読み手で Ctrl-C と同じく止める）が終了値 0 で終わる
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`tests/gate/` の下のファイル、`tools/test-shared-gate.sh`・`tools/run-shared-gate.py`・`tools/test-all.sh`、`docs/known-limits.md`（このチケットで受け入れる制約の行を足すときだけ）に収まる。`scripts/`・`checks/`・`skills/`・この repo に入れた写しの `pdh/` は変わらない
    6. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - SIGKILL で止める場面（受けた側が後始末できない。CI が SIGTERM のあとに SIGKILL を送る場合も、SIGKILL の時点では同じ）。
    - scripts/test-all.sh の一番上のプロセスだけへ SIGTERM を送る場面。下の試験は止まらずに最後まで回り、自分で後始末する見込み（確かめていない）。
    - Linux で scripts/test-all.sh 全体を止める場面（コンテナに node などを揃える手間に比べ、Linux で違うのは spawn-worker.sh の setsid だけで、AC 3 で覆う）。
    - GitHub issue 258（製品の全体試験の時間切れ）。
    
    ## 確かめられなかった前提
    
    - CI や agent の shell が実際に group へ送るのか一番上のプロセスだけへ送るのかは観察していない（どちらも AC 1 で覆う）。
    - scripts/test-all.sh の一番上だけへ送ったときに下が自分で後始末するか（範囲の外にした理由。確かめていない）。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘（progress.md の ac-read の行）に従い、AC 4 の #255 の試験に repo のルートを渡す形にし（main be7f56d8 で 5 行とも ok を確かめた）、AC 2 の送り先を test-all.sh を起こした group と書き、AC 3 で数える場所（コンテナの中）と除くものを書き、AC 1 の場面を (a)〜(c) に分けた。
    - 読み手が挙げた「一番上のプロセスだけへ送る」場面は、unittest について AC 1 の (c) に入れた。scripts/test-all.sh の一番上だけ、Linux の全体、SIGKILL は上の「今回やらないこと」にした。起票はしていない。
    
    ## 依頼と返し方
    
    - **Q1=1（推奨）** AC 1〜6 のまま進める。
    - **Q1=2** Linux の AC 3 を外して進める（macOS だけで確かめる）。Docker の image を用意する手間が減るが、CI（Linux）で同じ形で直ったかを確かめない。
    - 別の案や AC の文の直しは、自由に書いてください。
    
    返事を受けたら、その番号と内容を first-agreement に記録して ./ticket.sh start へ進みます。

## Q1 closed | human | 2026-12-17T13:03:21Z@5ab081f1da5f817e7fb0cbeaf5ba7fcd1dcdb931 | pdh（GitHub issue 259）: SIGTERM で止めると偽の読み手が残る件を下の AC で直してよいか（会話の Q1450）
    Q1=1（会話の Q1450=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 を版 47808b2e のとおり合意。決まり: 依頼者の「バグチケは全部進めて」。issue 259 の場面は Linux でも起き再現できているので、AC 3 を外すと再現した場面を確かめないことになり、案 2 を選ぶ理由が無い。scripts/test-all.sh の一番上だけへ送る場面は、確かめないまま閉じるなら承認の依頼の未確認の条件に書く）

## Q2 open | human | 2026-12-17T13:36:20Z#approval@9db794bb23c0e8f44b39bdc49a88bcea1045149f | pdh（GitHub issue 259）: SIGTERM で止めても偽の読み手が残らない直しを候補版 9db794bb で閉じてよいか（会話の Q1451）
    pdh（GitHub issue 259）: shared gate の試験を SIGTERM で途中で止めても偽の読み手が残らない直しを、候補版 9db794bb で閉じてよいかを決めてください（会話の問いの番号は Q1451）。
    
    ## このチケットで達成したこと
    
    配布元で PDH を直す人や agent が、shared gate の試験を SIGTERM で途中で止めても（CI がジョブを止める、agent の shell の時間切れ）、試験が起こした偽の読み手（試験用の偽の `claude`）と `spawn-worker.sh` が残らなくなった。macOS と Linux（Docker の Ubuntu 24.04）で確かめた。
    
    - 試験を1つずつ回すときは、プロセスグループへ送っても、unittest のプロセスだけへ送っても、後始末の最中に送っても残らない。
    - `bash scripts/test-all.sh` 全体を止めたときも残らない。
    - 止めたときの終了値は 0 以外のまま。Ctrl-C で止めたときと最後まで回したときの動き（GitHub issue 255）は変わらない。
    
    直し方: 試験の途中の SIGTERM を Ctrl-C と同じ後始末の道に通し、後始末の最中の SIGTERM は後始末が終わるまで保留する。shared gate の親は SIGTERM を受けても shard の後始末が終わるのを待ち、shell は試験の木をそれまで消さない。変えたのは試験の仕組みだけで、次の 5 つ。
    
    - `tests/gate/test_pdh_cleanup.py`
    - `tests/gate/test_pdh_status.py`
    - `tools/run-shared-gate.py`
    - `tools/test-shared-gate.sh`
    - `tools/test-all.sh`
    
    ## AC ごとの確かめ（版は 36cd6c8c。全体試験だけ e901b31a。そのあとの変更は tickets/ の下の記録だけ）
    
    1. 試験を1つずつ止める: チケットの試験 `tests/test-ticket-local.sh` が 5 行とも ok。止め方は、読み手が見えた直後に group へ（2 つの試験）、後始末の最中に group へ、unittest だけへ（2 つの試験）。直す前の木では 5 行とも NG（5・4・5・15・4 個が残る）。
    2. 全体を止める: 1.09 秒動いた読み手の所で group に SIGTERM を送ると、`scripts/test-all.sh` は -15 ですぐ終わり、10 秒後に残り 0。直す前の main be7f56d8 では 10 個残った。
    3. Linux: `tests/test-linux.sh`（Docker の Ubuntu 24.04、Python 3.12）が ok で、コンテナの中で残り 0。直す前の木では 10 個残った。
    4. Ctrl-C の振る舞い: #255 のチケットの試験に repo のルートを渡すと 5 行とも ok。#255 の全体を Ctrl-C で止める試験も、0.19 秒で -2 で終わり、残り 0。
    5. tickets/ の外の差分は上の 5 つだけ。
    6. 全体試験は e901b31a で `bash scripts/test-all.sh` が終了値 0（shared gate 408 件）。
    
    反例の読み手と差分の読み手の判定は、どちらも ok（evidence.md）。
    
    ## 利用者が確かめる方法
    
    配布元の worktree で、claude と codex を PATH から外して回す。
    
    - AC 1: `bash tickets/261217-125550-sigterm-leaves-fake-reader/tests/test-ticket-local.sh`（約 2 分）。5 行とも `C1 ok` で終了値 0 なら満たす。
    - AC 3: `bash tickets/261217-125550-sigterm-leaves-fake-reader/tests/test-linux.sh`（Docker が要る）。`C3 ok linux` なら満たす。
    - AC 2: `SEND=SIGTERM python3 -I tickets/261217-125550-sigterm-leaves-fake-reader/tests/interrupt_shared_gate.py "$PWD" <新しいディレクトリ>`。最後の行が「Processes naming the test root after 10s: 0」で終了値 0 なら満たす（全体試験の途中まで回るので数分かかる）。
    
    ## 未確認・懸念・引き継ぎ
    
    - `scripts/test-all.sh` の一番上のプロセスだけへ SIGTERM を送る場面は確かめていない。下の試験は止まらずに最後まで回り、自分で後始末する見込み。
    - 反例の読み手が、コードを読んで狭い窓を見つけた。2つ目の読み手を起こす `spawn-worker.sh` の launcher が、supervisor を出してから pid.txt を書くまでの間に SIGTERM が届くと、後始末が読み手を見つけない。読み手が 28 回、PM が 6 回試して、一度も当たらなかった。launcher は `scripts/` にあり、このチケットでは変えられない。Ctrl-C でも同じ形。当たったという報告が出たら別の issue で扱う。
    - 差分の読み手の軽い指摘 2 件は直していない。
      - `run-shared-gate.py` の、shard を起こす前に SIGTERM が届いたときの分岐。AC の場面では働かないが、失敗を成功に見せない。
      - チケットの試験の、待ちが 120 秒で切れる場合。
    - 全体を止めたあと、10 秒の余裕のうち約 8 秒が残る（読み手が測った 1 回では、残りのプロセスは 1.70 秒で 0 になった）。
    - SIGKILL、Linux で全体を止める場面、issue 258 は範囲の外。
    - Docker の image `pdh259-ac3:local`・`pdh259-ubuntu-py-lsof:local` と、終わったコンテナ（名前が `pdh259-` で始まる）を手元に残してある。
    
    候補版 9db794bb23c0e8f44b39bdc49a88bcea1045149f で閉じてよいなら Q2=1、直すことがあれば Q2=2 と内容を返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `9db794bb23c0e8f44b39bdc49a88bcea1045149f`。初回合意の版 `47808b2e8e47a65bd1fd58cdd23f7b9c5d8d3af4`。
    - 全体試験を通した版（`suite-pass`）`e901b31ab41a54f16e0eca3942f0d357c95f350b`。その版から候補版までに変わったファイルは `tickets/261217-125550-sigterm-leaves-fake-reader/checklist.md`、`tickets/261217-125550-sigterm-leaves-fake-reader/coverage-results.json`、`tickets/261217-125550-sigterm-leaves-fake-reader/evidence.md`、`tickets/261217-125550-sigterm-leaves-fake-reader/suite-pass`、`tickets/261217-125550-sigterm-leaves-fake-reader/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T13:38:11Z@9653f65d1d47680856eeb56cb6fcf386381f08d6 | pdh（GitHub issue 259）: SIGTERM で止めても偽の読み手が残らない直しを候補版 9db794bb で閉じてよいか（会話の Q1451）
    Q2=1（会話の Q1451=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。根拠: 依頼者の「バグチケは全部進めて」。候補版 9db794bb23c0e8f44b39bdc49a88bcea1045149f で閉じてよい。launcher が pid.txt を書く前の窓は、当たった報告が出たら起票する）

