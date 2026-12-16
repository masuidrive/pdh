## Q1 open | human | 2026-12-16T14:01:33Z#human-agreement | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC で進めてよいか、Brief の文を直すかを決めてください（会話の Q1180）
    件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC で進めてよいか、Brief の文を直すかを決めてください（会話の Q1180）
    
    ## 背景と理由
    
    完了の承認を待つあいだにほかのチケットが閉じて main が進むと、PM は close の前に main を取り込みます。今の PDH は、取り込んで候補版の SHA が変わると `approval` の行を「別の版への承認」と扱い、人に完了の承認を頼み直させます。このチケットの変更が承認した版と同じでも同じです。12/16 は done のチケットのうち7件以上がこの頼み直しをしました（どれも `approval` の行を書いたあとに main を取り込んだ形）。
    
    今の main（31bc23c2）で再現しました。承認まで記録した枝に main を取り込み（ぶつかりなし）、証拠と全体試験を取り直すと、`status` は `step=PDH-close-ticket waiting=human`、`missing: 今の版への完了の承認（記録は別の版への承認: … 'other.txt'）` を返します。
    
    ### 依頼者が言葉で決めた向き（写し）
    
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）
    - issue 237 の「望む動き」（監督が書いた本文。依頼者が 12/16 に選んだ向き「5C」）: 取り込みのあとも、AC ごとの証拠・counterexample・coverage・全体試験は取り込んだ版で取り直す。そのうえで、このチケット自身の変更が承認した版と同じで、取り込んだ版で記録がすべてそろっていれば、完了の承認を取り込んだ版に引き継ぎ、人に頼み直させない。「人が承認する対象は『この版』から『このチケットの変更』になる」
    
    ### PM が解釈して足したこと
    
    - 「このチケットの変更が同じ」は、承認した版と今のベースとの merge-base を `git merge-tree` で合わせた木（差分全体の読み手と `diff-review` がすでに使っている「比べる木」）から今の版までに、承認の判定で数えるファイルの差が無いことで決めます。新しい仕組みは足さず、直すのは `scripts/pdh_status.py` の承認の判定の1か所の見込みです（試しの写しで AC 1〜4 の動きを確かめた）。
    - ぶつかった取り込みは、数えるファイルがぶつかっていれば引き継ぎません。このチケットの側にそろえて直した場合も、ベースの変更を捨てているので「同じ変更」とは言えないためです（今の main ではこの場合だけ close の番になっていたので、ここは今より厳しくなります）。
    - 承認のあとにベースから取り込んだ `product-brief.md` の変更でも引き継ぎます（issue が「取り込んだベースの変更は、それぞれのチケットで承認済み」と書き、known-limits 90 行がベースの Brief の変更を合意との違いに数えないと受け入れているため）。依頼者に見せないことは known-limits に書きます（AC 4）。
    
    ## AC（全文）
    
    1. 完了の承認を `progress.md` の `approval` の行に記録したあと（2つ目の欄は承認した版の完全な SHA）、手元のベースのブランチ（`./ticket.sh close` が取り込む先）が進み、チケットの枝で `git merge <ベースのブランチ>` を行い（1回でも複数回でもよい）、取り込んだ版で AC ごとの証拠・`counterexample` の行・coverage・`suite-pass` を取り直して commit したとき、承認した版と「今の版と手元のベースのブランチの merge-base」を `git merge-tree --write-tree` で合わせた木（`scripts/README.md` の「比べる木」）から今の版までに、承認の判定で数えるファイル（このチケットの `evidence.md`・`checklist.md`・`suite-pass`・`progress.md`・`decision.json`・`coverage-results.json`・`workers.json`・`requests.md`・`ticket.md`・このチケットの `tests/`・`pdh-prose.txt` に載っている文書・`tickets/ignore.md` を除くすべてのファイル）の差が無ければ、`pdh.py status` は1行目に `step=PDH-close-ticket waiting=agent next=./ticket.sh close` を、`pdh.py next` は1行目に `waiting=agent reason=nothing-missing` を返し、`今の版への完了の承認` を求める人の番を返さない。`approval` の行は承認した版の SHA のまま書き換えない
    2. 上の取り込みのあと、AC ごとの証拠・`counterexample` の行・coverage・`suite-pass` のどれかを取り込んだ版で取り直していないあいだは、`pdh.py status` と `pdh.py next` は今と同じく、そのステップ（PDH-verify-behavior・PDH-review-counterexample・PDH-check-readiness）の番を返し、PDH-close-ticket の番を返さない
    3. 上の比べる木から今の版までに、承認の判定で数えるファイルの差があるときは承認を引き継がず、`pdh.py status` は1行目に `step=PDH-close-ticket waiting=human` と `missing: 今の版への完了の承認（記録は別の版への承認: …）` を、`pdh.py next` は1行目に `waiting=human reason=needs-human` を返す。少なくとも次の場合がこれに当たる: 取り込みで製品のファイルがぶつかり、直して commit した場合（このチケットの側にそろえた場合を含む）。取り込みの merge commit（`git commit --amend` でまとめた場合を含む）か、そのあとの commit で、取り込みで入った変更のほかに製品のファイルを変えた場合。取り込まずに、承認した版のあとに製品のファイルを変えた場合。rebase で承認した版が今の版の祖先でなくなった場合
    4. 手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満のときは、承認を引き継がず、今と同じく人の番を返す。このことと、承認のあとにベースから取り込んだ `product-brief.md` の変更は承認を古くせず依頼者に見せないことを、`docs/known-limits.md` にそれぞれ1行で書く
    5. 完了承認の依頼（`requests.md` の見出しが `#approval`）を開いているあいだと、依頼を閉じて `approval` の行を書く前の判定（GitHub issue 204・231 の直し）、初回合意の依頼の判定（GitHub issue 222 の直し）は変えない。`tests/gate/test_pdh_status.py` の `RequestTest` の、名前が `test_stale_` で始まる試験と `test_approval_request_` で始まる試験は、変えずに通る
    6. `scripts/README.md` の、ベースを取り込んだあとの扱いを書いた段落の「`approval` は取り込み後の版で取り直します」と、`status` の表の `approval` の行を、比べる木から今の版までに承認の判定で数えるファイルの差が無ければ承認を引き継ぐ、という文に直す。AC ごとの証拠・`counterexample`・`suite-pass` を取り込み後の版で取り直すことは残す
    7. 1つ目と3つ目の AC の場面を確かめる試験を `tests/gate/` に足す。直す前の版（main の 31bc23c2）の `scripts/` では、1つ目の AC の場面の試験が落ちる
    8. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_status.py`・`scripts/pdh.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`product-brief.md`・`PRINCIPLES.md`・`AGENTS.md`・`skills/`・`pdh/`（この repo に入れた写し）は変わらない
    9. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    足す known-limits の行の文案（AC 4）:
    - 完了の承認のあとにベースを取り込んだとき、手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満のときは、承認を取り込んだ版に引き継がない（GitHub issue 237） / このチケットの変更が承認した版と同じでも、完了の承認を人に頼み直す / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で頼み直しが報告されたら見直す / `scripts/pdh_status.py`、`scripts/pdh.py` の `BaseComparison` / 見張り: （実装で足す試験の名前）
    - 完了の承認のあとにベースのブランチから取り込んだ `product-brief.md` の変更は、承認を古くせず、依頼者に見せない（GitHub issue 237） / ベースの変更がこのチケットの AC の意味を変えても、依頼者が見ないまま閉じることがある / 閉じる前に `git diff <承認した版> HEAD -- product-brief.md` で、承認のあとに変わった Brief を見る / 承認のあとに取り込んだ Brief の変更で AC と食い違ったまま閉じた例が1件出たら、Brief が変わった取り込みでは承認を引き継がない / `scripts/pdh_status.py` / 見張り: （実装で足す試験の名前）
    
    ## 今回やらないこと
    
    - 完了承認の依頼を開いているあいだや、依頼を閉じて `approval` の行を書く前に取り込んだ場合（GitHub issue 204・231 の判定のまま。依頼は今と同じく古いものとして取り下げを求める）。12/16 の例にこの形は無かった。
    - 初回合意の依頼の扱い（GitHub issue 222 の判定のまま）。
    - 取り込みのあとに証拠・counterexample・coverage・全体試験を取り直す決まり（12/08 の合意）。
    - 閉じた記録に「承認した版とは別の、取り込んだ版で閉じた」と書き足すこと（`approval` の行の SHA と git の履歴でたどれる）。
    
    ## 確かめられなかった前提
    
    - Git 2.38 未満で引き継がないこと（コードの読みだけ。手元に古い Git が無い）。
    - GitHub の bot の checkout に手元のベースのブランチがそろうか（そろわなければ AC 4 のとおり今と同じく頼み直す）。
    
    ## PM が決まりで選んだこと（読み手の指摘の処置）
    
    - 会話を引き継がない読み手（ac-read-1）の指摘で、AC 1・3 を「比べる木から今の版までに、承認の判定で数えるファイルの差があるか」で書き直した（前の文は比べる相手が無かった）。ほかのチケットのファイルも数える。
    - AC 5 は issue の番号でなく、変えずに通る既存の試験の名前で書いた。
    - known-limits は既存の行を広げず、新しく2行書く（承認の引き継ぎは既存の行と別の場面のため）。
    - rebase で取り込むと承認した版が祖先でなくなり、今と同じく人の番になる（今の版で正しく動く）。AC 3 の例に足しただけで、起票も known-limits への記入もしない。
    - 読み手が挙げた「どの版を承認しどの版で閉じたかをたどれること」は、今の版のバグではないので AC に入れない（PDH 原則 4）。起票もしない。
    
    ## 決めてほしいこと
    
    読み手は、AC 1 が Brief の許せない失敗「承認していない版で閉じられる。」とぶつかると指摘しました。AC 1 では、承認した commit とは別の commit（取り込んだ版）で閉じます。issue の望む動きは「承認する対象は『このチケットの変更』になる」ですが、Brief の文は「版」のままです。Brief の文を変えるのは依頼者が決めることなので、PM は変えずに止め、ここで聞きます。
    
    - Q1=1 (推奨): Brief の許せない失敗の1文も直す。文案「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」。AC に「`product-brief.md` のこの1文を文案のとおりに直す」を足し、AC 8 の変わらないファイルから `product-brief.md` を外して、新しい番号で合意を聞き直します。理由: Brief は会話が切れても agent が意図をたどるための文書で、文が「版」のままだと、あとから Brief を読む agent や読み手が、この動きを許せない失敗と読みます（今回の読み手もそう読みました）。
    - Q1=2: Brief は変えず、AC 1〜9 のまま進める。「版」をこのチケットの変更と読むことは、この合意の記録と `scripts/README.md` に残す。`./ticket.sh start` に進みます。
    - Q1=3: 進めない。チケットを取り下げます。
    
    文案の直しや別の案も、自由に書いて返せます。返事は `Q1180=1` のように返してください。

