## Q1 open | human | 2026-12-08T14:59:05Z#human-agreement | PDH #168: `scripts/test-all.sh` の1行目まわりの処理（約160行）を、合意した約束を落として減らすかを決めてください。
    PDH #168: `scripts/test-all.sh` の1行目まわりの処理（約160行）を、合意した約束を落として減らすかを決めてください。
    
    **背景と理由**　依頼者は 12/08 の Q466=1 で「#168 は、1行目まわりの約260行をまとめて減らせないかを、一緒に見る」と決めました。AC を作る前に、`scripts/pdh.py` の全体試験の部品（679〜946 行）と、それを足した GitHub #134・#138・#139・#144・#162 のチケットの AC と試験を調べました（main 636f8a2。チケット `tickets/261208-144327-install-notes-linux-first-line/` の `progress.md` の「Q466」の行）。
    
    分かったこと:
    
    - 約260行のうち、1行目に関わるのは #134・#138・#139・#144・#162 が足した約160行です（`pdh_worker.py`・`pdh_next.py` の21行を含む）。残りの約130行は、1行目によらない記録と使い回し（#113 と #102 の直し）です。
    - 1行目に関わる部品は次の4つで、扱う場面が重なりません。
      1. 実行権限が無いか `#!` で始まらない `scripts/test-all.sh` を、next が `bash <1行目のオプション>` で起こす（#134・#138・#139）。
      2. そのファイルを手で打った回を記録するかを、1行目の5つのオプション（`-e`・`-u`・`-o errexit`・`-o nounset`・`-o pipefail`）が効いているかで決める（#134・#138・#139）。
      3. 実行権限と `#!` のあるファイルを手で打った回は、ファイルをもう1度起こして比べ、`./scripts/test-all.sh` と同じ shell とオプションで回ったときだけ記録する（#144。端末から打った回、10秒の上限、擬似端末を作れないときを含む）。
      4. next の全体試験が落ちたとき、案内に1行目と見分け方を出す（#162）。
    - 合意した約束を保ったまま消せる行は見つかりませんでした。どの部品も、5つのチケットの AC の文と、それを確かめる試験が要ります。同じことを2か所でしている所も、どの場面でも通らない道もありませんでした。
    - 減らせるのは、合意した AC の約束を落とす案だけです。約束を落とす変更は、PM が決めずに依頼者に聞きます。
    - #168 の直し（導入・更新の note）は `install.py` に数行足すだけで、上の部品を使いません。どの案を選んでも、#168 の直しは要ります。
    
    **依頼と返し方**
    
    1. (推奨) **減らさない**。#168 の直しだけをします（AC は Q521）。得るもの: 5つのチケットで合意した約束がすべて残ります。失うもの: 1行目まわりの約160行とその試験、下の案で消える known-limits の行の保守が続きます。推す理由: どの案も合意した約束を落とします。案2は Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を入れたり、新しいバージョンに入れ替えたりできる」に、案4は Brief の許せない失敗「AC に要る以上の時間をかけられる」に触れます。案3は減る行が少なく、別の制約を広げます。
    2. **実行権限と `#!` の無い `scripts/test-all.sh` を扱わない**（部品1・2を消す）。next はそのファイルの全体試験を起こさず、実行権限と `#!` の1行目を足すよう案内します。手で打った回は記録しません。得るもの: 約45行と試験約7件が減ります。known-limits の2行（実行権限の無いファイルを PATH の bash で回すと1行目の bash と結果が違いうる行、5つのほかのオプションは調べない行）が無くなります。next の全体試験はいつも、製品の人が打つ `./scripts/test-all.sh` と同じになります。失うもの: そのファイルを持つ製品は、実行権限か1行目を変えて commit するまで PDH-check-readiness を通れません（#134・#138・#139・#144 の AC の「実行権限が無いものでも」「前の版と同じ」が落ちる）。導入・更新の note で前もって知らせることはできます。
    3. **実行権限の無いファイルの記録も、もう1度起こして比べる**（部品2を部品3にまとめる）。比べる相手は next の起こし方（`bash <1行目のオプション>`）です。得るもの: 約20行が減り、known-limits の1行（5つのほかのオプションは調べない行）が無くなり、記録を決める仕組みが1つになります。失うもの: 記録が残る回が減り（例: `#!/bin/bash -v` を `bash` で打った回、PATH と違う bash で打った回）、そのあとの next や手で打った回は全体試験を回し直します。もう1度起こすことに伴う known-limits の4行（起動ファイルがもう1回読まれる、起動ファイルが PATH を変えると記録しない、10秒の上限、擬似端末）が、実行権限の無いファイルにも広がります（#138・#139・#144 の AC の「前の版と同じ」が落ちる）。
    4. **手で打った回は記録しない**（部品2・3を消す）。通った記録は、next の全体試験が通ったときに next が残します。記録があるときの使い回しは、next でも手で打った回でも今までどおりで、ヘルパーの1行も今のままです。得るもの: 約85行と試験約15件が減ります。known-limits の6行（5つのほかのオプションは調べない行、環境変数だけが違う回の結果を使い回す行と、もう1度起こすことに伴う4行）が無くなり、そのうち3行は依頼者が #144 の Q1〜Q3 で受け入れたものです。環境変数だけが違う回の結果を使い回す誤りも起きなくなります。失うもの: 製品の人や PM が手で通した版でも、next がもう1度全体試験を回します（#113 の「手で打った回も 0 で終われば記録する」と、#134〜#144 の AC の「…の回は通れば記録が残る」が落ちる）。#113 は、PM が手で回したあと next が同じ版を回し直した実走（約9分）がきっかけでした。今の PDH の流れでは worker は全体試験を回さないので、起きるのは人や PM が手で回したときです。
    
    行と試験の数は見積もりです（試作していません）。2〜4 は組み合わせられます（2 と 4 なら部品1〜3がすべて消えます）。
    
    `Q1=1` のように番号で返してください（組み合わせるなら `Q1=2,4` のように）。1 なら、Q521 の AC で合意を待ちます。2〜4 なら、選んだ案を AC に足して `scope.md` を書き直し、前提を確かめ直して、合意をもう一度聞きます（Q521 は取り下げます）。

