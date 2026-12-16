## Q1 open | human | 2026-12-16T07:37:34Z#human-agreement | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    
    ## 起きていること（確かめた）
    PM が初回合意の依頼を `pdh.py request open` で開いたあとに、scope.md の AC と ac-check の行を書き換えて commit し、その依頼を `request close Q1 "Q1=1 進める"` で閉じると、`status` は `waiting=agent`、`next` は `reason=answered` を返して `first-agreement` の行を書くよう案内します。依頼者が読んだのは書き換える前の AC なので、読んでいない AC で初回合意が記録されます（Brief の許せない失敗「合意していない AC で作られる」）。今の main（4471f5df）の scripts で、issue のとおりに起きることを使い捨ての一時ディレクトリで再現しました。開いたままのあいだも、`status` は「返事を待つ。受けたら request close Q1 で残す」と言い続け、取り下げを案内しません。Brief だけを変えた場合も同じでした。
    
    ## 依頼者がすでに言葉で決めた向き（出典つき）
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）。
    - issue 222 の本文（監督が書いたもので、依頼者の言葉ではない）の直し方:「開いたあとに AC が変わった依頼の返事は合意として扱わず、取り下げて新しい番号で聞き直すよう案内する」。
    - 監督の指示: GitHub issue 204（完了承認の依頼の同じ形。main の 5fb62a94）の変更と試験を読み、同じ仕組みで直せるかを確かめること。
    
    ## PM が解釈して足した部分
    - 204 の仕組み（依頼を開いた commit からの差分で古い依頼と判定し、閉じた古い依頼の返事は反映せず、開いたままなら `request cancel` を案内する）を、見出しが `#human-agreement` の依頼にも当てます。変えるのは `scripts/pdh_status.py` だけで、`scripts/pdh_next.py` は変えずに済みます（`next` は同じ関数を呼ぶだけ）。
    - 数えるファイルは、204 の「4つの記録以外の全ファイル」ではなく、`product-brief.md` とこのチケットの `scope.md` の2つにします。初回合意の依頼は `./ticket.sh start` の前に main で開くことが多く、待つあいだにほかのチケットの commit が main に入るためです。全ファイルを数えると、関係のない commit のたびに依頼が古くなり、依頼者に何度も聞き直すことになります。2つは、合意のあとに `check_tree` が合意した版と比べるファイルと同じです。
    
    ## AC（全文）
    1. 人宛ての初回合意の依頼（`pdh.py request open` が初回合意の番で開き、`requests.md` の見出しに `#human-agreement` が付いたもの）を開いた commit（`request open` が作る commit）のあとに、`product-brief.md` かこのチケットの `scope.md` に差分があるとき（commit していない作業ツリーの変更と、未追跡のファイルも数える。変えて元に戻したものは差分に数えない）、その依頼を `pdh.py request close` で閉じてあれば、初回合意の番の `pdh.py status` と `pdh.py next` は返事を記録に反映する agent の番（`next` の `reason=answered`）を返さず、その依頼を `pdh.py request cancel` で取り下げたときと同じく、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく閉じた commit からの変更で決める
    2. 同じ条件で、その依頼が開いたままなら、`pdh.py status` と `pdh.py next` は、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で、その依頼の番号を挙げて `pdh.py request cancel <番号>` で取り下げるよう言う。この `needs:` の行は `初回合意` の語と、AC（scope.md）か Brief が変わったことを含み、`候補版` と `完了承認` の語を含まない。初回合意の番では、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく「返事を待つ」と `request close` の案内を返す
    3. 初回合意の依頼を開いた commit から差分があるのが `product-brief.md` とこのチケットの `scope.md` 以外のファイルだけのとき（例: このチケットの `progress.md` の `ac-check`・`ac-read` の行、ほかのチケットのファイル、ほかのチケットの commit で main に入った `scripts/` のファイル）は、`status` と `next` の出力は今と同じ（開いたままなら「返事を待つ」と `request close` の案内、閉じてあれば閉じた commit からの今の判定）。完了承認の依頼の扱いも今と同じ
    4. `scripts/README.md` の request の節の、完了承認の依頼を古いものとして扱う項目に、初回合意の依頼も、開いた commit から `product-brief.md` かそのチケットの `scope.md` に差分があれば同じく古いものとして扱うことを書く
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`scripts/pdh_next.py`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 合意のあとの範囲変更を選んでもらう依頼（`#question` で開く）。先に聞き、選ばれてから scope を直す順なので、開いたあとの scope の変更を数えるとかえって誤ります。
    - `ready` で、古い依頼の番号を引いた `first-agreement` の行を止めること。記録を書くのは agent で、記録は人が答えた証明にならない設計です（204 も足していません）。
    - Stop hook が、古い依頼を PM が出し直した返答を通すこと。古い依頼に返事を受けて閉じれば AC 1 で人の番に戻るので、読んでいない AC での合意は記録されません（204 と同じ判断）。
    - `github-bot/`（依頼者の決まり「coding botは触らなくていい」）。
    
    ## 確かめられなかった前提
    - なし。AC 1〜3 の今の出力は、上の再現で確かめました。`pdh_next.py` を変えずに済むことは、コードを読んで確かめました（AC を読んだ読み手も同じ結論でした）。実装後に変える必要が分かれば、止めて聞き直します。
    
    ## PM が決まりで選んだこと（`progress.md` の ac-read の行の処置の欄から）
    - 読み手の指摘で AC 1・2 を書き直しました。差分で決めること、開いた commit が無いときの扱い、`needs:` の文面を試験で確かめられる形にしたことの3点です。
    - scope.md を commit しないまま依頼を開くと、開いた直後から古い扱いになり、取り下げて聞き直す案内が出ます。204 の完了承認の判定と同じ扱いで、合意していない AC で進むことはありません。今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - 読み手が挙げたほかの場面（上の「今回やらないこと」の3つ）も、同じく今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - `next --alternatives` は回していません。DB と、`status`・`next` の出力の形（欄、`reason=` の値の種類）は変えないので、外部が使う CLI の契約にはあたらないと判断しました。
    
    ## 並行する GitHub issue 220 のチケット（261216-061930-open-request-reason）とぶつかりそうな所
    - 行の重なり: 220 は `scripts/pdh_next.py`（643〜675 行）、`scripts/README.md`（160 行）、`tests/gate/test_pdh_status.py`（2440 行付近・5448 行付近・5512 行・6042 行付近）を変えます。このチケットは `pdh_next.py` を変えず、README は 166 行、試験は `RequestTest` の 2223〜2345 行付近に足します。行は重ならない見込みです。
    - 意味の重なり: 220 の `reason=open-request` は、古いと判定した依頼を除いた開いている依頼から決まります。このチケットのあとは、AC が変わった初回合意の依頼だけが開いているときも `reason=open-request` は出ません。220 の AC 1 は除く依頼を「候補版が変わって取り下げを求められている完了承認の依頼」と書いているので、先に閉じたほうのあとに入るチケットで、試験の期待と README の文がずれていないかを確かめます。
    
    ## 選んでください
    - Q1=1 (推奨) AC 1〜6 で進める（数えるのは Brief と scope.md）。理由: issue の失敗（読んでいない AC での合意）を止め、合意のあとに `check_tree` が見るファイルと揃います。main にほかのチケットが入っても依頼が古くならないので、依頼者に余計に聞き直しません。
    - Q1=2 数えるのは scope.md だけにする（AC 1〜3 から Brief を外す）。Brief を変えて閉じた依頼は、今と同じく反映の番になります。Brief を PM が開いたあとに変えることはまれですが、変えた場合は読んでいない Brief で合意が記録されます。
    - Q1=3 Brief と scope.md に加えて、progress.md の `ac-check`・`ac-read` の行の変更も数える。確かめた前提の書き換えでも聞き直しになります。合意のあとの検査（`check_tree`）は ac-check の行の中身を比べないので、合意の前だけ厳しくなります。
    - 自由記述でも受け付けます。

