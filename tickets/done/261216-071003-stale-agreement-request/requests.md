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

## Q4 open | human | 2026-12-16T08:57:05Z#approval | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら返事を合意として扱わないようにしたチケットを、候補版 0410e2a8 で閉じてよいか決めてください（会話の Q1121）
    件名: pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら返事を合意として扱わないようにしたチケットを、候補版 0410e2a8 で閉じてよいか決めてください（会話の Q1121）
    
    ## このチケットで達成したこと
    対象は、PDH を使う製品で初回合意の依頼を `pdh.py request open` で出す PM（agent）と、その依頼に答える依頼者です。依頼（`requests.md` の見出しが `#human-agreement`）を開いたあとに、`product-brief.md` かそのチケットの `scope.md` が変わると、`pdh.py status` と `pdh.py next` はその依頼を古いものとして扱うようになりました。
    - 閉じた古い依頼の返事は、合意として反映する番（`reason=answered`）になりません。取り下げたときと同じ人の番（`waiting=human`。`status` は `asked: none` も返す）になり、`needs:` で新しい依頼を `request open` で開くよう言います。
    - 開いたままの古い依頼には、「返事を待つ／request close」を言いません。`needs:` で「AC（scope.md）か Brief が変わったので、初回合意の依頼を … request cancel Qn <理由> で取り下げる」と案内します。
    - 数えるのは開いた commit からの2ファイルの差分です。commit 済みの変更、ステージ済み・作業ツリー・未追跡の変更、amend で開いた commit にまとめた変更を数えます。変えて元に戻したものは数えません。ほかのファイル（progress.md の ac-check の行、ほかのチケット、main に入った scripts/ など）だけの変化では、今と同じです。完了承認の依頼の扱いも変えていません。
    - 変えたファイルは `scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の3つです（`git diff main...HEAD`）。
    
    ## 利用者が確かめる方法
    - worktree で `bash current-ticket/tests/test-ticket-local.sh` を、PATH から claude と codex を外して実行します。issue の場面（合意の依頼を開く → scope.md と ac-check を書き換えて commit → close → next）を通し、rc=0 なら成功です。`GATE_SCRIPTS_REVISION=4471f5df`（直す前の main）を付けると、`reason=answered` で落ちます。
    - gate の試験は `current-ticket/tests/gate-junit.sh <出力先> test_pdh_status.RequestTest.<試験名>` で回せます。足した試験は `test_stale_agreement_*` と `test_agreement_request_*` の6つです。
    
    ## AC ごとの確かめ（evidence.md、版はすべて 0410e2a8）
    1. 閉じた古い依頼で人の番になる: gate の `test_stale_agreement_answer_requires_a_new_request`、`…counts_brief_and_uncommitted_scope_changes`、`…counts_scope_amended_into_the_opening_commit`、`…falls_back_to_close_when_open_commit_was_refused` と ticket test。直す前（4471f5df）では足した試験の subTest が落ちました（1回目16件、2回目18件）。
    2. 開いたままの古い依頼に cancel を案内する（文面に「初回合意」を含み、「候補版」「完了承認」を含まない）: 同じ gate の試験と `test_stale_open_agreement_can_be_cancelled`。
    3. ほかのファイルだけの変化と完了承認の扱いは今と同じ: `test_agreement_request_stays_current_after_unrelated_edits_or_reverted_scope` と、204 の4つ・既存の4つの試験。
    4. README: request の節の 204 の項目に書いたことを差分で確かめました。
    5. 変わるファイル: `git diff main...HEAD --name-only` で3つだけでした。
    6. 全体試験: suite-2 が 53a6477d で exit 0（test-all: all checks passed）。そのあとの commit は記録だけです。
    
    ## 読み手と直し
    - 反例の読み手は、開いた commit に AC の書き換えを `git commit --amend` で足すと見逃す場面を挙げました。PM が再現し（needs-fix）、比べる起点を開いた commit の親にして直しました。直したあと PM が同じ場面を試し直し、ok でした。
    - 差分の読み手は、未追跡の分岐を試験が確かめていないと指摘しました（needs-fix）。試験を足して直し、修正の差分の読み手は指摘なし（ok）でした。
    - main を2回取り込み、そのたびに gate の14の試験・ticket test・反例の場面・全体試験を取り直しました。
    
    ## 懸念と引き継ぎ
    - GitHub issue 220 のチケット（まだ main に入っていない）とは、`git merge-tree` でぶつかりがありません。意味の上では、このチケットのあとは、AC が変わった初回合意の依頼だけが開いているとき、220 の `reason=open-request` は出ません。220 の AC 1 と README の文は除く依頼を「完了承認の依頼」とだけ書いているので、後から入るほうで確かめてください。
    - 完了承認の依頼でも、開いた commit に製品の変更を amend でまとめると、古い依頼と扱われない見込みです（同じ件名で開いた commit を探すため。試していません）。AC 3 の範囲の外なので直していません。起票するかは監督に報告済みです。
    - 開いた commit のコミットメッセージまで書き換えた場合は、件名が一致しないので、閉じた commit からの従来の判定に戻るはずです（コードを読んで判断しただけで、試していません）。
    
    ## 選んでください
    - Q4=1 候補版 0410e2a84b7d1c541076ab94e66cd645a32a0411 で閉じてよい
    - Q4=2 差し戻す（理由を添えてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `0410e2a84b7d1c541076ab94e66cd645a32a0411`。初回合意の版 `95091e49520e65b4c92a26ab7b5f039580f1e130`。
    - 全体試験を通した版（`suite-pass`）`53a6477d940830406e34ae6170bc624b784bafc2`。その版から候補版までに変わったファイルは `tickets/261216-071003-stale-agreement-request/coverage-results.json`、`tickets/261216-071003-stale-agreement-request/evidence.md`、`tickets/261216-071003-stale-agreement-request/progress.md`、`tickets/261216-071003-stale-agreement-request/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-16T09:05:22Z@a721680739aa5e53b1eb2696e94559a52de7d731 | pdh（GitHub issue 222）: 初回合意の依頼を開いたあとに AC か Brief が変わったら返事を合意として扱わないようにしたチケットを、候補版 0410e2a8 で閉じてよいか決めてください（会話の Q1121）
    Q4=1（会話の Q1121=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 0410e2a84b7d1c541076ab94e66cd645a32a0411 で閉じてよい。監督の理由: AC 1〜6 とも候補版で確かめられ、読み手2人の指摘も直っている。監督が自分の clone でチケットの試験 rc=0、coverage の gate の14試験が候補版で通り、4471f5df の scripts で24件落ちることを確かめた。完了承認の amend の件は GitHub issue 231 に起票済み。close の順番は issue 220 → 198 → 221 → このチケットで、監督の合図を待つ）

