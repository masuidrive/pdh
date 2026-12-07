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

## Q2 open | human | 2026-12-07T23:48:30Z#approval | PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 候補版 3085592 を閉じてよいか、承認をお願いします。
    PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 候補版 3085592 を閉じてよいか、承認をお願いします。
    
    **このチケットで達成したこと**
    
    - 配布元で PDH を直す人と agent: 追跡している .md を消すか名前を変えて、まだ index に載せていない状態でも、`python3 tools/check-links.py`（`bash scripts/test-all.sh` の中で動く）が traceback で落ちなくなりました。結果は、消したことを index に載せたあとと同じ出力と終了コードです。消したことで切れたリンクは、今までどおり `link target does not exist` の行で知らせます。
    - PDH を入れた製品の人と agent: `bash pdh/checks/verify-checklist.sh` を引数なしで打つと、`Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` の1行を標準エラーに出し、終了コード 2 で終わります（`ticket-name.sh` と同じ形）。`PDH_PHASE=test` のときと、引数を渡したときの動きは変わりません。
    - 試験の条件: AC1 は、この版を commit した状態の使い捨ての clone で確かめました。AC2 は、この版を `install.py` で入れた使い捨ての製品のルートで確かめました。`install.py` は codex を PATH から外し、`OPENAI_API_KEY` を外して動かしました。Codex の設定（config.toml）は変わっていません。
    
    **変えたもの**
    
    - `tools/check-links.py`: ファイルの一覧を `git ls-files -z` で受け取り、作業ツリーのそのパスに何も無いものを外します。
    - `checks/verify-checklist.sh`: `PDH_PHASE` の行のあとで、引数が無ければ使い方を出して終了コード 2 で終わります。
    - 常設の試験: `tests/test_check_links.py`（2件）、`tests/gate/test_pdh.py` の `test_verify_checklist_without_arguments`。
    
    **AC ごとの証拠**（確かめた版は d49956a。そのあとの commit はチケットの記録だけです）
    
    - AC1: `evidence.md` の AC1 の行。チケットの試験 `tests/test_repo.py` の4件で確かめました。この版の clone で、リンクされていない .md を外す、リンクされている `USAGE.md` を外す、同じディレクトリで名前を変える、別のディレクトリへ移すの4場面です。どれも、index に載せる前と、消したことを index に載せたあとの出力と終了コードが同じでした。常設の `tests/test_check_links.py` の2件も通りました。直す前の版（main 6375771）では、どれも traceback で落ちます。
    - AC2: `evidence.md` の AC2 の行。チケットの試験 `tests/test_product.py` の4件と、常設の gate の試験で確かめました。引数なしは (2, 空, Usage の1行)、`PDH_PHASE=test` の引数なしは (0, 空, 空) でした。引数を渡したときは、4つのチケット × 引数1つと2つ × `PDH_PHASE` なしと `ready` の16通りで、直す前の版と出力・終了コードが同じでした。直す前の版では、引数なしが `$1: unbound variable` で落ちます。
    - 全体試験: 369b3c8 で通りました（`suite-pass`）。unittest は 192 件・104 件・26 件、check-links は 172 files で、どれも失敗0件です。SKIP は前からある1つです（AC5 旧版比較 16 件。この環境の ps が `-o sid=` を受け付けないため）。
    
    **利用者が確かめる方法**
    
    - AC1: 候補版を clone して `git checkout 3085592` します。`USAGE.md` を作業ツリーの外へ `mv` して、`python3 tools/check-links.py; echo $?` を打ちます。USAGE.md を指す `link target does not exist` の行と `1` が出れば成功です。次に `git add -- USAGE.md` で消したことを index に載せ、同じコマンドを打つと、同じ出力と `1` が出ます。
    - AC2: 候補版の `install.py --target <使い捨ての製品>` で PDH を入れ、製品のルートで `bash pdh/checks/verify-checklist.sh; echo $?` を打ちます。`Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` と `2` が出れば成功です。
    - 試験の再実行: チケットの worktree のルートで `bash tickets/261207-230603-links-skip-deleted-checklist-usage/tests/test-ticket-local.sh`。
    
    **読み手の指摘と扱い**
    
    - AC の読み手（ac-read-1）: 合意の前に、AC1 の対象を「作業ツリーのそのパスに何も無い .md」にし、AC2 に「標準出力には何も出さず」を足しました。
    - 反例の読み手（review-1）: `USAGE.md` を別のディレクトリ（docs/）へ移し、移した先まで index に載せると、標準エラーの行の順番が違うと示しました。AC1 が比べる「消したことを index に載せたあと」とは1文字まで同じだったので、判定は ok です。順番の違いは `git ls-files` が追跡していないファイルを先に出すためで、直す前の版にもあります。起票の候補にしました。この場面はチケットの試験に足しました。
    - 差分の読み手（review-2）: 指摘1件。最初の直し（bc04bf9）は、名前に空白や非 ASCII を含む .md を黙って外し、切れたリンクがあっても `0 files` で通していました。直す前の版は traceback で落ちていたので、このチケットの変更で壊したものとして直しました（23e11cb、`git ls-files -z`）。足した試験は、直しの前の版で落ちることを確かめました。review-3 が、直ったこと、修正の差分に新しい指摘が無いことを確かめました。
    
    **未確認の条件と懸念**
    
    - Linux と Docker では回していません。全体試験もチケットの試験も macOS だけで回しました。`git ls-files -z` と NUL での分け方は git の決まりどおりの動きで、OS で変わらない見込みですが、確かめていません。
    - DB の変更、外部が使う API・CLI の契約の変更はありません。
    
    **起票の候補**（AC の外です。起票はしていません。直す順番は依頼者が決めます）
    
    1. `checks/verify-coverage.sh` も、引数なしで打つと `$1: unbound variable`（終了コード 1）で終わります。
    2. `tools/test-all.sh` の最後の `bash -n` のループは、追跡している .sh を消して index に載せる前に回すと、`No such file or directory`（終了コード 127）で全体試験を落とします。
    3. `tools/check-links.py` は、追跡している .md のパスに壊れたシンボリックリンクかディレクトリがあると、index の状態によらず traceback で落ちます。
    4. `tools/check-links.py` の行の順番は、追跡していない .md を `git add` する前とあとで入れ替わります。行の集まりと終了コードは同じです（review-1 から）。
    5. 証拠を取ったあとに `ticket.md` を直すと、AC ごとの証拠が取り直しになります。`scripts/pdh.py` の `RECORDS` に `ticket.md` が無いためです。このチケットで、close の前に `ticket.md` へ結果をまとめたときに起き、元に戻しました。結果は `progress.md` の「結果」に書きました。
    
    **依頼と返し方**
    
    1. (推奨) 候補版 3085592（30855923215181470cd072c7a9c2090dbb55ac50）で閉じてよい。AC は2つとも、利用者の入口（この版の clone と、この版を入れた製品）で確かめました。直す前の版との比べと全体試験もそろっています。
    2. 差し戻す（理由を書いてください）。
    
    `Q2=1` のように返してください。1 なら承認を記録して commit し、監督から close の番を受けて `./ticket.sh close` に進みます。2 なら、理由に合うステップへ戻ります。

## Q2 closed | human | 2026-12-07T23:50:31Z@f14318bc7a5d142dac5642584f13b53ac18d0498 | PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 候補版 3085592 を閉じてよいか、承認をお願いします。
    Q2（会話の Q311）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言った。監督が確かめたこと: 使い捨ての clone の 3085592 で、USAGE.md とリンクされていない requests.md を作業ツリーの外へ mv すると、index に載せる前とあとで check-links.py の標準出力・標準エラー・終了コード（1、USAGE.md を指す8行）が同じ。verify-checklist.sh は引数なしで Usage の1行と終了コード 2、PDH_PHASE=test で 0。first-agreement から候補版までの製品の差分は checks/verify-checklist.sh・tools/check-links.py と試験だけ。369b3c8 のあとは記録だけで、ready が通る