## Q2 open | human | 2026-12-08T14:59:13Z#human-agreement | PDH #168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 完了条件（AC）と、known-limits に足す1行に合意してください。
    PDH #168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 完了条件（AC）と、known-limits に足す1行に合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。この AC は、Q520 で「減らさない」（1）を選んだときのものです。Q520 で 2〜4 を選んだら、AC を書き直して、この依頼は取り下げます。対象の版は commit 98adf8f です（チケット `tickets/261208-144327-install-notes-linux-first-line/`、ブランチは main。手元だけで push していない）。
    
    今の main（636f8a2）で起きていること（macOS と ubuntu:24.04 の container で再現した）: 実行権限があり、1行目が `#!/bin/bash -e -u`・`#!/usr/bin/env bash -eu`・`#!/bin/bash -o errexit` などの `scripts/test-all.sh` を持つ製品に `install.py` を回すと、出る note はヘルパーの1行を足す案内の1つだけです。2行目にヘルパーの1行があれば、何も出ません。macOS ではこれらの1行目でも本体まで進みます。Linux の kernel は interpreter より後ろを1つの語として渡すので、bash・sh・dash・zsh・env は本体の前で止まります（exit 1・2・125・127）。よく使われる `#!/bin/bash -euo pipefail` も Linux で止まります。
    
    **依頼者がすでに言葉で決めた向き**
    
    - GitHub #168 の本文: 「本来は、導入・更新の時点で、その1行目では Linux で本体が回らないことが分かるはず。」
    - 12/08 の Q373 への答え: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」
    - 12/08 の Q466=1: 「直す側の4件（#165〜#168）も並行して進める。#168 は、1行目まわりの約260行をまとめて減らせないかを、一緒に見る」（調べた結果と、減らすかの問いは Q520）
    - #113 の本文の「しないこと」: 製品の既存の `scripts/test-all.sh` は書き換えない。
    
    **PM が解釈して足した部分**
    
    - 知らせ方は、`install.py` の出力の `note` の行にしました（今のヘルパーの1行の案内と同じ形）。導入・更新は止めず、`scripts/test-all.sh` も書き換えません。macOS だけで使う製品もあるためです。
    - 知らせる1行目は、`next` が `./scripts/test-all.sh` として起こすファイル（実行権限があり `#!` で始まる）のうち、interpreter が bash・sh・dash・zsh・env で、その後ろに語が2つ以上ある形です（`env -S` の形を除く）。判定は1行目の文字だけで決め、何も起こしません。
    - 示す直し方は「1行目の interpreter より後ろを1語以下にし、ほかのオプションは本体の `set` で指定する」です。この形は、どの1行目にも、Linux・macOS・busybox のどれにも使えます（両 OS で確かめた）。
    
    **誰が何をできるようになるか**　製品の人（または pdh-update を頼まれた agent）が、導入・更新の出力の note で、その1行目では Linux（GitHub の bot の runner を含む）で `./scripts/test-all.sh` も `next` の全体試験も本体を回さないことと、直し方を知ります。チケットの終わりの全体試験の番で初めて止まり、1行目を直した commit で証拠と読み手の判定を取り直す時間（Brief の許せない失敗「AC に要る以上の時間をかけられる」）を、導入・更新の時点で避けられます。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の `install.py`（`--check` の回と変更を書く回の両方。`install.py` を回す OS によらない）は、製品の作業ツリーの `scripts/test-all.sh` が（symlink なら向き先が）ファイルで、`install.py` を回す人の実行権限があり、その1行目が `#!` で始まり、`#!` より後をスペースとタブで区切った語の最初の語（interpreter）のファイル名（最後の `/` より後）が `bash`・`sh`・`dash`・`zsh`・`env` のどれかで、最初の語より後に語が2つ以上あるとき（ただし、最初の語のファイル名が `env` で2つ目の語が `-S` で始まるものを除く。例 `#!/bin/bash -e -u`、`#!/bin/bash -euo pipefail`、`#!/bin/bash -o errexit`、`#!/usr/bin/env bash -eu`、`#!/bin/sh -e -u`）、`note` の行を1つ足す。その行は、その1行目と、Linux では interpreter より後ろが1つの語として渡されるので本体の前で止まり、製品の人が打つ `./scripts/test-all.sh` も `pdh.py next` の全体試験も本体を回さないことと、Linux でも回すには1行目の interpreter より後ろを1語以下にし（例 `#!/bin/bash`、`#!/usr/bin/env bash`）、ほかのオプションは本体の `set` で指定する（例 `set -euo pipefail`）ことを示す。2行目にヘルパーの1行があってもなくても、製品の PDH がすでに最新（`PDH already up to date`）でも同じ。`scripts/test-all.sh` は書き換えず、`install.py` の終了コードと、そのほかの出力の行は、前の版（このチケットの branch を切った main の `install.py`）と同じ。
    - 1つ目の AC に当たらない製品（`scripts/test-all.sh` が無いかファイルでない製品、実行権限が無い製品、1行目が `#!` で始まらない製品、interpreter のファイル名が `bash`・`sh`・`dash`・`zsh`・`env` のどれでもない製品（`#!/usr/bin/perl -w -l`）、interpreter より後の語が1つ以下の製品（`#!/bin/bash -eu`、`#!/usr/bin/env bash`）、`env` の2つ目の語が `-S` で始まる製品（`#!/usr/bin/env -S bash -e -u`）を含む）では、このチケットの版の `install.py` の出力・変更・終了コードは前の版（このチケットの branch を切った main の `install.py`）と同じ。
    
    `docs/known-limits.md` に足す1行（AC のほか。今の行と同じ形）:
    
    - 導入・更新が `scripts/test-all.sh` の1行目について出す note は、1行目の文字だけで決める。`#!/usr/bin/env -S` で始まる形には出さないが、busybox の env（Alpine など）は `-S` を受け付けず、Linux でも本体の前で止まる。逆に、GNU の env が語を分ける `-S` 以外の書き方（`#!/usr/bin/env -vS …`、`#!/usr/bin/env --split-string=…`）には、Linux でも本体まで進むのに出る / busybox の env の製品は導入・更新では気づかず、`next` の全体試験が落ちたときの案内（1行目と見分け方）で気づく。`-vS` などの製品には、直さなくてよい1行目の note が出る / 1行目の interpreter より後ろを1語以下にし、ほかのオプションは本体の `set` で指定する / busybox の env で回す製品か、`-S` 以外の書き方で語を分ける製品が報告されたら見直す / `install.py` の `build_plan` / 見張り: `tests/test_install_minimal.py` の試験（名前は実装で決める）
    
    **PM が決まりで選んだこと**（理由の決まりは `progress.md` にある）:
    
    - AC の読み手 ac-read-1（commit 439f477 の AC を読んだ）の指摘で、AC を次のとおり書き直しました。
      - 直し方の「語を1つにまとめる」は、例の `#!/bin/bash -o errexit` や `#!/bin/bash -euo pipefail` には使えない（Linux の bash は `-o` の次の引数を名前として読む）。そこで、どの形にも使える「本体の `set` で指定する」に変え、例に `-euo pipefail` を足しました。
      - interpreter を絞っていなかったので、Linux でも本体まで進む perl にも note が出た。そこで、止まることを確かめた bash・sh・dash・zsh・env に絞りました。ヘルパーの1行は sh の構文なので、ヘルパーを使う製品はこのどれかです。
      - `scripts/test-all.sh` がディレクトリのときと、向き先の無い symlink のときが、どちらの AC にも入っていなかった。そこで、2つ目の AC を「1つ目の AC に当たらない製品」の形にしました。
    - 書き直した AC は、AC の読み手に読ませていません。`next` は、合意の前の AC の読み手を1回しか起こさない作りです（`pdh/scripts/pdh_next.py` の ONCE）。その作りに従い、手で起こす回り道もしません（GitHub #162 のチケットと同じ）。
    - AC に入れず、known-limits に書くもの: busybox の env が `-S` を受け付けないことと、GNU の env の `-vS`・`--split-string` の形（上の1行）。どちらも env の珍しい書き方か Alpine などでの外れで、#168 の起きること（GitHub の runner の ubuntu を含む Linux で知らせない）を直すのに要らないためです。
    - AC に入れず、起票の候補にしたもの（起票はしていない。閉じたあとに監督が扱う）: pdh-update の skill の報告の項目に `install.py` の `note` の行が無く、agent が更新したときに note が人に届くとは限らないこと。今のヘルパーの1行の note も同じで、前からの足りなさです。
    - AC に入れないもの: 導入のあとで1行目をこの形に変えた製品と、更新しない製品。`next` の全体試験が落ちたときの案内（GitHub #162 の直し。1行目と見分け方を出す）で分かります。
    - 別の進め方（`next --alternatives`）は回していません。変えるのは `install.py` の出力に `note` の行を1つ足すことだけで、DB を持たず、既存の出力の行・終了コード・製品のファイルを変えないためです。1行目まわりの別の形（減らす案）は Q520 で聞いています。
    
    今回やらないこと:
    
    - 製品の `scripts/test-all.sh` とヘルパーの1行を書き換えること。
    - `next` の全体試験の起こし方と、落ちたときの案内（GitHub #144・#162 で決めたもの）を変えること。
    - `github-bot/` を変えること。
    - push、PR、GitHub への書き込み。
    
    変わること:
    
    - 得るもの: Linux で本体の前で止まる1行目を、導入・更新の時点で note で知り、どの OS でも使える直し方が分かります。
    - 失うもの: 当たる製品では、導入・更新のたびに note が1行増えます（1行目を直すまで）。上の known-limits の場面では、外れた note が出るか、出ません。
    - 変わらないもの: `install.py` の終了コード、ほかの出力の行、製品のファイル、`next` の動き。
    
    確かめられなかった前提:
    
    - GitHub の bot の runner と Actions では確かめていません。ubuntu:24.04 の container と macOS で確かめました。
    - `install.py` を通した端から端までは、実装のあとの試験で確かめます。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。
    
    **依頼と返し方**
    
    1. (推奨) **この AC（commit 98adf8f の `scope.md`）と known-limits の1行で合意する**。推す理由: #168 の本文の「導入・更新の時点で、その1行目では Linux で本体が回らないことが分かる」を、製品のファイルを変えず、導入・更新を止めずに満たします。全体試験の番で初めて止まって証拠を取り直す時間（Brief の許せない失敗「AC に要る以上の時間をかけられる」）を避けられます。
    2. **ほかの直し**。直してほしい所をそのまま書いてください。
    
    `Q2=1` のように番号で返してください。1 なら（Q520 も 1 のとき）、返事を `first-agreement` の行に記録して commit し、`./ticket.sh start` から実装に進みます。2 なら、`scope.md` を直して前提を確かめ直し、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-08T15:01:31Z@b4d7f2782798cc4b01fcdeb4a1afb9f9742a67ab | PDH #168: `scripts/test-all.sh` の1行目まわりの処理（約160行）を、合意した約束を落として減らすかを決めてください。
    監督が引き取った（監督の Claude が決めた。依頼者の答えではない）。減らすかは、監督が会話の Q467 で依頼者に聞く。このチケットでは減らさず、issue 168 の直しだけをする。Q466 の『一緒に見る』は、このチケットの progress.md の調べで済んだ。依頼者が減らす案を選んだら、別のチケットにする。