## Q5 open | human | 2026-12-16T10:15:00Z#approval | pdh（GitHub issue 222）: main を取り込んで取り直した候補版 6d7ba36c で、このチケットを閉じてよいか決めてください（会話の Q1122）
    件名: pdh（GitHub issue 222）: main（GitHub issue 220・198・221 を含む e242b362）を取り込んで取り直した候補版 6d7ba36c で、このチケットを閉じてよいか決めてください（会話の Q1122）
    
    ## 背景
    前の候補版 0410e2a8 は Q4=1（会話の Q1121=1）で承認を受けました。そのあと close の番が来て main を取り込んだので、候補版が変わりました。承認していない版では閉じられないので、新しい候補版で聞き直します。
    
    ## 前の候補版から変わったこと
    - main の取り込み（e242b362）だけです。ぶつかりはありませんでした。このチケットの3つのファイル（`scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py`）の差分は変わっていません（`git diff main...HEAD`）。
    - 取り直したこと:
      - gate の14の試験（coverage）が通りました。
      - ticket test は rc=0 でした。
      - 全体試験 suite-3 は 72834838 で exit 0（test-all: all checks passed）でした。
      - evidence と coverage を新しい版に直しました。
    
    ## GitHub issue 220 との意味の重なり（監督の指示で確かめた）
    - 220 の `reason=open-request` は、古いと判定した依頼を除いた開いている人宛ての依頼から決まります。
    - AC が変わった初回合意の依頼 Q1 だけが開いているときは、次のとおりでした。
      - 初回合意の番では、`next` は `waiting=human reason=needs-human` を返します（`open-request` ではありません）。
      - 別の依頼で合意を記録して agent の番に進んだあとも、Q1 が開いたままなら `waiting=agent` のままで、`needs:` に「初回合意の依頼を … request cancel Q1」を出します。
    - 220 の5つの試験も、取り込んだ版で通りました。
    - README は変えません。160 行（220）は「開いている人間宛ての依頼によって agent の番から人の番に替わる回」を書き、166 行（204 とこのチケット）は古い依頼に cancel を案内すると書いていて、食い違いはありません。
    
    ## AC ごとの確かめ（evidence.md、版はすべて 6d7ba36c）
    1〜3: gate の試験（足した6つと、204 の4つ・既存の4つ）と ticket test。直す前の版（4471f5df）では足した試験が落ちることを確かめました。
    4: README の request の節の 204 の項目に書いてあります。
    5: `git diff main...HEAD` で、変わったのは3つのファイルだけです。
    6: 全体試験 suite-3 が 72834838 で exit 0。
    
    ## 懸念と引き継ぎ
    前の依頼（Q4）と同じです。完了承認の amend の件は GitHub issue 231 に起票済みです。
    
    ## 選んでください
    - Q5=1 候補版 6d7ba36c9adf1a28a9690c75a9ee91eb479f808a で閉じてよい
    - Q5=2 差し戻す（理由を添えてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6d7ba36c9adf1a28a9690c75a9ee91eb479f808a`。初回合意の版 `95091e49520e65b4c92a26ab7b5f039580f1e130`。
    - 全体試験を通した版（`suite-pass`）`728348387e47133cb833f3c66d514aa41b00969b`。その版から候補版までに変わったファイルは `tickets/261216-071003-stale-agreement-request/coverage-results.json`、`tickets/261216-071003-stale-agreement-request/evidence.md`、`tickets/261216-071003-stale-agreement-request/progress.md`、`tickets/261216-071003-stale-agreement-request/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q5 closed | human | 2026-12-16T10:15:38Z@50c063b2bed3b664a956eb74a63bd7a7747d1336 | pdh（GitHub issue 222）: main を取り込んで取り直した候補版 6d7ba36c で、このチケットを閉じてよいか決めてください（会話の Q1122）
    Q5=1（会話の Q1122=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 6d7ba36c9adf1a28a9690c75a9ee91eb479f808a で閉じてよい。監督の理由: Q1121 で承認した変更と同じで、増えたのは main から取り込んだ分だけ。issue 220 との重なりも、AC が変わった依頼には cancel を案内し open-request を出さない形で、README の 160 行と 166 行に食い違いが無いことを確かめてある）

