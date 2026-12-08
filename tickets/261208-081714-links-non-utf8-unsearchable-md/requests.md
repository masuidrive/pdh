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

