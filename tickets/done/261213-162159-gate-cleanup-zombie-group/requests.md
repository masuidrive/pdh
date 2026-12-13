## Q1 open | human | 2026-12-13T16:36:54Z#human-agreement | pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直すチケットの、完了条件（AC）を決めてください
    pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直すチケットの、完了条件（AC）を決めてください
    
    ## 背景と理由
    
    - 起きること: 全体試験（macOS）で、gate の試験 `NextTest` の1つが、試験の中身ではなく後始末 `stop_workers` の `os.killpg` で `PermissionError` を出して ERROR になり、全体試験が失敗で終わることがある。12/14 に全体試験6回中1回起きた。1回ごとに回し直しで約4分かかり、チケットの全体試験で起きると回し直すまで先に進めない。
    - 原因（PM が再現して確かめた。本物の claude・codex は起こしていない）: macOS は、process group に、終わって回収を待つ process（zombie）だけが残っているとき、`killpg` に `PermissionError` を返す（Linux は成功を返す）。後始末は GitHub issue 208 のチケットで入った形で、worker の supervisor（`pid.txt` の PID）に SIGKILL を送り、続けて同じ番号の process group に SIGKILL を送るが、`ProcessLookupError` だけを捕まえている。supervisor の子がもう終わっている所に後始末が来ると、SIGKILL で終わった supervisor を launchd が回収するまでのごく短い間に `killpg` が届き、`PermissionError` になる（同じ形を100回繰り返して1回起きた）。
    - もう1つの害: `PermissionError` が出ると後始末はそこで止まり、残りの worker を止めない。2つの worker を置いて確かめると、2つ目の生きている process group が残った。issue 208 が防いだ「偽の CLI が消えたあとに残った worker が本物の `claude`・`codex` を起こす」場面に、この道からまた入りうる。
    - 直し方の見込み: 2つの `stop_workers`（`tests/gate/test_pdh_status.py` の `NextTest` と `tests/gate/test_pdh_worker.py` の `WorkerTest`）で、`PermissionError` も捕まえて次へ進む。macOS が `PermissionError` を返すのは group に生きている process が無いときなので、止めるべき process は見逃さない。製品のコード（`scripts/`）は変えず、試験の数も全体試験の時間も増やさない。写しで試すと、例外が出ず、2つ目の group も止まった。
    
    ## 依頼者の言葉と、監督の選択（写したもの）
    
    - 依頼者の目標（監督が渡したもの）: 「pdhをsimpleにすることです。性能をおとさずに。」
    - 依頼者の決まり（12/08 の問いの答え、監督が渡したもの）: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。このチケットを起票してすぐ直すと決めたのは監督の選択で、依頼者の答えではない。
    - 依頼者の決まり: 「coding botは触らなくていい」（`github-bot/` は変えない）。
    - issue の本文（監督が書いたもので、依頼者の言葉ではない）: 起きることと頻度（6回中1回）、1回の損失（回し直し約4分）、いつ見直すか（すぐ）。
    
    ## 今回の完了条件（AC。PM が書いたもの）
    
    1. `tests/gate/test_pdh_status.py` の `NextTest` と `tests/gate/test_pdh_worker.py` の `WorkerTest` の後始末 `stop_workers` は、`rc.txt` の無い worker の `pid.txt` の PID の process group に SIGKILL を送って OS が `PermissionError` を返したとき、例外を出さず（その試験を ERROR にせず）、そのあとの `rc.txt` の無い worker の supervisor とその process group にも SIGKILL を送る。これを、macOS で、`rc.txt` の無い worker を2つ、それぞれの `stop_workers` が止める対象として（`NextTest` では `.git/pdh-workers/workers.json` に、`WorkerTest` ではそれに加えて `started` に）この順に置き、1つ目の `pid.txt` を、終わって回収されていない process（zombie）だけが入った process group の先頭の PID に、2つ目の `pid.txt` を、生きている process group（先頭とその子）の先頭の PID にして、2つの `stop_workers` を呼ぶチケットの試験で確かめる。直す前の版では2つとも `PermissionError` を出し、2つ目の process group が生きて残る
    2. 直したあとの版でも、GitHub issue 208 のチケットの試験（`tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`）を macOS と Linux のコンテナ（`--linux`）で回すと、どちらも試験がすべて通り、見張りの行は0行のまま
    3. このチケットの差分で、`tickets/` の外で変えるのは `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけで、`def test_` の行を足さない
    
    誰が何をできるようになるか: PDH の配布元で開発する人と、その全体試験を回す PM・worker が、macOS でも、後始末の `PermissionError` で全体試験が落ちず、後始末が途中で止まって worker が残る心配なく、全体試験を回せる。製品に PDH を入れて使う人には直接の変化は無い。
    
    ## 今回やらないこと（PM が決まりで選んだもの）
    
    - gate の全体試験そのものが macOS で通ることは AC に足さない。PDH-check-readiness の全体試験（どのチケットにも付く AC）で確かめる。
    - `tests/gate/test_pdh_status.py` の 5615 行の `os.killpg(caller.pid, …)` は直さない。caller は `exec sleep 60` で試験の待ちの上限（15 秒）より長く生きているので、zombie だけの group にならない。今の版で正しく動く場面として、起票も known-limits への記入もしない。
    
    ## 確かめた前提
    
    - AC ごとの前提は実物で確かめた。確かめられなかった前提は無い。AC2 は、直す前の版（main 2353eca0）で issue 208 のチケットの試験を macOS と Linux のコンテナで回し、どちらも試験がすべて通り、見張りは0行だった。
    
    ## 選んでください
    
    - `Q1=1`（推奨）上の AC1〜3 で進める。全体試験が後始末で落ちて回し直す時間（Brief の「AC に要る以上の時間をかけられる」）と、後始末が途中で止まって残った worker が本物の CLI を起こしうる道（Brief の「実データや認証が、許した環境と送信先の外で使われる」）を、試験の後始末の `except` を広げるだけで塞ぐ。保守するコードは増えず、試験の数も全体試験の時間も増えない。失うもの: 2つのファイルに小さな差分が入る。
    - `Q1=2` 直さず、docs/known-limits.md に「macOS の全体試験がまれに後始末の PermissionError で落ちる。回し直す」と書いて受け入れる。得るもの: 差分が無い。失うもの: 全体試験6回に1回ほど約4分の回し直しが続き、後始末が途中で止まって worker が残る道も残る。
    - 自由記述: AC の文の直しや、ほかの向きがあれば書いてください。
    
    返し方: `Q1=1` のように番号で返してください。1 なら、この AC で着手し（`./ticket.sh start`）、実装と確かめのあと、完了の承認をお願いします。

## Q1 closed | human | 2026-12-13T16:37:40Z@d627e7158e6a1f04682178ebf4851dada56c735d | pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直すチケットの、完了条件（AC）を決めてください
    Q900=1（記録の Q1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: 依頼者が 12/08 に Q373 で決めた「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して」に当たる、issue 211 の「いつ見直すか」は「すぐ」、except を広げるだけで scripts/ も試験の数も変えない形は依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う。AC1〜3 で進める）

## Q2 open | human | 2026-12-13T17:10:00Z#approval | pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直したチケットを、候補版 3423f678 で閉じてよいか決めてください
    pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直したチケットを、候補版 3423f678 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    - 対象: PDH の配布元で開発する人と、その全体試験（`bash scripts/test-all.sh`）を回す PM・worker。macOS（`setsid` の無い道）。
    - できるようになったこと: gate の試験 `NextTest`（`tests/gate/test_pdh_status.py`）と `WorkerTest`（`tests/gate/test_pdh_worker.py`）の後始末 `stop_workers` が、worker の process group に SIGKILL を送って macOS が `PermissionError` を返しても、例外を出さずに次の worker へ進む。そのため、後始末で試験が ERROR になって全体試験が落ちることがなくなり、後始末が途中で止まって残りの worker が生きて残ることもなくなった。
    - 原因: macOS は、process group に、終わって回収を待つ process（zombie）だけが残っているとき、`killpg` に `PermissionError` を返す（Linux は成功を返す）。後始末は `ProcessLookupError` だけを捕まえていたので、SIGKILL で終わった supervisor が回収される前のごく短い間に `killpg` が届くと例外になり、残りの worker を止めずに終わっていた。
    - 変えたこと: 2つの `stop_workers` で、`os.kill` と `os.killpg` の例外を `contextlib.suppress(ProcessLookupError, PermissionError)` で抑えるようにした（2ファイルで import 1行、コメント1行、`try`/`except` の書き換え）。`scripts/` は変えず、試験の数も変えていない。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. 後始末が `PermissionError` で止まらず、続く worker も止める（macOS）: チケットの試験 `tests/test-ticket-local.sh` で確かめた。試験は、先に、zombie だけの group への `killpg` が `PermissionError` を返すことを確かめる。そのあと zombie の group の worker と生きている group の worker をこの順に置いて、2つの `stop_workers` を呼ぶ。候補版 a078f47b（製品の差分は候補版と同じ）では2つとも例外を出さず、2つ目の group も止まって終了値0。直す前の版 e8afc76e では2つとも `PermissionError`、2つ目の group が残って終了値1。
    2. GitHub issue 208 のチケットの試験が引き続き通る: d435c3a3（製品の差分は候補版と同じ）で macOS と Linux のコンテナの両方を回した。`WorkerTest` 3試験と `NextTest` 96試験が通り、見張りは各0行、終了値0。
    3. 差分の範囲: 初回合意の版からの差分で、`tickets/` の外で変わったのは `tests/gate/test_pdh_status.py` と `tests/gate/test_pdh_worker.py` だけ。足した `def test_` は0行。
    
    ## 読み手と全体試験
    
    - 反例の読み手（42d0dc70）は、zombie の親を別の process にし、zombie だけの group に zombie を2つ入れた場面を試した。違反は出ず、判定は ok。
    - 差分の読み手（42d0dc70）の指摘は無く、判定は ok。
    - 全体試験 suite-1（42d0dc70）は通った。その版から候補版までに変わったのはチケットの記録だけ。
    - main とのぶつかり: main は start のあと進んでいない（6c3f7cfb）。`git merge-tree` もぶつからなかった。
    
    ## 利用者が確かめる方法
    
    このチケットの worktree で、`bash tickets/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh` を macOS で回す。2行とも `no exception; live group left running: False` が出て、終了値が0なら直っている。引数に `e8afc76e` を渡すと、直す前の版で2行とも `PermissionError` が出て、終了値が1になる。
    
    ## 懸念と確かめていないこと
    
    - 実際の全体試験での再発が無いことは、まれ（12/14 の観察で6回中1回）にしか起きないため、回数では確かめていない。原因の場面は、チケットの試験で毎回作って確かめている。
    - `tickets/*/workers.json` 側に置いた worker の場面と、`pid.txt` の値が異常な場面は、AC の外として試していない。
    - このチケットで起票したものは無い。作業の中で見つけた `scripts/pdh.py` の `run_suite_probe` の `killpg` の件（同じ macOS の振る舞いで、ごくまれに `PermissionError` が漏れうる）は、監督に渡して扱ってもらっている。
    
    ## 選んでください
    
    - `Q2=1`（推奨）候補版 `3423f6783eda29de64f22926af9731390125e3e5` で閉じてよい。AC1〜3 を候補版と同じ製品の差分の版で確かめ、全体試験も通った。閉じると、以後の全体試験がこの後始末で落ちなくなる（Brief の「AC に要る以上の時間をかけられる」を防ぐ）。
    - `Q2=2` 差し戻す。直してほしいことを書いてください（実装に戻る）。
    
    返し方: `Q2=1` のように番号で返してください。1 なら、承認を記録し、close の番を受けてから `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `3423f6783eda29de64f22926af9731390125e3e5`。初回合意の版 `e8afc76e11decb5eb00a73dfae1609213c7c8356`。
    - 全体試験を通した版（`suite-pass`）`42d0dc704cc02339b7e70196faf0960c08c0fdf7`。その版から候補版までに変わったファイルは `tickets/261213-162159-gate-cleanup-zombie-group/evidence.md`、`tickets/261213-162159-gate-cleanup-zombie-group/progress.md`、`tickets/261213-162159-gate-cleanup-zombie-group/suite-pass`、`tickets/261213-162159-gate-cleanup-zombie-group/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-13T17:10:56Z@b2c03a34c0891f87e4af8254dec18cb77a4d8ccd | pdh（GitHub issue 211）: gate の試験の後始末が macOS で PermissionError を出して全体試験を落とすことを直したチケットを、候補版 3423f678 で閉じてよいか決めてください
    Q901=1（記録の Q2。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。候補版 3423f678 で閉じてよい。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...3423f678 の tickets の外は tests/gate/test_pdh_status.py と test_pdh_worker.py の stop_workers と import だけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、監督の clone でチケットの試験が候補版で rc=0・2つとも例外なしで生きた group も止まる、e8afc76e では rc=1・2つとも PermissionError で生きた group が残る、suite-pass 42d0dc70 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。監督が伝えた）

