## Q1 open | human | 2026-12-08T17:01:03Z#human-agreement | PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、完了条件（AC）に合意してください。
    PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、完了条件（AC）に合意してください。
    
    ## 何が起きていて、なぜ今あなたの返事が要るか
    
    PM が AC の初回合意を `pdh.py request open` で聞き、返事を `pdh.py request close` で記録したあと、`first-agreement` の行を書く前にチケットの `ticket.md` を書き換えて commit すると、`pdh.py status` と `pdh.py next` は「合意をもう一度聞く番」に戻ります。案内どおりに進めた PM は同じ合意を聞き直し、あなたは同じ AC にもう一度答え、実装はその返事を待つことになります。完了承認の番で同じことが起きる件は GitHub issue 165 で直しました（main 3ec363a）。今回は初回合意の番を直します。
    
    PM は今のコード（main d71328d）を読み、使い捨ての repo で再現しました。`ticket.md` のほかに、`checklist.md` を書き換えて commit したときも、commit せずに作業ツリーに置いたときも、同じく聞き直す番に戻ります。直す形（どのファイルの変更なら聞き直さないか）はまだ決まっていないので、この AC への合意で決めてください。
    
    ## あなたがすでに言葉で決めた向き（出典つき）
    
    - 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373 の答え）。
    - 「simpleにするのは行数とかの話じゃないよ」。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない（あなたの決まり）。
    - pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる（あなたの決まり）。
    - 「coding botは触らなくていい」。`github-bot/` は変えません（あなたの決まり）。
    
    GitHub issue 171 の本文は監督が書いたもので、あなたの言葉ではありません。issue の本文は「合意を求めた AC（`scope.md`）が変わっていなければ、合意を聞き直させないはず」と書いています。
    
    ## PM が解釈して足した部分
    
    - 保証すること: 返事を記録したあと「返事を記録に反映する番」（`waiting=agent`）のままにするのは、合意の依頼の材料（Brief、`scope.md`、known-limits、製品）が変わっていないときだけ。変えてよいのは、材料に入らないチケットの記録（`ticket.md`・`checklist.md`）と、返事と合意を書く `requests.md`・`progress.md` だけ。完了承認の番（GitHub issue 165）と同じ4つのファイルなので、返事を反映する番の決まりが2つの番で1つになります。
    - `checklist.md` も許すのは、`skills/pdh/SKILL.md` 53 行が「チケットの作業中に頼まれたことは、着手の前に `checklist.md` へ1依頼1行で足す」と決めているからです。合意の返事に別の頼みごとが入っていれば、PM は `first-agreement` の行の前に `checklist.md` を書き換えます。
    - `checklist.md` と `ticket.md` は合意の依頼の材料に入っておらず（人に見せた依頼の本文は `requests.md` にそのまま残ります）、合意のあともゲートは Brief と `scope.md` だけを合意の版と比べます。そのため、許しても「合意していない AC で作られる」危険は増えません。
    - 直し方の見込み: `scripts/pdh_status.py` の `settled` が完了承認の番だけで許している `checklist.md`・`ticket.md` を、初回合意の番でも許す。`scripts/README.md` の説明と試験を合わせて直します。`stuck` の番は変えません。
    
    ## 誰が何をできるようになるか
    
    初回合意の依頼に答えたあなたが、同じ合意をもう一度聞かれずに済みます。返事のあと PM が `ticket.md` や `checklist.md` を書き換えて commit しても、PM は返事を `first-agreement` の行に写して `./ticket.sh start` へ進めます。Brief・`scope.md`・known-limits・製品が変わったときは、今までどおり聞き直されます。
    
    ## AC の全文（tickets/261208-165014-agreement-answer-then-ticket-edit/scope.md）
    
    - 初回合意の番で `pdh.py request open` が開いた人宛ての依頼への返事を `pdh.py request close` で記録したあと、人宛ての依頼を新しく開かずに、`first-agreement` の行を書く前に、返事を記録したあとに変わったファイル（git が追跡しているファイルの、commit していない作業ツリーと index の変更を含む。追跡していない新しいファイルは数えない）がそのチケットの `ticket.md`・`checklist.md`・`requests.md`・`progress.md` だけで、`pdh.py status` と `pdh.py next` が初回合意の記録を待つ番（1行目の `step=PDH-agree-scope` と、`missing:` の `初回合意の記録が無い`）を返すときは、どちらも1行目に `waiting=agent` を返し、`missing:` でその返事を記録に反映していないと知らせる（`ticket.md` か `checklist.md` を書き換えて commit したあとも、合意を聞き直させない）
    - 同じ返事を記録したあと、人宛ての依頼を新しく開かずに、`tickets/` の外のファイル（`product-brief.md` と known-limits の文書を含む）か、そのチケットの `scope.md` が1つでも変わっていて（git が追跡しているファイルの、commit していない作業ツリーと index の変更を含む。追跡していない新しいファイルは数えない）、`pdh.py status` と `pdh.py next` が初回合意の記録を待つ番（1行目の `step=PDH-agree-scope` と、`missing:` の `初回合意の記録が無い`）を返すときは、直す前と同じく、どちらも1行目に `waiting=human` を返し、`needs:` で `pdh.py request open` で番号を取って聞くよう案内する
    - 1つ目の場面で `ticket.md` か `checklist.md` を書き換えて commit したあとに、`progress.md` に `first-agreement` の行（合意の依頼を開く前の HEAD の完全な commit SHA と人の返事）を書いて commit すると、`./ticket.sh start` の前のチケットでは、`pdh.py status` と `pdh.py next` はどちらも1行目に `waiting=agent` と `next=./ticket.sh start <チケットの名前>` を返す
    
    ## 今回やらないこと
    
    - 完了承認の番（GitHub issue 165 で直した）と `stuck` の番の判定は変えません。
    - 返事のあとに人宛ての別の依頼を開いて、取り下げたり閉じたりした場面は直しません。完了承認の番と同じ動きで、GitHub issue 174 に起票済みです。AC は「人宛ての依頼を新しく開かずに」の場面で書いています。
    - 下の「起票の候補」の2つは直しません。
    - `github-bot/` は変えません。
    
    ## 確かめられなかった前提
    
    なし。3つの AC の前提は、main d71328d の scripts を写した使い捨ての repo で、start の前のチケットを作って確かめました（`progress.md` の `ac-check` の行）。AC1 は今は満たしておらず（`waiting=human` に戻る）、AC2・AC3 は今も満たしています。
    
    ## PM が決まりで選んだこと
    
    - 合意の前の `next --alternatives` は回しません。`status`・`next` の出力の形と終了コードの意味は変えず、DB のスキーマや外部が使う API・CLI の契約の変更に当たらないためです。
    - 会話を引き継がない AC の読み手（ac-read-1）の指摘を、次のように扱いました（`progress.md` の `ac-read` の行）。
      - 追跡していない新しいファイルを「commit していない変更」に数えるかが決まっていなかった: AC1・AC2 を書き直し、git が追跡しているファイルの変更だけを数えると書きました。今のコードも追跡していないファイルを数えません（使い捨ての repo で確かめました）。
      - start 済みのチケットで合意する場面: 同じく聞き直す番に戻り、AC1 はこの場面も覆います。`first-agreement` を書いたあとは今も正しく `PDH-plan-tests` へ進むので、記録はしません。
      - 同じチケットのほかのファイル（`tests/coverage.tsv`、`evidence.md`、`workers.json` など）、GitHub の bot、返事が変更の求めだった場面: AC に入れません。合意の前にこれらを書く手順は無く、bot も同じ scripts を通り、変更の求めのときの案内は直す前から同じだからです。
    - 起票の候補（今の版でもおかしく動くバグ。PM は GitHub に書かない決まりなので、まだ起票しておらず、監督に報告します）:
      1. 返事を記録したあと `first-agreement` の行の前に、ほかのチケットのファイルが変わると（返事のあとに別のバグを `./ticket.sh new` で起票したとき、並行しているほかの PM が main に commit したとき）、今回の issue と同じく合意を聞き直す番に戻ります。この issue の起きること（`ticket.md`）を直すのに要らないので、AC に入れていません。
      2. `progress.md` は返事を記録する所なので許しており、人に見せた `ac-check`・`ac-read` の行を返事のあとに書き換えても聞き直しません（直す前の版から同じ）。
    
    ## 選んでほしいこと
    
    Q1=1 (推奨) この AC で進める。初回合意の番でも、完了承認の番と同じく `ticket.md` と `checklist.md` の変更を許す。
      - 得るもの: 合意の返事に別の頼みごとがあって、PM が SKILL.md のとおり `checklist.md` に足したときも、聞き直しません（Brief の費用の行「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」）。返事を反映する番の決まりが2つの番で同じになり、PDH の決まりが1つ減ります（あなたの決まり「pdh を simple にする」）。
      - 失うもの: issue の起きること（`ticket.md`）より1ファイル広く許します。ただし `checklist.md` は合意の材料に入らないので、Brief の許せない失敗「合意していない AC で作られる」に触れません。コードの量は 2 と同じです。
    
    Q1=2 AC1 と AC3 から `checklist.md` を外し、`ticket.md` だけを許す形で進める。
      - 得るもの: issue の起きることだけを直す、いちばん狭い変更になります。
      - 失うもの: 返事のあとに `checklist.md` を書き換えて commit すると、今までどおり合意を聞き直します（別の issue として残ります）。初回合意と完了承認で、許すファイルが違う決まりになります。
    
    Q1=3 ほかの変更を求める（直してほしい所を書いてください）。
    
    返し方: `Q1=1` のように番号で返してください。1 なら、PM はその返事を `first-agreement` の行に記録して `./ticket.sh start` し、実装に入ります。2 か 3 なら、AC を直して、直した AC への合意をもう一度聞きます（合意の材料の `scope.md` が変わるので、この番号の返事では記録しません）。

## Q1 closed | human | 2026-12-08T17:03:23Z@67d8fefe41bc48386f769bd268d64290ad4b64c0 | PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、完了条件（AC）に合意してください。
    Q550=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり:
    - 依頼者は会話の Q373 で、条件に当たると起きるバグを直すと決めた。
    - SKILL.md の『チケットの作業中に頼まれたことは、着手の前に checklist.md へ足す』により、合意の返事に別の頼みごとがあれば PM は checklist.md を書く。そのたびに合意を聞き直すのは、issue 171 の起きることと同じ形の損失で、Brief の費用の行（人が答えるのは AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ）に反する。
    - checklist.md と ticket.md は合意の材料ではない。ゲートが合意の版と比べるのは Brief と scope.md で、依頼の本文は requests.md に残る。なので、許しても落とす約束は無い。
    - 1 は完了承認の番と同じ4ファイルにそろえる形で、2 は番ごとに許すファイルを分ける条件が要り、コードが増える（依頼者の目的『pdh を simple にする』と、Brief の許せない失敗『AC に要る以上のコード』）。

