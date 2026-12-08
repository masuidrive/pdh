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

## Q2 open | human | 2026-12-08T17:30:54Z#question | PDH（GitHub issue 171）: AC1・AC2 の場面を「その依頼より後の番号の人宛ての依頼が無いとき」に狭める再合意を選んでください。
    PDH（GitHub issue 171）: AC1・AC2 の場面を「その依頼より後の番号の人宛ての依頼が無いとき」に狭める再合意を選んでください。
    
    ## 何が起きたか
    
    初回合意（記録の Q1、会話の Q550=1）のあと、直しを実装しました（`scripts/pdh_status.py` の `settled` で、初回合意の番でも `ticket.md` と `checklist.md` の変更を許す）。AC の試験は3つとも通り、差分の読み手の指摘はありません。
    
    会話を引き継がない反例の読み手が、AC1 の文に反する場面を見つけました。PM はこの版と直す前の版（初回合意の版 96f6fe8）の scripts の両方で、次のように再現しました。
    
    1. 初回合意の番で、合意の依頼 Q1 と別の問い Q2 を開く（どちらも合意の番の依頼として記録される）。
    2. Q2 の返事を閉じる。
    3. チケットのメモのファイル（`note.md`）を commit する。
    4. Q1（合意）の返事を閉じる。
    5. `ticket.md` を commit する。
    
    Q1 を閉じたあとに変わったのは `requests.md`・`progress.md`・`ticket.md` だけで、Q1 のあとに人宛ての依頼は開いていません。今の AC1 の文では `waiting=agent` になるはずですが、`status` と `next` は `waiting=human` を返し、合意を聞き直すよう案内しました。5 を除いても同じです。
    
    原因は、`human_turn` が閉じた人宛ての依頼のうち番号の最も大きいもの（ここでは Q2）で番を決め、Q2 を閉じた時からの変更を比べることです（3 の `note.md` が数えられる）。直す前の版でも同じ動きで、今回の変更で起きたものではありません。完了承認の番の GitHub issue 174 や、known-limits にある「後の番号を取り下げると人の番に戻る」行と同じ仕組みです。
    
    ## あなたがすでに言葉で決めた向き（出典つき）
    
    - 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373 の答え）。
    - AC の合意（Q550=1）は監督の Claude が依頼者に代わって選びました（依頼者の答えではありません）。
    
    ## PM が解釈して足した部分
    
    - PM 共通の決まりで、読み手の指摘が直す前の版でも同じ動きなら、このチケットではコードを直さず、起票の候補にします。一方で、known-limits の行で AC の約束を打ち消すこともしません。そのため、AC の文をコードが見分ける範囲にそろえる再合意を聞きます。
    - 「その依頼より後の番号の人宛ての依頼が無く」は、今の「人宛ての依頼を新しく開かずに」（返事のあとに開いた依頼）に加え、返事の前に開いた後の番号の依頼も除きます。コードは番号の最も大きい人宛ての依頼で番を決めるので、この範囲と同じになります。issue 171 の場面（合意の依頼を1つだけ開き、返事のあとに `ticket.md` を commit する）は、どちらの文でも直ったままです。
    
    ## 変える AC の行（scope.md）
    
    AC1:
    ```
    - 初回合意の番で …返事を `pdh.py request close` で記録したあと、人宛ての依頼を新しく開かずに、`first-agreement` の行を書く前に、…
    + 初回合意の番で …返事を `pdh.py request close` で記録したあと、その依頼より後の番号の人宛ての依頼が無く、`first-agreement` の行を書く前に、…
    ```
    AC2:
    ```
    - 同じ返事を記録したあと、人宛ての依頼を新しく開かずに、`tickets/` の外のファイル…
    + 同じ返事を記録したあと、その依頼より後の番号の人宛ての依頼が無く、`tickets/` の外のファイル…
    ```
    ほかの文字は変えません。AC3 は「1つ目の場面」を引くので、文は変えません。
    
    ## 選んでほしいこと
    
    Q2=1 (推奨) 変更する。AC1・AC2 の「人宛ての依頼を新しく開かずに」を「その依頼より後の番号の人宛ての依頼が無く」にし、コードは今のまま。
      - 得るもの: AC の範囲がコードの見分ける範囲と同じになり、合意した AC を満たして閉じられます（Brief の許せない失敗「満たしていない AC があるのに完了と言われる」を避ける）。issue 171 の場面は直ったままです。コードは増えません。
      - 失うもの: 合意の番に人宛ての依頼を2つ以上開き、後の番号を先に閉じた場面は、直す前と同じ動きのままです（合意を聞き直すか、後の番号の返事を合意の返事として挙げる）。PM は監督に起票の候補として報告します。
    
    Q2=2 維持する。AC はそのままにして、コードを直す（番を決める依頼を番号の順ではなく、合意の依頼から選ぶようにする）。
      - 得るもの: 2つ開いた場面も聞き直しません。
      - 失うもの: 番を決める依頼の選び方を変えることになり、取り下げの扱い（known-limits の行）や GitHub issue 174 と同じ仕組みに触れます。issue 171 の範囲を超え、AC に要る以上のコードと時間がかかります（Brief の許せない失敗と費用の行）。
    
    返し方: `Q2=1` のように番号で返してください。1 なら、PM は AC の2行を直し、`ac-check` の行と再合意の記録を書いて、証拠と全体試験に進みます。2 なら、実装に戻ってコードを直します。

