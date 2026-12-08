## Q1 open | human | 2026-12-08T14:52:36Z#human-agreement | PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    どちらも 2026-12-08 に GitHub issue 163・164 のチケットで見つけ、AC の外として起票した2件です。どちらも、配布元の全体試験（`scripts/test-all.sh` が呼ぶ `tools/test-all.sh`）の中で動く `tools/check-links.py` の、権限の無いディレクトリの扱いです。
    
    今のコードで確かめたこと（一時の git repo で、2件とも再現しました）:
    
    - GitHub issue 166: 読める .md が、検索の権限（x）の無いディレクトリの中のファイルをリンクで指すと、Python 3.9・3.10・3.12（CI の版）は PermissionError の traceback で落ちます。同じ .md のほかの切れたリンクの行も出ません。3.14 は traceback は出ませんが、実際にあるファイルを `link target does not exist` と書きます。リンク先の有無を見る `Path.exists()` が、3.12 以前は Permission denied を例外で投げ、3.14 はどの誤りでも「無い」と返すためです。リンク先が .md でないファイル（`tests/coverage.tsv` など）でも同じです。
    - GitHub issue 167: 読む権限（r）の無いディレクトリの中の、追跡していない .md は、git の一覧（`git ls-files --others`）に入りません。git は標準エラーに `warning: could not open directory 'noread/': Permission denied` を出しますが、check-links.py は標準エラーを捨てているので、`1 files, all intra-repo links resolve`・終了コード 0 で通ります。mode 000（r も x も無い）のディレクトリの中の追跡していない .md も同じです。
    - git はこの warning を言葉の設定に合わせて訳します。Debian の git で de_DE.UTF-8 にすると独語になりました（git に日本語の訳はありません）。
    - 試しに直した版では、2件とも1行で知らせて終了コード 1 になり、repo 全体の確かめも通りました（Python 3.9・3.10・3.12・3.14）。
    
    このチケットが終わると、配布元で PDH を直す人と agent は、検索の権限の無いディレクトリの中を指すリンクがあっても、CI の Python 3.12 で traceback で止まらず、3.14 でも実際にあるファイルを「無い」と言われずに、調べられなかったリンクを1行で受け取ります。読む権限の無いディレクトリがあると、全体試験は黙って通らず、そのディレクトリのパスと終了コード 1 を返します。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 会話の Q373 の答え:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」
    - 会話の Q466=1: GitHub issue 165〜168 を並行して進める。
    - GitHub issue 166 の本文（12/08、issue 163・164 のチケットの起票の候補から監督が起票したもの）の「本来は」:「Python の版によらず、traceback を出さずに、リンク先を調べられなかったこと（Permission denied）が分かる1行を出し、ほかのリンクも調べて終了コード 1 で終わるはず」
    - GitHub issue 167 の本文（同じく監督が起票したもの）の「本来は」:「ほかの読めない .md と同じく、調べられなかったことを1行で知らせて終了コード 1 で終わるはず」
    
    **完了条件（AC の全文）**
    
    - pdh の repo で、`python3 tools/check-links.py` が読む .md のリンクのうち、`#` の前にパスがあり、そのパスをリンク元のディレクトリから求めてシンボリックリンクをたどった先（今のコードの `Path.resolve` の結果）が repo の中にあるもの（リンク先の有無を調べるもの。repo の外に当たるリンクは今までどおり調べない）について、その先を stat で調べると、OS が「無い」（Python の FileNotFoundError か NotADirectoryError）以外の誤りを返すとき（検索の権限（x）の無いディレクトリの下のファイルはこれに当たる。リンク先が .md でも .md でないファイルでも同じ）、Python 3.12（GitHub Actions の CI の版）でも 3.14 でも、traceback を出さずに、そのリンクごとに1行、標準エラーに `check-links: <リンク元>:<行>: cannot check link target: <リンク先>: <OS が返す誤りの説明>`（検索の権限の無いディレクトリの下なら説明は `Permission denied`）を出す。そのリンクには `link target does not exist` の行を出さず、`#` のあとの見出しも調べない。ほかのリンクと一覧のほかの .md は今までどおり調べて、切れたリンクの行と cannot read の行を出す。標準出力には何も出さず、終了コード 1 で終わる。stat が FileNotFoundError か NotADirectoryError を返すリンク先は、今までどおり `link target does not exist` の行にする。Python 3.14 でリンク先がシンボリックリンクの輪のときもこの条件に当たり、説明は `Too many levels of symbolic links` になる（今の 3.14 は `link target does not exist` の行）。Python 3.12 でリンク先がシンボリックリンクの輪のときに、パスを求める所（`Path.resolve`）が RuntimeError の traceback で落ちるのは、直す前と同じで、この条件の外とする。
    - pdh の repo で、`python3 tools/check-links.py` が調べる一覧を作る `git ls-files --cached --others --exclude-standard '*.md'` が、ディレクトリを開けずに標準エラーに `warning: could not open directory '<ディレクトリ>/': <説明>` の行を出すとき（読む権限（r）の無い、無視されていないディレクトリはこれに当たる。検索の権限（x）が有っても無くても同じ）、`python3 tools/check-links.py` は、そのディレクトリごとに1行、標準エラーに `check-links: <ディレクトリ>/: cannot read: <説明>`（読む権限が無ければ説明は `Permission denied`）を出す。ほかの .md のリンクは今までどおり調べて、切れたリンクの行と cannot read の行を出し、標準出力には何も出さず、終了コード 1 で終わる。git はそのディレクトリの中を一覧にできないので、この行は、中に .md があるか、追跡しているかによらず出る。git の言葉の設定（LANG・LC_ALL・LANGUAGE）が英語でなくても同じ行を出す（訳の入った Debian の git と de_DE.UTF-8 の locale で確かめる）。`github-bot/.github/` とその下のディレクトリは、今の一覧と同じく除いて行を出さない。GitHub issue 164 の場面のうち、ディレクトリに読む権限も無いとき（mode 000）は、今の .md の cannot read の行に加えて、そのディレクトリの行も出る。
    
    **PM が解釈して足したこと**
    
    - AC1 の行の形を `<リンク元>:<行>: cannot check link target: <リンク先>: <説明>` にしました。issue 166 は行の形を決めていません。今のリンクの行（`<リンク元>:<行>: link target does not exist: <リンク先>`）と同じ並びにして、どのリンクを調べられなかったかが分かるようにしました。説明は、今の cannot read の行と同じく OS の誤りの説明をそのまま使います。
    - AC1 で「無い」と扱うのは、OS が FileNotFoundError か NotADirectoryError を返すときだけにしました。ほかの誤りはどれも cannot check link target の行にします。issue 163・164 のチケットで、一覧から外すパスを同じ分け方にしています。この分け方だと、3.14 でリンク先がシンボリックリンクの輪のときの行も、`link target does not exist` から `cannot check link target: ...: Too many levels of symbolic links` に変わります（終了コード 1 は同じ）。
    - AC1 で確かめる Python の版は、3.12（CI の版）と 3.14（手元の python3）にしました。README は Python 3.11 以降を求めていますが、直すコードは版で動きの分かれる所を使いません。
    - AC2 は、git の warning のうち `could not open directory` の行だけを読みます。ほかの warning（ディレクトリの中の .gitignore を読めない、など）のときは、.md は一覧に入り、今の cannot read の行になります。
    - AC2 で、git を言葉の設定によらず英語で動かします。そうしないと、英語でない設定では warning を読めず、issue 167 と同じく黙って通ります（Debian の docker で確かめました）。
    - AC2 の行は、ほかの読めない .md と同じ `<パス>: cannot read: <説明>` の形にしました（パスはディレクトリで、末尾に `/` が付きます）。
    - AC2 の行は、ディレクトリの中に .md があるかどうかによらず出ます。git が中を一覧にできないので、check-links.py には中に何があるか分かりません。
    - `github-bot/.github/` とその下は、今の一覧と同じく除きます。その下の .md は今も調べていないので、行を出すと、調べないファイルのために失敗することになります。
    - GitHub issue 164 の場面のうち mode 000 のディレクトリでは、.md の cannot read の行に加えて、ディレクトリの行も出ます。中の追跡していない .md も調べられていないことを示す行です。.md の行は今のまま出ます。`tests/test_check_links.py` の1件は、期待を2行に直します。
    - 会話を引き継がない読み手に AC を読ませ、3か所を直しました。
      - AC1 を、repo の中に当たるリンク先に限りました。repo の外に当たるリンクは、今も直したあとも調べません。
      - AC2 に、言葉の設定を確かめる環境を書きました。
      - `github-bot/.github/` 自体も除くと書きました。
      - ほかの指摘は直していません。理由は `progress.md` の `ac-read` の行にあります。
    - 別の進め方を出す役（`next --alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです（check-links.py を使うのは配布元の全体試験だけです）。
    
    **今回やらないこと**
    
    - Python 3.12 以前で、リンク先がシンボリックリンクの輪のときの traceback（`Path.resolve()` の RuntimeError）。直す前の版でも同じ動きで、権限の誤りではないので、AC に入れず、起票の候補として報告に並べます。known-limits には書きません。
    - 製品に入る `pdh/tools/check-links.py` の写し。pdh のスクリプトも製品の全体試験も、これを呼びません。
    
    **確かめられなかった前提**: ありません。root で動く環境（Docker の既定など）では権限の場面を作れないので、常設の試験は今と同じく root のときは飛ばし、root でない macOS と、Debian の docker の root でない利用者で確かめます。git の warning の訳は、この Mac の Apple Git では起きないので、Debian の docker で確かめます。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。検索の権限の無いディレクトリの中を指すリンクでも、読む権限の無いディレクトリでも、check-links.py は調べられなかったものを1行で示して終了コード 1 で終わります。CI の 3.12 で原因の分からない traceback に手を止められず、切れたリンクが黙って残ったまま全体試験が通ることもなくなります（Brief の「確かめていないのに『できました』と言う」と「AC に要る以上の時間をかけられる」を避けます）。今の動き（切れたリンクの行、今の cannot read の行、repo の外のリンクを調べないこと）は変えません。
    2. AC2 から「git の言葉の設定が英語でなくても同じ行を出す」を外して進める。git に言葉の設定を渡すコードが要らなくなります。その代わり、訳の入った git を英語でない設定で使う人の環境では、読む権限の無いディレクトリの .md が今と同じく黙って調べられません。依頼者の手元（git に日本語の訳が無い）と CI（英語の設定）は、1 でも 2 でも同じに動きます。PM が AC2 を書き換えて、もう一度合意を聞きます。
    3. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 か 3 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T14:54:08Z@04ce5bdf7bf3a548edb179d99a51d1f5da06d2a7 | PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 完了条件（AC）に合意してください。
    Q510=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 依頼者は会話の Q373 で、条件に当たると起きるバグを直すと決めた。PM 共通の決まりにより、AC には issue 166・167 の起きること（調べられないのに知らせない、traceback で落ちる）を直すのに要るものを入れる。2 にすると、訳の入った git を英語でない言葉の設定で使う環境では issue 167 の起きること（黙って調べない）が残るので、直したことにならない。1 で足すのは git に渡す環境変数1つで、AC に要る以上のコードにはならない（Brief の許せない失敗）。

