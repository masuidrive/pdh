## Q1 open | human | 2026-12-07T10:24:06Z#human-agreement | PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit 5788d34（チケット `tickets/261207-100254-suite-keeps-shebang-errexit/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を今のコードと使い捨ての製品で確かめた `ac-check` 2行、AC の読み手（ac-read-1、claude）の答えと指摘と処置を書いた `ac-read` の行。
    
    今の main（a901fa0）で起きていること（使い捨ての製品で、`next` を全体試験の番まで進めて再現した）:
    
    - `next` が起こす全体試験の worker は `bash scripts/test-all.sh` を打つ（`scripts/pdh_worker.py` 484 行）。`bash <ファイル>` で起こすと先頭の行は読み飛ばされるので、`#!/bin/bash -e` の `-e` は効かない。途中の `false` のあとも進み、最後の `echo` が成功して終了コード 0 になり、`next` が `suite-pass` を書いた。ヘルパーの1行が無い製品でも起きる。
    - ヘルパーの1行がある製品では、その回が `.git/pdh-suite/` に通った記録として残った。そのあと製品の人が `./scripts/test-all.sh` と打っても、全体試験は回らず「Suite passed at …」が出て終了コード 0 になった。
    - PM や bot が手で `bash scripts/test-all.sh` を打った回も同じく通った記録になり、`next` はそれを使って `suite-pass` を書いた。
    
    誰が何をできるようになるか: `scripts/test-all.sh` の先頭の行の `-e` だけで「途中の試験が失敗したら止まる」ようにしている製品で、依頼者は、途中の試験が失敗した版に `suite-pass` が付いて完了の承認を求められることが無くなる。誰がどの起こし方で全体試験を打っても、`-e` が効かずに回った回は通った記録にならない。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の PDH を入れた製品で、`scripts/test-all.sh` が先頭の行で `-e` を渡している（先頭の行の、`-` 1つで始まる語に `e` がある。例 `#!/bin/bash -e`、`#!/bin/bash -eu`）とき、`suite-pass` を書く番（PDH-check-readiness）の `pdh.py next` が起こした全体試験では `-e` が効く。先頭の行が `#!/bin/bash -e` で、本文に `set -e` が無く、途中のコマンドが失敗して最後のコマンドが成功する `scripts/test-all.sh`（2行目にヘルパーの1行があるものと無いもの、実行権限があるものと無いもののどれでも）では、全体試験は失敗したコマンドの所で止まり（そのあとのコマンドは動かない）、製品の人が `bash -e scripts/test-all.sh` と打ったとき（実行権限があれば `./scripts/test-all.sh` と打ったときも）と同じ 0 以外の終了コードで終わる。そのあとの `next` は `suite-pass` を書かずに終了コードと出力の場所を返し、`.git/pdh-suite/` に通った記録は残らない。先頭の行で `-e` を渡していない `scripts/test-all.sh` では、`next` が起こした全体試験の終了コードと `suite-pass` は前の版（a901fa0）と同じ。
    - このチケットの版の PDH を入れた製品で、2行目にヘルパーの1行があり、先頭の行で `-e` を渡している `scripts/test-all.sh` を、`-e` が効かない起こし方（`bash scripts/test-all.sh`、`sh scripts/test-all.sh` など）で回したとき、通った記録が無ければ本体を回し、終了コードが 0 でも `.git/pdh-suite/` に通った記録を残さない（その回の終了コードと出力は、ヘルパーの1行を足す前と同じ）。そのため、そのあとに打った `./scripts/test-all.sh` は全体試験を回して途中で止まり、`next` はその回を使って `suite-pass` を書かない。`-e` が効く起こし方（`./scripts/test-all.sh`、`bash -e scripts/test-all.sh`）で通った回と、先頭の行で `-e` を渡していない `scripts/test-all.sh` の回は、今までどおり記録する。通った記録があるときの使い回しは、起こし方によらず今までどおり。
    
    PM が決まりで選んだこと（理由の決まりは `progress.md` にある）:
    
    - 1つ目の AC は、最初は「全体試験を製品の人と同じ `./scripts/test-all.sh` で起こす」形でした。AC の読み手が、その形では、先頭の行に bash 以外の shell を書いた製品で全体試験の shell が変わり、実行権限の無い製品は回らなくなると指摘しました。起こすのは今までどおり bash にし、先頭の行が `-e` を渡しているときだけ `-e` を足す形に書き直しました（Brief の外部制約「製品の開発手順と通常の試験を保ったまま」）。下の 2 が最初の形です。
    - 2つ目の AC は、`bash scripts/test-all.sh` の終了コードと出力を変えず、通った記録を残さないだけにしました（同じく Brief の外部制約。#113 の本文の「鍵に shell や shell のオプションを入れない」）。
    - 別の進め方（`next --alternatives`）は回していません。DB も、製品の人が打つコマンドの終了コードと出力も変えないためです。
    
    変わること: 先頭の行が `-e` を渡している製品では、途中で失敗する全体試験が、`next` でも 0 以外で終わる（今は 0 で `suite-pass` が付く）。その製品で手で `bash scripts/test-all.sh` を打った回は、0 で終わっても記録されないので、`next` は全体試験を回し直す。先頭の行で `-e` を渡していない製品は変わらない。
    
    確かめられなかった前提: Linux と GitHub の bot の runner では確かめていない（macOS でだけ確かめた）。1つ目の AC の形は、先頭の行の扱いが OS で違っても `bash -e` で起こすので同じに動く見込み。
    
    今回やらないこと（AC に入れず、起票の候補として報告に並べる）:
    
    - 先頭の行が `#!/bin/bash -o errexit` の製品。2つ目の AC の見分け方は `-o errexit` を見ないので、`bash scripts/test-all.sh` の回は今までどおり通った記録になる。この書き方は Linux では bash が受け付けない（macOS でだけ動く）。
    - 先頭の行の `-e` 以外のオプション（`-u`、`-o pipefail` など）。pdh の全体試験でも `bash scripts/test-all.sh` でも、今までどおり効かない。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。このチケットの読み手と全体試験は、入れ替える前の `pdh/` が起こします。チケットの中で入れ替えない理由は #113 と同じです（close は squash merge で、ブランチの commit は main に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。
    
    **依頼と返し方**
    
    1. (推奨) **この AC（commit 5788d34 の `scope.md`）と、閉じたあとにすることで合意する**。得るもの: #134 の場面（先頭の行の `-e` に頼る全体試験で、途中の失敗が通ったと記録される）が、`next` の全体試験でも、手で打った `bash scripts/test-all.sh` でも起きなくなる。`-e` を渡していない製品の全体試験の結果は変わらない。失うもの: 上の「今回やらないこと」の2つは残る。推す理由: Brief の許せない失敗「満たしていない AC があるのに完了と言われる」を #134 の場面で無くしつつ、Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を…入れ替えたりできる」を守れるため。
    2. **全体試験を製品の人と同じ `./scripts/test-all.sh` で起こす形にする（最初の形）**。得るもの: 先頭の行のどのオプションも shell も、製品の人の `./scripts/test-all.sh` と同じになる（`-u`、`-o pipefail`、`-o errexit` も効く）。失うもの: 実行権限の無い `scripts/test-all.sh` は終了コード 126 で回らなくなる（使い捨ての製品で再現）。回すために今の bash を残すと、そのファイルでは `-e` が効かない。先頭の行が `#!/bin/sh` で bash の書き方を使う製品、改行が CRLF の製品、先頭の行の interpreter が無い環境では、前の版で通った全体試験が通らなくなる。
    3. **ほかの直し**。直してほしい所をそのまま書いてください。
    
    `Q1=1` のように番号で返してください。1 なら、返事を `first-agreement` の行に記録して commit し、実装に進みます。2 か 3 なら、`scope.md` を直して前提を確かめ直し、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-07T10:31:20Z@f139572dbd8093558fe4cd5e5a2d8b3419d765b0 | PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1（会話の Q220）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『#134やって』と言い、監督は依頼者に『AC の合意を聞く所まで来たら、決まりで決まるものは今夜と同じく私が選んで進めます』と伝えていた。選んだ理由: 2 は実行権限の無い scripts/test-all.sh が 126 で回らなくなり、Brief の外部制約『製品の開発手順と通常の試験を保ったまま』に反する。1 は #134 の起きることを直し、-e を渡していない製品は変えない