## Q1 closed | human | 2026-12-16T14:03:32Z@6202675992ba4685d5f50771ab91eb9308738cf9 | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC で進めてよいか、Brief の文を直すかを決めてください（会話の Q1180）
    Q1=1（会話の Q1180=1。12/16、依頼者の答え。依頼者が会話で「1」と返し、監督がこれを Q1180 への答えと読んで伝えた）。Brief の許せない失敗の1文を「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」に直す AC を足し、新しい番号で合意を聞き直す。承認のあとにベースから取り込んだ product-brief.md の変更の扱い（引き継がずに聞き直すか、引き継いで known-limits に書くか）は依頼者に別に聞いており、その答えを受けてから新しい依頼を開く

## Q2 open | human | 2026-12-16T14:06:48Z#human-agreement | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC（Brief の1文の直しと、Brief が変わったら引き継がない条件を入れた版）で進めてよいか決めてください（会話の Q1181）
    件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC（Brief の1文の直しと、Brief が変わったら引き継がない条件を入れた版）で進めてよいか決めてください（会話の Q1181）
    
    ## 背景と理由
    
    完了の承認を待つあいだにほかのチケットが閉じて main が進むと、PM は close の前に main を取り込みます。今の PDH は、取り込んで候補版の SHA が変わると `approval` の行を「別の版への承認」と扱い、人に完了の承認を頼み直させます。このチケットの変更が承認した版と同じでも同じです。12/16 に done になったチケットのうち10件で、この頼み直しが起きていました（どれも `approval` の行を書いたあとに main を取り込んだ形）。今の main（31bc23c2）で再現しました。
    
    前の依頼（会話の Q1180、記録の Q1）への依頼者の答えを受けて、AC を直しました。この依頼は、直した AC の全文への合意を聞くものです。
    
    ### 依頼者が言葉で決めた向き（写し）
    
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）
    - issue 237 の「望む動き」（監督が書いた本文。依頼者が 12/16 に選んだ向き「5C」）: 取り込みのあとも、AC ごとの証拠・counterexample・coverage・全体試験は取り込んだ版で取り直す。そのうえで、このチケット自身の変更が承認した版と同じで、取り込んだ版で記録がすべてそろっていれば、完了の承認を取り込んだ版に引き継ぎ、人に頼み直させない。
    - Q1180=1（12/16、依頼者の答え）: Brief の許せない失敗の「承認していない版で閉じられる。」を「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」に直す。→ AC 1。Brief の変更は合意の版に入れるため、main に commit 済み（e5e23d03。下の Brief の差分の節に出ます）。
    - 問い2（12/16、依頼者の答え）: 承認のあとで、取り込んだベースから `product-brief.md` が変わっていたら、承認を引き継がず、人の番にして聞き直す。known-limits に「Brief の変更を依頼者に見せない」の行は足さない。→ AC 2・4・5・7。
    
    ### PM が解釈して足したこと
    
    - 「このチケットの変更が同じ」は、承認した版と今のベースとの merge-base を `git merge-tree` で合わせた木（差分全体の読み手と `diff-review` がすでに使っている「比べる木」）から今の版までに、承認の判定で数えるファイルの差が無いことで決めます。新しい仕組みは足さず、直すのは `scripts/pdh_status.py` の承認の判定の所の見込みです。試しの写しで、AC 2〜5 の動き（Brief の条件を含む）を確かめました。
    - ぶつかった取り込みは、数えるファイルがぶつかっていれば引き継ぎません。このチケットの側にそろえて直した場合も、ベースの変更を捨てているので「同じ変更」とは言えないためです。今の main ではこの場合だけ close の番になっていたので、ここは今より厳しくなります。
    - Brief の条件は、承認した版と今の版の `product-brief.md` の中身を比べて決めます（このチケットで変えたか、ベースから入ったかは問いません）。
    
    ## Brief の差分（起票の前の版から。AC 1 の1文だけ）
    
    ```diff
    -- 許せない失敗: 確かめていない AC や、満たしていない AC があるのに完了と言われる。合意していない AC で作られる。合意のあとで、頼んだ人が選んでいないのに範囲を変えられる。承認していない版で閉じられる。AC に要る以上のコードを書かれる。AC に要る以上の時間をかけられる。実データや認証が、許した環境と送信先の外で使われる。
    +- 許せない失敗: 確かめていない AC や、満たしていない AC があるのに完了と言われる。合意していない AC で作られる。合意のあとで、頼んだ人が選んでいないのに範囲を変えられる。承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。AC に要る以上のコードを書かれる。AC に要る以上の時間をかけられる。実データや認証が、許した環境と送信先の外で使われる。
    ```
    
    ## AC（全文）
    
    1. このチケットの版の `product-brief.md` の「許せない失敗」の行では、「承認していない版で閉じられる。」が「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」に替わっていて、この行のほかの文とほかの行は直す前の版（main の 31bc23c2）のまま
    2. 完了の承認を `progress.md` の `approval` の行に記録したあと（2つ目の欄は承認した版の完全な SHA）、手元のベースのブランチ（`./ticket.sh close` が取り込む先）が進み、チケットの枝で `git merge <ベースのブランチ>` を行い（1回でも複数回でもよい）、取り込んだ版で AC ごとの証拠・`counterexample` の行・coverage・`suite-pass` を取り直して commit したとき、承認した版と「今の版と手元のベースのブランチの merge-base」を `git merge-tree --write-tree` で合わせた木（`scripts/README.md` の「比べる木」）から今の版までに、承認の判定で数えるファイル（このチケットの `evidence.md`・`checklist.md`・`suite-pass`・`progress.md`・`decision.json`・`coverage-results.json`・`workers.json`・`requests.md`・`ticket.md`・このチケットの `tests/`・`pdh-prose.txt` に載っている文書・`tickets/ignore.md` を除くすべてのファイル）の差が無く、承認した版と今の版とで `product-brief.md` の中身が同じなら、`pdh.py status` は1行目に `step=PDH-close-ticket waiting=agent next=./ticket.sh close` を、`pdh.py next` は1行目に `waiting=agent reason=nothing-missing` を返し、`今の版への完了の承認` を求める人の番を返さない。`approval` の行は承認した版の SHA のまま書き換えない
    3. 上の取り込みのあと、AC ごとの証拠・`counterexample` の行・coverage・`suite-pass` のどれかを取り込んだ版で取り直していないあいだは、`pdh.py status` と `pdh.py next` は今と同じく、そのステップ（PDH-verify-behavior・PDH-review-counterexample・PDH-check-readiness）の番を返し、PDH-close-ticket の番を返さない
    4. 上の比べる木から今の版までに、承認の判定で数えるファイルの差があるとき、または承認した版と今の版とで `product-brief.md` の中身が違うとき（ベースから取り込んだ変更で変わった場合を含む）は承認を引き継がず、`pdh.py status` は1行目に `step=PDH-close-ticket waiting=human` と `missing: 今の版への完了の承認（記録は別の版への承認: …）` を、`pdh.py next` は1行目に `waiting=human reason=needs-human` を返す。少なくとも次の場合がこれに当たる: 取り込みで製品のファイルがぶつかり、直して commit した場合（このチケットの側にそろえた場合を含む）。取り込みの merge commit（`git commit --amend` でまとめた場合を含む）か、そのあとの commit で、取り込みで入った変更のほかに製品のファイルを変えた場合。取り込まずに、承認した版のあとに製品のファイルを変えた場合。rebase で承認した版が今の版の祖先でなくなった場合。承認のあとにベースのブランチで `product-brief.md` が変わり、それを取り込んだ場合
    5. 手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満のときは、承認を引き継がず、今と同じく人の番を返す。このことを `docs/known-limits.md` に1行で書く
    6. 完了承認の依頼（`requests.md` の見出しが `#approval`）を開いているあいだと、依頼を閉じて `approval` の行を書く前の判定（GitHub issue 204・231 の直し）、初回合意の依頼の判定（GitHub issue 222 の直し）は変えない。`tests/gate/test_pdh_status.py` の `RequestTest` の、名前が `test_stale_` で始まる試験と `test_approval_request_` で始まる試験は、変えずに通る
    7. `scripts/README.md` の、ベースを取り込んだあとの扱いを書いた段落の「`approval` は取り込み後の版で取り直します」と、`status` の表の `approval` の行を、比べる木から今の版までに承認の判定で数えるファイルの差が無く、`product-brief.md` が承認した版と同じなら承認を引き継ぐ、という文に直す。AC ごとの証拠・`counterexample`・`suite-pass` を取り込み後の版で取り直すことは残す
    8. 2つ目と4つ目の AC の場面を確かめる試験を `tests/gate/` に足す。直す前の版（main の 31bc23c2）の `scripts/` では、2つ目の AC の場面の試験が落ちる
    9. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_status.py`・`scripts/pdh.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`product-brief.md` は初回合意の版に入れる（1つ目の AC）ので、この差分には出ない。`PRINCIPLES.md`・`AGENTS.md`・`skills/`・`pdh/`（この repo に入れた写し）は変わらない
    10. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    足す known-limits の行の文案（AC 5）:
    - 完了の承認のあとにベースを取り込んだとき、手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満のときは、承認を取り込んだ版に引き継がない（GitHub issue 237） / このチケットの変更が承認した版と同じでも、完了の承認を人に頼み直す / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で頼み直しが報告されたら見直す / `scripts/pdh_status.py`、`scripts/pdh.py` の `BaseComparison` / 見張り: （実装で足す試験の名前）
    
    ## 今回やらないこと
    
    - 完了承認の依頼を開いているあいだや、依頼を閉じて `approval` の行を書く前に取り込んだ場合（GitHub issue 204・231 の判定のまま。依頼は今と同じく古いものとして取り下げを求める）。12/16 の例にこの形は無かった。
    - 初回合意の依頼の扱い（GitHub issue 222 の判定のまま）。
    - 取り込みのあとに証拠・counterexample・coverage・全体試験を取り直す決まり（12/08 の合意）。
    - SKILL の流れ図の「対象版の close を承認」と PDH-close-ticket の「対象版への明示の承認」の文（承認した版を `approval` の行に記録することを言っていて、直した Brief と食い違わないため）。
    - 閉じた記録に「承認した版とは別の、取り込んだ版で閉じた」と書き足すこと（`approval` の行の SHA と git の履歴でたどれる）。
    
    ## 確かめられなかった前提
    
    - Git 2.38 未満で引き継がないこと（コードの読みだけ。手元に古い Git が無い）。
    - GitHub の bot の checkout に手元のベースのブランチがそろうか（そろわなければ AC 5 のとおり今と同じく頼み直す）。
    
    ## PM が決まりで選んだこと（読み手の指摘の処置）
    
    - 会話を引き継がない読み手（ac-read-1。合意の前の1回の決まりで、AC を直したあとも起こし直していない）の指摘で、AC 2・4 を「比べる木から今の版までに、承認の判定で数えるファイルの差があるか」で書き直した（前の文は比べる相手が無かった）。ほかのチケットのファイルも数える。
    - AC 6 は issue の番号でなく、変えずに通る既存の試験の名前で書いた。
    - known-limits は既存の行を広げず、新しく1行書く（承認の引き継ぎは既存の行と別の場面のため）。
    - rebase で取り込むと承認した版が祖先でなくなり、今と同じく人の番になる（今の版で正しく動く）。AC 4 の例に足しただけで、起票も known-limits への記入もしない。
    - 読み手が挙げた「どの版を承認しどの版で閉じたかをたどれること」は、今の版のバグではないので AC に入れない（PDH 原則 4）。起票もしない。
    - 読み手が挙げた「承認のあとにベースから入った Brief の変更を依頼者が見ない」は、依頼者の答え（問い2）で AC 2・4 に入れた。
    
    ## 依頼と返し方
    
    - Q2=1: この AC 1〜10 で進める。`first-agreement` を記録し、`./ticket.sh start` で実装に進みます。
    - Q2=2: AC を直してから進める（直す所を書いてください）。直した AC を新しい番号で見せ直します。
    
    返事は `Q1181=1` のように返してください。

