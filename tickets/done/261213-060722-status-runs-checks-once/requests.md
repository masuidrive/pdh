## Q1 open | human | 2026-12-13T06:15:41Z#human-agreement | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにするチケットの、完了条件（AC）に合意してください。
    PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにするチケットの、完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    `status`（`next`・`request open` も同じ処理を通る）は、PDH-verify-behavior の番で `verify-checklist.sh` と `verify-coverage.sh` を自分で起こします。止まれば、その番の理由（「verify-checklist.sh が通る記録」など）を返します。通ると、PDH-check-readiness の番で同じ process の中から `ready` を呼びます。`ready` は `pdh/checks/` の検査のスクリプトをすべて起こすので、同じ版に同じ2本がもう一度回ります。
    
    12/13 に今の main（2e511b3e）で測り直しました。gate の試験の fixture（完了の承認を記録したあとの close の番）で `status` を20回ずつ打った中央値です。
    
    - 今の main: 1.737 秒、git の process 155
    - 試作: 1.273 秒（-0.46 秒、-27%）、git の process 114。試作は、`status` が呼ぶ `ready` でだけ2本を飛ばす1行の変更です（`ready` は2本を `status` が通したあとにしか呼ばれない）
    - 時間の差のほとんどは `verify-coverage.sh`（1回 0.43 秒、git 38）でした。issue の本文の「約 0.3 秒」は GitHub issue 203 の直しの前の値です
    - 試作では、close の番の `status`・`next`・`request open` の標準出力・標準エラー・終了コードは今の main と同じでした。`./ticket.sh close` が起こす `pdh.py ready` は、今までどおり4本すべてを起こします
    
    ## 依頼者がすでに決めた向き
    
    - 12/12（監督が伝えた依頼者の決定）: 起票を決め、「GitHub issue 203 のチケットが閉じたあと、status の時間を測り直すときに見直す」とした。issue 203 は 12/13 に閉じ、監督が着手を決めた。
    - 依頼者の大きな目標（原文）:「pdhをsimpleにすることです。性能をおとさずに。」
    - 依頼者の決まり（原文）:「coding botは触らなくていい」。`github-bot/` は変えない。
    - issue の本文（監督か PM が書いたもので、依頼者の言葉ではない）: 同じ版に同じ検査を2回回しており、本来は1回で足りる。直し方は書いていない。
    
    ## AC の全文（PM が書いた）
    
    1. 完了の承認を記録したあとの close の番のチケット（gate の試験の fixture、`tests/gate/test_pdh_git_calls.py` の `build_close_ticket(1)`。`status` が `step=PDH-close-ticket waiting=agent` を返す）で、`pdh.py status`・`pdh.py next`・宛先が人（既定）の `pdh.py request open` の1回の呼び出しが起こす `verify-checklist.sh` と `verify-coverage.sh` は、それぞれ1回（変える前の版は2回ずつ）。同じ fixture で、`./ticket.sh close` が `pre_close_command` で起こすのと同じ `pdh.py ready <チケット> <合意の版>` が起こす検査のスクリプトは、変える前の版と同じ
    2. 次の5つの場面のそれぞれで、変える前の版（このチケットの初回合意の版）と変えた版の `pdh.py status`・`pdh.py next`・宛先が人（既定）の `pdh.py request open`・`pdh.py ready <チケット> <合意の版>` の標準出力・標準エラー・終了コードが同じ。比べるときは、gate の試験の fixture の同じ commit で、`pdh/scripts/` と `pdh/checks/` を git が変更と数えない形（`git update-index --assume-unchanged`）で2つの版に入れ替えて打ち、`request open` が作った commit は版ごとに打つ前の commit に戻す。(1) 完了の承認を記録したあとの close の番、(2) 完了の承認を聞く番（`approval` の行が無い）、(3) `checklist.md` に `- [ ]` の行が残り `verify-checklist.sh` で止まる、(4) `coverage-results.json` が今の版の観察でなく `verify-coverage.sh` で止まる、(5) `pdh/checks/` に置いた、閉じたほかのチケットの検査（`closed-with-acceptance.sh`）でない検査のスクリプトが、標準出力と標準エラーに書いて 0 以外で終わる
    3. 上の close の番のチケットで、2つ目の AC と同じ入れ替え方で、変える前の版と変えた版の `pdh.py status` を交互に20回ずつ打つと、全40回が `step=PDH-close-ticket waiting=agent` を返し、1回の時間の中央値と、1回が起こす git の process の数が、どちらも変えた版のほうが小さい。両方の版の中央値と git の process の数を `evidence.md` に書く
    
    誰が何をできるようになるか（AC の読み手の答え）: coding agent（会話でも bot でも）と進み具合を見る人が、close の番で `status`・`next`・`request open` を打ったとき、同じ検査が二重に回らなくなり、返事が早くなる。止まる理由と次の操作は今と変わらない。
    
    ## PM が解釈して足したこと・決まりで選んだこと
    
    - 直し方は AC に書きません。実装の worker には、試作の形（`status` が呼ぶ `ready` でだけ2本を飛ばす）を先に考えるよう頼みます。コードを減らす形を優先するためです（依頼者の目標の原文）。
    - 1回の `status` の呼び出しのあいだに、ほかの process が HEAD かチケットの記録（`checklist.md`・`coverage-results.json`）を変える場面は、AC に入れていません。今の版でも `status` は証拠・反例・承認の記録を lock の外で読み、`ready` だけを lock の中で読み直しています。直すと2本は lock の外の1回だけになり、その窓が 0.5〜1 秒ほど広がります。`./ticket.sh close` の `ready` は今までどおり lock の中で4本すべてを起こすので、閉じる版の検査は変わりません。
    - AC の読み手（ac-read-1）の指摘で、`request open` の宛先、比べ方（入れ替え方と `request open` の commit の戻し方）、場面 (5) の検査の種類、測る条件（全40回が close の番を返す）を AC に書き足しました。
    - 読み手の「Python の中で同じ検査をすれば0回になる」には、AC を1回のままにしました。close の `ready` が起こすのは `pdh/checks/` のスクリプトなので、`status` も同じスクリプトの結果で判断するほうが、ずれが出ずコードも増えないためです。
    - 読み手が挙げた、AC が扱っていない場面（ほかの ready・test が lock を持っているあいだ、証拠を後回しにした場面、製品の大きさ、人が完了を決める場面）は、どれも今の版で正しく動き、この直しの対象でないので、AC に入れず、起票も known-limits への記入もしません（`next` の needs の決まり）。後回しの場面は `status` が `ready` を呼ばないので二重に回っておらず、通常の全体試験が見張ります。
    - `next --alternatives` は回しません。DB のスキーマも、外部が使う CLI の契約（引数・出力・終了コード）も変えないためです。
    
    ## 今回やらないこと
    
    - `pdh.py ready` と `./ticket.sh close` の検査の中身と順番は変えません。
    - `verify-coverage.sh` 自体を速くすることはしません。
    - `github-bot/` は変えません。
    
    ## 確かめられなかった前提
    
    - AC 2 の場面 (2)〜(5) は、試作ではまだ比べていません（close の番の (1) だけ比べた）。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）: この AC で進める。今の出力と止まる場面を変えずに、`status` 1回の時間をおよそ 4 分の 1 減らせます。Brief の「AC に要る以上の時間をかけられる」を減らし、検査は close の `ready` に残るので「確かめていない AC があるのに完了と言われる」を守る力は落ちません。
    - Q1=2: AC を直す（直す所を書いてください）。
    - Q1=3: 直さずに閉じる（issue 206 は直さないことにする）。
    
    返事を受けたら、初回合意を記録して作業を始めます。

