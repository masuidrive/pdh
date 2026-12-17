## Q1 open | human | 2026-12-17T09:41:49Z#human-agreement | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 次の直し方と AC で進めてよいですか。known-limits に書く案は採れないと考えます（会話の番号は Q1380）
    Q1. PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 次の直し方と AC で進めてよいですか。known-limits に書く案は採れないと考えます（会話の番号は Q1380）
    
    ## 依頼者の言葉（写したもの）
    
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）。
    - GitHub issue 249 の本文（PM が起票し、依頼者の言葉ではない）: open の commit が断られたまま、AC か製品の変更を commit してから close すると、open から close までの変更を数えずに返事を合意・承認として反映する。
    
    ## 誰が何をできるようになるか（PM の解釈）
    
    PDH を使う依頼者は、PM が合意か承認の依頼を開いたときの commit が断られた（sandbox が commit を止めた、製品の pre-commit hook が落ちた）あとで、PM が AC や製品を変えて先に commit しても、見ていない AC や版への返事として扱われなくなります。PDH は依頼が古いと判定します。開いているあいだは `request cancel` で取り下げるよう、閉じたあとは新しい依頼で聞き直すよう PM に言います。
    
    ## 再現（main の 5aa77196、GitHub issue 234 の直しが入った版）
    
    - 初回合意: open の commit を hook で断らせ、`scope.md` と `progress.md` を名前を挙げて commit すると、開いたままの `status` は「返事を待つ」でした。`request close` のあとの `next` の1行目は `reason=answered` でした。close も断らせて記録をあとで入れても同じです。
    - 完了承認: 同じく open を断らせ、`app.txt` を名前を挙げて commit すると、閉じたあとの `next` は `reason=answered` でした。close も断らせた場合も同じです。
    - issue 234 の直しの前の版（b5b5168c）でも同じ結果でした。
    - issue 234 との関係: #234 の直しで、変更と記録を同じ commit に入れた場合は古い依頼になります。変更を記録より先に別の commit にした場合は数えません。#234 の承認の依頼の注意に書いた「open と close がどちらも断られた場面」は、この issue の道の1つです。あのとき反例の読み手が挙げた未追跡のファイルは ready が止めましたが、変更を commit すると返事を反映します。
    - 起きる条件: commit が断られ、PM が変更を記録より先に名前を挙げて commit したとき。実際の発生はまだ観察していません。`request open` は断られると「sandbox の中なら外で commit する」と案内するので、断られること自体はまれではないと見ています。
    
    ## 案（PM の整理と推奨）
    
    1. 開いたときの HEAD を見出しに残し、そこから比べる（推奨。下の AC）。
       - 長所: 断られた open の道をすべて（close も断られた場合を含めて）ふさぎます。sandbox で外で commit する今の使い方は変わりません。前の版の記録は今の判定のまま読めます。
       - 短所: 初回合意と完了承認の依頼の見出しの形が変わります（`<時刻>#<印>@<SHA>`）。見出しの形を確かめる既存の試験の期待を直します。
       - 試しの直しで、再現の試験はすべて通りました。既存の 58 件のうち落ちたのは、見出しの形の 5 件と、断られた open の試験 1 件だけです。
    2. open の commit が断られたら、記録を元に戻して依頼を開かない。
       - 短所: sandbox で commit が止まる環境では依頼を開けなくなります。記録を commit したあとで履歴を書き換えた場合は防げません。
    3. known-limits に書く（直さない）。
       - 1回の損失は、依頼者が見ていない AC や版で合意か承認が記録されることで、Brief の許せない失敗に当たります。known-limits に書ける条件（1回の損失が小さい）に合いません。
    
    ## AC（案 1）
    
    1. 人宛ての初回合意の依頼（`requests.md` の見出しに `#human-agreement`）を `pdh.py request open` で開いたときの commit が断られ（`commit できなかった` の知らせが出る）、`requests.md` を commit しないまま、`scope.md` か `product-brief.md` の変更を名前を挙げて commit したとき（例: `git commit -m <件名> -- <パス>`）、その依頼が開いたままなら `status` と `next` は「返事を待つ」を返さず `request cancel` で取り下げるよう `needs:` で言い、そのあと `request close` で返事を残しても `next` の1行目に `reason=answered` が出ず、新しい依頼を開くよう言う。`request close` の commit も断られ、残った記録をあとで別の commit で入れた場合も、`next` の1行目に `reason=answered` が出ない
    2. 人宛ての完了承認の依頼（`requests.md` の見出しに `#approval`）を開いたときの commit が断られ、`requests.md` を commit しないまま、そのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイル（例: 製品の `app.txt`）の変更を名前を挙げて commit したときも、開いたままなら `request cancel` を言い、`request close` のあとの `next` の1行目に `reason=answered` が出ず、新しい依頼を開くよう言う。`request close` の commit も断られ、残った記録をあとで別の commit で入れた場合も同じ
    3. 直し方: `request open` は、初回合意と完了承認の依頼（見出しの印が `#human-agreement` か `#approval`）だけ、見出しの時刻の欄の印のあとに、開いたときの HEAD を `@<完全な SHA>` で足す（見出しの時刻の欄は `<時刻>#<印>@<SHA>` になる）。`status` と `next` は、その SHA が HEAD の祖先なら、見出しを足した commit を探す前に、その SHA から比べて依頼が古いかを決める（close の commit が初めて見出しを入れた場合も同じ）。見出しに `@<SHA>` が無いとき（前の版が書いた記録）、その SHA が HEAD の祖先でないとき、その SHA の commit が clone に無いときは、今の判定（見出しを足した一番古い commit の親から比べる）のまま。ほかの印（`#question`・`#reread-limit`・`#stuck`）の見出しの形と、閉じたあとの変更を数える判定は変えない
    4. 開いたときの commit が断られない場合の判定（件名を保つ amend、件名を変える amend、件名の先頭に文字を足す commit hook、チケットの記録だけをまとめた amend、開いたあとに何も変えない場合）は変えない。`tests/gate/test_pdh_status.py` の名前が `test_stale_` で始まる試験、`test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit`・`test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit`・`test_approval_request_allows_ticket_records_amended_into_the_opening_commit` は、変えずに通る
    5. 期待を書き換える既存の試験は2種類に限る。1つは `test_agreement_request_uses_the_commit_saving_a_refused_open` で、断られた open のあと `scope.md` を変えた時点（記録を commit する前）から古い依頼として扱う期待にする。もう1つは見出しの印を確かめる所（部品の `assert_mark` と、`test_update_refuses_agreement_and_approval_requests_by_the_opening_reason` の `#<印> |` の照合）で、`#human-agreement` と `#approval` の印のあとには `@<完全な SHA>` が付き、ほかの印には付かないことを確かめる形にする
    6. `scripts/README.md` の、人間宛ての `open` が見出しの時刻に `#<語>` を残すと書いた箇条と、依頼を古いものとして扱う条件を書いた箇条（`開いた commit の親から比べて` を含む）を、開いたときの HEAD を `@<SHA>` で残してそこから比べることと、`@<SHA>` が無いか HEAD の祖先でないか clone に無いときの扱いに合わせて直す
    7. `tests/gate/test_pdh_status.py` に試験を足す。1つ目と2つ目の AC の場面（どちらも close も断られる場面を含む）の試験は、直す前の版（5aa77196）の `scripts/`・`checks/`・`skills/` を組にして置き、試験のファイルだけを閉じる版のものにした一時ディレクトリで落ちる。3つ目の AC の、`@<SHA>` を消した見出し、HEAD の祖先でない SHA、clone に無い SHA の3つの見出しでは、開いた commit に AC の変更をまとめて件名を変えて amend すると、今の判定で古い依頼になることを確かめる
    8. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_request.py`・`scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の中に収まる
    9. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 開いたあとにベースのブランチを取り込んだとき、ベースの変更も数えること。今の判定も同じで、このチケットでは変えません。
    - `#question`・`#reread-limit`・`#stuck` の依頼の見出し。
    - `scripts/README.md` の同じ箇条は、作業中のチケット 261217-072923-tidy-stale-duplicate-docs も直す範囲に入れています。先に閉じた方を取り込んでから直します。
    
    ## 確かめられなかった前提
    
    - 本物の sandbox で commit が断られた場面は試していません。pre-commit hook で断らせて代えました。
    - shallow clone で SHA が無い場面は、存在しない SHA に書き換えて代えました。
    
    ## PM が決まりで選んだこと
    
    - 推奨を案 1 にしました。Brief の許せない失敗（合意していない AC で作られる、承認していない変更を含む版で閉じられる）を防ぎ、今の sandbox の使い方を保つ案はこれだけです。
    - AC の読み手（ac-read-1）の指摘を受けて、AC を直しました。
      - AC 1・2: 名前を挙げた commit の場面に絞りました。
      - AC 3: 見出しの形の文を直し、clone に無い SHA の場合を足しました。
      - AC 5: 共通の部品 `assert_mark` の直し方を書きました。
      - AC 7: 初回合意で close も断られる場面と、3つの戻りの試験を足しました。
    - AC 7 の直す前の版は、main に入った issue 236 の直しの案内に合わせて、5aa77196 のファイルを組で置く形にしました。
    
    どれにしますか。
    1. 案 1 の AC で進める
    2. 案 2 で進める（AC を書き直して聞き直します）
    3. 直してほしいことがある（内容を書いてください）