## Q2 open | human | 2026-12-16T07:37:35Z#human-agreement | 件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    
    ## 起きていること（確かめた）
    PM が初回合意の依頼を `pdh.py request open` で開いたあとに、scope.md の AC と ac-check の行を書き換えて commit し、その依頼を `request close Q1 "Q1=1 進める"` で閉じると、`status` は `waiting=agent`、`next` は `reason=answered` を返して `first-agreement` の行を書くよう案内します。依頼者が読んだのは書き換える前の AC なので、読んでいない AC で初回合意が記録されます（Brief の許せない失敗「合意していない AC で作られる」）。今の main（4471f5df）の scripts で、issue のとおりに起きることを使い捨ての一時ディレクトリで再現しました。開いたままのあいだも、`status` は「返事を待つ。受けたら request close Q1 で残す」と言い続け、取り下げを案内しません。Brief だけを変えた場合も同じでした。
    
    ## 依頼者がすでに言葉で決めた向き（出典つき）
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）。
    - issue 222 の本文（監督が書いたもので、依頼者の言葉ではない）の直し方:「開いたあとに AC が変わった依頼の返事は合意として扱わず、取り下げて新しい番号で聞き直すよう案内する」。
    - 監督の指示: GitHub issue 204（完了承認の依頼の同じ形。main の 5fb62a94）の変更と試験を読み、同じ仕組みで直せるかを確かめること。
    
    ## PM が解釈して足した部分
    - 204 の仕組み（依頼を開いた commit からの差分で古い依頼と判定し、閉じた古い依頼の返事は反映せず、開いたままなら `request cancel` を案内する）を、見出しが `#human-agreement` の依頼にも当てます。変えるのは `scripts/pdh_status.py` だけで、`scripts/pdh_next.py` は変えずに済みます（`next` は同じ関数を呼ぶだけ）。
    - 数えるファイルは、204 の「4つの記録以外の全ファイル」ではなく、`product-brief.md` とこのチケットの `scope.md` の2つにします。初回合意の依頼は `./ticket.sh start` の前に main で開くことが多く、待つあいだにほかのチケットの commit が main に入るためです。全ファイルを数えると、関係のない commit のたびに依頼が古くなり、依頼者に何度も聞き直すことになります。2つは、合意のあとに `check_tree` が合意した版と比べるファイルと同じです。
    
    ## AC（全文）
    1. 人宛ての初回合意の依頼（`pdh.py request open` が初回合意の番で開き、`requests.md` の見出しに `#human-agreement` が付いたもの）を開いた commit（`request open` が作る commit）のあとに、`product-brief.md` かこのチケットの `scope.md` に差分があるとき（commit していない作業ツリーの変更と、未追跡のファイルも数える。変えて元に戻したものは差分に数えない）、その依頼を `pdh.py request close` で閉じてあれば、初回合意の番の `pdh.py status` と `pdh.py next` は返事を記録に反映する agent の番（`next` の `reason=answered`）を返さず、その依頼を `pdh.py request cancel` で取り下げたときと同じく、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく閉じた commit からの変更で決める
    2. 同じ条件で、その依頼が開いたままなら、`pdh.py status` と `pdh.py next` は、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で、その依頼の番号を挙げて `pdh.py request cancel <番号>` で取り下げるよう言う。この `needs:` の行は `初回合意` の語と、AC（scope.md）か Brief が変わったことを含み、`候補版` と `完了承認` の語を含まない。初回合意の番では、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく「返事を待つ」と `request close` の案内を返す
    3. 初回合意の依頼を開いた commit から差分があるのが `product-brief.md` とこのチケットの `scope.md` 以外のファイルだけのとき（例: このチケットの `progress.md` の `ac-check`・`ac-read` の行、ほかのチケットのファイル、ほかのチケットの commit で main に入った `scripts/` のファイル）は、`status` と `next` の出力は今と同じ（開いたままなら「返事を待つ」と `request close` の案内、閉じてあれば閉じた commit からの今の判定）。完了承認の依頼の扱いも今と同じ
    4. `scripts/README.md` の request の節の、完了承認の依頼を古いものとして扱う項目に、初回合意の依頼も、開いた commit から `product-brief.md` かそのチケットの `scope.md` に差分があれば同じく古いものとして扱うことを書く
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`scripts/pdh_next.py`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 合意のあとの範囲変更を選んでもらう依頼（`#question` で開く）。先に聞き、選ばれてから scope を直す順なので、開いたあとの scope の変更を数えるとかえって誤ります。
    - `ready` で、古い依頼の番号を引いた `first-agreement` の行を止めること。記録を書くのは agent で、記録は人が答えた証明にならない設計です（204 も足していません）。
    - Stop hook が、古い依頼を PM が出し直した返答を通すこと。古い依頼に返事を受けて閉じれば AC 1 で人の番に戻るので、読んでいない AC での合意は記録されません（204 と同じ判断）。
    - `github-bot/`（依頼者の決まり「coding botは触らなくていい」）。
    
    ## 確かめられなかった前提
    - なし。AC 1〜3 の今の出力は、上の再現で確かめました。`pdh_next.py` を変えずに済むことは、コードを読んで確かめました（AC を読んだ読み手も同じ結論でした）。実装後に変える必要が分かれば、止めて聞き直します。
    
    ## PM が決まりで選んだこと（`progress.md` の ac-read の行の処置の欄から）
    - 読み手の指摘で AC 1・2 を書き直しました。差分で決めること、開いた commit が無いときの扱い、`needs:` の文面を試験で確かめられる形にしたことの3点です。
    - scope.md を commit しないまま依頼を開くと、開いた直後から古い扱いになり、取り下げて聞き直す案内が出ます。204 の完了承認の判定と同じ扱いで、合意していない AC で進むことはありません。今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - 読み手が挙げたほかの場面（上の「今回やらないこと」の3つ）も、同じく今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - `next --alternatives` は回していません。DB と、`status`・`next` の出力の形（欄、`reason=` の値の種類）は変えないので、外部が使う CLI の契約にはあたらないと判断しました。
    
    ## 並行する GitHub issue 220 のチケット（261216-061930-open-request-reason）とぶつかりそうな所
    - 行の重なり: 220 は `scripts/pdh_next.py`（643〜675 行）、`scripts/README.md`（160 行）、`tests/gate/test_pdh_status.py`（2440 行付近・5448 行付近・5512 行・6042 行付近）を変えます。このチケットは `pdh_next.py` を変えず、README は 166 行、試験は `RequestTest` の 2223〜2345 行付近に足します。行は重ならない見込みです。
    - 意味の重なり: 220 の `reason=open-request` は、古いと判定した依頼を除いた開いている依頼から決まります。このチケットのあとは、AC が変わった初回合意の依頼だけが開いているときも `reason=open-request` は出ません。220 の AC 1 は除く依頼を「候補版が変わって取り下げを求められている完了承認の依頼」と書いているので、先に閉じたほうのあとに入るチケットで、試験の期待と README の文がずれていないかを確かめます。
    
    ## 選んでください
    - Q2=1 (推奨) AC 1〜6 で進める（数えるのは Brief と scope.md）。理由: issue の失敗（読んでいない AC での合意）を止め、合意のあとに `check_tree` が見るファイルと揃います。main にほかのチケットが入っても依頼が古くならないので、依頼者に余計に聞き直しません。
    - Q2=2 数えるのは scope.md だけにする（AC 1〜3 から Brief を外す）。Brief を変えて閉じた依頼は、今と同じく反映の番になります。Brief を PM が開いたあとに変えることはまれですが、変えた場合は読んでいない Brief で合意が記録されます。
    - Q2=3 Brief と scope.md に加えて、progress.md の `ac-check`・`ac-read` の行の変更も数える。確かめた前提の書き換えでも聞き直しになります。合意のあとの検査（`check_tree`）は ac-check の行の中身を比べないので、合意の前だけ厳しくなります。
    - 自由記述でも受け付けます。

