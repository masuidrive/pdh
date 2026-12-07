## Q1 open | human | 2026-12-07T13:43:00Z#human-agreement | Q1. PDH #138・#139（先頭の行の `-o errexit`・`-u`・`-o pipefail` などに頼る全体試験が、途中で失敗しても通ったと記録される）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1. PDH #138・#139（先頭の行の `-o errexit`・`-u`・`-o pipefail` などに頼る全体試験が、途中で失敗しても通ったと記録される）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit c2e516c（チケット `tickets/261207-133617-suite-keeps-shebang-options/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を今のコードと使い捨ての製品で確かめた `ac-check` 2行、AC の読み手（ac-read-1、claude）の答えと指摘と処置を書いた `ac-read` の行。2つの issue は同じ3か所（先頭の行を読む所、全体試験を起こす所、ヘルパーの1行が記録するかを決める所）を直し、#138 の直しは #139 の直しの1つの場合になるので、1つのチケットにしました。
    
    今の main（scripts は aa84cd1。#134 の直しが入った版）で起きていること（使い捨ての製品で、`next` を全体試験の番まで進めて再現した）:
    
    - `next` が起こす全体試験は、先頭の行の `-` 1つで始まる語に `e` があれば `bash -e scripts/test-all.sh`、無ければ `bash scripts/test-all.sh` を打つ（`scripts/pdh_worker.py` 486 行）。先頭の行が `#!/bin/bash -o errexit`・`#!/bin/bash -eu`・`#!/bin/bash -e -o pipefail` の3つとも、`./scripts/test-all.sh` は終了コード 1 で止まるのに、`next` の全体試験は終了コード 0 で最後まで進み、`next` が `suite-pass` を書いた。ヘルパーの1行がある製品では、その回が `.git/pdh-suite/` に通った記録としても残った。
    - PM や bot が手で打った `bash scripts/test-all.sh`（先頭の行が `-o errexit`・`-u`）と `bash -e scripts/test-all.sh`（`-eu`・`-e -o pipefail`）の回も通った記録になり、そのあとに製品の人が打つ `./scripts/test-all.sh` は全体試験を回さず「Suite passed at …」で終了コード 0 になった。
    
    誰が何をできるようになるか: `scripts/test-all.sh` の先頭の行のオプション（`-o errexit`、`-u`、`-o pipefail` など）で「失敗したら止まる」ようにしている製品で、依頼者は、自分の端末で `./scripts/test-all.sh` を打つと失敗する版に `suite-pass` が付いて完了の承認を求められることが無くなる。オプションが効かない起こし方で通った回は、通った記録にならない。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の PDH を入れた製品で、`scripts/test-all.sh` の先頭の行が bash か sh を指し（`#!/bin/bash`、`#!/bin/sh`、`#!/usr/bin/env -S bash` など）、オプションを渡しているとき、`suite-pass` を書く番（PDH-check-readiness）の `pdh.py next` が起こした全体試験は、製品の人が先頭の行のオプションをすべて付けて bash で回したときと同じ終了コードで終わり、0 以外なら `next` は `suite-pass` を書かない（先頭の行が bash を指し、その bash が PATH の先頭の bash と同じなら、macOS で `./scripts/test-all.sh` と打ったときとも同じ）。先頭の行が `#!/bin/bash -o errexit` で途中のコマンドが失敗して最後のコマンドが成功するもの（GitHub issue 138）、`#!/bin/bash -eu` で値の無い変数を読むもの（GitHub issue 139）、`#!/bin/bash -e -o pipefail` でパイプの前のコマンドが失敗してパイプの最後のコマンドが成功するもの（GitHub issue 139）の3つ（2行目にヘルパーの1行があるものと無いもの、実行権限があるものと無いもののどれでも）では、全体試験は、製品の人が `bash -o errexit scripts/test-all.sh`、`bash -eu scripts/test-all.sh`、`bash -e -o pipefail scripts/test-all.sh` と打ったとき（実行権限があれば、macOS で `./scripts/test-all.sh` と打ったときも）と同じ所で止まり、同じ 0 以外の終了コードで終わる。そのあとの `next` は `suite-pass` を書かずに終了コードと出力の場所を返し、通った記録（`.git/pdh-suite/` の下。worktree で回しても、本体の repo の `.git/` の下）は残らない。同じ3つの先頭の行で途中に失敗の無い `scripts/test-all.sh` では、全体試験は終了コード 0 で終わり、`next` は `suite-pass` を書く（ヘルパーの1行があれば通った記録も残る）。先頭の行がオプションを渡していない `scripts/test-all.sh` と、先頭の行が bash と sh 以外を指す `scripts/test-all.sh` では、`next` が起こした全体試験の終了コードと `suite-pass` は前の版（aa84cd1 の scripts）と同じ。
    - このチケットの版の PDH を入れた製品で、2行目にヘルパーの1行があり、先頭の行が bash か sh を指して bash の set のオプション（`set` が受け付ける1文字 `abefhkmnptuvxBCEHPT` と `-o 名前`）を渡している `scripts/test-all.sh` を、そのオプションのどれかが効かない起こし方で回したとき、通った記録が無ければ本体を回し、終了コードが 0 でも通った記録（`.git/pdh-suite/` の下）を残さない（その回の終了コードと出力は、前の版（aa84cd1 の scripts）と同じ）。先頭の行が `#!/bin/bash -o errexit` で `bash scripts/test-all.sh` と打った回（GitHub issue 138）、`#!/bin/bash -eu` で `bash -e scripts/test-all.sh` と打った回と、`#!/bin/bash -e -o pipefail` で `bash -e scripts/test-all.sh` と打った回（GitHub issue 139）のどれでもそうなる。そのあとの `next` はその回を使って `suite-pass` を書かず、そのあとに打った `./scripts/test-all.sh` もその回を使わない（「Suite passed at …」を出さない）。先頭の行の set のオプションがすべて効く起こし方（先頭の行と同じオプションを付けた `bash`、`next` の全体試験、先頭の行のとおりに回る OS での `./scripts/test-all.sh`）で通った回と、先頭の行が set のオプションを渡していない `scripts/test-all.sh`（`#!/usr/bin/env bash`、`-O 名前` や `-l` だけを渡すものなど）の回は、今までどおり記録する。先頭の行が bash と sh 以外を指す `scripts/test-all.sh` の回の記録は、前の版と同じ。通った記録があるときの使い回しは、起こし方によらず今までどおり。
    
    PM が決まりで選んだこと（理由の決まりは `progress.md` にある）:
    
    - #138 と #139 を1つのチケットにしました。分けると、先に閉じたチケットで書いた見分け方と試験を次のチケットで書き直し、読み手と全体試験を2回ずつ使うためです（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。AC の行ごとに、どの issue の場面かを書いています。
    - 先頭の行のオプションを bash に渡すのは、先頭の行が bash か sh を指すときだけにしました。bash と sh 以外の shell のオプションは、bash では意味が違うことがあり（zsh の `-f` は「rc ファイルを読まない」、bash の `-f` は「グロブを展開しない」）、前の版で通っていた全体試験の結果が変わるためです（Brief の外部制約「製品の開発手順と通常の試験を保ったまま」）。bash と sh 以外は前の版のまま `-e` だけを扱います。
    - ヘルパーの1行が記録を見送る条件は、set のオプション（`-e`、`-u`、`-x`、`-o pipefail` など）が効いていないときにしました。2つの issue が挙げたのはどれも set のオプションで、欠けると失敗する版が通る向きに変わるものです（依頼者の決まり「この issue の起きることを直すのに要るものだけを AC に入れる」）。
    - AC の読み手の指摘5つ（sh を指すときは macOS の `./` と同じにならない、記録の場所、比べる相手、Linux の `./`、set のオプションの範囲）は、どれも AC の文の誤りだったので、文を直しました。読み手が挙げた「AC が扱っていない場面」は、下の「今回やらないこと」に回しました（どれも前の版でも同じ動き）。
    - 別の進め方（`next --alternatives`）は回していません。DB も、製品の人が打つコマンドの終了コードと出力も、ヘルパーの1行も変えないためです。
    
    変わること: 先頭の行が bash か sh を指してオプションを渡している製品では、`next` の全体試験がそのオプションを付けて回る。途中で失敗する全体試験は 0 以外で終わり、`suite-pass` は付かない（今は 0 で付く）。手で打った `bash scripts/test-all.sh` などオプションが効かない回は、0 で終わっても記録されないので、`next` は全体試験を回し直す。製品の CI などが、先頭の行のオプションを効かせずに `bash scripts/test-all.sh` で回していて、そのオプションがあると落ちる製品では、`next` の全体試験が落ちるようになる（`./scripts/test-all.sh` と同じ結果。#134 で `-e` について選んだのと同じ向き）。先頭の行がオプションを渡していない製品と、bash と sh 以外を指す製品は変わらない。
    
    確かめられなかった前提: 直したあとの動きは、まだ実装していないので確かめていません。macOS で約 35 行の試作を作り、3つの場面で `next` の全体試験が `./` と同じ所で止まること、#134 の試験と tests/gate/test_pdh.py の 37 件が通ることだけを見ました（実装は worker に任せ、試作は使いません）。Linux（ubuntu:24.04 の docker）では、先頭の行の書き方ごとの `./` の動きだけを確かめ、`next` は回していません。GitHub の bot の runner では確かめていません。
    
    今回やらないこと（AC に入れず、起票の候補として報告に並べる。どれも前の版でも同じ動き）:
    
    - Linux（GitHub の bot の runner を含む）で、先頭の行が複数語（`-o errexit`、`-e -u`、`-e -o pipefail`）の製品。Linux は先頭の行の語を1つにまとめて渡すので、製品の人の `./` は本体の前に止まるが、`next` の全体試験は語を分けて bash に渡すので通りうる。
    - 先頭の行が sh を指す製品。`next` は POSIX モードでない bash で回し、製品の人の `./` は macOS では POSIX モードの bash、Linux では多くが dash で回る。
    - 先頭の行が bash と sh 以外（`#!/bin/zsh`、`#!/usr/bin/env python3` など）を指す製品。`next` はそのファイルを bash で回す。
    - ヘルパーの1行は、先頭の行の set 以外のオプション（`-O 名前`、`-l`、長いオプション）が効いていない回も記録し、使い回す（`next` の全体試験では、先頭の行の語をそのまま渡すので効く）。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。このチケットの読み手と全体試験は、入れ替える前の `pdh/` が起こします。チケットの中で入れ替えない理由は #113・#134 と同じです（close は squash merge で、ブランチの commit は main に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。
    
    **依頼と返し方**
    
    1. (推奨) **この AC（commit c2e516c の `scope.md`）と、閉じたあとにすることで合意する**。得るもの: #138 と #139 の場面（先頭の行の `-o errexit`・`-u`・`-o pipefail` が効かず、途中の失敗が通ったと記録される）が、`next` の全体試験でも、手で打った `bash scripts/test-all.sh` でも起きなくなる。オプションを渡していない製品と、bash と sh 以外を指す製品の全体試験の結果は変わらない。失うもの: 上の「今回やらないこと」の4つは残る。推す理由: Brief の許せない失敗「満たしていない AC があるのに完了と言われる」を2つの issue の場面で無くしつつ、Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を…入れ替えたりできる」を守れるため。
    2. **全体試験を製品の人と同じ `./scripts/test-all.sh` で起こす形にする**。得るもの: 先頭の行のどのオプションも shell も、製品の人の `./scripts/test-all.sh` と同じになる（sh を指す製品の POSIX モード、bash と sh 以外の shell、Linux で複数語の先頭の行も、`./` と同じ結果）。失うもの: #134 で選ばなかった形で、実行権限の無い `scripts/test-all.sh` は終了コード 126 で回らなくなる。先頭の行が `#!/bin/sh` で bash の書き方を使う製品、改行が CRLF の製品、先頭の行の interpreter が無い環境では、前の版で通った全体試験が通らなくなる。
    3. **ほかの直し**。直してほしい所をそのまま書いてください。
    
    `Q1=1` のように番号で返してください。1 なら、返事を `first-agreement` の行に記録して commit し、実装に進みます。2 か 3 なら、`scope.md` を直して前提を確かめ直し、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-07T14:04:51Z@96390137e094031f434d6f99cf7a61cdfb597aac | Q1. PDH #138・#139（先頭の行の `-o errexit`・`-u`・`-o pipefail` などに頼る全体試験が、途中で失敗しても通ったと記録される）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1（会話の Q280）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: 2 は #134 で選ばなかった形で、実行権限の無い scripts/test-all.sh が 126 で回らなくなり、Brief の外部制約『製品の開発手順と通常の試験を保ったまま』に反する。1 は #138・#139 の起きることを直し、オプションを渡していない製品と bash・sh 以外を指す製品は変えない