## Q1 closed | human | 2026-12-17T09:42:38Z@86a3c7efc7b01f429f8b007e5f2812220434c76c | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 次の直し方と AC で進めてよいですか。known-limits に書く案は採れないと考えます（会話の番号は Q1380）
    Q1=1（会話の Q1380=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 1: 初回合意と完了承認の依頼だけ、open の見出しに開いたときの HEAD を @<SHA> で残し、HEAD の祖先ならそこから比べる。AC 1〜9 は依頼を開く直前の版 b388a23a のとおり。決まり: 依頼者の「バグチケは全部進めて」「全部進めて」。案 3 は1回の損失が known-limits の条件に合わない。案 2 は sandbox で commit が止まる環境で依頼を開けなくなり、範囲を狭めるのは依頼者の判断が要る。案 1 は前の版の記録を今の判定のまま読み、人と PM の手順は増えない）

## Q2 open | human | 2026-12-17T10:42:14Z#question | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 反例の読み手が、合意した AC 1・2 と AC 3 が食い違う場面を見つけました。AC を変えてよいですか（会話の番号は Q1381）
    Q2. PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 反例の読み手が、合意した AC 1・2 と AC 3 が食い違う場面を見つけました。AC を変えてよいですか（会話の番号は Q1381）
    
    ## 見つかったこと
    
    - 場面: 合意か承認の依頼の open の commit が断られたあと、PM が「開いたときの HEAD」そのものを `git commit --amend -m <件名> -- <パス>` で書き換えて、AC（`scope.md`）か製品（`app.txt`）を変える。
    - 結果: 見出しに残した SHA が HEAD の祖先から外れます。そのため AC 3 の「その SHA が HEAD の祖先でないときは今の判定のまま」に従って、変更を見落とします。初回合意も完了承認も、開いたままは「返事を待つ」、閉じたあとは返事を反映する番になりました（PM が同じ入口から打って確かめました）。
    - AC 1・2 は「名前を挙げて commit したとき」と書いていて、`--amend` 付きの commit も入ります。AC 3 の直し方どおりに作ると、AC 1・2 を満たせません。
    - 今の実装（候補 e8b9b867）は、この場面以外の AC をすべて満たしています。全体試験は main を取り込んだ 2d30b4e9 で終了値0でした。差分の読み手の指摘は 0 件です。
    
    ## 案
    
    1. AC を変える（推奨）。記録の SHA の commit が clone にあれば、HEAD の祖先でなくても、その SHA から比べる。
       - 試しの直し（1行）で、上の場面は初回合意も完了承認も古い依頼になりました。既存と足した試験 61 件で落ちたのは、AC 7 の「HEAD の祖先でない SHA」の subTest（祖先の条件を確かめる試験）だけです。
       - 長所: 断られた open のあとの書き換えを、amend も含めてすべて数えます。
       - 短所: 依頼を開いたあとにチケットの枝を main の上へ rebase すると、main の変更も数えて聞き直しになります（安全側）。PDH の手順は rebase ではなく merge で取り込むので、ふつうは起きません。
       - 変える AC（下の「案 1 で変える AC」）: AC 1・2 に amend の場面を書き足し、AC 3 の戻る条件から「HEAD の祖先でないとき」を外し、AC 7 の戻りの試験を「`@<SHA>` を消した見出し」と「clone に無い SHA」の2つにして、amend の場面の試験を足します。
    2. AC 3 を保ち、AC 1・2 から `--amend` の場面を外して別に起票する。
       - 長所: 今の実装のまま閉じられます。
       - 短所: amend の場面は、依頼者が見ていない AC か版で合意・承認が記録される失敗（Brief の許せない失敗）のまま残ります。範囲を狭めるので、依頼者の判断が要ります。
    
    ## 案 1 で変える AC（変える所だけ。ほかの AC 4〜6・8・9 は変えない）
    
    - AC 1 の「名前を挙げて commit したとき（例: `git commit -m <件名> -- <パス>`）」を「名前を挙げて commit したとき（例: `git commit -m <件名> -- <パス>`。開いたときの HEAD を `git commit --amend -m <件名> -- <パス>` で書き換えた場合も含む）」にする。
    - AC 2 の「名前を挙げて commit したときも」を「名前を挙げて commit したとき（開いたときの HEAD を `--amend` で書き換えた場合も含む）も」にする。
    - AC 3 の「`status` と `next` は、その SHA が HEAD の祖先なら、見出しを足した commit を探す前に、その SHA から比べて依頼が古いかを決める」を「`status` と `next` は、その SHA の commit が clone にあれば（HEAD の祖先でなくても）、見出しを足した commit を探す前に、その SHA から比べて依頼が古いかを決める」にする。「見出しに `@<SHA>` が無いとき（前の版が書いた記録）、その SHA が HEAD の祖先でないとき、その SHA の commit が clone に無いときは」を「見出しに `@<SHA>` が無いとき（前の版が書いた記録）と、その SHA の commit が clone に無いときは」にする。
    - AC 6 の「`@<SHA>` が無いか HEAD の祖先でないか clone に無いときの扱い」を「`@<SHA>` が無いか clone に無いときの扱い」にする。
    - AC 7 の「1つ目と2つ目の AC の場面（どちらも close も断られる場面を含む）」を「1つ目と2つ目の AC の場面（どちらも close も断られる場面と、開いたときの HEAD を `--amend` で書き換える場面を含む）」にする。「`@<SHA>` を消した見出し、HEAD の祖先でない SHA、clone に無い SHA の3つの見出しでは」を「`@<SHA>` を消した見出しと clone に無い SHA の2つの見出しでは」にする。
    
    どれにしますか。
    1. 案 1 で AC を変えて進める
    2. 案 2 で進める（AC 1・2 を狭め、amend の場面を別に起票する）
    3. 別の考えがある（内容を書いてください）