## Q2 open | human | 2026-12-07T11:09:48Z#approval | Q2. PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 候補版 1165c3935f048ab2229f99d7ca9e608e798faeee でこのチケットを閉じてよいかを選んでください。
    Q2. PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 候補版 1165c3935f048ab2229f99d7ca9e608e798faeee でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/pdh.py`・`scripts/pdh_worker.py` と `docs/known-limits.md` です。このリポジトリに入っている `pdh/` の写しは入れ替えていません。`scripts/test-all.sh` の先頭の行の `-e`（`#!/bin/bash -e`）だけで「途中の試験が失敗したら止まる」ようにしている製品で、次のように変わります。
    
    1. 全体試験の番（PDH-check-readiness）の `pdh.py next` が起こす全体試験は、`scripts/test-all.sh` の先頭の行が `-e` を渡しているとき（`-` 1つで始まる語に `e` がある。`#!/bin/bash -e`、`#!/bin/bash -eu` など）だけ、`bash -e scripts/test-all.sh` で起こします。途中の試験が失敗すると、製品の人が打つ `bash -e scripts/test-all.sh`（実行権限があれば `./scripts/test-all.sh` も）と同じ所で止まり、同じ 0 以外の終了コードで終わります。`next` は `suite-pass` を書かず、終了コードと出力の場所を返します。2行目のヘルパーの1行があるかどうか、実行権限があるかどうかによりません。
       - 前の版（a901fa0）は `bash scripts/test-all.sh` で起こしていたので `-e` が効きませんでした。最後のコマンドが成功すると 0 で終わり、`suite-pass` が付きました。
       - 先頭の行で `-e` を渡していない製品の起こし方は変わりません。
    2. ヘルパーの1行は、先頭の行が `-e` を渡しているのに `-e` が効かない起こし方（`bash scripts/test-all.sh`、`sh scripts/test-all.sh` など）で回った回を、終了コードが 0 でも `.git/pdh-suite/` に記録しません。その回の終了コードと出力は前と同じです。
       - そのため、PM や bot が手で打った `bash scripts/test-all.sh` の回を、そのあとの `./scripts/test-all.sh` や `next` が使い回して「通った」とすることが無くなります。
       - `-e` が効く起こし方の回と、先頭の行で `-e` を渡していない製品の回は、今までどおり記録し、使い回します。
       - ヘルパーの1行そのもの（INSTALL.md の形）は変えていません。製品の `scripts/test-all.sh` を書き直す必要はありません。
    3. `docs/known-limits.md` に1行を足しました。`next` の全体試験は PATH の先頭の bash で回すので、先頭の行が指す bash と PATH の bash の版が違う環境（macOS の `/bin/bash` 3.2 と Homebrew の bash 5 など）では、`./scripts/test-all.sh` と止まる所や終了コードが食い違うことがある、という行です（反例の読み手が選んだ場面）。
    
    ## 確かめたことと、確かめる方法
    
    - 2つの AC は 7ddd724 で確かめました（`evidence.md` の AC ごとの行）。製品のコードは実装の commit e364738 から変わっていません。
      - 候補版の `scripts/` を使い捨ての製品の `pdh/` に置く gate の試験 13 件が通りました（`coverage-results.json`）。
      - 確かめる方法: チケットの worktree で `bash tickets/261207-100254-suite-keeps-shebang-errexit/tests/gate-junit.sh <JUnit の出力先> <試験の名前>...` を打ちます。13 件の名前は `tests/coverage.tsv` の test の欄にあります（`::` を `.` に替えて渡す）。全部で約 40 秒でした（macOS）。
      - 直す前の版と比べる方法: 同じコマンドに `GATE_SCRIPTS_REVISION=a901fa0` を付けて打つと、`scripts/` だけが直す前の版になります。足した試験8件が落ち、先頭の行で `-e` を渡していない試験4件は通ります（`coverage-results.json` の manual の行 `old-version`）。
    - 全体試験は、この repo の `next`（直す前の `pdh/`。worker は `bash scripts/test-all.sh` で起こす）が f920957 で回して通りました（約12分。gate 178 件、ほかの試験 98 件と 26 件など）。この repo の `scripts/test-all.sh` の先頭の行は `#!/usr/bin/env bash`（`-e` なし）なので、候補版のヘルパーは今までどおり `.git/pdh-suite/` に記録を残しました。1165c39 は f920957 に `suite-pass` を足しただけです。
    - 読み手と、その指摘への処置:
      - AC の読み手（ac-read-1、合意の前）: 1つ目の AC の最初の形（全体試験を `./scripts/test-all.sh` で起こす）では、bash 以外の shell を先頭の行に書いた製品の結果が変わり、実行権限の無い製品が回らなくなると指摘しました。合意の依頼（Q220）のとおり、今の形に書き直しました。
      - 反例の読み手（review-1）: PATH の bash と先頭の行の bash の版が違う環境を選びました。PM が、`echo A; [[ -f missing ]]; echo B; (exit 3)` を `bash -e` で回すと、ubuntu:24.04 の bash 5.2 は A のあと終了コード 1、macOS の `/bin/bash` 3.2 は B まで進んで終了コード 3 で終わることを確かめました。どちらも 0 以外で `suite-pass` は付きません。PM が `accepted` を選び、known-limits に1行書きました（決まり:「レビューは製品の範囲を広げない」）。
      - 差分の読み手（review-2）: 指摘はありませんでした。読み手も、`scripts/` だけを初回合意の 5788d34 に替えると、`-e` を見る試験5件が落ちることを確かめました。
      - 実装の worker は1回（implement-1、Codex）起こしました。Codex の設定が変わっていないことを、起こした前とあとで確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（会話の Q220、記録の Q1）は、監督が推奨の 1 を選んだものです。依頼者が自分で答えたのではありません。AC か「閉じたあとにすること」を変えるなら、2 を選んでメモに書いてください。
    - Linux と GitHub の bot の runner では確かめていません。証拠はどれも macOS で取りました。
    - 先頭の行が指す bash と PATH の bash の版が違う環境では、`next` の全体試験が `./scripts/test-all.sh` と違う所で止まることがあります（known-limits の行。回避は、先頭の行を `#!/usr/bin/env bash` にして本文に `set -e` を書くこと）。
    - 起票の候補（GitHub には書いていません）:
      1. 先頭の行が `#!/bin/bash -o errexit` の製品を `bash scripts/test-all.sh` で回すと、途中の失敗が通ったと記録されます。今回の見分け方は `-o errexit` を見ません。Linux の bash はこの書き方を受け付けません。
      2. 先頭の行の `-e` 以外のオプション（`-u`、`-o pipefail` など）は、`next` の全体試験でも `bash scripts/test-all.sh` でも、今までどおり効きません。
      3. 反例の読み手が挙げた逆向きの場面: 先頭の行の bash（macOS の `/bin/bash` 3.2）で動かない構文（`declare -A` など）を使う本体は、PATH の bash が新しい環境では、`./scripts/test-all.sh` が落ちても `next` の全体試験が通り、`suite-pass` が付くことがあります。前の版から同じ動きで、`-e` とは関係しません。PM は実物で確かめていません。
    - このリポジトリの `pdh/` は直す前の版のままです。閉じたあと、合意どおり手元の main の squash commit から INSTALL.md の手順で `pdh/` を入れ替え、手元の main に commit します（push はしません）。入れ替えるまで、この repo の `next` の全体試験は `bash scripts/test-all.sh` で起こします。この repo の `scripts/test-all.sh` は `-e` を渡していないので、結果は変わりません。
    
    ## 選んでください
    
    Q2=1 (推奨) 1165c39 で閉じてよい。得るもの: #134 の場面（先頭の行の `-e` に頼る全体試験で、途中の失敗が通ったと記録される）が、`next` の全体試験でも手で打った `bash scripts/test-all.sh` でも起きなくなります。失うもの: 上の起票の候補3つと known-limits の1行は残ります。推す理由: 2つの AC は候補版で確かめてあり、直す前の版で落ちる試験で見張っています。差分の読み手の指摘は0件で、反例の場面はどちらの bash でも失敗のまま `suite-pass` が付かないため、AC を変えずに known-limits に書きました。
    
    Q2=2 閉じずに直す。直すもの（AC の変更を含む）をメモに書いてください。PM は、AC を変えるなら PDH-agree-scope に、変えないなら PDH-implement-change に戻ります。
    
    Q2=3 閉じない（理由を書いてください）。PM は理由に合うステップへ戻ります。
    
    `Q2=1` のように番号で返してください。自由な返答も受け付けます。

## Q2 closed | human | 2026-12-07T11:34:01Z@3f6e75724fabedf59a23e3d13c09c17a2164c62a | Q2. PDH #134（先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない）: 候補版 1165c3935f048ab2229f99d7ca9e608e798faeee でこのチケットを閉じてよいかを選んでください。
    Q2（会話の Q222）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。監督が確かめたこと: 使い捨ての製品（候補版の scripts/ を pdh/scripts に置き、INSTALL.md の形のヘルパーの1行）で、先頭の行 #!/bin/bash -e・途中の false の scripts/test-all.sh は bash で rc 0 だが .git/pdh-suite/ に通った記録が残らず、./ と bash -e は rc 1。通る本体は bash では記録されず、./ で記録され、そのあと bash でも使い回される。tests/gate-junit.sh の 13 件は候補版で通り、GATE_SCRIPTS_REVISION=a901fa0 では 8 件落ちる