## Q2 closed | human | 2026-12-16T14:07:31Z@4c2ab0e96752770026ba3e27677aa4b2d3a8705b | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ AC（Brief の1文の直しと、Brief が変わったら引き継がない条件を入れた版）で進めてよいか決めてください（会話の Q1181）
    Q2=1（会話の Q1181=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜10 で進める。監督の確認: e5e23d03 の Brief の差分は許せない失敗の1文だけが Q1180=1 の文面に替わっている。AC 2 は比べる木からの差が無いこと・product-brief.md が同じこと・取り込んだ版で記録を取り直したことの3つがそろうときだけ引き継ぐ。AC 3 で取り直しの決まり（12/08）、AC 6 で初回合意と完了承認の依頼の判定（#204・#222・#231）を変えない。AC 4・5 は依頼者の2つの答えのとおり）

## Q3 open | human | 2026-12-16T14:48:44Z#approval | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐチケットを、候補版 6b275c56 で閉じてよいか決めてください（会話の Q1182）
    件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐチケットを、候補版 6b275c56 で閉じてよいか決めてください（会話の Q1182）
    
    ## このチケットで達成したこと
    
    対象は、チケットを並行して進め、完了の承認を待つあいだに main が進む使い方です（PDH の配布元でも製品でも同じ）。完了の承認を `approval` の行に記録したあと、チケットの枝で `git merge main` し、AC ごとの証拠・counterexample・coverage・全体試験を取り込んだ版で取り直すと、このチケットの変更が承認した版と同じなら、`pdh.py status` と `next` は承認を引き継ぎ、`./ticket.sh close` の番を返します。人に承認を頼み直させません。`approval` の行は承認した版の SHA のままです。
    
    - 引き継ぐ条件: 承認した版と「今の版と手元のベースのブランチの merge-base」を合わせた木（差分の読み手と diff-review が使っている比べる木）から今の版までに、承認の判定で数えるファイルの差（ぶつかったパスを含む）が無く、`product-brief.md` の中身が承認した版と同じこと。
    - 記録の取り直しは今までどおりです。引き継ぐときは、AC ごとの証拠・counterexample・coverage の結果・suite-pass が取り込んだベースを含む版で取ったものであることも求めます。足りなければ、取り直す記録のステップ（PDH-verify-behavior など）を返します。
    - 人の番に戻る場合（引き継がない）: 取り込みのぶつかりを直した、merge commit やそのあとで製品を変えた、ベースから `product-brief.md` が変わった、rebase した、手元のベースのブランチや `.ticket-config.yaml` が無い・古い、Git 2.38 未満。
    - Brief の許せない失敗の1文を「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」に直しました（Q1180=1、依頼者の答え。初回合意の版 e5e23d03 として main に入っています）。
    
    利用者が確かめる方法: チケットの worktree で `bash tickets/261216-135207-approval-survives-base-merge/tests/test-ticket-local.sh` を実行すると、取り込み2回で引き継ぐ場面と、人の番に戻る場面を含む8つの試験が通ります（終了値0）。引数に `before` を付けると、直す前の版（31bc23c2）の scripts では取り込みのたびに「今の版への完了の承認（記録は別の版への承認: … 'other-1.txt'）」が出て、試験が落ちることを確かめられます。実際の流れでは、次に承認のあと main を取り込んだチケットで、記録を取り直したあとの `pdh.py status` が `step=PDH-close-ticket waiting=agent next=./ticket.sh close` になれば成功です。
    
    ## AC ごとに確かめたこと
    
    1. Brief の1文: `git diff 31bc23c2 HEAD -- product-brief.md` が10行目の1文の置き換えだけ（版 17a1416e）。
    2. 取り込みで引き継ぐ: gate の試験 `test_approval_survives_two_base_merges_after_refreshing_records`（取り込み2回、取り込みのあとに known-limits を変えた場合を含む。status は close の番、next は `reason=nothing-missing`、approval の行はそのまま）。実際の ticket.sh の close の試験 `test_close_squashes_the_tested_files_after_merging_the_advanced_base_and_refreshing_records` で、新しい approval なしに ready が通り、試験した版を squash した（版 17a1416e）。
    3. 取り直すまで close に進まない: 同じ試験で verify → counterexample → check-readiness の順に止まった。ベースで `tickets/` の下だけが変わった取り込みも `test_ticket_only_base_merge_requires_fresh_observations_and_coverage` で、証拠・coverage・反例を取り直すまで close の番にならない（版 17a1416e）。
    4. 人の番に戻る: ぶつかりをこのチケットの側に直した場合、merge commit への製品の amend、ベースからの Brief の変更、合意を main に置いた rebase の試験と、既存の2つの試験が通った（版 17a1416e）。
    5. 手元のベースが無い・古い: `test_constraint_approval_without_ticket_config`・`test_constraint_approval_without_a_current_local_base` が通り、known-limits に1行（版 17a1416e）。Git 2.38 未満は、実装の worker が merge-tree を使えない状態を模して確かめたと報告している。PM は回していない。
    6. 依頼の判定は変えない: `RequestTest` の `test_stale_*` 8件・`test_approval_request_*` 3件が、変えずに通った（版 17a1416e）。
    7. 直す前の版で落ちる: ticket test の `before` で、31bc23c2 では取り込み2回とも人の番で落ちた（版 17a1416e）。
    8. README: 表の approval の行と取り込みの段落を、引き継ぐ条件の文に直した。取り直す記録の文は残した（版 17a1416e）。
    9. 変わるファイル: `git diff main...HEAD` の tickets/ の外は `docs/known-limits.md`・`scripts/README.md`・`scripts/pdh.py`・`scripts/pdh_status.py`・`tests/gate/test_pdh_status.py`・`tests/gate/test_pdh_ticket.py`（版 17a1416e）。
    10. 全体試験: suite-2 が 8281a6d1 で終了値0。
    
    ## 承認の前に知っておいてほしいこと
    
    - 反例の読み手が、ベースで `tickets/` の下だけ（ほかのチケットの起票など）が変わった取り込みでは、証拠を取り直さずに close の番になる場面を見つけました（AC 3 違反）。直したので、引き継ぐときは記録が取り込んだベースを含む版で取ったものかも確かめます。この直しで `scripts/pdh_status.py` が約60行増えました（承認の判定を前に出し、4つの記録の版を確かめる）。
    - 既存の試験 `tests/gate/test_pdh_ticket.py` の1つは、取り込みのあとに承認を頼み直すことを期待していました。AC 2 の動きに合わせて期待を直しました（試した内容である、取り込んだベースと試験した版の squash は残しています）。
    - 後回し（`deferred:`）の AC があるチケットで、承認のあとに取り込んだ場合の coverage の扱いは、差分の読み手がコードを読んだだけで、試していません。後回しの AC の試験の結果も、取り込んだ版で取り直すことになる見込みです。
    - このチケットで起票した issue はありません。
    
    ## 依頼と返し方
    
    候補版は `6b275c565e17fdd96e1de78ca685b601fc007953` です。
    
    - Q3=1: 候補版 6b275c56 で閉じてよい（known-limits に足した1行の制約も受け入れる）。approval の行を記録し、監督の指示を待って `./ticket.sh close` します。
    - Q3=2: 差し戻す（理由を書いてください）。理由に合うステップに戻ります。
    
    返事は `Q1182=1` のように返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 完了の承認のあとにベースを取り込むとき、手元のベースのブランチか `.ticket-config.yaml` が無い、手元のベースのブランチが古いまま `origin/<ベース>` を取り込む、Git 2.38 未満を使う、のどれかに当たれば承認を取り込んだ版に引き継がない（GitHub issue 237） / このチケットの変更が承認した版と同じでも、完了の承認を人に頼み直す / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で頼み直しが報告されたら見直す / `scripts/pdh_status.py`、`scripts/pdh.py` の `BaseComparison` / 見張り: `test_constraint_approval_without_ticket_config`、`test_constraint_approval_without_a_current_local_base`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6b275c565e17fdd96e1de78ca685b601fc007953`。初回合意の版 `e5e23d030308f71a40d8ebf16001a5b99492f859`。
    - 全体試験を通した版（`suite-pass`）`8281a6d18009a49802bf254ebc4067a01ee26124`。その版から候補版までに変わったファイルは `tickets/261216-135207-approval-survives-base-merge/checklist.md`、`tickets/261216-135207-approval-survives-base-merge/coverage-results.json`、`tickets/261216-135207-approval-survives-base-merge/evidence.md`、`tickets/261216-135207-approval-survives-base-merge/progress.md`、`tickets/261216-135207-approval-survives-base-merge/suite-pass`、`tickets/261216-135207-approval-survives-base-merge/tests/coverage.tsv`、`tickets/261216-135207-approval-survives-base-merge/ticket.md`、`tickets/261216-135207-approval-survives-base-merge/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-16T14:51:37Z@4b42d791db3c6c2ada3ebe276929503933cac53d | 件名: pdh（GitHub issue 237）: 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐチケットを、候補版 6b275c56 で閉じてよいか決めてください（会話の Q1182）
    Q3=1（会話の Q1182=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 6b275c565e17fdd96e1de78ca685b601fc007953 で閉じてよい。known-limits に足した1行も受け入れる）