## Q2 closed | human | 2026-12-17T10:43:18Z@4a4b69eef1f7d9dee6cb663b72f3f26a14805a73 | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 反例の読み手が、合意した AC 1・2 と AC 3 が食い違う場面を見つけました。AC を変えてよいですか（会話の番号は Q1381）
    Q2=1（会話の Q1381=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 1: 記録の SHA の commit が clone にあれば、祖先でなくてもそこから比べる。AC 1・2 に amend の場面を書き足し、AC 3 の戻る条件から祖先でないときを外し、AC 6・7 を合わせる。決まり: 案 2 は amend の場面を Brief の許せない失敗のまま残して範囲を狭めるので依頼者の判断が要る。案 1 は安全側に倒れ、PDH の手順は merge なので増える手間は小さい）

## Q3 open | human | 2026-12-17T10:43:35Z#question | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: Q1381=1 のとおり書き直した AC（版 0d967377）で再合意してよいですか（会話の番号は Q1382）
    Q3. PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: Q1381=1 のとおり書き直した AC（版 0d967377）で再合意してよいですか（会話の番号は Q1382）
    
    ## 依頼者の言葉と前の答え（写したもの）
    
    - 「バグチケは全部進めて」「全部進めて」（監督が渡した依頼者の言葉）。
    - Q1380=1（監督の Claude が依頼者に代わって選んだ）: 案 1。初回合意と完了承認の依頼だけ、open の見出しに開いたときの HEAD を `@<SHA>` で残してそこから比べる。AC 1〜9 は版 b388a23a。
    - Q1381=1（監督の Claude が依頼者に代わって選んだ）: 記録の SHA の commit が clone にあれば、祖先でなくてもそこから比べる。AC 1・2 に amend の場面を書き足し、AC 3 の戻る条件から「祖先でないとき」を外し、AC 6・7 を合わせる。
    
    ## 前の版（b388a23a）からの差（PM が Q1381 の答えを文にしたもの）
    
    1. AC 1: 「（例: `git commit -m <件名> -- <パス>`）」を「（例: `git commit -m <件名> -- <パス>`。開いたときの HEAD を `git commit --amend -m <件名> -- <パス>` で書き換えた場合も含む）」にした。
    2. AC 2: 「名前を挙げて commit したときも」を「名前を挙げて commit したとき（開いたときの HEAD を `--amend` で書き換えた場合も含む）も」にした。
    3. AC 3: 「その SHA が HEAD の祖先なら」を「その SHA の commit が clone にあれば（HEAD の祖先でなくても）」にし、今の判定に戻る条件から「その SHA が HEAD の祖先でないとき」を外した。
    4. AC 6: 「`@<SHA>` が無いか HEAD の祖先でないか clone に無いときの扱い」を「`@<SHA>` が無いか clone に無いときの扱い」にした。
    5. AC 7: AC 1・2 の場面に「開いたときの HEAD を `--amend` で書き換える場面」を足し、戻りの試験を「`@<SHA>` を消した見出しと clone に無い SHA の2つ」にした（「HEAD の祖先でない SHA」を外した）。
    6. AC 4・5・8・9 は変えていない。
    
    ## 変える根拠と得失
    
    - 根拠: 反例の読み手（review-1、e8b9b867）が、断られた open のあとに開いたときの HEAD を `--amend` で書き換えると、記録の SHA が HEAD の祖先から外れて見落とす場面を見つけた。PM が初回合意と完了承認の両方で同じ入口から再現した。
    - 維持案（b388a23a の AC）: 今の実装のまま。amend の場面は AC 1・2 に反し、見ていない AC か版で合意・承認が記録される。
    - 変更案（この版）: amend の場面も古い依頼として扱う。開いたあとにチケットの枝を rebase すると main の変更も数えて聞き直しになる（安全側）。試しの直しで、既存と足した試験 61 件で落ちたのは祖先の条件を確かめる subTest だけだった。
    
    ## 書き直した AC の全文（版 0d96737747276ce9bde23862e84917804fcb3b1d）
    
    1. 人宛ての初回合意の依頼（`requests.md` の見出しに `#human-agreement`）を `pdh.py request open` で開いたときの commit が断られ（`commit できなかった` の知らせが出る）、`requests.md` を commit しないまま、`scope.md` か `product-brief.md` の変更を名前を挙げて commit したとき（例: `git commit -m <件名> -- <パス>`。開いたときの HEAD を `git commit --amend -m <件名> -- <パス>` で書き換えた場合も含む）、その依頼が開いたままなら `status` と `next` は「返事を待つ」を返さず `request cancel` で取り下げるよう `needs:` で言い、そのあと `request close` で返事を残しても `next` の1行目に `reason=answered` が出ず、新しい依頼を開くよう言う。`request close` の commit も断られ、残った記録をあとで別の commit で入れた場合も、`next` の1行目に `reason=answered` が出ない
    2. 人宛ての完了承認の依頼（`requests.md` の見出しに `#approval`）を開いたときの commit が断られ、`requests.md` を commit しないまま、そのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイル（例: 製品の `app.txt`）の変更を名前を挙げて commit したとき（開いたときの HEAD を `--amend` で書き換えた場合も含む）も、開いたままなら `request cancel` を言い、`request close` のあとの `next` の1行目に `reason=answered` が出ず、新しい依頼を開くよう言う。`request close` の commit も断られ、残った記録をあとで別の commit で入れた場合も同じ
    3. 直し方: `request open` は、初回合意と完了承認の依頼（見出しの印が `#human-agreement` か `#approval`）だけ、見出しの時刻の欄の印のあとに、開いたときの HEAD を `@<完全な SHA>` で足す（見出しの時刻の欄は `<時刻>#<印>@<SHA>` になる）。`status` と `next` は、その SHA の commit が clone にあれば（HEAD の祖先でなくても）、見出しを足した commit を探す前に、その SHA から比べて依頼が古いかを決める（close の commit が初めて見出しを入れた場合も同じ）。見出しに `@<SHA>` が無いとき（前の版が書いた記録）と、その SHA の commit が clone に無いときは、今の判定（見出しを足した一番古い commit の親から比べる）のまま。ほかの印（`#question`・`#reread-limit`・`#stuck`）の見出しの形と、閉じたあとの変更を数える判定は変えない
    4. 開いたときの commit が断られない場合の判定（件名を保つ amend、件名を変える amend、件名の先頭に文字を足す commit hook、チケットの記録だけをまとめた amend、開いたあとに何も変えない場合）は変えない。`tests/gate/test_pdh_status.py` の名前が `test_stale_` で始まる試験、`test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit`・`test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit`・`test_approval_request_allows_ticket_records_amended_into_the_opening_commit` は、変えずに通る
    5. 期待を書き換える既存の試験は2種類に限る。1つは `test_agreement_request_uses_the_commit_saving_a_refused_open` で、断られた open のあと `scope.md` を変えた時点（記録を commit する前）から古い依頼として扱う期待にする。もう1つは見出しの印を確かめる所（部品の `assert_mark` と、`test_update_refuses_agreement_and_approval_requests_by_the_opening_reason` の `#<印> |` の照合）で、`#human-agreement` と `#approval` の印のあとには `@<完全な SHA>` が付き、ほかの印には付かないことを確かめる形にする
    6. `scripts/README.md` の、人間宛ての `open` が見出しの時刻に `#<語>` を残すと書いた箇条と、依頼を古いものとして扱う条件を書いた箇条（`開いた commit の親から比べて` を含む）を、開いたときの HEAD を `@<SHA>` で残してそこから比べることと、`@<SHA>` が無いか clone に無いときの扱いに合わせて直す
    7. `tests/gate/test_pdh_status.py` に試験を足す。1つ目と2つ目の AC の場面（どちらも close も断られる場面と、開いたときの HEAD を `--amend` で書き換える場面を含む）の試験は、直す前の版（5aa77196）の `scripts/`・`checks/`・`skills/` を組にして置き、試験のファイルだけを閉じる版のものにした一時ディレクトリで落ちる。3つ目の AC の、`@<SHA>` を消した見出しと clone に無い SHA の2つの見出しでは、開いた commit に AC の変更をまとめて件名を変えて amend すると、今の判定で古い依頼になることを確かめる
    8. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_request.py`・`scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の中に収まる
    9. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと（前と同じ）
    
    - 開いたあとにベースのブランチを取り込んだときにベースの変更も数えること（今の判定も同じ）。
    - `#question`・`#reread-limit`・`#stuck` の依頼の見出し。
    
    この版 0d967377 の AC で再合意してよいですか。
    1. 再合意する（この AC で進める）
    2. 直してほしいことがある（内容を書いてください）

