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

