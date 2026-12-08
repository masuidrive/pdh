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