## Q1 closed | human | 2026-12-13T14:27:16Z@d7531892528720365a468737f7b7c7a17db84fb9 | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにするチケットの、完了条件（AC）に合意してください。
    Q880=1（記録の Q1。12/13、依頼者は会話で「推奨」と答えた。そのとき未決の問いは Q880 と Q870 の2つで、どちらも推奨は 1 だったので、監督が Q880=1 と読んだ。この AC で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-13T15:15:43Z#approval | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 dfa180db8973abe0cbf97921d6b12ee2507af576 で閉じてよいかを決めてください。
    PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 dfa180db8973abe0cbf97921d6b12ee2507af576 で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    - 対象: PDH を使う coding agent（会話でも GitHub の bot でも）と、その進み具合を見る人。製品の repo で `pdh.py status`・`pdh.py next`・宛先が人の `pdh.py request open` を打つ場面。
    - できるようになったこと: close の番などで `ready` の検査をするとき、同じ版に `verify-checklist.sh` と `verify-coverage.sh` を2回ずつ回していたのが1回ずつになった。gate の試験の fixture（承認を記録したあとの close の番）で `status` 1回が 1.815 秒から 1.331 秒（-0.48 秒、約 27%）、git の process が 155 から 114 に減った（12/14、load average 約 9〜10）。
    - 変わらないこと: 3つのコマンドと `pdh.py ready` の出力・終了コード・止まる場面。`./ticket.sh close` が起こす `pdh.py ready` は、今までどおり `pdh/checks/` の検査をすべて起こす。
    - 変えたコード: `scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_request.py`（`scripts/` は差し引き約 6 行減。`request open` の lock の取り方を `pdh.validation_lock` にまとめ、自前の lock 待ちのコードを消した）、通常の試験 `tests/gate/test_pdh_git_calls.py`（close の番の `status` が2本を1回ずつ起こすことを見張る確認を足した）と `tests/gate/test_pdh_status.py`（`request open` の lock の取り方に合わせて、lock の取り合いの試験を直した）。`github-bot/` と `checks/` は変えていない。
    
    ## 合意のときの説明の訂正
    
    合意の依頼では「直すと2本は lock の外の1回だけになり、ほかの process が記録を変えても気づかない窓が 0.5〜1 秒ほど広がる」と書きました。反例の読み手と PM の再現で、`status` がチケットのディレクトリの lock を待つあいだ（最大 60 秒）も窓になり、その間の commit や、commit しない記録の書き換えで、変える前の版なら止まる場面で close の番を返すと分かりました。どちらもこのチケットの変更で壊したものなので直しました（lock の中で読んだ HEAD が `status` の検査したものと違うとき、または lock を待ったときは、2本も回す）。今残るのは、lock を待たない1回の `status` の中で、lock を持たない process が記録を書き換える場面だけで、合意の依頼で説明した範囲です。
    
    ## AC ごとの確かめ（すべて候補版の製品と同じ版 ef3be5a3 で観察。evidence.md）
    
    1. close の番で3コマンドが2本を1回ずつ（変える前は2回ずつ）、`pdh.py ready` は両方の版で4本を1回ずつ: チケットの試験 `test_check_invocations`（audit hook で `bash pdh/checks/*.sh` を数えた）。
    2. 5つの場面で、変える前の版と4コマンドの標準出力・標準エラー・終了コードが同じ: `test_cli_behavior`（バイト単位で比べた）。あわせて、lock を待つあいだに記録を commit する場面・commit せずに書き換える場面も、`status`・`next` が変える前と同じ出力になることを `test_checklist_commit_while_waiting_for_ready`・`test_uncommitted_records_while_waiting_for_ready` で確かめた（直す前の版ではどちらも落ちた）。
    3. 交互に20回ずつ打ち、全40回が close の番、中央値と git の process の数がどちらも小さい: `test_status_performance`（1.815 秒→1.331 秒、155→114）。
    
    ## 読み手と全体試験
    
    - 反例の読み手 review-1: lock 待ちのあいだの commit で close の番を返す反例 → 直した（上の訂正）。PM が同じ道で commit しない書き換えも再現 → 直した。
    - 差分の読み手 review-2: (5) AC に要らない書き換え1件（`coverage_required` の文字列を定数にした所）→ 依頼者のコードレビューの定義「5 は消す」で戻した。修正の差分を読んだ review-3・review-4 は指摘なし。
    - 全体試験: 0264ab9c で通った（test-all: all checks passed）。候補版 dfa180db までに変わったのは記録だけ。
    - main とのぶつかり: `git merge-tree` で無い（12/14、main 553c60ca）。
    
    ## 確かめていないこと・残ること
    
    - 承認を聞く番の `request open` が lock を待つあいだに記録が書き換わる場面は、試験していない（`status`・`next` と同じ `run_ready` を通ることをコードで確かめた）。
    - 本物の `pdh_coverage.py collect` と同時に走らせる場面は、lock を持つ別の process で代えて確かめた。
    - 起票した issue と、known-limits に足した行はありません。
    
    ## 依頼と返し方
    
    - Q2=1（推奨）: 候補版 dfa180db8973abe0cbf97921d6b12ee2507af576 で閉じる。出力と止まる場面を変えずに `status` 1回の時間を約 27% 減らし（Brief の「AC に要る以上の時間をかけられる」を減らす）、close の `ready` は4本すべてを回すので「確かめていない AC があるのに完了と言われる」を守る力は落ちません。
    - Q2=2: 閉じずに直す（直す所を書いてください）。
    
    返事を受けたら、承認を記録して close の番を監督に求めます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `dfa180db8973abe0cbf97921d6b12ee2507af576`。初回合意の版 `2566cf584b40a3d43f4963738d32608efffaf915`。
    - 全体試験を通した版（`suite-pass`）`0264ab9c0dc0b541af651734e9f00926813e3bf7`。その版から候補版までに変わったファイルは `tickets/261213-060722-status-runs-checks-once/evidence.md`、`tickets/261213-060722-status-runs-checks-once/suite-pass`、`tickets/261213-060722-status-runs-checks-once/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-13T15:35:55Z | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 dfa180db8973abe0cbf97921d6b12ee2507af576 で閉じてよいかを決めてください。
    main が d5b15366 に進んだ（GitHub issue 208 の squash f1b9f974 と入れ替え）ため取り下げる。main を取り込んで証拠と全体試験を取り直し、新しい番号で聞き直す

## Q3 open | human | 2026-12-13T15:42:51Z#approval | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 76771525abd087259fe2d75c4554db866560e4d3 で閉じてよいかを決めてください。
    PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 76771525abd087259fe2d75c4554db866560e4d3 で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    - 対象: PDH を使う coding agent（会話でも GitHub の bot でも）と、その進み具合を見る人。製品の repo で `pdh.py status`・`pdh.py next`・宛先が人の `pdh.py request open` を打つ場面。
    - できるようになったこと: close の番などで `ready` の検査をするとき、同じ版に `verify-checklist.sh` と `verify-coverage.sh` を2回ずつ回していたのが1回ずつになった。gate の試験の fixture（承認を記録したあとの close の番）で `status` 1回が 1.801 秒から 1.353 秒（-0.45 秒、約 25%）、git の process が 155 から 114 に減った（12/14、main d5b15366 を取り込んだ版、load average 約 8）。
    - 変わらないこと: 3つのコマンドと `pdh.py ready` の出力・終了コード・止まる場面。`./ticket.sh close` が起こす `pdh.py ready` は、今までどおり `pdh/checks/` の検査をすべて起こす。
    - 変えたコード: `scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_request.py`（`scripts/` は差し引き約 6 行減。`request open` の lock の取り方を `pdh.validation_lock` にまとめ、自前の lock 待ちのコードを消した）、通常の試験 `tests/gate/test_pdh_git_calls.py`（close の番の `status` が2本を1回ずつ起こすことを見張る確認を足した）と `tests/gate/test_pdh_status.py`（`request open` の lock の取り方に合わせて、lock の取り合いの試験を直した）。`github-bot/` と `checks/` は変えていない。
    
    ## 合意のときの説明の訂正
    
    合意の依頼では「直すと2本は lock の外の1回だけになり、ほかの process が記録を変えても気づかない窓が 0.5〜1 秒ほど広がる」と書きました。反例の読み手と PM の再現で、`status` がチケットのディレクトリの lock を待つあいだ（最大 60 秒）も窓になり、その間の commit や、commit しない記録の書き換えで、変える前の版なら止まる場面で close の番を返すと分かりました。どちらもこのチケットの変更で壊したものなので直しました（lock の中で読んだ HEAD が `status` の検査したものと違うとき、または lock を待ったときは、2本も回す）。今残るのは、lock を待たない1回の `status` の中で、lock を持たない process が記録を書き換える場面だけで、合意の依頼で説明した範囲です。
    
    ## AC ごとの確かめ（すべて main を取り込んだ版 33f197ab で観察。候補版までに変わったのは記録だけ。evidence.md）
    
    1. close の番で3コマンドが2本を1回ずつ（変える前は2回ずつ）、`pdh.py ready` は両方の版で4本を1回ずつ: チケットの試験 `test_check_invocations`（audit hook で `bash pdh/checks/*.sh` を数えた）。
    2. 5つの場面で、変える前の版と4コマンドの標準出力・標準エラー・終了コードが同じ: `test_cli_behavior`（バイト単位で比べた）。あわせて、lock を待つあいだに記録を commit する場面・commit せずに書き換える場面も、`status`・`next` が変える前と同じ出力になることを `test_checklist_commit_while_waiting_for_ready`・`test_uncommitted_records_while_waiting_for_ready` で確かめた（直す前の版ではどちらも落ちた）。
    3. 交互に20回ずつ打ち、全40回が close の番、中央値と git の process の数がどちらも小さい: `test_status_performance`（1.801 秒→1.353 秒、155→114）。
    
    ## 読み手と全体試験
    
    - 反例の読み手 review-1: lock 待ちのあいだの commit で close の番を返す反例 → 直した（上の訂正）。PM が同じ道で commit しない書き換えも再現 → 直した。
    - 差分の読み手 review-2: (5) AC に要らない書き換え1件（`coverage_required` の文字列を定数にした所）→ 依頼者のコードレビューの定義「5 は消す」で戻した。修正の差分を読んだ review-3・review-4 は指摘なし。
    - 全体試験: main を取り込んだ b668c390 で通った（test-all: all checks passed）。候補版までに変わったのは記録だけ。
    - main: GitHub issue 208 が閉じて main が d5b15366 に進んだので、前の承認の依頼（記録の Q2）を取り下げ、main を取り込んだ（merge の commit d3967385。ぶつかりは無かった。main から入ったのは gate の試験の `stop_workers` の変更だけ）。チケットの試験と全体試験を取り直した。読み手は、取り込んだ変更がこのチケットの差分でないので起こし直していない（`pdh.py next` も求めなかった）。取り込んだあと `git merge-tree` で main とぶつからないことを確かめた。
    
    ## 確かめていないこと・残ること
    
    - 承認を聞く番の `request open` が lock を待つあいだに記録が書き換わる場面は、試験していない（`status`・`next` と同じ `run_ready` を通ることをコードで確かめた）。
    - 本物の `pdh_coverage.py collect` と同時に走らせる場面は、lock を持つ別の process で代えて確かめた。
    - 起票した issue と、known-limits に足した行はありません。
    
    ## 依頼と返し方
    
    - Q3=1（推奨）: 候補版 76771525abd087259fe2d75c4554db866560e4d3 で閉じる。出力と止まる場面を変えずに `status` 1回の時間を約 25% 減らし（Brief の「AC に要る以上の時間をかけられる」を減らす）、close の `ready` は4本すべてを回すので「確かめていない AC があるのに完了と言われる」を守る力は落ちません。
    - Q3=2: 閉じずに直す（直す所を書いてください）。
    
    返事を受けたら、承認を記録して close の番を監督に求めます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `76771525abd087259fe2d75c4554db866560e4d3`。初回合意の版 `2566cf584b40a3d43f4963738d32608efffaf915`。
    - 全体試験を通した版（`suite-pass`）`b668c390e92b408d72f997db3180c7d97ba78ae1`。その版から候補版までに変わったファイルは `tickets/261213-060722-status-runs-checks-once/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-13T15:46:01Z@4c7cef63b99fa665a5491b4f9ea8f807428999c1 | PDH（GitHub issue 206）: `pdh.py status`・`next`・`request open` が `verify-checklist.sh` と `verify-coverage.sh` を `ready` と二重に起こさないようにしたチケットを、候補版 76771525abd087259fe2d75c4554db866560e4d3 で閉じてよいかを決めてください。
    Q882=1（記録の Q3。12/14、候補版 76771525 で閉じてよい。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...76771525 の tickets の外の差分は scripts/ 3つと tests/gate 2つで dfa180db と同じ、merge-tree でぶつからない、初回合意から github-bot/ の差分なし、監督の clone でチケットの試験が候補版で5件 OK・初回合意の scripts/checks では4件 FAIL、suite-pass b668c390 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。合意のときの説明の訂正は、直したあとに残る場面が合意で説明した範囲に収まるので、決まりで決まると監督が判断した）

