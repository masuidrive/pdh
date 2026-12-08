## Q1 open | human | 2026-12-08T08:25:27Z#human-agreement | PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    どちらも 2026-12-08 に GitHub issue 146・147・148 のチケットで見つけ、AC の外として起票した2件です。依頼者が 12/08 に「平行で進められることは先のも含めて進めて」と言い、監督がこの2件を1つのチケットで並行して始めると決めました。2件とも、配布元の全体試験（`scripts/test-all.sh`）の中で動く `tools/check-links.py` の、GitHub issue 148 で足した「cannot read」の扱いから漏れた場面です。
    
    - GitHub issue 163: check-links.py が読む .md に、UTF-8 として読めない .md（Shift_JIS で保存した .md など）があると、`UnicodeDecodeError` の traceback で落ちます。どの .md が原因かは、traceback を読まないと分かりません。
    - GitHub issue 164: 追跡している .md が、検索の権限（x）の無いディレクトリの中にあると、check-links.py はその .md を黙って調べる一覧から外し、ほかのリンクが切れていなければ終了コード 0 で通ります。中の切れたリンクは見つかりません。
    
    今のコードで確かめたこと（main の使い捨ての clone で、2件とも再現しました）:
    
    - check-links.py は .md を1か所（`read_markdown`）で読み、一覧の .md も、リンクの `#` が見出しを指す先の .md もそこを通ります。受け止めるのは OSError だけで、UnicodeDecodeError は OSError の仲間ではないので traceback になります（Python 3.9・3.10・3.12・3.14 で同じ）。
    - 一覧を作るとき、作業ツリーに無いパスを `os.path.lexists` で外しています（GitHub issue 141 の直し）。これは lstat がどんな誤りを返しても「無い」と扱うので、Permission denied のパスも外れます。clone で、終わったチケットのディレクトリ（.md が6つ）の x を外すと、236 files が 230 files になり、終了コード 0 で通りました。
    - 同じ repo の全体試験の構文の確かめ（`tools/check-shell-syntax.sh`、GitHub issue 147 の直し）は、lstat が「無い」（ENOENT か ENOTDIR）を返すパスだけを外し、ほかの誤りは知らせています。check-links.py も同じ分け方にします。
    - clone で試しに直すと、どちらの場面も `cannot read` の1行と終了コード 1 になり、今の試験（GitHub issue 141・148 の4件）も通りました。
    
    このチケットが終わると、配布元で PDH を直す人と agent は、UTF-8 として読めない .md があっても traceback で止まらず、読めなかった .md のパスを1行ずつ受け取り、ほかの切れたリンクもまとめて分かります。検索の権限の無いディレクトリの中の .md があると、全体試験は黙って通らず、調べられなかった .md のパスと終了コード 1 を返します。
    
    **完了条件（AC の全文）**
    
    - pdh の repo で、`python3 tools/check-links.py` が読む .md（調べる一覧の .md と、リンクの `#` が見出しを指す先の .md）のうちに、中身に UTF-8 として正しくないバイト列があるもの（Python が UnicodeDecodeError を返すもの。「依頼」の2文字を Shift_JIS で保存した .md はこれに当たる）があるとき、traceback を出さずに、読めなかったパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <Python が UnicodeDecodeError に付ける説明>`（たとえば `check-links: a.md: cannot read: 'utf-8' codec can't decode byte 0x88 in position 2: invalid start byte`）を出す。パスは repo のルートからのもので、一覧の .md は一覧のパス、リンク先は今の `anchor not found` の行と同じくシンボリックリンクをたどったあとのパス。読めなかったファイルの中のリンクと、そのファイルの見出しを指すリンクの `#` は調べず、ほかのリンクは今までどおり調べて切れたリンクの行を出す。標準出力には何も出さず、終了コード 1 で終わる。
    - pdh の repo で、`git ls-files --cached --others --exclude-standard` が挙げる .md（`github-bot/.github/` の下を除く。`python3 tools/check-links.py` が調べる一覧の元）のうちに、作業ツリーのそのパスを lstat で調べると OS が「無い」（Python の FileNotFoundError か NotADirectoryError）以外の誤りを返すもの（検索の権限（x）の無いディレクトリの中の .md はこれに当たる）があり、読めるほかの .md にそれを指すリンクが無いとき、`python3 tools/check-links.py` はその .md を調べる一覧から外さず、そのパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <そのパスを読もうとして OS が返す誤りの説明>`（検索の権限の無いディレクトリの中なら説明は `Permission denied`）を出す。ほかの .md のリンクは今までどおり調べて切れたリンクの行を出し、標準出力には何も出さず、終了コード 1 で終わる。lstat で FileNotFoundError か NotADirectoryError になる .md（index に載っていて作業ツリーから消したもの）は、今までどおり一覧から外す。読めるほかの .md にそれを指すリンクがあるときの動き（リンク先を見つける所）は変えない。
    
    **PM が選んだこと**
    
    - AC1 の `cannot read:` のあとの説明は、Python が UnicodeDecodeError に付ける文（どのバイトの何番目で読めなかったか）にしました。ほかの読めない .md も Python の誤りの説明をそのまま使っています（issue の「本来は」の「ほかの読めない .md と同じく」）。自前の文を作るより少ないコードで済みます。
    - AC2 で一覧から外すのは、lstat が「無い」（FileNotFoundError か NotADirectoryError）を返すパスだけにしました。Permission denied のほか、親のディレクトリが自分を指すシンボリックリンクのとき（Too many levels of symbolic links）なども一覧に残し、`cannot read` の行にします。全体試験の構文の確かめと同じ分け方で、作業ツリーから消したパスを外す GitHub issue 141 の直しも保てます。AC の言う範囲と、コードが見分ける範囲を同じにしました。
    - 会話を引き継がない読み手に AC を読ませ、2か所を直しました。
      - AC1 の例「日本語を Shift_JIS で保存した .md」は、UTF-8 としても読めてしまう Shift_JIS のバイト列があるので、「「依頼」の2文字を Shift_JIS で保存した .md」にしました。
      - AC2 の説明を、lstat の誤りではなく「そのパスを読もうとして OS が返す誤りの説明」と決めました。
      - ほかの指摘は直していません。理由は `progress.md` の `ac-read` の行にあります。
    - 別の進め方を出す役（`next --alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    **今回やらないこと**
    
    次の2つは、直す前の版でも同じ動きで、この2件の起きることを直すのに要らないので、AC に入れず、起票の候補として報告に並べます。known-limits には書きません。
    
    - 読める .md が、検索の権限の無いディレクトリの中の .md をリンクで指すと、Python 3.12 以前（GitHub Actions の CI の 3.12 を含む）では PermissionError の traceback で落ち、3.14 では、あるファイルを `link target does not exist` と書きます。AC2 は、この場面の動き（リンク先を見つける所）を変えないと書いています。
    - 追跡していない .md が、x はあって読む権限（r）の無いディレクトリの中にあると、git の一覧に入らず、git の warning も check-links.py が捨てるので、知らせずに調べられません。
    
    製品に入る `pdh/tools/check-links.py` の写しは、AC の対象にしません。pdh のスクリプトも製品の全体試験も、これを呼びません。
    
    **確かめられなかった前提**: ありません。root で動く環境（Docker など）では検索の権限を外せないので、AC2 の常設の試験は root のときは飛ばし、root でない環境で確かめます（同じ repo の構文の確かめの試験と同じ）。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。UTF-8 として読めない .md でも、検索の権限の無いディレクトリの中の .md でも、check-links.py は読めなかったパスを1行で示して終了コード 1 で終わります。原因の分からない落ち方で手を止めず、切れたリンクが黙って残ったまま全体試験が通ることもなくなります（Brief の「AC に要る以上の時間をかけられる」を避けます）。直すのは2件の起きることだけで、今の動き（切れたリンクの行、作業ツリーから消した .md を外すこと、リンク先を見つける所）は変えません。
    2. AC2 に、読める .md が検索の権限の無いディレクトリの中の .md を指す場面も入れて進める。CI の Python 3.12 でも traceback にならず、`cannot read` の行で終わるようになります。その代わり、2件の起きることを直すのに要らないコード（リンク先を見つける所の変更）が増えます（Brief の「AC に要る以上のコードを書かれる」）。この場面は起票の候補として別に扱えます。PM が AC2 を書き換えて、もう一度合意を聞きます。
    3. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 か 3 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T08:26:59Z@3e9238e6cbbfcc730ca522d7c46a857025699516 | PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    Q1=1（この AC で進める）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: AC は GitHub issue 163・164 の『本来は』（ほかの読めない .md と同じく cannot read の1行を出して終了コード 1）のとおりで、閉じた言い方で、known-limits に足す行は無い。2 のリンク先が検索の権限の無いディレクトリの中にある場面は、直す前の版でも同じ動きで、issue 163・164 の場面ではないので、AC の読み手の指摘を照らす決まり（直す前と同じ動きは起票する）と Brief の費用の行により、AC に入れず起票する。

