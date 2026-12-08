## Q1 open | human | 2026-12-08T04:20:41Z#human-agreement | PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    2026-12-07 に GitHub issue 141 のチケットで、AC の外として見つけた3つです。依頼者は 12/08 に、この3つを1つのチケットで進めると決めました。
    
    - `pdh/checks/verify-coverage.sh` を引数なしで打つと、使い方を出さずに `$1: unbound variable`（終了コード 1）で終わります（GitHub issue 146）。打った人は、打ち方の誤りなのか、チェックの不合格なのかを見分けられません。
    - 配布元で、追跡している .sh を消すか名前を変えて、index に載せる前に `bash scripts/test-all.sh` を回すと、最後の構文の確かめで `No such file or directory`（終了コード 127）を出して全体試験が落ちます（GitHub issue 147）。
    - 配布元で、追跡している .md のパスに壊れたシンボリックリンクかディレクトリがあると、`tools/check-links.py` が traceback で落ちます（GitHub issue 148）。どのファイルが原因かを traceback から読み取るまで迷います。
    
    今のコードで確かめたこと（main の使い捨ての clone で、3つとも再現しました）:
    
    - verify-coverage.sh は `set -u` のまま `$1` と `$2` を読みます。引数1つでも `$2: unbound variable` で落ちます（issue は「試していない」と書いていました）。同じ checks/ の `ticket-name.sh`・`verify-checklist.sh` は、使い方の1行を標準エラーに出して終了コード 2 で終わります。pdh 自身はいつも引数2つで呼ぶので、引数を2つ渡したときの動きを変えずに直せます。
    - 全体試験の最後の構文の確かめは、`git ls-files --cached --others` が挙げる .sh を1つずつ `bash -n` にかけます。index にあって作業ツリーに無い .sh も一覧に入るので、そこで落ちます。消したことを `git add` で index に載せてから回すと通ります。main の使い捨ての clone で、終わったチケットの試験の .sh を1つ消して index に載せずに全体試験を最後まで回すと、それより前の試験はすべて通り、最後の構文の確かめだけが終了コード 127 で落ちました（約 17 分）。
    - check-links.py は .md を2か所で読みます（調べる一覧の .md と、リンクの `#` が見出しを指す先の .md）。どちらも読み損ねを受け止めないので、壊れたシンボリックリンクなら FileNotFoundError、ディレクトリなら IsADirectoryError の traceback で落ちます。読む権限の無いファイルと、自分を指すシンボリックリンクも、同じ OSError の仲間の traceback になります。
    
    このチケットが終わると、次のようになります。
    
    - PDH を入れた製品の人と agent は、verify-coverage.sh の打ち方を誤ったときに使い方の1行を受け取り、チェックの不合格と見分けられます。
    - 配布元で PDH を直す人と agent は、.sh を消したり名前を変えたりした途中の状態でも、全体試験を最後まで回せます。check-links.py は、読めなかった .md のパスを1行で知らせ、ほかの切れたリンクも続けて知らせます。
    
    **完了条件（AC の全文）**
    
    - このチケットの版の PDH を入れた製品のルートで、`bash pdh/checks/verify-coverage.sh` を引数なしか引数1つで打つと、`unbound variable` を出さずに、標準出力には何も出さず、標準エラーに `Usage: bash pdh/checks/verify-coverage.sh TICKET_DIR AGREED` の1行を出して終了コード 2 で終わる（`pdh/checks/ticket-name.sh`・`pdh/checks/verify-checklist.sh` を引数なしで打ったときと同じ形）。環境変数 `PDH_PHASE` が `test` のときは、引数の数によらず、今までどおり何もせず終了コード 0 で終わる。引数を2つ以上渡したときの動きは変えない。
    - pdh の repo で、index に載っているのに作業ツリーのそのパスに何も無い .sh ファイル（追跡している .sh を消すか `mv` で名前を変えて、まだ index に載せていないもの）があるときに `bash scripts/test-all.sh` を打つと、最後の構文の確かめ（`git ls-files --cached --others --exclude-standard` が挙げる .sh を1つずつ `bash -n` にかける所）は、`No such file or directory` を出さずに、そのファイルを外して残りの .sh を確かめる。この確かめの結果（通るか、どの .sh の構文の誤りで落ちるか）は、同じ作業ツリーでそのファイルを消したことを index に載せたあとと同じになる。それより前の試験がすべて通り、残りの .sh に構文の誤りが無ければ、`test-all: all checks passed` を出して終了コード 0 で終わる。残りの .sh に構文の誤りがあれば、今までどおりその .sh の構文の誤りを出し、`test-all: all checks passed` を出さずに 0 以外の終了コードで終わる。
    - pdh の repo で、`python3 tools/check-links.py` が読む .md（調べる一覧の .md と、リンクの `#` が見出しを指す先の .md）のうちに、開くか読むと OS が誤り（Python の OSError）を返すもの（壊れたシンボリックリンクとディレクトリはこれに当たる）があるとき、traceback を出さずに、読めなかったパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <OS の誤りの説明>`（ディレクトリなら説明は `Is a directory`）を出す。パスは repo のルートからのもので、一覧の .md は一覧のパス、リンク先は今の `anchor not found` の行と同じくシンボリックリンクをたどったあとのパス。読めなかったファイルの中のリンクと、そのファイルの見出しを指すリンクの `#` は調べず、ほかのリンクは今までどおり調べて切れたリンクの行を出す。リンク先を見つける所（`link target does not exist` の行を出す場面と、repo の外を指すので調べない場面。リンク先が壊れたシンボリックリンクのときは、このどちらかになる）は変えない。標準出力には何も出さず、終了コード 1 で終わる。
    
    **PM が選んだこと**
    
    - verify-coverage.sh に引数を3つ以上渡したときは、今は3つ目から使わずに動くので、変えません。issue は引数が足りないときだけを挙げています。
    - 全体試験の構文の確かめでは、GitHub issue 141 の check-links.py と同じく、作業ツリーのそのパスに何も無い .sh だけを外します。壊れたシンボリックリンクやディレクトリの .sh は、今もパスを書いた1行で落ちるので、変えません。
    - check-links.py の「読めない .md」は、「開くか読むと OS が誤りを返す .md」として閉じました。
      - 壊れたシンボリックリンクとディレクトリは、どちらもこれに当たります。
      - コードは、この誤りをまとめて受け止めるのが最も少ない形です。AC が言う範囲と、コードが見分ける範囲を同じにしました。
      - 読む所が2か所あるので、両方を AC に挙げました。片方だけを直すと、ほかの .md から見出しを指されるディレクトリで traceback が残ります。
    - 会話を引き継がない読み手に AC を読ませ、指摘を受けて AC2 と AC3 を直しました。
      - AC2: index に載せたあとと同じになるのは「最後の構文の確かめの結果」だと限り、全体試験の終わり方を別の文にしました。
      - AC3: 行を「読めなかったパスごとに1行」にし、パスの決め方を書きました。リンク先を見つける所（`link target does not exist` の行など）は変えないと書きました。「index に載せる前もあとも」は外しました（ディレクトリは index に載らないため）。
      - ほかの指摘は直していません。理由は `progress.md` の `ac-read` の行にあります。
    - 別の進め方を出す役（`next --alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    **今回やらないこと**
    
    次の1つは AC に入れず、起票の候補として報告に並べます。known-limits には書きません。
    
    - check-links.py は、UTF-8 で読めない .md があると UnicodeDecodeError の traceback で落ちます。OSError ではないので AC3 の外で、直す前からの動きです。
    
    読み手が挙げた、Brief の場面のうち AC が扱っていないもの（PDH の入れ替え、GitHub の bot、engine の選択、製品の大きさ）は、どれもこの issue の起きることを直すのに要らないので、AC に入れず、known-limits にも書きません。入れ替えは、同じ版の `pdh/` を置くだけで、入れたときと同じファイルになります。
    
    製品に入る `pdh/tools/` の check-links.py と test-all.sh は、AC の対象にしません。製品の全体試験は、この2つを呼びません（直した版は、入れ替えのときに製品にも入ります）。
    
    **確かめられなかった前提**: ありません。AC1 は、実装のあと、このチケットの版を使い捨ての製品に入れて確かめます。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。3つの道具は、打ち方の誤り、途中の状態、読めないファイルのどれでも、原因を1行で示すか、index に載せたあとと同じ判定を返します。原因の分からない落ち方で手を止めないので、Brief の「AC に要る以上の時間をかけられる」を避けられます。pdh が使う形（verify-coverage.sh に引数を2つ渡す、切れたリンクを行で知らせる、残りの .sh の構文の誤りで落ちる）は変えません。
    2. AC3 の「読めない .md」を、issue が挙げた壊れたシンボリックリンクとディレクトリの2つだけに狭めて進める。issue の文面どおりになりますが、読む権限の無いファイルや、自分を指すシンボリックリンクでは、今までどおり traceback が残ります。コードは2つを見分けるために、受け止める誤りを選び分けることになります。PM が AC3 を書き換えて、もう一度合意を聞きます。
    3. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 か 3 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T04:22:01Z@327ac348a9435407b1c2e522a02bccb6b9483989 | PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 完了条件（AC）に合意してください。
    Q1=1（この AC で進める）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: 3つの AC は issue の「本来は」の形で、AC3 の「開くか読むと OS が誤りを返す .md」は、PM 共通の決まり「AC が言う範囲はコードが見分ける範囲と同じにする」で 2 より 1 に決まる。AC は「など」で開いておらず、pdh が使う形（引数2つの verify-coverage.sh、切れたリンクの行、残りの .sh の構文の誤り）を変えず、github-bot/ を変えない。UTF-8 で読めない .md は直す前からの動きなので、起票で扱う

## Q2 open | human | 2026-12-08T06:11:51Z#approval | PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 候補版 2240dc6 を閉じてよいか、承認をお願いします。
    PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 候補版 2240dc6 を閉じてよいか、承認をお願いします。
    
    **このチケットで達成したこと**
    
    - PDH を入れた製品の人と agent: `bash pdh/checks/verify-coverage.sh` を引数なしか引数1つで打っても、`unbound variable` は出なくなりました。標準出力は空で、標準エラーに `Usage: bash pdh/checks/verify-coverage.sh TICKET_DIR AGREED` の1行が出て、終了コード 2 で終わります（`ticket-name.sh`・`verify-checklist.sh` と同じ形）。`PDH_PHASE=test` なら、引数の数によらず何も出さずに 0 です。引数を2つ以上渡したときの動きは変わりません。
    - 配布元で PDH を直す人と agent（その1）: 追跡している .sh を消すか名前を変えて、まだ index に載せていない状態でも、`bash scripts/test-all.sh` は最後の構文の確かめで `No such file or directory` を出さず、そのファイルを外して残りの .sh を確かめます。前の試験がすべて通り構文の誤りが無ければ、`test-all: all checks passed` で終了コード 0 です。残りの .sh に構文の誤りがあれば、今までどおりその誤りを出して落ちます。この確かめの結果は、消したことを index に載せたあとと同じです。
    - 配布元で PDH を直す人と agent（その2）: `python3 tools/check-links.py` が読む .md（一覧の .md と、`#` が見出しを指す先の .md）に、開くか読むと OS が誤りを返すもの（壊れたシンボリックリンク、ディレクトリ、読む権限の無いファイル、自分を指すシンボリックリンク）があっても、traceback で落ちなくなりました。読めなかったパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <OS の誤りの説明>` が出て、ほかの切れたリンクも続けて知らされます。標準出力は空で、終了コード 1 です。
    - 試験の条件: AC1 は、この版を `install.py` で入れた使い捨ての製品のルートで確かめました。`install.py` は、codex を PATH から外し、`OPENAI_API_KEY` を外して動かしました。Codex の設定（config.toml）は変わっていません。AC2 と AC3 は、この版を commit した状態の使い捨ての clone で確かめました。読む権限の場面は、root ではない macOS で回したので、飛ばしていません。
    
    **変えたもの**
    
    - `checks/verify-coverage.sh`: `PDH_PHASE` の行のあとで、引数が2つ未満なら使い方を出して終了コード 2 で終わります（4行）。
    - `tools/check-shell-syntax.sh`（新規）と `tools/test-all.sh`: 最後の構文の確かめを小さなスクリプトに移しました。lstat が「無い」（ENOENT か ENOTDIR）と返すパスだけを外し、残りを `bash -n` にかけます。
    - `tools/check-links.py`: .md を読む2か所をまとめ、OSError を受け止めて、パスごとに1回だけ `cannot read` の行を出します。読めないファイルの中のリンクと、その見出しを指す `#` は調べません。リンク先を見つける所は変えていません。
    - 常設の試験: `tests/gate/test_pdh.py` の `test_verify_coverage_with_too_few_arguments`、`tests/test_shell_syntax.py`（2件）、`tests/test_check_links.py` の2件。どれも、直す前のコードで落ちることを確かめました。
    - `github-bot/`、`docs/known-limits.md`、Brief は変えていません。
    
    **AC ごとの証拠**（確かめた版は 038e937。そのあとの commit はチケットの記録だけです）
    
    - AC1: `evidence.md` の AC1 の行。チケットの試験 `tests/test_scenarios.py` の3件（この版を入れた製品）と、常設の gate の試験で確かめました。引数なしと引数1つは (2, 空, Usage の1行)、`PDH_PHASE=test` は引数0〜2個とも (0, 空, 空) でした。引数2つと3つは、存在しない SHA と合意の SHA × `PDH_PHASE` なしと `ready` の8通りで、直す前の版と出力と終了コードが同じでした。直す前の版（初回合意 5306c0f）では、引数なしと引数1つが `unbound variable` と終了コード 1 で落ちます。
    - AC2: `evidence.md` の AC2 の行。この版の使い捨ての clone 2つで、追跡している .sh を1つ作業ツリーの外へ移し、index に載せずに全体試験を最後まで回しました（約 23 分ずつ）。1つ目は `test-all: all checks passed`、終了コード 0 で、`No such file or directory` は出ませんでした。2つ目は、構文の誤りのある .sh も置き、その syntax error を出して終了コード 2 で、`all checks passed` は出ませんでした。構文の確かめだけを index に載せる前とあとで回した結果が1文字まで同じことは、チケットの試験で確かめました。直す前の main 45a1bd5 では、同じ操作で最後の構文の確かめだけが終了コード 127 で落ちます。
    - AC3: `evidence.md` の AC3 の行。チケットの試験 `tests/test_scenarios.py` の7件（この版の clone）と、常設の試験で確かめました。一覧の壊れたシンボリックリンク（index に載せる前もあとも）、見出しを指されるディレクトリ、一覧から外したディレクトリとそれを指すシンボリックリンク、自分を指すシンボリックリンク、読む権限の無いファイルの、どれも `cannot read` の1行だけで終了コード 1 でした。一覧から外した壊れたシンボリックリンクを指すリンクは、直す前の版と同じ出力でした。直す前の版では、読めない .md の場面がすべて traceback で落ちます。
    - 全体試験: b37a326 で通りました（`suite-pass`）。gate 213 件・unittest 108 件・26 件、check-links 210 files、coding-bot・pdh-hooks の検査が、どれも失敗0件です。SKIP は前からある1つです（AC5 旧版比較 16 件。この環境の ps が `-o sid=` を受け付けないため）。
    - main とのぶつかり: `git merge-tree --write-tree main HEAD` は、ぶつからずに木を1つ返しました。
    
    **利用者が確かめる方法**
    
    - AC1: 候補版の `install.py --target <使い捨ての製品>` で PDH を入れます。製品のルートで `bash pdh/checks/verify-coverage.sh; echo $?` を打ちます。標準エラーに `Usage: bash pdh/checks/verify-coverage.sh TICKET_DIR AGREED` の1行が出て、`2` が出れば成功です。
    - AC2: 候補版を clone して `git checkout 2240dc6` します。追跡している .sh を1つ（たとえば `tickets/done/261207-230603-links-skip-deleted-checklist-usage/tests/test-ticket-local.sh`）作業ツリーの外へ `mv` し、`bash tools/check-shell-syntax.sh; echo $?` を打ちます。何も出ずに `0` が出れば成功です（直す前は `No such file or directory` と `127`）。全体を確かめるなら、同じ状態で `bash scripts/test-all.sh` を打ちます（約 20 分）。最後の行が `test-all: all checks passed` なら成功です。
    - AC3: 同じ clone で `mv USAGE.md USAGE.md.bak && mkdir USAGE.md` のあと `python3 tools/check-links.py; echo $?` を打ちます。標準エラーに `check-links: USAGE.md: cannot read: Is a directory` の1行と `1` が出て、traceback が無ければ成功です。
    - 試験の再実行: チケットの worktree のルートで `bash tickets/261208-040120-coverage-usage-deleted-sh-unreadable-md/tests/test-ticket-local.sh`。直す前の版と比べるときは `REVISION=5306c0f` を渡します。
    
    **読み手の指摘と扱い**
    
    - AC の読み手（ac-read-1）: 合意の前の指摘で、AC2 と AC3 を直しました（Q1 の依頼に書いたとおりです）。
    - 反例の読み手（review-1）: 追跡している .md が検索の権限の無いディレクトリの中にあると、check-links.py が `cannot read` を出さずに終了コード 0 で通す、という場面を選びました。一覧の絞り込み（GitHub issue 141 の `os.path.lexists`）が、Permission denied を「無い」と扱うためです。直す前の main 45a1bd5 でも同じ動きで、一覧から外れたファイルは check-links.py が読まないので AC3 の外です。直さずに起票の候補にしました。
      - PM が同じ型を AC2 に当てると、このチケットで足した構文の確かめが、検索の権限の無いディレクトリの .sh を黙って外し、直す前は落ちた場面（Permission denied、終了コード 126）を通すようになっていました。このチケットの変更で壊したものとして needs-fix にし、implement-3 が直しました（889650e。外すのを ENOENT と ENOTDIR だけにした）。足した試験は、直す前の形で落ちることを確かめました。直した版で場面を試し直し、判定は ok です。
    - 差分の読み手（review-2）: 指摘はありません（判定 ok）。
    - 実装の途中の退行: 最初の実装（2fa0304）は、gate の試験の共通の準備に verify-coverage.sh を足し、ready を通す gate の試験を落としていました。PM が見つけて差し戻し、862ccb2 で準備を元に戻して直しました。全体試験の gate 213 件は通っています。
    
    **未確認の条件と懸念**
    
    - Linux と Docker では回していません。全体試験もチケットの試験も macOS だけで回しました。lstat の誤りの番号（ENOENT、ENOTDIR）と OSError の扱いは OS で変わらない見込みですが、確かめていません。
    - root で回すと、読む権限の場面の試験は飛ばされます（権限が効かないため）。
    - 合意のあとに `docs/known-limits.md` に足した行はありません。
    - DB の変更、外部が使う API・CLI の契約の変更はありません。
    
    **起票の候補**（AC の外です。起票はしていません。直す順番は依頼者が決めます）
    
    1. `tools/check-links.py` は、UTF-8 で読めない .md（一覧の .md か、`#` が見出しを指す先の .md）があると、`UnicodeDecodeError` の traceback で終了コード 1 になります。OSError ではないので AC3 の外で、直す前からの動きです（ac-read-1 から）。
    2. `tools/check-links.py` は、追跡している .md が検索の権限の無いディレクトリの中にあると、そのファイルを一覧から黙って外し、`cannot read` の行を出さずに終了コード 0 で通します（中の切れたリンクも知らせません）。直す前の版でも同じです（review-1 から）。
    
    **依頼と返し方**
    
    1. (推奨) 候補版 2240dc6（2240dc63658eee99213e43fcf1ce903f3bd6758a）で閉じてよい。3つの AC は、利用者の入口（この版を入れた製品と、この版の clone）で確かめました。直す前の版との比べ、AC2 の全体試験2つ、readiness の全体試験もそろっています。
    2. 差し戻す（理由を書いてください）。
    
    `Q2=1` のように返してください。1 なら承認を記録して commit し、監督から close の番を受けて `./ticket.sh close` に進みます。2 なら、理由に合うステップへ戻ります。

## Q2 closed | human | 2026-12-08T06:13:46Z@44e4b1676e0f6696eb0e44b3059ec555fcb60ff3 | PDH GitHub issue 146・147・148（verify-coverage.sh、全体試験の構文の確かめ、check-links.py が、原因の分かりにくい誤りで落ちる）: 候補版 2240dc6 を閉じてよいか、承認をお願いします。
    Q2=1（閉じてよい）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: 3つの AC はチケットの試験11件（候補版で通り、5306c0f で10件落ちる）と常設の試験、AC2 の全体試験2つでそろい、全体試験は製品が同じ b37a326 で通った。反例の読み手の場面は直す前の版から同じ動きなので起票で扱い、同じ型でこのチケットの変更が壊した所は直した。差分の読み手の指摘は無く、known-limits に足した行も無い。監督は 2240dc6 の差分と merge-tree、チケットの試験と常設の試験を自分の clone で確かめた

