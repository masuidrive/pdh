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

