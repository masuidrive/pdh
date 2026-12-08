## Q1 open | human | 2026-12-08T20:41:57Z#human-agreement | PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    GitHub issue 166・167 のチケットで見つけ、AC の外として起票した1件です。配布元の全体試験（`scripts/test-all.sh` が呼ぶ `tools/test-all.sh`）の中で動く `tools/check-links.py` の、シンボリックリンクの輪（たどると前に通ったシンボリックリンクに戻るもの）の扱いです。
    
    今のコードで確かめたこと（一時の git repo で再現しました）:
    
    - 読める .md が、輪のシンボリックリンクをリンクで指すと、Python 3.9・3.10・3.12（CI の版。macOS の 3.12.8 と Ubuntu 24.04 の 3.12.3）は `RuntimeError: Symlink loop` の traceback で落ちます。同じ .md のほかの切れたリンクの行も、ほかの読めない .md の `cannot read` の行も出ません。リンク先のパスを求める `Path.resolve()` が、3.12 以前は輪を見つけると例外を投げるためです。3.14 の `Path.resolve()` は投げません。
    - 3.14 は traceback を出さず、輪が repo の中なら `cannot check link target: <リンク先>: Too many levels of symbolic links` の1行（issue 166 の直しで足した行）を出し、輪が repo の外なら、ほかの repo の外のリンクと同じく調べません。3.12 以前は、輪が repo の外でも落ちます。
    - 試しに直した版（パスの求め方を 3.14 と同じにした版）では、試した11の形のどれでも、Python 3.9・3.10・3.12 が 3.14 と同じ行と終了コードを出し、traceback は出ませんでした。repo 全体の確かめと `tests/test_check_links.py` も、3.12 と 3.14 で通りました。
    
    このチケットが終わると、配布元で PDH を直す人と agent（会話の agent と GitHub Actions の CI）は、.md のリンクの先にシンボリックリンクの輪があっても、CI の Python 3.12 で原因の分からない traceback で止まらず、手元の 3.14 と同じ1行で、どのリンクを調べられなかったかを受け取ります。ほかの切れたリンクも同じ実行でそろって出ます。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 12/09 の会話の Q469 の答え（原文）:「469=1」。その選択肢では、GitHub issue 172 を「GitHub issue 166 と同じ形の小さい直し」として、GitHub issue 170 と並行してすぐ直すとしています。直し方は決めていません。
    - 会話の Q373 の答え（GitHub issue 166・167 のチケットに写しがあります）:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」
    
    **issue の本文（監督が書いたもの。依頼者の言葉ではありません）の「本来は」**
    
    - 「Python の版によらず、traceback を出さずに、そのリンク先を調べられなかったことが分かる1行を出し、ほかのリンクも調べて終了コード 1 で終わるはず」
    
    **完了条件（AC の全文）**
    
    - pdh の repo で、`python3 tools/check-links.py` が読む .md に、直す前の版（232308f の `tools/check-links.py`。このチケットを始めるときの main と同じ中身）を Python 3.12（GitHub Actions の CI の版）で打つと `RuntimeError: Symlink loop` の traceback で落ちるリンク（以下、輪のリンク。どれも、`#` の前のパスをリンク元のディレクトリから求めてシンボリックリンクをたどると、前に通ったシンボリックリンクにもう一度着く）があっても、Python 3.12 でも 3.14 でも traceback を出さず、輪のリンクごとに、直す前の版を Python 3.14 で打ったときと同じ行を標準エラーに出す（その版で行が出ないリンクには出さない）。ほかのリンクと一覧のほかの .md は今までどおり調べて、今までどおりの行（`link target does not exist`・`anchor not found`・`cannot check link target`・`cannot read` の行）を出す。行を1つでも出したときは、標準出力には何も出さずに終了コード 1 で終わり、1つも出さないときは、今までどおり標準出力に `check-links: <数> files, all intra-repo links resolve` を出して終了コード 0 で終わる。
    - 輪のリンクのうち、repo の中の自分を指すシンボリックリンクを指すリンク、repo の中の互いを指す2つのシンボリックリンクの片方を指すリンク、repo の中の自分を指すシンボリックリンクのディレクトリの下のパスを指すリンクの3つには、Python 3.12 でも 3.14 でも、そのリンクごとに1行、標準エラーに `check-links: <リンク元>:<行>: cannot check link target: <リンク先>: Too many levels of symbolic links` を出し、そのリンクには `link target does not exist` の行も `anchor not found` の行も出さない（リンク先が .md でも .md でないファイルでも、`#` が付いていても同じ）。`../` で repo の外の自分を指すシンボリックリンクを指すリンクと、repo の中のシンボリックリンクを経て repo の外の自分を指すシンボリックリンクに着くリンクの2つには、ほかの repo の外に当たるリンクと同じく行を出さない。
    
    **PM が解釈して足したこと**
    
    - AC1 で、出す行を「直す前の版を Python 3.14 で打ったときと同じ行」と決めました。issue の「本来は」の「Python の版によらず」を、そのまま確かめられる形にしたものです。3.14 は今、輪が repo の中なら issue 166 の直しで足した `cannot check link target` の行を出すので、新しい行の形は作りません。
    - 輪が repo の外にあるリンクは、行を出しません。issue 166・167 のチケットで「repo の外に当たるリンクは今までどおり調べない」と決めてあり、3.14 も今そう動きます。3.12 以前は今それでも落ちるので、traceback を出さないことは AC1 に入れました。
    - AC2 には、行の形を確かめる形を5つ、閉じた形で挙げました。repo の中と外にまたがる輪は AC1（3.14 と同じ行）だけで約束します。試した2つの形（repo の中の a.md が repo の外を経て a.md に戻る輪と、repo の外の輪のディレクトリの下のパス）は、試しの版で 3.14 と同じ行になりました。
    - 確かめる Python の版は、3.12（CI の版）と 3.14（手元の python3）にしました。README は Python 3.11 以降を求めていますが、3.11・3.13 は手元にありません。3.10〜3.12 の `Path.resolve()` が同じ作りであることは、ソースで確かめました。
    - 会話を引き継がない読み手に AC を読ませ、4か所を直しました。
      - 「直す前の版」を、232308f の `tools/check-links.py` と書きました。
      - 「輪のリンク」は traceback で決め、シンボリックリンクにもう一度着くことは説明だと分かるようにしました。
      - ほかのリンクに出す今までの行を、4種類すべて挙げました。
      - AC2 の「見出しも調べない」を、外から見える「`anchor not found` の行を出さない」にしました。
      - ほかの指摘（製品に入る写しと Python 3.13 を AC が扱っていない、Linux で試していない）は AC を直していません。known-limits にも書かず、起票もしません。理由は `progress.md` の `ac-read` の行にあります（Linux は、PM が Ubuntu 24.04 の docker で確かめてあります）。
    
    **今回やらないこと**
    
    - 製品に入る `pdh/tools/check-links.py` の写し。pdh のスクリプトも製品の全体試験も、これを呼びません。この repo の `pdh/` の写しは、close のあとの入れ替えの commit で変わります。
    - 変えるのは `tools/check-links.py` と `tests/test_check_links.py` の見込みです。`docs/known-limits.md` に書くことはありません。
    
    **確かめられなかった前提**: Python 3.11・3.13 では打っていません（手元にありません）。GitHub Actions の CI の実物でも回していません（push しないため）。CI と同じ Ubuntu 24.04 の docker の Python 3.12.3 で、macOS と同じ結果になることは確かめました。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。シンボリックリンクの輪を指すリンクがあっても、CI の Python 3.12 で原因の分からない traceback に手を止められず、手元の 3.14 と同じ1行で調べられなかったリンクを受け取ります。ほかの切れたリンクも同じ実行でそろって出るので、全体試験が落ちた理由をすぐ見分けられます（Brief の「AC に要る以上の時間をかけられる」を避けます）。3.14 の今の出力は変えません。
    2. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T20:43:39Z@32bae58f3a46c9dec16ec42237ec3e756fc5fd87 | PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了条件（AC）に合意してください。
    Q580=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) AC1・AC2 は issue 172 の本文の『本来は』（Python の版によらず traceback を出さず、調べられなかったリンクが分かる1行を出し、ほかのリンクも調べて終了コード 1）を、そのまま確かめられる形にしたもので、新しい行の形を作らない。(2) 依頼者が Q469=1 で #172 を『#166 と同じ形の小さい直し』としてすぐ直すと決め、Q373 で『ある条件のときだけ起きるもの…は直して』と決めている。(3) Brief の差分は無い。(4) 監督が確かめた: scope.md の2つの AC が依頼の文と同じ、ac-check 2行と ac-read 1行がある、tools/check-links.py は 232308f から main まで変わっていない。