## Q2 closed | human | 2026-12-08T17:32:35Z@f47f07dac3003d16d705bcd7d9c1bca8d6fe6c3b | PDH（GitHub issue 171）: AC1・AC2 の場面を「その依頼より後の番号の人宛ての依頼が無いとき」に狭める再合意を選んでください。
    Q551=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 反例の場面は直す前の版 96f6fe8 と同じ動きで、今回の変更で壊したものではないので、PM 共通の決まりの読み手の指摘の扱い (1) により、このチケットでは直さない。known-limits の行で AC の約束を打ち消さない決まりがあるので、AC の文をコードが見分ける範囲にそろえる。Brief の費用の行（今のチケットで直すのは満たしていない AC と壊したものだけ）と、許せない失敗（AC に要る以上のコード）により、2 は採らない。issue 171 の起きること（依頼1つで、返事のあとに ticket.md を commit すると聞き直す）は直ったままである。狭める約束は、Q550=1 で監督が選んだこのチケットの AC にだけあり、製品がこれまで持っていた約束ではない。GitHub #165 の Q501 と同じ扱い。PM が挙げた、Q2・Q1 の順に閉じてから ticket.md を commit した場面で動きが変わることは、直す前から ticket.md を commit しない場面で同じ動き（Q2 の返事を挙げる）があり、新しい種類の動きではない。この仕組みは GitHub #174 にコメントで足した。