## Q2 closed | human | 2026-12-08T15:01:39Z@e1412f40dd84c18dac92724e74dc0af71fac39dd | PDH #168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 完了条件（AC）と、known-limits に足す1行に合意してください。
    Q521=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 依頼者は会話の Q373 で、条件に当たると起きるバグを直すと決めた。AC は issue 168 の起きること（導入・更新が知らせない）を直すのに要る note の1行だけで、製品のファイル・終了コード・ほかの出力を変えず、Brief の許せない失敗に触れない。known-limits の1行は AC が対象にしない env の書き方の外れで、AC の約束を打ち消さない。なお issue 168 の本文は監督が書いたもので、依頼者の言葉ではない。

## Q3 open | human | 2026-12-08T16:15:51Z#approval | PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: commit e547183 を完了としてよいか判断してください。
    PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: commit e547183 を完了としてよいか判断してください。
    
    **このチケットで達成したこと**
    
    - 対象: PDH を入れる人・入れ替える人（製品の人か、pdh-update を頼まれた agent）。`install.py --target <製品>` を、`--check` を付けても付けなくても回したとき。
    - 場面: 製品の `scripts/test-all.sh` が（symlink なら向き先が）ファイルで、回す人の実行権限があり、1行目が `#!` で始まり、interpreter（最初の語）のファイル名が `bash`・`sh`・`dash`・`zsh`・`env` のどれかで、その後ろに語が2つ以上あるとき。例 `#!/bin/bash -e -u`、`#!/usr/bin/env bash -eu`、`#!/bin/bash -o errexit`。ただし `#!/usr/bin/env -S …` は除きます。
    - できるようになったこと: 出力に次の `note` の行が1つ足されます。ヘルパーの1行の note があるときは、そのすぐ後に出ます。2行目にヘルパーの1行があってもなくても、`PDH already up to date` の回でも出ます。
    
      > note（タブ）scripts/test-all.sh: 1行目 `#!/bin/bash -e -u` は、Linux では interpreter より後ろが1つの語として渡されるため、本体の前で止まる。./scripts/test-all.sh でも pdh.py next の全体試験でも本体は回らない。Linux でも回すには、1行目の interpreter より後ろを1語以下にし（例 `#!/bin/bash`、`#!/usr/bin/env bash`）、ほかのオプションは本体の set で指定する（例 `set -euo pipefail`）。
    
      これで、Linux（GitHub の bot の runner を含む）でチケットの終わりの全体試験の番になってから気づくのではなく、導入・更新の時点で1行目を直せます。
    - 変わらないもの: `scripts/test-all.sh` は書き換えません。終了コードと、ほかの出力の行は前の版（branch を切った main 30495e4 の `install.py`）と同じです。当たらない製品（`#!/bin/bash -eu`、`#!/usr/bin/env bash`、`#!/usr/bin/env -S bash -e -u`、実行権限なし、`#!/usr/bin/perl -w -l` など）では、出力・変更・終了コードがすべて前の版と同じです。
    - 変えたコード（起点 30495e4 からの差分）:
      - `install.py` の `build_plan`: 1行目の文字だけで判定し、note を1つ足す。何も起こしません。
      - `tests/test_install_minimal.py`: 試験を3件足した（note を出す11の形、出さない13の形、known-limits の見張り）。
      - `docs/known-limits.md`: 合意した1行を足した（下の「合意のあとに known-limits に足した行」）。
      - チケットの `tests/`: 前の版と出力を比べる `compare-install.py`、JUnit を書く `install-junit.sh`・`junit.py`、1行目ごとに本体まで進むかを見る `linux-shebangs.sh`。
    
    **利用者が確かめる方法**
    
    - 実物で確かめる:
      - 準備: 使い捨ての Git の製品に、1行目が `#!/bin/bash -e -u` で実行権限のある `scripts/test-all.sh` と `product-brief.md` を置いて commit します。
      - 操作: この版の配布元で `python3 install.py --target <製品> --check` を回します（codex を PATH から外し、`OPENAI_API_KEY` を外す）。
      - 成功の印: 上の `note` の行が1つ出て、終了コードが 0、`scripts/test-all.sh` が変わらないこと。1行目を `#!/bin/bash` にすると、その note は出ません。
    - 試験を回し直す:
      - `bash tickets/261208-144327-install-notes-linux-first-line/tests/install-junit.sh <JUnit の出力先> <tests/coverage.tsv の auto の試験の名前>` で回します。`PDH_LINUX_IMAGE=<image>` を付けると docker の container で回り、`INSTALL_REVISION=30495e4` を付けると `install.py` だけ前の版になります。
      - `python3 tickets/261208-144327-install-notes-linux-first-line/tests/compare-install.py` は、前の版と同じ35の製品に回して比べます。
    
    **AC ごとの確かめ**（`evidence.md` の AC の行。確かめた版は 61117d5。そのあとの commit はチケットの記録だけ）
    
    - AC1（note を出す形）: 確かめた。
      - macOS と ubuntu:24.04 の container で、11の形（AC の例の5つ、dash、zsh、タブ区切り、`env -i bash`、symlink、行末 CR）を試しました。ヘルパーの1行あり・なしで、`--check`・変更を書く回・commit 後の `--check` のどれでも、note がちょうど1つ、決めた中身で出ました。`scripts/test-all.sh` のバイト・モード・symlink は変わらず、終了コードは 0 でした。
      - `compare-install.py` で、前の版の出力にその note の1行を足したものと一致しました。macOS と container の両方です。終了コード・標準エラー・作業ツリー・`.pdh-install.lock` も同じでした。
      - container で、note を出す9つの1行目は本体の前で止まり、note の直し方で直した5つは本体まで進みました。
      - 前の版の `install.py` では、66の subTest すべてで note が0件で落ちました。
    - AC2（当たらない製品は前の版と同じ）: 確かめた。
      - 13の形で note が出ませんでした。
      - `compare-install.py` で、`--check` と変更を書く回の出力・変更・終了コードが、前の版と同じでした（macOS と container）。
      - 今ある3件の試験は、変えずに通りました。
    
    **AC の読みについて（判断してほしい所）**
    
    PM は、1つ目の AC の「`--check` の回と変更を書く回の両方」を、計画を作り終えた回（変更・retain・note の行か `PDH already up to date` を出す回）と読みました。導入・更新が別の理由で止まる回（下の反例）は入らない、という読みです。止まる回も入ると読むなら、1つ目の AC を満たしていません。その場合は、止まる回にも1行目の note を出すように直します（下の 2）。
    
    **レビューの指摘と扱い**
    
    - 反例の読み手（review-1）: 1行目が `#!/bin/bash -e -u` の製品でも、導入が別の理由で止まる回は note が出ない場面を選びました。止まる理由は、commit していない `ticket.sh`、README.md の `scripts/` の付かない `test-all.sh` などです。
      - PM が前の版と今の版で再現しました。どちらも、終了コード 1 と停止の1行だけで、note は出ません。
      - 前の版も、止まる回はヘルパーの note を含めてどの note も出しません。このチケットは止まる経路を変えていません。そこで PM 共通の決まり（読み手の指摘の扱い (1)「直す前の版でも同じ動きなら、直さずに起票の候補か known-limits にする」）と、依頼者の決まり「レビューは製品の範囲を広げない」で、直さずに `accepted` としました。
      - 影響は、止まった回に note が出ないことです。止まった理由を直して回し直すと、計画を作り終えた回に note が出ます。PDH を入れる・入れ替えるにはその回が要るので、PDH の入った製品は一度は note を受け取ります。
      - known-limits の行にせず、起票の候補にしました。止まる回に note を出さないのは、1行目の note だけでなく `install.py` の note 全体の前からの動きだからです。
    - 差分の読み手（review-2）: 指摘なし（コードレビューの定義の5つのどれにも当たらない）。
    - 実装のあとに PM が直したのは、チケットの `compare-install.py` だけです（0dc4da7）。container（root）で回すと配布元のモードが 0664 になり、試験の側の照合が落ちたので、配布物をバイトと実行権限で照らすようにしました。製品のコードは変えていません。
    
    **全体試験**
    
    `next` が 092dd4b で起こした `scripts/test-all.sh`（macOS）が exit 0 で終わり（unittest の 255件・115件・26件などがすべて OK）、`suite-pass` に記録しました。092dd4b と候補版の製品のファイルは同じです。
    
    **依頼者が決めた向きと、issue の本文**
    
    - 依頼者が言葉で決めたこと: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して」（会話の Q373 への答え）と、依頼者の決まり（「レビューは製品の範囲を広げない」「レビューはあくまでコードレビュー」「simpleにするのは行数とかの話じゃないよ」「coding botは触らなくていい」）。
    - AC の合意（会話の Q521）と、減らすか（会話の Q520）は、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではありません。減らすかは、監督が会話の Q467 で依頼者に聞いています。このチケットでは減らしていません。
    - GitHub issue 168 の本文（「本来は、導入・更新の時点で、その1行目では Linux で本体が回らないことが分かるはず」など）は監督が書いたもので、依頼者の言葉ではありません。
    
    **承認の前に伝えること**
    
    - 確かめていないこと:
      - GitHub の bot の runner と Actions で、導入・更新を回すこと（`github-bot/` は変えていません）。
      - busybox の env の環境。known-limits の行に書いたとおり、`#!/usr/bin/env -S …` の製品には note が出ませんが、busybox の env では止まります。
    - 起票の候補（起票していない。閉じたあとに監督が扱う）: 導入・更新が止まると、計画で集めた note（ヘルパーの1行、1行目の note、`.ticket-config.yaml` の note など）を出さない。前の版からの動きです。
    - 合意の前に挙がった起票の候補（pdh-update の報告に install.py の note の行が入らない）は、監督が GitHub issue 173 に起票しました。このチケットで起票した issue はありません。
    - main とのぶつかり: `git merge-tree --write-tree main HEAD` で、main（1154165）とぶつからないことを確かめました。branch を切ったあと、main の `install.py`・`tests/test_install_minimal.py`・`docs/known-limits.md` は変わっていません。pm-114 が `install.py` を変えると、そちらが先に main に入った場合はぶつかることがあります。
    - DB の変更: ありません。
    - 閉じたあとにすること（AC ではない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。
    
    **依頼と返し方**
    
    候補の版は commit e547183（ブランチ `features/261208-144327-install-notes-linux-first-line`。手元だけで push していない）です。
    
    1. (推奨) **この版で完了とする**。推す理由: 2つの AC を、両 OS の試験と前の版との比べで確かめました。反例は前の版と同じ動きで、issue 168 の起きること（PDH を入れた製品が知らされない）には関わりません。差分の読み手の指摘は無く、全体試験が通りました。
    2. **止まる回にも1行目の note を出すよう直してから閉じる**。得るもの: 1つ目の AC を、止まる回も入る読みで満たします。失うもの: `install.py` の `main` の止まる経路を変え、止まる理由ごとの試験と前の版との比べを足すので、確かめ直しと読み手・全体試験の回し直しに1時間ほどかかります。止まる回はほかの note を出さないので、出し方がそろわなくなります。
    3. **ほかの直しをしてから閉じる**。直してほしい所をそのまま書いてください。
    
    `Q3=1` のように番号で返してください。1 なら、返事を `approval` の行に記録して commit します。`./ticket.sh close` は、監督から close の番と手順が届いてから実行します。2・3 なら、直して確かめ直し、もう一度聞きます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 導入・更新が `scripts/test-all.sh` の1行目について出す note は、1行目の文字だけで決める。`#!/usr/bin/env -S` で始まる形には出さないが、busybox の env（Alpine など）は `-S` を受け付けず、Linux でも本体の前で止まる。逆に、GNU の env が語を分ける `-S` 以外の書き方（`#!/usr/bin/env -vS …`、`#!/usr/bin/env --split-string=…`）には、Linux でも本体まで進むのに出る / busybox の env の製品は導入・更新では気づかず、`next` の全体試験が落ちたときの案内（1行目と見分け方）で気づく。`-vS` などの製品には、直さなくてよい1行目の note が出る / 1行目の interpreter より後ろを1語以下にし、ほかのオプションは本体の `set` で指定する / busybox の env で回す製品か、`-S` 以外の書き方で語を分ける製品が報告されたら見直す / `install.py` の `build_plan` / 見張り: `tests/test_install_minimal.py` の `test_constraint_installer_only_exempts_env_options_starting_with_uppercase_s`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e547183089da7f960af67d6d555abacd9719e538`。初回合意の版 `98adf8f0a55099c9bb89eea056a3eb7cdffa0a32`。
    - 全体試験を通した版（`suite-pass`）`092dd4b03dceed71d9ae14850a2ee000f5c05561`。その版から候補版までに変わったファイルは `tickets/261208-144327-install-notes-linux-first-line/evidence.md`、`tickets/261208-144327-install-notes-linux-first-line/progress.md`、`tickets/261208-144327-install-notes-linux-first-line/suite-pass`、`tickets/261208-144327-install-notes-linux-first-line/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T16:23:34Z@5eb99e5f6a356172dccfd27da6ba1019cf0a2449 | PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: commit e547183 を完了としてよいか判断してください。
    Q522=3。1つ目の AC の『--check の回と変更を書く回の両方』を、計画を作り終えた回（変更・retain・note の行か PDH already up to date を出す回）に狭める再合意をしてから、もう一度完了の承認を聞く。コードは直さない。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: AC の文は止まる回を除いていないので、PM の読みのまま承認すると、文のままでは満たしていない AC で完了とすることになる（Brief の許せない失敗）。known-limits の行で AC の約束を打ち消さない決まりがあるので、AC の文かコードのどちらかを変える。止まる回にどの note も出さないのは前の版からの install.py 全体の動きで、このチケットは止まる経路を変えていない（読み手の指摘の扱い (1)）。止まった回は何も入れず、止まった理由を直して回し直した回に note が出るので、issue 168 の起きること（PDH を入れた製品が1行目を知らされない）は計画を作り終えた回で直る。PM 共通の決まり（issue の起きることを直すのに要るものは AC に入れる）に照らすと止まる回は要らず、2 は AC に要る以上のコードになる（Brief の許せない失敗）。狭める約束は Q521=1 で監督が選んだこのチケットの AC にだけあり、製品がこれまで持っていた約束ではない。GitHub #165 の Q501 と同じ扱い。