## Q2 open | human | 2026-12-08T22:22:55Z#approval | PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了を承認してください。
    PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了を承認してください。
    
    **このチケットで達成したこと**
    
    - 対象: 配布元の pdh で `python3 tools/check-links.py`（全体試験の中でも呼ばれる）を打つ人。GitHub Actions の CI（Ubuntu、Python 3.12）と手元の Python 3.14 の両方です。
    - できるようになったこと: repo の .md が、シンボリックリンクの輪を指していても、3.12 で traceback を出して止まりません。そのリンクについては、3.14 で今まで出ていたのと同じ1行（repo の中の輪なら `cannot check link target: <リンク先>: Too many levels of symbolic links`）を出します。ほかの切れたリンクも同じ実行でそろって出て、終了コード 1 で終わります。3.14 の出力は変わりません。
    - 試験の開始条件: root でない macOS（Python 3.12.8 と 3.14.2）で、使い捨ての clone と一時の git repo で打ちました。CI と同じ Ubuntu 24.04 の docker（Python 3.12.3）でも打ちました。
    
    **利用者が確かめる方法**
    
    - 準備: 候補版の clone のルートに、自分を指すシンボリックリンクを置きます（`ln -s zz-loop.md zz-loop.md`。`.git/info/exclude` に `/zz-loop.md` を足します）。追跡していない `links-fixture.md` の1行目で `zz-loop.md` を、2行目で `missing.md` を指します。
    - 操作: Python 3.12 で `python3 tools/check-links.py` を打ちます。
    - 成功の印: traceback が出ず、`links-fixture.md:1: cannot check link target: zz-loop.md: Too many levels of symbolic links` と `links-fixture.md:2: link target does not exist: missing.md` の2行が出て、終了コード 1 になります。直す前の版では `RuntimeError: Symlink loop` の traceback です。
    - 試験の再実行: `PYTHON312=<3.12 の python> bash tickets/261208-203230-links-symlink-loop/tests/test-ticket-local.sh`（直す前の版の 3.14 の出力と比べます）。
    
    **AC ごとの確かめ方（evidence.md の行。確かめた版は 033b120、全体試験は 60bc1ed。どちらも製品は今の候補版と同じ）**
    
    - AC1（輪のリンクで traceback を出さず、3.14 と同じ行。ほかのリンクは今までどおり）: チケットの試験6件（c095e91、3.12.8 と 3.14.2）。輪の形15個と clone 全体で、直す前の版の 3.14 と同じ標準出力・標準エラー・終了コードでした。4万7件のランダムな比べ合わせで、3.14 は全件が直す前の版と同じ、3.12 は輪のリンク6,737件が直す前の版の 3.14 と同じ、輪でない33,270件が直す前の版の 3.12 と同じでした。Ubuntu の 3.12.3 の12の場面も同じでした。
    - AC2（repo の中の輪の3つの形は1行、repo の外の輪の2つの形は行なし）: 同じチケットの試験と常設の `tests/test_check_links.py`（11件。足した2件は直す前の版の 3.12 で落ちます）。
    - 全体試験: suite-2（60bc1ed）が `test-all: all checks passed` で通りました。check-links は 314 files でした。
    
    **途中で変わったこと**
    
    - 最初の直し（1行の置き換え）は、反例と差分の読み手が、3.12 だけで AC1 に反する形を見つけました（輪のあとに `..` が続くリンク）。今の版の 3.12 は、3.14 より余分な行を出すほか、3.14 では行が出るリンクを黙って通すこともありました。
    - AC は変えずに直しました。Python 3.13 以降の `os.path.realpath`（輪の所を残して残りをたどる）と同じ手順を `tools/check-links.py` に約30行で持たせ、3.12 以前で、輪に当たったときだけ使います。差分は `tools/check-links.py` +54/-1、`tests/test_check_links.py` +38 です。2人目の差分の読み手は、新しい指摘は無いと返しました。
    
    **懸念と未確認**
    
    - 製品の差分は、依頼者が Q469 で言った「#166 と同じ形の小さい直し」より大きくなりました（1行から約50行）。3.12 の AC を守るのに要る分だけで、3.14 では足した処理に入りません。
    - Python 3.11・3.13 と、GitHub Actions の CI の実物では打っていません（手元に無い、push しない）。3.13 は 3.14 と同じく足した処理に入りません。
    - 製品に入る `pdh/tools/check-links.py` の写しは、close のあとの入れ替えの commit で変わります。
    - このチケットで起票した issue はありません。known-limits に足した行もありません。
    
    **依頼と返し方**
    
    候補版は cd423f35af64272f8bc9af1b2023dffe9278a77b です。
    
    1. (推奨) この版で閉じる。CI の 3.12 でも、輪のリンクで traceback に止められず、3.14 と同じ行で原因のリンクが分かります。
    2. 閉じない。直してほしいところを書く（自由記述）。
    
    `Q2=1` のように返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `cd423f35af64272f8bc9af1b2023dffe9278a77b`。初回合意の版 `42e9a8999efedf748cc706d3dd30c27bbaa62974`。
    - 全体試験を通した版（`suite-pass`）`60bc1edfe648c059afdabcc9a4f70269e1ed3f02`。その版から候補版までに変わったファイルは `tickets/261208-203230-links-symlink-loop/checklist.md`、`tickets/261208-203230-links-symlink-loop/evidence.md`、`tickets/261208-203230-links-symlink-loop/progress.md`、`tickets/261208-203230-links-symlink-loop/suite-pass`、`tickets/261208-203230-links-symlink-loop/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-08T22:24:06Z@a213bd9a30a2dac7be97af656e50f6e219539add | PDH GitHub issue 172（check-links.py が、Python 3.12 以前で、シンボリックリンクの輪を指すリンクで traceback を出して落ちる）: 完了を承認してください。
    Q581=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は tools/check-links.py と tests/test_check_links.py だけで、Brief・PRINCIPLES・known-limits・github-bot/・pdh/ の差分は無い。(2) git merge-tree で main とも、並行している #178・#180・#181 の branch ともぶつからない。(3) 監督が使い捨ての repo に、自分を指す・互いを指す・自分を指すディレクトリの下・輪のあとに .. が続く・ただの切れたリンクの5つを置いて回した。直す前の版（232308f）は 3.12.8 で traceback を出し、候補版は 3.12.8 で traceback を出さず、出力が直す前の版の 3.14.2 と同じで、終了コード 1。3.14.2 の出力は直す前と同じ。(4) 全体試験 suite-2 は 60bc1ed で rc 0、60bc1ed と候補版は tickets の外で同じ。(5) scope.md に『など』は無い。(6) 差分が約50行に増えたのは、合意した AC1 を 3.12 で満たすのに要るためで、AC は変えていない。『#166 と同じ形の小さい直し』は監督が Q469 の選択肢に書いた見込みで、依頼者の言葉ではない。