## Q2 cancelled | human | 2026-12-16T07:37:40Z | 件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    誤って Q1 と同じ依頼を二度開いた。Q1 で聞く

## Q1 cancelled | human | 2026-12-16T07:37:52Z | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    重複して開いた Q2 を取り下げたので、同じ本文を新しい番号 Q3 で開き直す（取り下げた Q2 より前の番号の返事は反映されないため）

## Q3 open | human | 2026-12-16T07:37:54Z#human-agreement | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    
    ## 起きていること（確かめた）
    PM が初回合意の依頼を `pdh.py request open` で開いたあとに、scope.md の AC と ac-check の行を書き換えて commit し、その依頼を `request close Q1 "Q1=1 進める"` で閉じると、`status` は `waiting=agent`、`next` は `reason=answered` を返して `first-agreement` の行を書くよう案内します。依頼者が読んだのは書き換える前の AC なので、読んでいない AC で初回合意が記録されます（Brief の許せない失敗「合意していない AC で作られる」）。今の main（4471f5df）の scripts で、issue のとおりに起きることを使い捨ての一時ディレクトリで再現しました。開いたままのあいだも、`status` は「返事を待つ。受けたら request close Q1 で残す」と言い続け、取り下げを案内しません。Brief だけを変えた場合も同じでした。
    
    ## 依頼者がすでに言葉で決めた向き（出典つき）
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）。
    - issue 222 の本文（監督が書いたもので、依頼者の言葉ではない）の直し方:「開いたあとに AC が変わった依頼の返事は合意として扱わず、取り下げて新しい番号で聞き直すよう案内する」。
    - 監督の指示: GitHub issue 204（完了承認の依頼の同じ形。main の 5fb62a94）の変更と試験を読み、同じ仕組みで直せるかを確かめること。
    
    ## PM が解釈して足した部分
    - 204 の仕組み（依頼を開いた commit からの差分で古い依頼と判定し、閉じた古い依頼の返事は反映せず、開いたままなら `request cancel` を案内する）を、見出しが `#human-agreement` の依頼にも当てます。変えるのは `scripts/pdh_status.py` だけで、`scripts/pdh_next.py` は変えずに済みます（`next` は同じ関数を呼ぶだけ）。
    - 数えるファイルは、204 の「4つの記録以外の全ファイル」ではなく、`product-brief.md` とこのチケットの `scope.md` の2つにします。初回合意の依頼は `./ticket.sh start` の前に main で開くことが多く、待つあいだにほかのチケットの commit が main に入るためです。全ファイルを数えると、関係のない commit のたびに依頼が古くなり、依頼者に何度も聞き直すことになります。2つは、合意のあとに `check_tree` が合意した版と比べるファイルと同じです。
    
    ## AC（全文）
    1. 人宛ての初回合意の依頼（`pdh.py request open` が初回合意の番で開き、`requests.md` の見出しに `#human-agreement` が付いたもの）を開いた commit（`request open` が作る commit）のあとに、`product-brief.md` かこのチケットの `scope.md` に差分があるとき（commit していない作業ツリーの変更と、未追跡のファイルも数える。変えて元に戻したものは差分に数えない）、その依頼を `pdh.py request close` で閉じてあれば、初回合意の番の `pdh.py status` と `pdh.py next` は返事を記録に反映する agent の番（`next` の `reason=answered`）を返さず、その依頼を `pdh.py request cancel` で取り下げたときと同じく、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく閉じた commit からの変更で決める
    2. 同じ条件で、その依頼が開いたままなら、`pdh.py status` と `pdh.py next` は、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で、その依頼の番号を挙げて `pdh.py request cancel <番号>` で取り下げるよう言う。この `needs:` の行は `初回合意` の語と、AC（scope.md）か Brief が変わったことを含み、`候補版` と `完了承認` の語を含まない。初回合意の番では、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う。開いた commit が無いとき（`request open` の commit が断られたとき）は、今と同じく「返事を待つ」と `request close` の案内を返す
    3. 初回合意の依頼を開いた commit から差分があるのが `product-brief.md` とこのチケットの `scope.md` 以外のファイルだけのとき（例: このチケットの `progress.md` の `ac-check`・`ac-read` の行、ほかのチケットのファイル、ほかのチケットの commit で main に入った `scripts/` のファイル）は、`status` と `next` の出力は今と同じ（開いたままなら「返事を待つ」と `request close` の案内、閉じてあれば閉じた commit からの今の判定）。完了承認の依頼の扱いも今と同じ
    4. `scripts/README.md` の request の節の、完了承認の依頼を古いものとして扱う項目に、初回合意の依頼も、開いた commit から `product-brief.md` かそのチケットの `scope.md` に差分があれば同じく古いものとして扱うことを書く
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`scripts/pdh_next.py`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 合意のあとの範囲変更を選んでもらう依頼（`#question` で開く）。先に聞き、選ばれてから scope を直す順なので、開いたあとの scope の変更を数えるとかえって誤ります。
    - `ready` で、古い依頼の番号を引いた `first-agreement` の行を止めること。記録を書くのは agent で、記録は人が答えた証明にならない設計です（204 も足していません）。
    - Stop hook が、古い依頼を PM が出し直した返答を通すこと。古い依頼に返事を受けて閉じれば AC 1 で人の番に戻るので、読んでいない AC での合意は記録されません（204 と同じ判断）。
    - `github-bot/`（依頼者の決まり「coding botは触らなくていい」）。
    
    ## 確かめられなかった前提
    - なし。AC 1〜3 の今の出力は、上の再現で確かめました。`pdh_next.py` を変えずに済むことは、コードを読んで確かめました（AC を読んだ読み手も同じ結論でした）。実装後に変える必要が分かれば、止めて聞き直します。
    
    ## PM が決まりで選んだこと（`progress.md` の ac-read の行の処置の欄から）
    - 読み手の指摘で AC 1・2 を書き直しました。差分で決めること、開いた commit が無いときの扱い、`needs:` の文面を試験で確かめられる形にしたことの3点です。
    - scope.md を commit しないまま依頼を開くと、開いた直後から古い扱いになり、取り下げて聞き直す案内が出ます。204 の完了承認の判定と同じ扱いで、合意していない AC で進むことはありません。今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - 読み手が挙げたほかの場面（上の「今回やらないこと」の3つ）も、同じく今の版で正しく動く場面として扱い、起票も known-limits への記入もしません。
    - `next --alternatives` は回していません。DB と、`status`・`next` の出力の形（欄、`reason=` の値の種類）は変えないので、外部が使う CLI の契約にはあたらないと判断しました。
    
    ## 並行する GitHub issue 220 のチケット（261216-061930-open-request-reason）とぶつかりそうな所
    - 行の重なり: 220 は `scripts/pdh_next.py`（643〜675 行）、`scripts/README.md`（160 行）、`tests/gate/test_pdh_status.py`（2440 行付近・5448 行付近・5512 行・6042 行付近）を変えます。このチケットは `pdh_next.py` を変えず、README は 166 行、試験は `RequestTest` の 2223〜2345 行付近に足します。行は重ならない見込みです。
    - 意味の重なり: 220 の `reason=open-request` は、古いと判定した依頼を除いた開いている依頼から決まります。このチケットのあとは、AC が変わった初回合意の依頼だけが開いているときも `reason=open-request` は出ません。220 の AC 1 は除く依頼を「候補版が変わって取り下げを求められている完了承認の依頼」と書いているので、先に閉じたほうのあとに入るチケットで、試験の期待と README の文がずれていないかを確かめます。
    
    ## 選んでください
    - Q3=1 (推奨) AC 1〜6 で進める（数えるのは Brief と scope.md）。理由: issue の失敗（読んでいない AC での合意）を止め、合意のあとに `check_tree` が見るファイルと揃います。main にほかのチケットが入っても依頼が古くならないので、依頼者に余計に聞き直しません。
    - Q3=2 数えるのは scope.md だけにする（AC 1〜3 から Brief を外す）。Brief を変えて閉じた依頼は、今と同じく反映の番になります。Brief を PM が開いたあとに変えることはまれですが、変えた場合は読んでいない Brief で合意が記録されます。
    - Q3=3 Brief と scope.md に加えて、progress.md の `ac-check`・`ac-read` の行の変更も数える。確かめた前提の書き換えでも聞き直しになります。合意のあとの検査（`check_tree`）は ac-check の行の中身を比べないので、合意の前だけ厳しくなります。
    - 自由記述でも受け付けます。

## Q3 closed | human | 2026-12-16T07:38:57Z@8df903bd40abe50019dace8f6e230e7728c1bb9e | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら、その依頼の返事を合意として扱わないようにする AC で進めてよいか決めてください（会話の Q1120）
    Q3=1（会話の Q1120=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 で進める。数えるのは Brief と scope.md。監督の理由: 合意のあとに check_tree が比べるファイルと揃い、読んでいない AC での合意を止められる。main に関係の無い commit が入っても依頼は古くならない。2 は Brief の穴を残し、3 は合意のあとの検査より合意の前だけを厳しくする。issue 220 との意味の重なりの見立てもそのとおりでよい（後から入るほうで確かめる）。cancelled_followup の振る舞いは既存の試験 test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn が見張っている意図した動きなので起票しない）