## Q3 closed | human | 2026-12-17T10:44:05Z@dbae9be34054f4d482d074f4cc00741c4fe3e331 | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: Q1381=1 のとおり書き直した AC（版 0d967377）で再合意してよいですか（会話の番号は Q1382）
    Q3=1（会話の Q1382=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。書き直した AC の版 0d967377 で再合意。監督が b388a23a から 0d967377 の scope.md の差が AC 1・2 の amend の場面、AC 3 の clone にあれば祖先でなくてもと戻る条件、AC 6・7 の合わせだけで、Brief が変わっていないことを確かめた）

## Q4 open | human | 2026-12-17T12:01:52Z#approval | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 対象の版 da105c0ecb27afa7aa3ace2db18d5c6724cf2168 で、このチケットを閉じてよいですか（会話の番号は Q1383）
    Q4. PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 対象の版 da105c0ecb27afa7aa3ace2db18d5c6724cf2168 で、このチケットを閉じてよいですか（会話の番号は Q1383）
    
    ## このチケットで達成したこと
    
    - 対象: PDH を使う依頼者と PM。PM が初回合意か完了承認の依頼を `pdh.py request open` で開いたときの commit が断られた場面（sandbox が commit を止めた、製品の pre-commit hook が落ちた）。
    - できるようになったこと: その後に PM が AC（`scope.md`・`product-brief.md`）や製品を、記録より先に名前を挙げて commit しても、PDH は依頼を古いと判定します。開いたときの HEAD を `git commit --amend` で書き換えた場合と、close の commit も断られた場合も同じです。開いているあいだは `status` と `next` が `request cancel <番号>` を案内し、閉じたあとは返事を反映せず新しい依頼を案内します。依頼者が見ていない AC や版への返事として合意・承認が記録されることはなくなります。
    - 直し方:
      - `request open` は、初回合意と完了承認の依頼の見出しの時刻の欄に、開いたときの HEAD を `@<完全な SHA>` で足します。形は `<時刻>#<印>@<SHA>` です。
      - `status` と `next` は、その SHA の commit が clone にあれば（HEAD の祖先でなくても）、そこから比べます。
      - `@<SHA>` が無い見出し（前の版が書いた記録）と、clone に無い SHA は、今までの判定に戻ります。
      - ほかの印（`#question`・`#reread-limit`・`#stuck`）の見出しの形と、閉じたあとの変更を数える判定は変えていません。
    - 変えたファイル（`tickets/` の外）: `scripts/pdh_request.py`・`scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の4つ。
    - 途中で AC を変えました。反例の読み手が amend の場面の見落としを見つけ、Q1381=1 と Q1382=1 で書き直した版 0d967377 に再合意しました（どちらも監督の Claude が依頼者に代わって選んだもの）。
    - DB の変更、外部に公開している API の非互換の変更はありません。
    - このチケットで起票した issue はありません。
    
    ## 利用者が確かめる方法
    
    - 試験で確かめる（手元で再現しにくいため）: 配布元の worktree で `tools/test-shared-gate.sh` と同じ並べ方の一時ディレクトリを作り、claude と codex の CLI を PATH から外して次を回します。
      - `RequestTest.test_refused_agreement_open_counts_scope_committed_before_saving_the_request`
      - `RequestTest.test_refused_approval_open_counts_product_committed_before_saving_the_request`
      - `RequestTest.test_agreement_request_falls_back_when_opening_sha_is_unavailable`
    - 開始条件: open の commit は Git の pre-commit hook（`exit 1`）で断らせ、`commit できなかった` の知らせが出て HEAD が動かないことを確かめてから、hook を戻して AC か `app.txt` を commit します（普通の commit と `--amend`）。
    - 成功の目印: 開いたままなら `status` と `next` の `needs:` に `request cancel Q1` が出ます。閉じたあとの `next` の1行目は `reason=answered` になりません。
    - 結果:
      - 対象の版の組では3つとも通りました。
      - 直す前の版（5aa77196 の `scripts/`・`checks/`・`skills/`）の組では、初回合意で 12、完了承認で 8 の subTest が落ちました。
      - 祖先を条件にしていた途中の版（e8b9b867）の組では、amend の 6 と 4 だけが落ちました。
    - 全体試験: cf92c577（main 21fd0f06 を取り込んだ版。製品は対象の版と同じ）で `bash scripts/test-all.sh` が終了値0でした（shared gate 408 件、skip 0）。記録は `suite-pass` にあります。
    - 読み手: 反例の読み手の反例（amend）は、今の版で通り、e8b9b867 では落ちます。修正の差分の読み手 review-3 の指摘はありません。
    
    ## 未確認の条件と懸念
    
    - 実際の sandbox による commit の拒否では確かめていません。試験は pre-commit hook で拒否を作りました。どちらも `git commit` が終了値0以外で終わる点は同じと見ています。
    - 見立て（確かめていません）: amend で到達できなくなった、開いたときの commit は、のちに `git gc` で消えることがあります。そうなると「clone に無い」扱いになり、今までの判定（見出しを足した最も古い commit の親から比べる）に戻ります。その場合、amend の場面をまた見落としえます。
      - 影響: open が断られ、開いたときの HEAD を amend で書き換え、その commit が gc で消えたあとに `status`・`next` を打った場合だけです。
      - 回避策: 依頼を開いたあとは amend せず、新しい commit を作ります。
      - 再調査の条件: 依頼を開いてから返事までのあいだに gc が走る使い方が見つかったとき。
    - 依頼を開いたあとに枝を rebase すると、記録の SHA から main の変更も数え、古い依頼として聞き直しになります。安全側に倒れる動きで、PDH の手順は merge です。
    - 全体試験の `AC5 旧版比較 16 件` の SKIP（この環境の ps が `-o sid=` を受け付けない）は、main と同じです。
    
    1. 閉じてよい
    2. 直してほしい点がある（内容を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `da105c0ecb27afa7aa3ace2db18d5c6724cf2168`。初回合意の版 `b388a23a4f06b1991a0dc4763fd2a2b40e37e070`。再合意で改訂した版 `0d96737747276ce9bde23862e84917804fcb3b1d`。
    - 全体試験を通した版（`suite-pass`）`30a5abce73b0d9c9377bc2ad15351936b229a67b`。その版から候補版までに変わったファイルは `tickets/261217-092330-refused-open-counts-later-changes/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-17T12:04:26Z@fcff3f54d5def9d06396c5f5db31010097703ab7 | PDH（配布元。チケット 261217-092330-refused-open-counts-later-changes、GitHub issue 249）: 対象の版 da105c0ecb27afa7aa3ace2db18d5c6724cf2168 で、このチケットを閉じてよいですか（会話の番号は Q1383）
    Q4=1（会話の Q1383=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。根拠は依頼者の「バグチケは全部進めて」。対象の版 da105c0ecb27afa7aa3ace2db18d5c6724cf2168 で閉じてよい。監督が tickets の外の差分が4ファイル、merge-tree が clean、再合意の版から scope.md と Brief が同じ、suite-pass から tickets の外の差分が無いこと、足した3つの試験が対象の版の scripts で通り 21fd0f06 の scripts で落ちること、承認の依頼に git gc の見立てがあることを確かめた）

