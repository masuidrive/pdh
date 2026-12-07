## Q1 open | human | 2026-12-07T23:10:51Z#human-agreement | PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    2026-12-07 に、ほかのチケットの PM が次の2つを見ました（check-links.py は1件、verify-checklist.sh は2件）。
    
    - 配布元の全体試験（`bash scripts/test-all.sh`）の中で動く `tools/check-links.py` は、追跡している .md を消したり名前を変えたりしたあと、そのことを index に載せる前に回すと、FileNotFoundError の traceback で落ちます。traceback から原因（消したことを index に載せていない）を読み取るまで迷います。
    - `pdh/checks/verify-checklist.sh` を引数なしで打つと、使い方を出さずに `$1: unbound variable`（終了コード 1）で終わります。使い方を知るには、スクリプトを読む必要があります。
    
    今のコードで確かめたこと（main の使い捨ての clone で再現しました）:
    
    - check-links.py は `git ls-files --cached --others` で調べるファイルを決めます。index にあって作業ツリーに無いファイルも一覧に入るので、そのファイルを読むところで落ちます。消したことを `git add` で index に載せてから回すと、そのファイルを指すリンクを `link target does not exist` の行で知らせて終了コード 1 で終わり、そうしたリンクが無ければ通ります。
    - verify-checklist.sh は `set -u` のまま、6行目で `$1` を読みます。同じ checks/ の `ticket-name.sh` は、引数が足りないと `Usage: …` の1行を標準エラーに出して、終了コード 2 で終わります。pdh 自身は checks/ のスクリプトをいつも引数2つで呼ぶので、引数を渡したときの動きを変えずに直せます。
    
    このチケットが終わると、配布元で PDH を直す人と agent は、.md を消したり名前を変えたりした途中の状態でも全体試験を回せます。古いリンクが残っていれば、その行で分かります。PDH を入れた製品の人と agent は、verify-checklist.sh を引数なしで打つと使い方の1行を受け取り、打ち方を誤ったことと、チェックに落ちたことを見分けられます。
    
    **完了条件（AC の全文）**
    
    - pdh の repo で、index に載っているのに作業ツリーのそのパスに何も無い .md ファイル（追跡している .md を消すか `mv` で名前を変えて、まだ index に載せていないもの）があるときに `python3 tools/check-links.py` を打つと、traceback を出さずに、そのファイルを調べる対象から外して残りのファイルを調べる。標準出力・標準エラー・終了コードは、同じ作業ツリーでそのファイルを消したことを index に載せたあとに打ったときと同じになる（そのファイルを指すリンクがあれば、今までどおり `check-links: <リンク元>:<行>: link target does not exist: <リンク先>` の行を出して終了コード 1、切れたリンクが1つも無ければ `check-links: <数> files, all intra-repo links resolve` を出して終了コード 0）。
    - このチケットの版の PDH を入れた製品のルートで、`bash pdh/checks/verify-checklist.sh` を引数なしで打つと、`$1: unbound variable` を出さずに、標準出力には何も出さず、標準エラーに `Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` の1行を出して終了コード 2 で終わる（`pdh/checks/ticket-name.sh` を引数なしで打ったときと同じ形）。環境変数 `PDH_PHASE` が `test` のときは、今までどおり何もせず終了コード 0 で終わる。引数を1つ以上渡したときの動きは変えない。
    
    **PM が選んだこと**
    
    - check-links.py の直し方: issue は「消したファイルを飛ばす」か「どのファイルが無いかを1行で知らせる」のどちらかを求めていました。AC1 では「飛ばす」を選びました。
      - check-links.py は追跡していない .md も調べます。index ではなく作業ツリーの中身を調べる道具なので、作業ツリーに無いファイルは、もともと調べる対象に入りません。
      - 飛ばせば、結果は index に載せたあとと同じになります。消したファイルを指すリンクは、今も1行ずつ（`link target does not exist`）知らせます。
      - 「無いことを知らせて落とす」にすると、index に載せれば通る状態でも全体試験を止めます。
      - 決めた決まり: PRINCIPLES.md の 3（AC に要る以上のコードを書かない）。
    - 会話を引き継がない読み手に AC を読ませ、指摘を受けて2か所を直しました。
      - AC1 の対象を「作業ツリーのそのパスに何も無い .md」にしました。
      - AC2 に「標準出力には何も出さず」を足しました。
      - ほかの指摘は直していません。理由は `progress.md` の `ac-read` の行にあります。
    - 別の進め方を出す役（`next --alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    **今回やらないこと**
    
    次の3つは AC に入れず、起票の候補として報告に並べます。known-limits には書きません。
    
    - `checks/verify-coverage.sh` も、引数なしで打つと `$1: unbound variable`（終了コード 1）で終わります。verify-checklist.sh と同じ型です。
    - `tools/test-all.sh` の最後の `bash -n` のループは、追跡している .sh を消して index に載せる前に回すと、`bash: <パス>: No such file or directory`（終了コード 127）で全体試験を落とします。原因は1行で分かります。
    - check-links.py は、追跡している .md のパスに壊れたシンボリックリンクかディレクトリがあると、index に載せる前もあとも traceback で落ちます。直す前からの動きで、そのパスに何かがあるので AC1 の外です。
    
    製品に入る `pdh/tools/check-links.py` は AC の対象にしません。製品の全体試験はこの道具を呼びません（直した版は、入れ替えのときに製品にも入ります）。
    
    **確かめられなかった前提**: ありません。AC2 は、実装のあと、このチケットの版を使い捨ての製品に入れて確かめます。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。全体試験を回す人は、index に載せたあとと同じ判定を、途中の状態でも1回で得られます。消したことで切れたリンクは、今までどおり行で知らせます。verify-checklist.sh は、同じ checks/ の ticket-name.sh と同じ形で使い方を返します。どちらも原因の分からない誤りで手を止めないので、Brief の「AC に要る以上の時間をかけられる」を避けられます。
    2. AC1 を「作業ツリーに無いファイルを1行で知らせて、終了コード 1 で終わる」に変えて進める。index に載せ忘れたことに全体試験の中で気づけますが、index に載せれば通る状態でも全体試験が止まり、`git add` してから回し直す手間が増えます。PM が AC1 を書き換えて、もう一度合意を聞きます。
    3. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 か 3 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-07T23:11:53Z@66581cd2d1eba753edba5c361c539e7fae22693d | PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 完了条件（AC）に合意してください。
    Q1（会話の Q310）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言い、#141 を進めると決めた。選んだ理由: AC は2つとも閉じた言い方で、issue の起きること2つだけを扱う。check-links.py の直し方は issue が挙げた2つのうち「飛ばす」で、index に載せたあとと同じ判定になり、消したことで切れたリンクは今までどおり知らせる（2 は index に載せれば通る状態でも全体試験を止める）。AC の外の3つを起票の候補にした扱いは、依頼者の決まり（起きることを直すのに要るものだけを AC に入れる）のとおり

