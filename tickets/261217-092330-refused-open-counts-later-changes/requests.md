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

