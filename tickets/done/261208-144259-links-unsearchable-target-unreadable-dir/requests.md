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

## Q2 open | human | 2026-12-08T16:34:08Z#approval | PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 fcede49 を閉じてよいか、承認をお願いします。
    PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 fcede49 を閉じてよいか、承認をお願いします。
    
    **このチケットで達成したこと**
    
    配布元で PDH を直す人と agent（会話の agent と GitHub Actions の CI）が、`python3 tools/check-links.py`（全体試験 `scripts/test-all.sh` の中で動く）を root でない環境で打つ場面です。権限の誤りは root では起きないので、確かめはどれも root でない利用者で行いました。
    
    - AC1（GitHub issue 166）: 読める .md が、検索の権限（x）の無いディレクトリの中のファイル（.md でも .md でないファイルでも）を指していても、Python 3.12（CI の版）で traceback で落ちなくなりました。3.14 でも、実際にあるファイルを `link target does not exist` と書かなくなりました。代わりに `check-links: <リンク元>:<行>: cannot check link target: <リンク先>: Permission denied` の1行を出し、ほかのリンクの結果も出して、終了コード 1 で終わります。
    - AC2（GitHub issue 167）: 読む権限（r）の無いディレクトリ（mode 300 も mode 000 も）があると、その中の追跡していない .md を黙って飛ばして終了コード 0 で通ることがなくなりました。`check-links: <ディレクトリ>/: cannot read: Permission denied` の1行を出して、終了コード 1 で終わります。git の言葉の設定が英語でなくても（独語で確かめました）同じ行を出します。
    
    利用者が確かめる方法（どれも root でない利用者で、候補版の使い捨ての clone で打ちます）:
    
    - AC1: どこからもリンクされていない `tickets/done/261207-143547-request-tag-action/` を `chmod 600` にし、repo のルートに `[a](tickets/done/261207-143547-request-tag-action/tests/coverage.tsv)` と `[b](missing.md)` を書いた .md を置いて、`python3 tools/check-links.py` を打ちます。1つ目のリンクに `cannot check link target: …: Permission denied`、2つ目に `link target does not exist: missing.md` が出て、traceback が出ず、終了コード 1 なら成功です。CI と同じ Python 3.12 でも同じ結果になります。終わったら `chmod 755` で戻します。
    - AC2: repo のルートに無視されないディレクトリを作り、.md を1つ置いて `chmod 300` にし、`python3 tools/check-links.py` を打ちます。`check-links: <ディレクトリ>/: cannot read: Permission denied` の1行と終了コード 1 なら成功です。直す前の版は `all intra-repo links resolve` と終了コード 0 でした。
    - まとめて再実行するときは、worktree のルートで `PYTHON312=<Python 3.12 のパス> DOCKER_LOCALE=1 tickets/261208-144259-links-unsearchable-target-unreadable-dir/tests/test-ticket-local.sh` を打ちます（独語の場面は docker の `debian:trixie` を使い、apt で数分かかります）。
    
    **AC ごとの証拠**（どちらも `evidence.md` の AC の行。確かめた版は c16e1e0 で、候補版 fcede49 と製品のファイルは同じです）
    
    - AC1: チケットの試験を Python 3.14.2 と 3.12.8 で回し、初回合意の版 04ce5bd の check-links.py と比べました。.md でない `tests/coverage.tsv` と .md の `requests.md#x` を指すリンクは、どちらの Python でも `cannot check link target: …: Permission denied` の行になりました。切れたリンクの行と、ディレクトリの中の6つの .md の `cannot read` の行も出て、終了コード 1 です。04ce5bd は、3.12 で PermissionError の traceback、3.14 で `link target does not exist` でした。無いファイルと、親がファイルのパスは、今までどおり `link target does not exist` です。repo の外を指すリンクは、今までどおり調べません。シンボリックリンクの輪は、3.14 では `cannot check link target: loop.md: Too many levels of symbolic links` になり、3.12 では直す前と同じ RuntimeError の traceback です（AC の外。GitHub issue 172）。
    - AC2: mode 300 のディレクトリの中の追跡していない .md で、`zz-noread/: cannot read: Permission denied` の1行と終了コード 1 になりました（04ce5bd は終了コード 0）。中に追跡している .md だけがあるとき、.md が無いとき、mode 000 のときも、ディレクトリの1行です。mode 000 で追跡している .md があるとき（GitHub issue 164 の場面）は、ディレクトリの行と .md の行の2行です。`github-bot/.github/` 自体とその下のディレクトリ、無視したディレクトリには行を出しません。Debian trixie の docker で LANG=de_DE.UTF-8 にすると、git の warning は独語になりますが、この版は同じ英語の1行と終了コード 1 です（git に LC_ALL=C を渡さない版は黙って終了コード 0）。
    - 常設の試験 `tests/test_check_links.py` は 9件が 3.14 と 3.12 で通りました。足した2件と、期待を2行に直した1件は、04ce5bd の check-links.py では落ちます。チケットの試験15件は、飛ばしたものなしで通りました。
    
    **変えたこと**
    
    - `tools/check-links.py`（+18/-5）
      - リンク先の有無を `dest.exists()` ではなく `dest.stat()` で調べます。FileNotFoundError か NotADirectoryError なら今までどおり `link target does not exist`、ほかの誤りなら `cannot check link target` の行にして、そのリンクの見出しは調べません。
      - git の一覧を LC_ALL=C で作り、git の標準エラーの `could not open directory` の行を、`github-bot/.github/` とその下を除いて `cannot read` の行にします。
    - `tests/test_check_links.py`（+56/-4）: 試験を2件足し、mode 000 の1件の期待を2行に直しました。
    - `github-bot/`、`docs/known-limits.md`、Brief、`scripts/`、`checks/` は変えていません。
    
    **合意のあとに変わったこと**: AC の文は変えていません。差分の読み手の指摘で、AC に要らない分岐（同じディレクトリの warning を2回目から捨てる仕組み）を消しました。
    
    **レビューの指摘と扱い**
    
    - 反例の読み手（review-1）: 名前に改行を含む、読む権限の無いディレクトリでは、git の warning が2行に割れて読めず、この版も直す前の版も黙って終了コード 0 で通ります。PM が両方の版で再現しました。判定は ok にしました。AC2 の条件（git がその形の1行を出すとき）に当たらず、直す前と同じ動きなので、直さずに起票の候補にしました（PM 共通の決まりの、読み手の指摘の扱いの (1)・(2)）。
    - 差分の読み手（review-2）: 仕様どおりに動かない所、失敗を成功として通す所、前の版でできていたことが落ちる所、何も確かめていない試験は無し。仕様より多いコードが1つ（上の分岐）あり、依頼者のコードレビューの定義（5 は消す）に従って c6d99f6 で消しました。修正の差分の読み手（review-3）は、直ったことと、新しい問題が無いことを確かめました。
    
    **全体試験**: reported_dirs を消したあとの 6664cce で、`bash scripts/test-all.sh` が通りました（test-all: all checks passed。check-links は 271 files）。6664cce から候補版までに変わったのは、チケットの記録だけです。
    
    **未確認の条件と懸念**
    
    - GitHub Actions の CI の実物（ubuntu-latest）では回していません（push しないため）。Ubuntu 24.04 の git 2.43.0 が同じ形の warning を出すことは、docker の root でない利用者で確かめました。CI の runner は root ではないので、権限の試験は CI でも回ります。
    - Python 3.11 と 3.13 では確かめていません（README は 3.11 以降を求めます）。直したコードは、版によって動きの分かれる所を使っていません。
    - git の版によって、同じディレクトリの warning を2回出すことがあれば、同じ行が2回出ます。手元の git では、どの場面でも1回でした。
    - 読み手が試さずに挙げた弱い候補があります。PM も確かめていません。
      - 名前に制御文字を含むディレクトリ: git が `?` に置き換えて warning を出すとみられ、報告するパスが実物と変わります。行と終了コード 1 は出るはずです。
      - Linux で約 4,000 バイトを超える深いパス: git が warning を 4096 バイトで切るとみられ、黙って通るかもしれません。
    - 今までと出力が変わる場面: mode 000 のディレクトリに追跡している .md があると、ディレクトリの行が加わって2行になります。3.14 でリンク先がシンボリックリンクの輪のときの行が変わります。どちらも AC に書いてあります。
    
    **起票した issue と起票の候補**
    
    - GitHub issue 172（監督が起票した）: Python 3.12 以前で、リンク先がシンボリックリンクの輪だと `Path.resolve()` の RuntimeError の traceback で落ちる。
    - 起票の候補（まだ起票していません）: 名前に改行を含む、読む権限の無いディレクトリがあると、git の warning が2行に割れて読めず、その中の追跡していない .md を知らせずに調べず、終了コード 0 で通る。2026-12-09 に反例の読み手が見つけ、候補版でも直す前の版でも同じでした。
    
    **known-limits**: 足した行はありません。
    
    **依頼と返し方**
    
    1. (推奨) 候補版 fcede49 で閉じてよい。2つの AC の場面を、CI と同じ Python 3.12 と手元の 3.14 で、直す前の版と比べて確かめ、全体試験も通っています。閉じると、全体試験が原因の分からない traceback で止まることも、読めないディレクトリの .md の切れたリンクを黙って残したまま通ることもなくなります（Brief の「確かめていないのに『できました』と言う」を防ぎます）。
    2. 差し戻す（理由を書いてください）。理由に合わせて、実装か証拠のステップに戻ります。
    
    `Q2=1` のように返してください。1 なら承認を記録して、監督の close の番を待ちます。2 なら理由に合わせて直し、新しい番号で聞き直します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fcede49a90a950dc7e941203eff7d6698ba6b437`。初回合意の版 `04ce5bdf7bf3a548edb179d99a51d1f5da06d2a7`。
    - 全体試験を通した版（`suite-pass`）`6664cce58e4dcdad0186e420e7061bdd8a1dd1ba`。その版から候補版までに変わったファイルは `tickets/261208-144259-links-unsearchable-target-unreadable-dir/evidence.md`、`tickets/261208-144259-links-unsearchable-target-unreadable-dir/progress.md`、`tickets/261208-144259-links-unsearchable-target-unreadable-dir/suite-pass`、`tickets/261208-144259-links-unsearchable-target-unreadable-dir/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-08T16:38:27Z@4c86d1ea3983645d5971f1053f21999f70e48eaf | PDH GitHub issue 166・167（check-links.py が、検索の権限の無いディレクトリの中を指すリンクで traceback か誤った行を出し、読む権限の無いディレクトリの中の .md を知らせずに調べない）: 候補版 fcede49 を閉じてよいか、承認をお願いします。
    Q511=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は tools/check-links.py と tests/test_check_links.py の2つで、依頼の文と合う。(2) git merge-tree で main とぶつからず、並行している #168・#173・#114 の branch ともぶつからない。(3) github-bot/ の差分が無い。(4) チケットの tests/test_scenarios.py を REVISION=fcede49 で回すと、Python 3.14 と 3.12 のどちらでも通る（飛ばしたのは docker の独語の試験だけ）。REVISION=04ce5bd（初回合意の版）では、検索できないディレクトリのリンク、読めないディレクトリの2つの試験、常設の試験の照合、シンボリックリンクの輪の試験が落ちる。リポジトリの外のリンクと無いファイルの試験は、今までどおりを見る試験で、どちらでも通る。(5) suite-pass の版 6664cce と候補版 fcede49 で、tickets の外が同じ。(6) known-limits の変更が無い。(7) AC の文に「など」が無い。Brief の許せない失敗のどれにも当たらない。反例の読み手の場面（名前に改行を含む読めないディレクトリ）は直す前の版と同じ動きで、GitHub #175 に起票した。

