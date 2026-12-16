## Q1 open | human | 2026-12-16T00:11:20Z#human-agreement | Q1. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 完了条件（AC）5件に合意してください
    Q1. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 完了条件（AC）5件に合意してください
    
    ## 背景と理由
    
    `--init` なしのコンテナでは、kill された worker の supervisor が zombie として残る。`kill -0` は zombie にも成功するため、`pdh.py worker wait` が LOST と言わず RUNNING と言い続け、PM は動いていない worker を待ち続ける。コンテナで全体試験を回すと gate の1件が落ちる。
    
    今の main（0bf201be）で確かめたこと:
    - ubuntu 24.04 のコンテナ（root でない利用者、`--init` なし、試験の python3 が PID 1）で gate の `test_pdh_worker` を回すと、20件のうち `test_running_killed_and_lost_workers_are_told_apart` だけが落ちる。`--init` を付けると通る。
    - 同じコンテナで、kill した supervisor の `/proc/<pid>/stat` の状態は `Z`、`spawn-worker.sh --wait` は `alive=yes` を出す。root でない利用者でも `/proc` を読める。
    
    ## 依頼者の言葉（出典つき）
    
    - 「バグチケは全部進めて」（監督から受け取った依頼）。
    - issue 205 の本文:「本来は、終了コードを残さずに消えた worker として LOST と言うはずです」。
    
    ## 誰が何をできるようになるか
    
    PDH を Linux のコンテナ（PID 1 が終わった子を回収しないもの）で動かす人の PM が、SIGKILL や OOM で消えた worker を10秒以内に LOST と知り、起こし直すか先へ進むかを決められる。
    
    ## AC（scope.md の全文）
    
    1. Linux のコンテナで PID 1 が終わった子を回収しないとき（ubuntu 24.04 に python3 と git を入れた image を `docker run` で `--init` なしに、root でない利用者で起こし、試験を回す `python3` を PID 1 にする）、worker の supervisor と子を SIGKILL で止めると、止めてから 10 秒以内に、`pdh.py status` が worker の状態を見る関数（`pdh_worker.observed`）が RUNNING でなく LOST を返し、`pdh.py worker wait <名前> --seconds 0` は1行目に `LOST name=<名前> engine=<engine> dir=<出力ディレクトリ>` を出して終了コード 5 で終わり、記録の state を LOST にする。これを、閉じる版の gate の `test_pdh_worker.WorkerTest.test_running_killed_and_lost_workers_are_told_apart` を、`tools/test-shared-gate.sh` と同じ配置（閉じる版の `scripts/` を `pdh/scripts/` に置く）でそのコンテナで回して確かめる。`scripts/` だけを直す前の版（main 0bf201be）のものにした配置では、同じ試験が kill のあとの待ちの loop（`assertLess`）で落ちる
    2. 同じコンテナで zombie になった supervisor について、`scripts/spawn-worker.sh --wait <出力ディレクトリ> 0` は `alive=no` を出す（直す前は `alive=yes`）
    3. 動いている worker は今までどおり RUNNING と言う。生死の判断を変えるのは、`/proc/<pid>/stat` が supervisor の状態を `Z`（zombie）と示すときだけで、`/proc` が無いか読めないとき、signal が拒まれる（EPERM）ときは今までどおりに判断する。閉じる版の gate の `test_pdh_worker` の試験は、AC 1 の配置とコンテナで `--init` なしと `--init` 付きの両方で全部通る
    4. 初回合意の版から閉じる版までの差分で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_worker.py` と `scripts/spawn-worker.sh` だけ。`pdh/`（写し）は変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## PM が解釈して足したこと
    
    - AC 2: `worker wait` が LOST と言うには `spawn-worker.sh --wait` の `alive=no` も要るので、`--wait` の出力も変わる。使い方を書いた入口なので結果を AC に挙げた。
    - AC 3 の「`Z` のときだけ変える」: AC の読み手の指摘（sandbox の中では signal が EPERM で拒まれ、今は「いる」と数えている。見分け方を変えると走っている worker を LOST と言いうる）を受けて、判断を変える場面を狭めた。
    - AC 4: 依頼に付いた決まり（ついでの直しを入れない、`pdh/` の写しを直さない）を観察できる形にした。試験は足さない。既存の gate の試験がコンテナでこの違反を拾い、通常の全体試験が回る macOS ではこの zombie は起きない（launchd が回収する）。直した結果に制約が残ると分かったら合意に戻る。
    
    ## 今回やらないこと
    
    - GitHub Actions の `container:` の job など、ほかの回収しない PID 1 の環境での確認（判断は PID 1 の種類によらず supervisor の状態だけで決まる）。
    - 通常の全体試験にコンテナの試験を足すこと。
    - `pdh/`（写し）の入れ替え。
    
    ## 確かめられなかった前提
    
    無し（ac-check の5行はどれも main 0bf201be で実物を確かめた）。
    
    ## 依頼と返し方
    
    - `Q1=1`（推奨）この AC 5件で進める。コンテナで消えた worker を PM が LOST と知れるようになり、Brief の「答えたあとは見張らずに待てる」がコンテナでも成り立つ。
    - `Q1=2` AC を直す（直す点を添える）。
    返事を受けたら初回合意を記録し、`./ticket.sh start` して実装の worker を起こす。

## Q1 closed | human | 2026-12-16T00:51:18Z@01992c0b79534f6f2c8859cbdb5c5552159492fa | Q1. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 完了条件（AC）5件に合意してください
    Q1=1（会話の Q980。この AC 5件で進める。試験は足さない）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。理由: AC は issue の「LOST と言うはず」をそのまま観察する形で、既存の gate 試験がコンテナで違反を拾うので、Linux でしか回らない試験を足すのは原則 3（AC に要る以上のコードを書かない）に反する（監督が伝えた）

## Q2 open | human | 2026-12-16T03:49:37Z#approval | Q2. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 候補版 805c01e05c7951da581d6b760fd6920cf5738983 を閉じてよいかを決めてください
    Q2. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 候補版 805c01e05c7951da581d6b760fd6920cf5738983 を閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    PID 1 が終わった子を回収しない Linux のコンテナ（`docker run` を `--init` なしで起こしたものなど）で PDH を動かす人の PM が、SIGKILL や OOM で消えた worker を、RUNNING と待ち続けずに10秒以内に LOST と知れるようになった。`pdh.py worker wait` は `LOST name=… dir=…` と終了コード 5 を返して記録の state を LOST にし、`status` もその worker を動いているものとして数えない。`spawn-worker.sh --wait` も zombie の supervisor に `alive=no` を出す。
    
    直し方: worker の生死を `kill -0` だけで見ていた2か所（`scripts/pdh_worker.py` の `supervised`、`scripts/spawn-worker.sh` の `--wait`）が、`kill -0` が通ったあと `/proc/<pid>/stat` を読み、状態が `Z`（zombie）なら「いない」とする。`/proc` が無いか読めないとき、signal が拒まれる（EPERM）ときは今までどおり。製品の差分は main に対してこの2ファイル、+18 / -3 行。
    
    結果を左右した試験の開始条件: ubuntu 24.04 に python3・git を入れた image、`--user 1000:1000`（root でない）、試験を回す `python3` を `exec` で PID 1 にする（PID 1 が bash だと引き取った子を回収して起きない）。
    
    ## AC ごとの確かめ（どれも候補版の製品と同じ e5d03a0a で確かめた。そのあと変わったのは `tickets/` の記録だけ）
    
    1. コンテナで kill した worker が10秒以内に LOST: チケットの試験で、`tools/test-shared-gate.sh` と同じ配置の gate の `test_running_killed_and_lost_workers_are_told_apart` が `--init` なし（pid=1、uid=1000）で通り、`scripts/` だけ直す前の版（0bf201be）にすると `assertLess` の待ちの loop で落ちた（evidence.md の1行目）。
    2. zombie の supervisor に `--wait` が `alive=no`: 同じ試験で、`/proc` が `state=Z ppid=1` を示す supervisor に、候補版は `alive=no`、直す前の版は `alive=yes`（2行目）。
    3. 動いている worker は RUNNING のまま: `--init` なしと付きの両方で gate の `test_pdh_worker` 20件が通った（走っている worker に `RUNNING` と 75 を返す前半を含む）。差分で `Z` のときだけ判断が変わることを、PM と差分の読み手が読んだ（3行目）。
    4. 変わるのは2ファイルだけ: `git diff --stat main..HEAD -- . ':!tickets'` が `scripts/pdh_worker.py` と `scripts/spawn-worker.sh` だけ。`pdh/` の写しは変えていない（4行目）。
    5. 全体試験: macOS で `bash scripts/test-all.sh` が終了値0（5行目、`suite-pass`）。
    
    読み手: 反例の読み手は、混雑で再開を待っている codex の worker を kill する場面を挙げた。PM が候補版でもコンテナで試し、LOST・終了コード 5・記録の state LOST で、1行目に前からある `resumes=0` の欄が入るだけだった。この欄は前からあり、このチケットの変更とは関係しないので、判定は ok。差分の読み手の指摘は無し。
    
    ## 利用者が確かめる方法
    
    - 準備: docker と image `pdh144-ubuntu-py:local`（ubuntu 24.04 + python3・git。`PDH_LINUX_IMAGE` で変えられる）。チケットの worktree で、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外す。
    - 操作: `./pdh/scripts/test-ticket-local.sh`（約2分）。
    - 成功の表示: 最後の行が `PASS: worker zombie checks (<HEAD> vs 0bf201be)`、終了値0。途中に `--init` なしと付きの `Ran 20 tests … OK`、直す前の版の `FAIL: test_running_killed_and_lost_workers_are_told_apart`、`alive=no` と `alive=yes` の2行が出る。
    
    ## 承認の前に知っておいてほしいこと
    
    - 通常の全体試験は macOS で回り、macOS では launchd が supervisor を回収するので、この zombie は起きない。この場面を見張るのはチケットの試験（コンテナ）だけで、通常の試験には足していない（AC の合意の Q980=1 で決めた）。
    - ほかのチケットの close で main が進んだため、main を3回取り込み、そのたびにチケットの試験・反例・全体試験を取り直した。製品の差分は変わっていない。
    - 見つけたほかの不具合を2つ監督に報告した（このチケットでは直さず、起票もしていない。起票は監督が決める）。(a) PATH に空の要素があって cwd に `codex` という名前のファイルがあると、`tests/test_install_minimal.py` の `path_without_codex` が落ちる。(b) 負荷が高いとき（load average 約150）、全体試験の1回で、全試験が通ったあとに `tools/test-all.sh` の見張りが偽の `claude` の呼び出しを検出して終了値1になった。同じ版で回し直すと通った。
    - このチケットで起票した issue は無い。合意のあとに known-limits に足した行も無い。
    
    ## 依頼と返し方
    
    - `Q2=1`（推奨）候補版 805c01e05c7951da581d6b760fd6920cf5738983 で閉じる。コンテナで消えた worker を PM が LOST と知れるようになり、Brief の「答えたあとは見張らずに待てる」がコンテナでも成り立つ。返事を受けたら承認を記録し、`./ticket.sh close` を監督の指示で実行する。
    - `Q2=2` 差し戻す（理由を添える）。理由に応じたステップに戻る。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `805c01e05c7951da581d6b760fd6920cf5738983`。初回合意の版 `5f6ff90f013c57adc97cc9851756896ec8b91638`。
    - 全体試験を通した版（`suite-pass`）`9862ae1403f2603cd9131eda24192d365c129a63`。その版から候補版までに変わったファイルは `tickets/261216-000531-zombie-worker-told-lost/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T03:51:28Z@1ce67b9b35d6a4ecd95cb45fadd35512828586f4 | Q2. PDH（配布元。チケット 261216-000531-zombie-worker-told-lost「--init なしのコンテナで kill された worker を LOST と言う」、GitHub issue 205）: 候補版 805c01e05c7951da581d6b760fd6920cf5738983 を閉じてよいかを決めてください
    Q2=1（会話の Q981。候補版 805c01e05c7951da581d6b760fd6920cf5738983 で閉じる）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。理由: AC 5件とも候補版で確かめられ、読み手の指摘も残っていない。監督が main との分かれ目からの差分（2ファイル）、merge-tree の衝突なし、suite-pass の版と候補版の tickets の外の差が無いこと、AC の文が初回合意から変わっていないことを確かめ、自分の clone でチケットの試験（コンテナ）を回して PASS を見た（監督が伝えた）