## Q3 open | human | 2026-12-08T18:31:28Z#approval | PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、commit 0a57261 を完了としてよいか判断してください。
    PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、commit 0a57261 を完了としてよいか判断してください。
    
    **このチケットで達成したこと**
    
    - 対象: PDH で AC の初回合意を `pdh.py request open` で聞き、人の返事を `pdh.py request close` で記録した PM（agent）と、その合意に答えた人。
    - 場面: 返事を記録したあと `first-agreement` の行を書く前に、そのチケットの `ticket.md` か `checklist.md` を書き換えたとき。commit したときも、commit せずに作業ツリーか index に置いたときも含みます。`./ticket.sh start` の前のチケットでも、start 済みのチケットでも同じです。合意の依頼より後の番号の人宛ての依頼が無いときに限ります。
    - できるようになったこと: `status` と `next` は1行目に `step=PDH-agree-scope waiting=agent` を返し、`missing:` で「人の返事（Q1: …）を記録に反映していない。初回合意の記録が無い」と知らせます。PM は合意を聞き直さずに `first-agreement` の行を書き、`./ticket.sh start` へ進めます。前は `waiting=human next=ask-human` に戻り、合意を新しい番号で聞き直すよう案内していました。
    - 変わらないもの: 返事のあとに `product-brief.md`、known-limits の文書、製品のファイル（`tickets/` の外）、そのチケットの `scope.md` のどれかが変わったときは、前と同じく `waiting=human` を返し、`request open` で聞き直すよう案内します。完了承認の番と `stuck` の番の判定は変えていません。
    
    **変えたこと**（main からの差分。製品のファイルは3つ）
    
    - `scripts/pdh_status.py` の `settled`: 返事のあとに変わってよいファイルに、初回合意の番（`human-agreement`）でも `checklist.md` と `ticket.md` を足しました（前は完了承認の番だけ）。
    - `scripts/README.md` の `open` の段落: 「完了承認の番では」を「初回合意と完了承認の番では」にしました。
    - `tests/gate/test_pdh_status.py` の RequestTest: AC ごとに1つ、計3つの試験を足しました。
    
    **利用者が確かめる方法**
    
    - 試験を回し直すとき: 配布元の worktree で、チケットの `tests/gate-junit.sh` に JUnit の出力先と、`tests/coverage.tsv` の auto の試験の名前（`test_pdh_status.RequestTest.test_first_agreement_…` の形）を渡します。この版の `scripts/` で回り、通れば成功です。`GATE_SCRIPTS_REVISION=96f6fe8aeb9852c0b9ddc6e7cb5b48eab1698560` を付けると、`scripts/` を初回合意の版にして同じ試験を回します。AC1 の試験が落ちれば、直す前の動きが再現しています。
    - 手で試すとき: PDH を入れた使い捨ての repo で、start の前のチケットに `scope.md`、`ac-check` と `ac-read` の行を commit します。`pdh.py request open` で合意を聞き（1行目に `for=human-agreement`）、`pdh.py request close Q1` で返事を記録したあと、`ticket.md` に1行足して commit し、`pdh.py status` を打ちます。1行目が `waiting=agent` なら直っています。直す前は `waiting=human` です。
    
    **AC ごとの確かめ**（`evidence.md` の AC の行。確かめた版は main 514bdfe を merge した 034c0a9。そのあとの commit はチケットの記録だけ）
    
    - AC1: 確かめた。
      - 返事のあとの次の7つの場面で、`status` と `next` はどちらも1行目に `step=PDH-agree-scope` と `waiting=agent` を返しました。`missing:` は「人の返事（Q1: Q1=1 進めてよい）を記録に反映していない。初回合意の記録が無い」で始まりました。
        - `ticket.md` を commit した。
        - `checklist.md` を commit した。
        - その両方を commit した。
        - `ticket.md` を作業ツリーに置いた。
        - `ticket.md` を index に載せた。
        - start 済みのチケットで `ticket.md` を commit した。
        - 追跡していないファイルを置いた。
      - 初回合意の版 96f6fe8 の scripts では、追跡していないファイルの場面を除く6つで `waiting=human` に戻り、試験が落ちます（12 の subTest）。
      - 返事のあとに `requests.md`・`progress.md` だけが変わる前からの場面も、初回合意と完了承認の両方で agent の番のままです。
    - AC2: 確かめた。
      - 次の8つの場面で、`status` と `next` はどちらも1行目に `waiting=human` を返し、`needs:` に `request open` で番号を取る案内を出しました。
        - `product-brief.md` を commit した。
        - `docs/known-limits.md` を commit した。
        - 製品のファイル（`app.txt`）を commit した。
        - `scope.md` を commit した（AC の行を変えずに空行を足す）。
        - `ticket.md` と `product-brief.md` を同じ commit で変えた。
        - `product-brief.md` を index に載せた。
        - `tickets/` の外の新しいファイルを index に載せた。
        - `scope.md` を作業ツリーに置いた。
      - 初回合意の版でも同じ結果です。
    - AC3: 確かめた。返事のあと `ticket.md` か `checklist.md` を commit してから、合意の依頼を開く前の HEAD の完全な SHA で `first-agreement` の行を書いて commit すると、`status` と `next` は1行目に `waiting=agent` と `next=./ticket.sh start <名前>` を返しました。初回合意の版でも同じです。
    - 前からある試験も、この版で通りました。完了承認の番の3つ、取り下げの2つ、返事の反映の2つ、`stuck` の1つです。
    
    **レビューの指摘と扱い**
    
    - 反例の読み手（review-1）の指摘: 初回合意の番に人宛ての依頼を2つ開き、後の番号（Q2）を先に閉じてから合意の依頼（Q1）を閉じると、AC1 の場面なのに `waiting=human` に戻ります。
      - PM が試すと、初回合意の版でも同じ動きでした。番は、番号の最も大きい人宛ての依頼で決まるためです。
      - 再合意（会話の Q551=1）で AC1・AC2 を「その依頼より後の番号の人宛ての依頼が無く」の場面に狭め、判定を `ok`（AC の外）にしました。コードは直していません。
      - main を merge したあとも、この版と初回合意の版の両方で試し直し、同じ結果でした。
    - 差分の読み手（review-2）: 指摘なし。
    
    **全体試験**
    
    `next` が a53caff（main 514bdfe を merge したあと）で起こした `scripts/test-all.sh` が exit 0 で終わり、`suite-pass` に記録しました。a53caff と候補版で、製品のファイルは同じです。
    
    **依頼者が決めた向きと、issue の本文**
    
    - 依頼者が言葉で決めたこと:
      - 会話の Q373 への答え「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。
      - 依頼者の決まり「レビューは製品の範囲を広げない」「レビューはあくまでコードレビュー」「simpleにするのは行数とかの話じゃないよ」「coding botは触らなくていい」。
    - 監督の Claude が依頼者に代わって選んだもの（依頼者の答えではない）: AC の合意（Q550=1）と、AC を狭める再合意（Q551=1）。
    - GitHub issue 171 の本文は監督が書いたもので、依頼者の言葉ではありません。
    
    **承認の前に伝えること**
    
    - 直す前と同じ動きのまま残る場面:
      - 返事のあとに `progress.md` の `ac-check`・`ac-read` の行を書き換えても、聞き直しません。`progress.md` は返事を記録する所なので、変更を許しています（GitHub issue 177）。
      - 返事のあとに、ほかのチケットのファイルが変わると聞き直します。返事のあとに別のバグをチケットに起票したときや、ほかの PM の commit を取り込んだときです（GitHub issue 176）。
      - 合意の番に人宛ての依頼を2つ以上開き、後の番号を先に閉じた場面です。再合意で AC の外にしました（GitHub issue 174 にコメントで足した）。
    - 確かめていないこと: GitHub の bot で動かすことです（`github-bot/` は変えていません）。bot も同じ `scripts/` の `request` と `status` を通ります。
    - このチケットで起票した issue: GitHub issue 176・177 です（PM が候補を報告し、監督が起票した）。反例の場面は GitHub issue 174 にコメントで足しました。
    - main とのぶつかり: この依頼を開く前に `git merge-tree --write-tree main HEAD` を回し、今の main（1a5c208）とぶつからないことを確かめました。main 514bdfe はこの branch に merge 済みです。そのあと main に入った commit は `tools/check-links.py`・`tests/test_check_links.py`・`pdh/` の入れ替えだけで、このチケットが変えたファイルには触れていません。
    - DB の変更: ありません。
    - close と、この repo の `pdh/` の入れ替えは、監督から close の番と手順が届いてから行います（push はしない）。
    
    **依頼と返し方**
    
    候補の版は commit 0a57261（ブランチ `features/261208-165014-agreement-answer-then-ticket-edit`。手元だけで push していない）です。
    
    Q3=1 (推奨) **この版で完了とする**。推す理由: 3つの AC を、この版と初回合意の版との比べで確かめました。反例は再合意で AC の外になり、差分の読み手の指摘は無く、全体試験が通りました。
    Q3=2 **直してから閉じる**。直してほしい所をそのまま書いてください。
    
    `Q3=1` のように番号で返してください。1 なら、返事を `approval` の行に記録して commit します。`./ticket.sh close` は、監督から close の番と手順が届いてから実行します。2 なら、直して確かめ直し、もう一度聞きます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `0a572610031c5256623a5744f999efc6699d5f11`。初回合意の版 `96f6fe8aeb9852c0b9ddc6e7cb5b48eab1698560`。再合意で改訂した版 `8efa1fe106846a7a07ee5cc248d7aa31ddd515e4`。
    - 全体試験を通した版（`suite-pass`）`a53caffc25545318ea0502ace3898c9455cced68`。その版から候補版までに変わったファイルは `tickets/261208-165014-agreement-answer-then-ticket-edit/checklist.md`、`tickets/261208-165014-agreement-answer-then-ticket-edit/suite-pass`、`tickets/261208-165014-agreement-answer-then-ticket-edit/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T18:34:31Z@8b42272159bdc962380b3761f35a1b17701fd811 | PDH（GitHub issue 171）: 初回合意の返事のあとに ticket.md か checklist.md を commit しても合意を聞き直させない直しの、commit 0a57261 を完了としてよいか判断してください。
    Q552=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 候補版 0a57261 の製品の差分は scripts/pdh_status.py・scripts/README.md・tests/gate/test_pdh_status.py の3つで、狭めた AC と合う。(2) git merge-tree で main 1a5c208 とぶつからず、並行している #114 の候補版 c27f964 ともぶつからない。(3) github-bot/ と pdh/ の差分が無い。(4) AC の試験4つを、チケットの gate-junit.sh で候補版の木から回すと4つとも通る。GATE_SCRIPTS_REVISION=96f6fe8（初回合意の版）の scripts では、AC1 の試験が12の subTest で落ち、AC2・AC3 の試験と前からある試験は通る（直す前と同じ動きを約束する AC なので、これで合う）。(5) suite-pass の版 a53caff と候補版 0a57261 で、tickets の外が同じ。(6) known-limits の変更が無い。(7) AC の文に「など」が無い。Brief の許せない失敗のどれにも当たらない。反例の場面は Q551=1 で AC の外にし、同じ仕組みを GitHub #174 にコメントで足した。

