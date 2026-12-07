# 経過

## AC の前提を実物で確かめた記録

- ac-check | pdh の repo で、index に載っているのに作業ツリーのそのパスに何も無い .md ファイル（追跡している .md を消すか `mv` で名前を変えて、まだ index に載せていないもの）があるときに `python3 tools/check-links.py` を打つと、traceback を出さずに、そのファイルを調べる対象から外して残りのファイルを調べる。標準出力・標準エラー・終了コードは、同じ作業ツリーでそのファイルを消したことを index に載せたあとに打ったときと同じになる（そのファイルを指すリンクがあれば、今までどおり `check-links: <リンク元>:<行>: link target does not exist: <リンク先>` の行を出して終了コード 1、切れたリンクが1つも無ければ `check-links: <数> files, all intra-repo links resolve` を出して終了コード 0）。 | main 6375771 の `tools/check-links.py` 90〜94 行（`git ls-files --cached --others --exclude-standard '*.md'` で調べるファイルを決める）、105〜107 行と 79 行（一覧の各ファイルを `read_text` で読む）、118〜121 行（リンク先が無ければ `link target does not exist` の1行）、139 行（`<数> files, all intra-repo links resolve`）。main 6375771 の使い捨ての clone で、作業ツリーから `mv` で外へ出して打った | 今は、index に載っていて作業ツリーに無い .md を `--cached` が一覧に入れ、`read_text` で FileNotFoundError の traceback、終了コード 1（`USAGE.md` を外したときも、どこからもリンクされていない `tickets/done/261207-143547-request-tag-action/requests.md` を外したときも同じ）。同じ状態で `git add -- <パス>` で消したことを index に載せてから打つと、`USAGE.md` では `check-links: AGENTS.md:9: link target does not exist: USAGE.md` など USAGE.md を指す8行と終了コード 1、`requests.md` では `check-links: 157 files, all intra-repo links resolve` と終了コード 0（外す前は 158 files）。一覧から作業ツリーに無いファイルを外せば、index に載せたあとと同じ一覧になり、残りの処理は変わらない。追加で確かめた（ac-read-1 のあと）: そのパスに壊れたシンボリックリンクを置くと、index に載せる前も `git add` のあとも FileNotFoundError の traceback、ディレクトリを置くと IsADirectoryError の traceback。どちらも index の状態によらない前からの動きで、そのパスに何かがあるので AC の外（起票の候補）
- ac-check | このチケットの版の PDH を入れた製品のルートで、`bash pdh/checks/verify-checklist.sh` を引数なしで打つと、`$1: unbound variable` を出さずに、標準出力には何も出さず、標準エラーに `Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` の1行を出して終了コード 2 で終わる（`pdh/checks/ticket-name.sh` を引数なしで打ったときと同じ形）。環境変数 `PDH_PHASE` が `test` のときは、今までどおり何もせず終了コード 0 で終わる。引数を1つ以上渡したときの動きは変えない。 | main 6375771 の `checks/verify-checklist.sh` 4〜6 行（`set -euo pipefail`、`PDH_PHASE` が `test` なら終了コード 0、`file="$1/checklist.md"`）、`checks/ticket-name.sh` 16〜19 行（引数の数が違うと `Usage: bash pdh/checks/ticket-name.sh TICKET [AGREED]` を標準エラーに出して終了コード 2）、pdh が checks/ を呼ぶ所（`scripts/pdh.py` 332 行、`scripts/pdh_status.py` 706 行。どちらもチケットのパスと合意の SHA の2つを渡す）。main 6375771 の使い捨ての clone の製品のルートで、引数なしで打った | 今は `bash pdh/checks/verify-checklist.sh` も `bash checks/verify-checklist.sh` も `line 6: $1: unbound variable` で終了コード 1。`PDH_PHASE=test` を付けると引数なしでも終了コード 0。`bash pdh/checks/ticket-name.sh` は `Usage: bash pdh/checks/ticket-name.sh TICKET [AGREED]` で終了コード 2。pdh は引数なしで呼ばないので、6 行の前で引数の数を見れば、引数を渡したときの動きは変わらない

## 会話を引き継がない読み手が AC を読んだ記録

