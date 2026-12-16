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