## Q2 open | human | 2026-12-08T08:41:17Z#question | PDH GitHub issue 163・164（check-links.py）: 反例で見つかった場面に合わせて、合意した AC2 の除外の書き方を直してよいか選んでください。
    PDH GitHub issue 163・164（check-links.py）: 反例で見つかった場面に合わせて、合意した AC2 の除外の書き方を直してよいか選んでください。
    
    **背景と理由**
    
    Q460=1 で合意した AC で実装し（`tools/check-links.py` の変更は 18adf1a）、AC ごとの証拠を取りました。Python 3.14 と 3.12 で、checklist に書いた AC1・AC2 の場面はすべて期待どおりでした。
    
    そのあと、実装の会話を引き継がない反例の読み手が、AC2 を満たさない場面を1つ見つけ、PM が同じ版で再現しました。
    
    - 検索の権限（x）の無いディレクトリに追跡している .md があり、それを指すリンクは無いが、読める .md がそのディレクトリの中の .md でないファイル（たとえば `tests/coverage.tsv`）を指している。
    - Python 3.14 では AC2 のとおりになります（.md ごとの `cannot read: Permission denied` の行と、そのリンクの `link target does not exist` の行、終了コード 1）。
    - Python 3.12（GitHub Actions の CI の版）では、リンク先を調べる所で PermissionError の traceback になり、`cannot read` の行は1行も出ません（終了コード 1）。直す前の版でも同じ traceback で、このチケットの変更が壊したものではありません。
    
    AC2 は「読めるほかの .md に『その .md』を指すリンクが無いとき」に `cannot read` の行を約束し、「その .md を指すリンクがあるときの動き（リンク先を見つける所）は変えない」と書いています。Q460=1 で選んだのは「検索の権限の無いディレクトリの中を指すリンクの場面は AC に入れず、起票する」向きでした。ところが AC2 の文は除外するリンク先を「その .md」に限っていて、同じディレクトリの .md でないファイルや、ほかの検索の権限の無いディレクトリの下を指すリンクが除外から漏れていました。
    
    今の AC2 の文のまま満たすには、リンク先を調べる所で誤りを受け止める必要があります。けれども、そうすると「その .md を指すリンクがあるときの動きは変えない」と食い違います。どちらかの文を変えないと満たせないので、合意した範囲を変えるかどうかの選択をお願いします。
    
    **変える文（案 1。AC1 は変えません）**
    
    ```
    - 読めるほかの .md にそれを指すリンクが無いとき
    + 読める .md のどれにも、検索の権限の無いディレクトリの下のファイルを指すリンクが無いとき
    - 読めるほかの .md にそれを指すリンクがあるときの動き（リンク先を見つける所）は変えない。
    + 読める .md に、検索の権限の無いディレクトリの下のファイルを指すリンクがあるときの動き（リンク先を見つける所）は変えない。
    ```
    
    案 1 の AC2 の全文:
    
    - pdh の repo で、`git ls-files --cached --others --exclude-standard` が挙げる .md（`github-bot/.github/` の下を除く。`python3 tools/check-links.py` が調べる一覧の元）のうちに、作業ツリーのそのパスを lstat で調べると OS が「無い」（Python の FileNotFoundError か NotADirectoryError）以外の誤りを返すもの（検索の権限（x）の無いディレクトリの中の .md はこれに当たる）があり、読める .md のどれにも、検索の権限の無いディレクトリの下のファイルを指すリンクが無いとき、`python3 tools/check-links.py` はその .md を調べる一覧から外さず、そのパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <そのパスを読もうとして OS が返す誤りの説明>`（検索の権限の無いディレクトリの中なら説明は `Permission denied`）を出す。ほかの .md のリンクは今までどおり調べて切れたリンクの行を出し、標準出力には何も出さず、終了コード 1 で終わる。lstat で FileNotFoundError か NotADirectoryError になる .md（index に載っていて作業ツリーから消したもの）は、今までどおり一覧から外す。読める .md に、検索の権限の無いディレクトリの下のファイルを指すリンクがあるときの動き（リンク先を見つける所）は変えない。
    
    **依頼と返し方**
    
    1. (推奨) AC2 の除外を、上の文に広げる。コードは今の版のまま変えません。
       - 得るもの: 追加のコードが無く、Q460=1 で選んだ向き（リンク先の場面は AC に入れず、起票する）のまま進められます。issue 163・164 の起きること（traceback で落ちる、知らせずに終了コード 0 で通る）は、Python の版によらず直っています。
       - 失うもの: CI の Python 3.12 で、読める .md が検索の権限の無いディレクトリの下のファイルを指していると、今までどおり traceback で落ち、その場合は `cannot read` の行も出ません（直す前と同じ）。この場面は起票の候補の1つ目で扱います（下書きを、.md でないリンク先も含む形に広げました）。
       - 推奨の理由: Brief の「AC に要る以上のコードを書かれる」を避け、合意した向きを保てるため。
    2. AC2 の除外を消し、リンク先を調べる所も直す。読める .md が検索の権限の無いディレクトリの下を指しても、Python の版によらず traceback にならず、AC2 の `cannot read` の行が出るようにします。
       - 得るもの: 起票の候補の1つ目も、このチケットで直ります。
       - 失うもの: issue 163・164 の起きることを直すのに要らないコードが増えます（Q460 の 2 と同じ向き）。そのリンクの行の形（今の 3.14 と同じ `link target does not exist` か、調べられなかったと分かる行か）を PM が AC に書き、もう一度合意を聞きます。
    3. AC2 を今の文のまま保つ。今の文の2つの約束が食い違うので満たす実装が無く、このチケットは AC2 が未達のまま止まります。
    
    `Q2=1` のように返してください。1 なら scope.md の AC2 を案 1 に直して再合意を記録し、反例の判定を書き直して、差分の読み手と全体試験へ進みます。2 なら AC2 を書き直して、新しい番号で聞き直します。3 なら、このチケットはここで止めます。

## Q2 closed | human | 2026-12-08T08:42:57Z@ee28967b2b3d9fffc0b366e3f087e913ee761236 | PDH GitHub issue 163・164（check-links.py）: 反例で見つかった場面に合わせて、合意した AC2 の除外の書き方を直してよいか選んでください。
    Q2=1（AC2 の除外を『読める .md のどれにも、検索の権限の無いディレクトリの下のファイルを指すリンクが無いとき』に広げ、『読める .md に、検索の権限の無いディレクトリの下のファイルを指すリンクがあるときの動き（リンク先を見つける所）は変えない』にする。コードは変えない）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: Q460=1 で、検索の権限の無いディレクトリの中を指すリンクの場面は AC に入れず起票すると決めた。今の AC2 の除外は『その .md を指すリンク』に限っていて、その向きより狭く書いていた。1 は文を Q460=1 の向きに合わせるだけで範囲を広げない。2 は Q460 で選ばなかった向きで、Brief の費用の行に当たる。3 は AC を満たさないまま止まる。リンク先の場面は GitHub issue 166 に起票した（リンク先が .md でないファイルの場面も含む）。

## Q3 open | human | 2026-12-08T09:09:19Z#approval | PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 796a433 を閉じてよいか、承認をお願いします。
    PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 796a433 を閉じてよいか、承認をお願いします。
    
    **このチケットで達成したこと**
    
    - 配布元で PDH を直す人と agent（その1、GitHub issue 163）: `python3 tools/check-links.py` が読む .md（一覧の .md と、`#` が見出しを指す先の .md）に、UTF-8 として読めない .md（「依頼」を Shift_JIS で保存した .md など）があっても、traceback で落ちなくなりました。読めなかったパスごとに1行、標準エラーに `check-links: <パス>: cannot read: 'utf-8' codec can't decode byte 0x88 in position 2: invalid start byte` の形の行が出ます。ほかの切れたリンクも続けて知らされ、標準出力は空で、終了コード 1 です。
    - 配布元で PDH を直す人と agent（その2、GitHub issue 164）: 検索の権限（x）の無いディレクトリの中に、追跡している .md（または git が挙げる追跡していない .md）があると、今までは黙って調べる一覧から外され、終了コード 0 で通っていました。いまは一覧から外さず、パスごとに `check-links: <パス>: cannot read: Permission denied` の1行を出して、終了コード 1 で終わります。作業ツリーから消した .md（GitHub issue 141）は、今までどおり外します。
    - 試験の条件: どれも、この版を commit した状態の使い捨ての clone と一時の git repo で確かめました。権限の場面は root ではない macOS で回したので、飛ばしていません。Python は 3.14.2 と 3.12.8（GitHub Actions の CI の版）の両方で確かめました。
    
    **利用者が確かめる方法**
    
    - 準備: この版の clone を作り、repo のルートで操作します（root ではない利用者で）。
    - その1: `printf '# 依頼\n' | iconv -f UTF-8 -t SHIFT_JIS > tickets/done/261207-143547-request-tag-action/requests.md` のあと `python3 tools/check-links.py; echo $?` を打ちます。`check-links: tickets/done/261207-143547-request-tag-action/requests.md: cannot read: 'utf-8' codec can't decode byte 0x88 in position 2: invalid start byte` の1行と `1` が出れば成功です。traceback が出れば失敗です。
    - その2: `chmod 600 tickets/done/261207-143547-request-tag-action` のあと `python3 tools/check-links.py; echo $?` を打ち、`chmod 755 tickets/done/261207-143547-request-tag-action` で戻します。そのディレクトリの .md 6つの `cannot read: Permission denied` の6行と `1` が出れば成功です。`all intra-repo links resolve` と `0` が出れば失敗です。
    - まとめて試すなら、この版の worktree のルートで `PYTHON312=<Python 3.12 のパス> bash tickets/261208-081714-links-non-utf8-unsearchable-md/tests/test-ticket-local.sh` を打ちます（10件。PYTHON312 を渡さないと 3.12 の1件は飛ばします）。
    
    **合意のあとに変えたこと（再合意）**
    
    - 反例の読み手が、AC2 を満たさない場面を見つけました。検索の権限の無いディレクトリの中の .md を指すリンクは無いが、読める .md がそのディレクトリの中の .md でないファイル（`tests/coverage.tsv`）を指していると、Python 3.12 ではリンク先を調べる所で traceback になり、`cannot read` の行が出ません（直す前の版でも同じ traceback）。
    - 合意した AC2 の除外は「その .md を指すリンク」に限っていて、Q460=1 で選んだ向き（検索の権限の無いディレクトリの中を指すリンクの場面は AC に入れず起票する）より狭く書いていました。
    - Q461（記録の Q2）で、監督の Claude が依頼者に代わって 1 を選び（依頼者の答えではありません）、AC2 の除外を「読める .md のどれにも、検索の権限の無いディレクトリの下のファイルを指すリンクが無いとき」に広げました。コードは変えていません。除外した場面は GitHub issue 166 で扱います。
    
    **変えたもの**
    
    - `tools/check-links.py`（+16/-5）:
      - 一覧から外すのを、lstat が「無い」（FileNotFoundError か NotADirectoryError）と返すパスだけにしました。全体試験の構文の確かめ（`tools/check-shell-syntax.sh`、GitHub issue 147）と同じ分け方です。
      - .md を読む所で UnicodeDecodeError も受け止め、Python の説明をそのまま `cannot read:` のあとに出します。
      - リンク先を調べる所は変えていません。
    - 常設の試験: `tests/test_check_links.py` に3件（一覧の UTF-8 として読めない .md、一覧の外で見出しを指される UTF-8 として読めない .md、mode 000 のディレクトリの中の追跡している .md。最後の1件は root では飛ばします）。直す前の 37bf17c の check-links.py と組み合わせると3件とも落ちます。
    - `github-bot/`、`docs/known-limits.md`、Brief、`scripts/`、`checks/` は変えていません。known-limits に足した行はありません。
    
    **AC ごとの証拠**（そのあとの commit はチケットの記録だけで、製品のファイルは 18adf1a から変わっていません）
    
    - AC1: `evidence.md` の AC1 の行（11f1c62 で観察し、398ccd2 で collect し直した結果も同じ）。チケットの試験3件（一覧の requests.md を index に載せる前とあと、見出しを指される USAGE.md と切れたリンク、一覧の外の sj.md とそれを指すシンボリックリンク）と常設の試験2件で確かめました。どれも cannot read の行だけで終了コード 1、anchor not found は出ません。直す前の版は、どの場面も UnicodeDecodeError の traceback です。
    - AC2（再合意のあとの文）: `evidence.md` の AC2 の行（bdf0949）。チケットの試験5件と常設の試験1件で確かめました。
      - x を外したディレクトリの追跡している6つの .md と、r を残して x を外したディレクトリの追跡していない .md は、それぞれ cannot read: Permission denied の行と終了コード 1。直す前の版は、黙って外して終了コード 0。
      - 作業ツリーから消した .md と、親をファイルに替えた .md は、index に載せる前もあとも直す前の版と同じ結果。
      - 除外した場面（リンク先が検索の権限の無いディレクトリの下）は、3.12 では両版とも同じ traceback、3.14 では link target does not exist の行が直す前と同じ。
    - 通常の試験（どのチケットにも付く AC）: 59349e0 で `bash scripts/test-all.sh` が通りました（`test-all: all checks passed`。check-links は 243 files）。`suite-pass` に記録済みです。
    
    **読み手の指摘と扱い**
    
    - AC の読み手（ac-read-1）: AC1 の例（「日本語を Shift_JIS で保存した .md」は、UTF-8 として読めるバイト列もあるのでいつも当たるとは限らない）と、AC2 の説明を lstat と読み込みのどちらから取るかを直しました。ほかの指摘は直していません（理由は `progress.md` の `ac-read` の行）。
    - 反例の読み手（review-1）: 上の再合意のきっかけです。判定は rescope のあと、再合意した AC2 で ok にしました。
    - 差分の読み手（review-2）: 指摘なし。直す前の版で足した試験が落ちることと、UnicodeDecodeError を受け止める所だけを戻すと UTF-8 の2件が落ちることも、読み手が確かめました。
    
    **起票した issue**（監督が起票しました）
    
    - GitHub issue 166: 読める .md が、検索の権限の無いディレクトリの中のファイルを指すと、Python 3.12 以前は traceback で落ち、3.14 はあるファイルを無いと書く（リンク先が .md でないファイルの場面も含む）。
    - GitHub issue 167: 読む権限（r）の無いディレクトリの中の追跡していない .md を、知らせずに調べない。
    
    **確かめていないこと**
    
    - root で回したときの試験（権限の試験は root では飛ばします）。Linux での実行（macOS でだけ回しました）。
    
    **完了条件（AC の全文。AC2 は再合意のあとの文）**
    
    - pdh の repo で、`python3 tools/check-links.py` が読む .md（調べる一覧の .md と、リンクの `#` が見出しを指す先の .md）のうちに、中身に UTF-8 として正しくないバイト列があるもの（Python が UnicodeDecodeError を返すもの。「依頼」の2文字を Shift_JIS で保存した .md はこれに当たる）があるとき、traceback を出さずに、読めなかったパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <Python が UnicodeDecodeError に付ける説明>`（たとえば `check-links: a.md: cannot read: 'utf-8' codec can't decode byte 0x88 in position 2: invalid start byte`）を出す。パスは repo のルートからのもので、一覧の .md は一覧のパス、リンク先は今の `anchor not found` の行と同じくシンボリックリンクをたどったあとのパス。読めなかったファイルの中のリンクと、そのファイルの見出しを指すリンクの `#` は調べず、ほかのリンクは今までどおり調べて切れたリンクの行を出す。標準出力には何も出さず、終了コード 1 で終わる。
    - pdh の repo で、`git ls-files --cached --others --exclude-standard` が挙げる .md（`github-bot/.github/` の下を除く。`python3 tools/check-links.py` が調べる一覧の元）のうちに、作業ツリーのそのパスを lstat で調べると OS が「無い」（Python の FileNotFoundError か NotADirectoryError）以外の誤りを返すもの（検索の権限（x）の無いディレクトリの中の .md はこれに当たる）があり、読める .md のどれにも、検索の権限の無いディレクトリの下のファイルを指すリンクが無いとき、`python3 tools/check-links.py` はその .md を調べる一覧から外さず、そのパスごとに1行、標準エラーに `check-links: <パス>: cannot read: <そのパスを読もうとして OS が返す誤りの説明>`（検索の権限の無いディレクトリの中なら説明は `Permission denied`）を出す。ほかの .md のリンクは今までどおり調べて切れたリンクの行を出し、標準出力には何も出さず、終了コード 1 で終わる。lstat で FileNotFoundError か NotADirectoryError になる .md（index に載っていて作業ツリーから消したもの）は、今までどおり一覧から外す。読める .md に、検索の権限の無いディレクトリの下のファイルを指すリンクがあるときの動き（リンク先を見つける所）は変えない。
    
    **依頼と返し方**
    
    候補版は 796a433（`features/261208-081714-links-non-utf8-unsearchable-md`）です。`git merge-tree` で、今の main とぶつからないことを確かめました。
    
    1. (推奨) この版で閉じてよい。2つの AC は、この版を利用者と同じ入口で試した証拠がそろっていて、全体試験も通っています。
    2. 差し戻す（理由を書いてください）。
    
    `Q3=1` のように返してください。1 なら承認を記録し、監督から close の番と手順を受けてから `./ticket.sh close` します。2 なら、理由に当たるステップへ戻ります。

## Q3 closed | human | 2026-12-08T09:11:53Z@1ec14c22e4f2c99fdffd941182ba8b2bb88e59b2 | PDH GitHub issue 163・164（check-links.py が、UTF-8 として読めない .md で traceback を出し、検索の権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 796a433 を閉じてよいか、承認をお願いします。
    Q3=1（候補版 796a433 で閉じてよい）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版の製品の差分は tools/check-links.py と tests/test_check_links.py の2ファイル、main とぶつからない、初回合意の版 37bf17c から github-bot/ の差分が無い、チケットの試験10件は候補版で通り（Python 3.12 の比べは PYTHON312 を渡さず飛ばした）、tests/test_check_links.py は候補版で通り、初回合意の版の tools/check-links.py では足した3件が落ちる、suite-pass の 59349e0 と候補版で製品が同じ、known-limits の差分は無い、AC は閉じている。合意のあとの AC2 の文の変更は、Q461 で監督が依頼者に代わって選んだもので、依頼の本文に書いてある。