## Q4 open | human | 2026-12-08T16:25:52Z#approval | PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 1つ目の AC を狭めた再合意のあとの commit ebd7ebc を完了としてよいか判断してください。
    PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 1つ目の AC を狭めた再合意のあとの commit ebd7ebc を完了としてよいか判断してください。
    
    **前の承認の依頼（会話の Q522）から変わったこと**
    
    - Q522=3 のとおり、1つ目の AC の括弧を次の文に狭めました（commit 54df9df、同じ commit で ac-check の行も直した）。2つ目の AC は変えていません。
      - 前: 「`--check` の回と変更を書く回の両方。`install.py` を回す OS によらない」
      - 後: 「`--check` の回と変更を書く回の両方で、計画を作り終えた回。計画を作り終えた回とは、`PDH installation stopped:` を出して止まらずに、変更・retain・note の行か `PDH already up to date` を出す回で、計画を作る途中か変更を書く途中で `PDH installation stopped:` を出して止まる回は入らない。`install.py` を回す OS によらない」
    - 再合意を `progress.md` の `re-agreement` の行に記録しました（回答の欄は Q3 を閉じた文）。
    - `evidence.md` の AC1 の行を直した AC の文にし、反例の判定を `accepted` から `ok` にしました。直した AC では、止まる回は AC の外です。
    - 製品のファイル（`install.py`・`tests/test_install_minimal.py`・`docs/known-limits.md`）は、前の候補版 e547183 から変わっていません。変わったのはチケットの記録だけです。
    
    **このチケットで達成したこと**
    
    - 対象: PDH を入れる人・入れ替える人（製品の人か、pdh-update を頼まれた agent）。`install.py --target <製品>` を `--check` を付けても付けなくても回し、計画を作り終えたとき。
    - 場面: 製品の `scripts/test-all.sh` が（symlink なら向き先が）ファイルで、回す人の実行権限があり、1行目が `#!` で始まり、interpreter（最初の語）のファイル名が `bash`・`sh`・`dash`・`zsh`・`env` のどれかで、その後ろに語が2つ以上あるとき（例 `#!/bin/bash -e -u`、`#!/usr/bin/env bash -eu`、`#!/bin/bash -o errexit`。`#!/usr/bin/env -S …` は除く）。
    - できるようになったこと: 出力に次の `note` の行が1つ足されます。ヘルパーの1行の note があればそのすぐ後に出ます。ヘルパーの1行があってもなくても、`PDH already up to date` の回でも出ます。
    
      > note（タブ）scripts/test-all.sh: 1行目 `#!/bin/bash -e -u` は、Linux では interpreter より後ろが1つの語として渡されるため、本体の前で止まる。./scripts/test-all.sh でも pdh.py next の全体試験でも本体は回らない。Linux でも回すには、1行目の interpreter より後ろを1語以下にし（例 `#!/bin/bash`、`#!/usr/bin/env bash`）、ほかのオプションは本体の set で指定する（例 `set -euo pipefail`）。
    
    - 変わらないもの: `scripts/test-all.sh` は書き換えません。終了コードとほかの出力の行は前の版（30495e4）と同じです。当たらない製品では、出力・変更・終了コードがすべて前の版と同じです。止まる回は前の版と同じく、停止の1行だけを出します。
    
    **利用者が確かめる方法**
    
    - 使い捨ての Git の製品に、1行目が `#!/bin/bash -e -u` で実行権限のある `scripts/test-all.sh` と `product-brief.md` を置いて commit します。この版の配布元で `python3 install.py --target <製品> --check` を回します（codex を PATH から外し、`OPENAI_API_KEY` を外す）。
    - 上の note が1つ出て、終了コードが 0、`scripts/test-all.sh` が変わらなければ成功です。1行目を `#!/bin/bash` にすると、その note は出ません。
    - 試験を回し直すときは、チケットの `tests/install-junit.sh` に `tests/coverage.tsv` の auto の試験の名前を渡します。`compare-install.py` は前の版との比べです。
    
    **AC ごとの確かめ**（`evidence.md` の AC の行。確かめた版は 61117d5。そのあとの commit は、チケットの記録と、再合意で直した `scope.md` だけ）
    
    - AC1（直した文）: 確かめた。
      - macOS と ubuntu:24.04 の container で、11の形×ヘルパーあり・なし×（`--check`・変更を書く回・最新の `--check`）のどれでも、note がちょうど1つ、決めた中身で出ました。ファイルは変わらず、終了コードは 0 でした。
      - `compare-install.py` で、両 OS とも「前の版の出力＋その note の1行」と一致しました。
      - 前の版の `install.py` では、この試験が落ちます。
      - 止まる回は直した AC の外で、前の版と同じく note を出しません（反例の行）。
    - AC2: 確かめた。13の形で、両 OS とも、出力・変更・終了コードが前の版と同じでした。
    
    **レビューの指摘と扱い**
    
    - 反例の読み手（review-1）: 導入が別の理由で止まる回は1行目の note が出ない、という場面です。
      - Q522=3 の再合意で1つ目の AC を狭めたので、`ok`（AC の外）としました。コードは直していません。
      - 止まる回にどの note も出さないのは前の版からの動きで、監督が起票しないと決めました。
    - 差分の読み手（review-2）: 指摘なし。
    
    **全体試験**
    
    `next` が 092dd4b で起こした `scripts/test-all.sh`（macOS）が exit 0 で、`suite-pass` に記録しました。092dd4b と候補版で、製品のファイルは同じです。
    
    **依頼者が決めた向きと、issue の本文**
    
    - 依頼者が言葉で決めたこと: 会話の Q373 への答え「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して」と、依頼者の決まり（「レビューは製品の範囲を広げない」「レビューはあくまでコードレビュー」「simpleにするのは行数とかの話じゃないよ」「coding botは触らなくていい」）。
    - 監督の Claude が依頼者に代わって選んだもの（依頼者の答えではない）: AC の合意（Q521）、減らすか（Q520）、AC を狭める再合意（Q522=3）。
    - GitHub issue 168 の本文は監督が書いたもので、依頼者の言葉ではありません。
    
    **承認の前に伝えること**
    
    - 確かめていないこと:
      - GitHub の bot の runner と Actions で導入・更新を回すこと（`github-bot/` は変えていません）。
      - busybox の env の環境（known-limits の行のとおり）。
    - このチケットで起票した issue と起票の候補: ありません。合意の前の候補は、監督が GitHub issue 173 に起票済みです。
    - main とのぶつかり: この依頼を開く前に `git merge-tree --write-tree main HEAD` を回し、main（3ec363a）とぶつからないことを確かめました。main の `install.py`・`tests/test_install_minimal.py`・`docs/known-limits.md` は、branch を切ったあと変わっていません。
    - DB の変更: ありません。
    - 閉じたあとにすること（AC ではない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。
    
    **依頼と返し方**
    
    候補の版は commit ebd7ebc（ブランチ `features/261208-144327-install-notes-linux-first-line`。手元だけで push していない）です。
    
    1. (推奨) **この版で完了とする**。推す理由: 直した2つの AC を、両 OS の試験と前の版との比べで確かめました。反例は直した AC の外で、差分の読み手の指摘は無く、全体試験が通りました。
    2. **直してから閉じる**。直してほしい所をそのまま書いてください。
    
    `Q4=1` のように番号で返してください。1 なら、返事を `approval` の行に記録して commit します。`./ticket.sh close` は、監督から close の番と手順が届いてから実行します。2 なら、直して確かめ直し、もう一度聞きます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 導入・更新が `scripts/test-all.sh` の1行目について出す note は、1行目の文字だけで決める。`#!/usr/bin/env -S` で始まる形には出さないが、busybox の env（Alpine など）は `-S` を受け付けず、Linux でも本体の前で止まる。逆に、GNU の env が語を分ける `-S` 以外の書き方（`#!/usr/bin/env -vS …`、`#!/usr/bin/env --split-string=…`）には、Linux でも本体まで進むのに出る / busybox の env の製品は導入・更新では気づかず、`next` の全体試験が落ちたときの案内（1行目と見分け方）で気づく。`-vS` などの製品には、直さなくてよい1行目の note が出る / 1行目の interpreter より後ろを1語以下にし、ほかのオプションは本体の `set` で指定する / busybox の env で回す製品か、`-S` 以外の書き方で語を分ける製品が報告されたら見直す / `install.py` の `build_plan` / 見張り: `tests/test_install_minimal.py` の `test_constraint_installer_only_exempts_env_options_starting_with_uppercase_s`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `ebd7ebc6178fe7c9fcbed9aca3a8c0fef2646fcb`。初回合意の版 `98adf8f0a55099c9bb89eea056a3eb7cdffa0a32`。再合意で改訂した版 `54df9df85c6fd9a424166053a4ea367caefa65d7`。
    - 全体試験を通した版（`suite-pass`）`092dd4b03dceed71d9ae14850a2ee000f5c05561`。その版から候補版までに変わったファイルは `tickets/261208-144327-install-notes-linux-first-line/evidence.md`、`tickets/261208-144327-install-notes-linux-first-line/progress.md`、`tickets/261208-144327-install-notes-linux-first-line/requests.md`、`tickets/261208-144327-install-notes-linux-first-line/scope.md`、`tickets/261208-144327-install-notes-linux-first-line/suite-pass`、`tickets/261208-144327-install-notes-linux-first-line/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-08T16:26:49Z@a1099d1232a480b0548b9e8bb9680ec56f874f29 | PDH GitHub issue 168（導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせない）: 1つ目の AC を狭めた再合意のあとの commit ebd7ebc を完了としてよいか判断してください。
    Q523=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 候補版 ebd7ebc と前の候補版 e547183 で tickets の外が同じで、e547183 で確かめた7つがそのまま当たる。7つとは、製品の差分が3ファイル、github-bot/ の差分が無い、install-junit.sh で AC の試験が候補版で通り合意した版 98adf8f の install.py では1行目の note の試験と制約の見張りだけが落ちる、suite-pass 092dd4b と製品が同じ、known-limits の1行が AC を打ち消していない、である。(2) scope.md の変更は1つ目の AC の括弧を Q522=3 のとおり計画を作り終えた回に狭めたものだけで、AC に「など」が無い。(3) git merge-tree で今の main 3ec363a とぶつからない。Brief の許せない失敗（確かめていない AC で完了と言う、合意していない AC で作る、承認していない版で閉じる、AC に要る以上のコード）のどれにも当たらない。