- ac-read | 配布元で PDH を直す人と agent は、追跡している .md を消すか名前を変えて index に載せる前でも、check-links.py と全体試験が traceback で止まらず、index に載せたあとと同じ判定（残った古いリンクの行）を得る。PDH を入れた製品の人と agent は、verify-checklist.sh を引数なしで打つと使い方の1行と終了コード 2 を受け取り、打ち方の誤りとチェックの不合格を見分けられる（ac-read-1） | (1) AC1 の「調べる対象から外して」は作り方の書き方（観察できる結果は後半で決まっているので致命的ではない）。(2) AC1 は、index では通常のファイルで、作業ツリーでは壊れたシンボリックリンクかディレクトリに変わった .md を含むかを決めていない。(3) AC1 は pdh の repo に限り、製品に入る pdh/tools/check-links.py を含まない。(4) AC2 は標準出力に何も出さないことを書いていない。(5) AC2 は使い捨ての製品に入れて確かめる必要がある（この repo の pdh/ は main の写しで、このチケットの間は変わらない）。(6) checks/verify-coverage.sh も引数なしで同じ `$1: unbound variable`（引数1つなら `$2` も。試していない）。(7) engine・bot・導入と入れ替えで AC が変わる場面は見当たらない。AC1 の受益者は Brief の「使う人」と少しずれる | (1) 直さない。観察できる結果（出力と終了コードが index に載せたあとと同じ）が AC の中にあり、足す要件が無い。(2) AC1 を「作業ツリーのそのパスに何も無い .md」に書き直して範囲を閉じた。壊れたシンボリックリンクとディレクトリは、直す前の版でも index の状態によらず traceback になる（使い捨ての clone で確かめた）ので、直す前の版でも同じ動きの指摘として AC に入れず、起票の候補にする。(3) 直さない。この issue の起きること（pdh の repo の全体試験が落ちる）を直すのに要らない。製品の全体試験は check-links.py を呼ばない。(4) AC2 に「標準出力には何も出さず」を足した。使い方を出して終わる結果を閉じた言い方にするため（ticket-name.sh も標準出力に何も出さない）。(5) AC は変えない。PDH-verify-behavior で、このチケットの版を使い捨ての製品に入れて確かめる。(6) AC に入れず、起票の候補にする（この issue の範囲: ほかの checks/ のスクリプトの同じ型は起票の候補）。(7) 直さない。Brief にあって AC が扱っていない場面のうち、この issue の起きることを直すのに要るものは無い。配布元での開発は AGENTS.md の「配布元で開発するとき」が扱う。(2)・(6) の扱いは ticket.md の「依頼者が決めたこと」の、AC の読み手が挙げた場面の決まりで PM が選んだ

## 利用者が判断すること

- 依頼者は AC に合意し、候補版の AC ごとの証拠を見て完了を決める。証拠が、index に載せる前の状態（AC1）や引数なしの打ち方（AC2）を実際には試さずに通ったと書いていると、その判断を誤る（Brief の許せない失敗「確かめていない AC があるのに完了と言われる」）。時間の予算は受けていない。

## 決めたこと

- PM が選んだ: `pdh.py next --alternatives` は回さない。DB のスキーマも、外部が使う API・CLI の契約も変えないため（`status` の needs が別の進め方を求める条件に当たらない）。verify-checklist.sh は、pdh が使う形（引数を渡したとき）の動きを変えず、変えるのは引数なしで打ったときの出力と終了コードだけ。check-links.py は配布元の全体試験の中で使う道具。
- PM が選んだ（合意の依頼に理由を書いて依頼者に見せる。別の問いにはしない）: GitHub issue 141 は check-links.py の直し方を「消したファイルを飛ばす」か「どのファイルが無いかを1行で知らせる」のどちらかとしていた。AC は「飛ばす」にした。check-links.py は `--others` で追跡していない .md も調べる、作業ツリーの中身を調べる道具なので、作業ツリーに無いファイルは調べる対象に入らない。飛ばせば index に載せたあとと同じ結果になり、消したファイルを指すリンクは今も1行ずつ（`link target does not exist`）知らせる。「無いことを知らせて落とす」にすると、index に載せれば通る状態でも全体試験を止める。決めた決まり: PRINCIPLES.md の 3（AC に要る以上のコードを書かない）。

## 起票の候補（AC の外。起票はせず、報告に並べる）

- `checks/verify-coverage.sh` を引数なしで打つと、`$1: unbound variable` で終了コード 1（verify-checklist.sh と同じ型。main 6375771 の使い捨ての clone で再現）。引数1つなら `$2` で同じことが起きると読み手が見ている（試していない）。
- `tools/test-all.sh` の最後の `bash -n` のループは、追跡している .sh を消して index に載せる前に回すと、`bash: <パス>: No such file or directory`（終了コード 127）で全体試験を落とす（main 6375771 の使い捨ての clone で再現。原因は1行で分かる）。
- `tools/check-links.py` は、追跡している .md のパスに壊れたシンボリックリンクがあると FileNotFoundError、ディレクトリがあると IsADirectoryError の traceback で落ちる。index に載せる前もあとも同じ（main 6375771 の使い捨ての clone で再現。ac-read-1 の指摘から）。
- request | Q1 | open | human | PDH GitHub issue 141（check-links.py と verify-checklist.sh が、原因の分からない誤りで落ちる）: 完了条件（AC）に合意してください。
- request | Q1 | closed | Q1（会話の Q310）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言い、#141 を進めると決めた。選んだ理由: AC は2つとも閉じた言い方で、issue の起きること2つだけを扱う。check-links.py の直し方は issue が挙げた2つのうち「飛ばす」で、index に載せたあとと同じ判定になり、消したことで切れたリンクは今までどおり知らせる（2 は index に載せれば通る状態でも全体試験を止める）。AC の外の3つを起票の候補にした扱いは、依頼者の決まり（起きることを直すのに要るものだけを AC に入れる）のとおり

## 合意

- first-agreement | 0bcfac971a202a335d1e78094e55da58693502b8 | Q1（会話の Q310）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言い、#141 を進めると決めた。選んだ理由: AC は2つとも閉じた言い方で、issue の起きること2つだけを扱う。check-links.py の直し方は issue が挙げた2つのうち「飛ばす」で、index に載せたあとと同じ判定になり、消したことで切れたリンクは今までどおり知らせる（2 は index に載せれば通る状態でも全体試験を止める）。AC の外の3つを起票の候補にした扱いは、依頼者の決まり（起きることを直すのに要るものだけを AC に入れる）のとおり
