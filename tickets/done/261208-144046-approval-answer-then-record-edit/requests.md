## Q1 open | human | 2026-12-08T14:49:17Z#human-agreement | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    
    ## 何が起きていて、何を決めてほしいか
    
    完了承認の返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に `checklist.md` か `ticket.md` を書き換えて commit すると、`pdh.py status` と `pdh.py next` が `waiting=human` に戻り、同じ承認を新しい番号で聞き直させます。直す範囲と完了条件（AC）に合意をお願いします。
    
    ## 依頼者が言葉で決めた向き（写し）
    
    - GitHub issue 165 の本文:「本来は、記録だけを commit したあとも status は `waiting=agent`（返事を記録に反映する番）のままで、承認を聞き直させないはずです。製品か、承認の依頼に書いた内容が変わったときだけ、聞き直しに戻るべきです。」
    - 会話の Q373:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。12/08 の Q466=1 で GitHub issue 165〜168 を並行して進めることになった。
    - 依頼者の決まり「coding botは触らなくていい」。`github-bot/` は変えない。
    
    ## PM が解釈して足したこと
    
    - 「承認の依頼に書いた内容」は、完了承認の依頼の本文の材料（製品、`scope.md`・`evidence.md`・`suite-pass`、known-limits、チケットの試験）と読みました。返事のあとに変えても聞き直さないのは、依頼の材料に入らない `checklist.md`・`ticket.md` と、返事と承認を書く `requests.md`・`progress.md` だけにします。ほかのファイルが1つでも変われば、今までどおり聞き直します。
    - 初回合意の返事のあとの判定は変えません。
    
    ## このチケットが終わると
    
    coding agent に製品を作らせている人は、完了承認に一度答えれば済みます。agent が返事のあとに `checklist.md` か `ticket.md` を整えて commit しても、同じ承認をもう一度聞かれません。製品か、承認の依頼の材料が変わったときは、今までどおり聞き直されます。
    
    ## AC（全文）
    
    1. 完了承認の番で `pdh.py request open` が開いた人宛ての依頼への返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に、返事を記録したあとに変わったファイル（commit していない変更を含む）がそのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` だけで、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、どちらも1行目に `waiting=agent` を返し、`missing:` でその返事を記録に反映していないと知らせる（`checklist.md` か `ticket.md` を書き換えて commit したあとも、完了承認を聞き直させない）
    2. 同じ返事を記録したあとに、そのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` のほかのファイルが1つでも変わっていて（commit していない変更を含む）、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、直す前と同じく、どちらも1行目に `waiting=human` を返し、`needs:` で `pdh.py request open` で番号を取って聞くよう案内する
    3. 1つ目の場面のあとに、`progress.md` に `approval` の行（完了承認の依頼が候補版として示した版の完全な commit SHA と人の返事）を書いて commit すると、`pdh.py status` と `pdh.py next` は1行目に `step=PDH-close-ticket` と `waiting=agent` と `next=./ticket.sh close` を返す
    
    ## 確かめたこと（main e520ae9 の scripts で作った使い捨ての repo）
    
    - 承認の返事を記録した直後は `waiting=agent`。`checklist.md` か `ticket.md` に1行足して commit すると、`status` も `next` も `waiting=human` に戻る（issue の再現。AC 1 は今は満たしていない）。
    - `evidence.md`・`suite-pass`・`docs/known-limits.md` を変えて commit したときも `waiting=human` に戻り、`request open` で聞くよう案内する（AC 2 は今も満たしている。直したあとも保つ）。
    - 返事のあとに `checklist.md` を commit し、依頼が示した候補版の SHA で `approval` の行を書くと、今も `status` と `next` は `next=./ticket.sh close` を返し、`pdh.py ready` も通る（AC 3 は今も満たしている）。
    - 確かめられなかった前提はありません。
    
    ## 今回やらないこと
    
    - 初回合意でも同じことが起きます。合意の返事を記録したあと、`first-agreement` の行の前に `ticket.md` を commit すると、合意を聞き直す番に戻ります（直す前の版で確かめた）。この issue を直すのに要らないので AC に入れず、起票の候補として監督に報告します。
    - 上の4つのほかのチケットの記録（`workers.json`・`coverage-results.json`・`decision.json`）が返事のあとに変わったときは、今までどおり聞き直します。
    - `github-bot/` は変えません。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘のうち、`next` の1行目の形、完了承認の番にあるときという条件、出力で見える約束、commit していない変更の扱い、AC 3 に `next` を足すことは、AC を書き直して直しました。
    - 読み手が「依頼者が決めること」と挙げた点は、聞かずに AC のままにしました。返事のあとの `checklist.md` の変更（`[x]` を `[-]` にする編集を含む）を聞き直さずに通す点です。issue 165 の本文が、`checklist.md` の変更では聞き直させないのが本来と書いています。完了承認の依頼の材料は `evidence.md` の AC ごとの行で、`checklist.md` は入りません。`approval` の行を書いたあとの `checklist.md` の変更は、直す前の版でも照合が許しています。
    - 閉じる場面（`./ticket.sh close`）と GitHub の bot は AC に入れていません。今の版でも `ready` が通り、bot も同じ scripts を通るためです。
    - 合意の前の別案（`pdh.py next --alternatives`）は回していません。出力の形と終了コードの意味は変えず、DB のスキーマや外部が使う API・CLI の契約を変えないためです。
    
    ## 返し方
    
    - Q1=1 この AC で進める（推奨。issue 本文の「本来は」のとおりで、人が完了承認に答え直す手間と待ち時間を無くし、製品か依頼の材料が変わったときの聞き直しは保つため。Brief の費用の行「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」）
    - Q1=2 AC を直してほしい（直す所を書いてください。AC を直してから聞き直します）
    
    Q1=1 なら、記録してこのチケットを start し、実装に進みます。

## Q1 closed | human | 2026-12-08T14:51:21Z@397491b3eb10adaa22fe25ca416168a042783cef | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    Q500=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 依頼者は会話の Q373 で、条件に当たると起きるバグを直すと決めた。Brief の費用の行（人が答えるのは AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ）により、承認の材料が変わっていないのに聞き直させるのは費用になる。AC は Brief の許せない失敗『承認していない版で閉じられる』に触れない（製品と承認の依頼の材料が変われば今までどおり聞き直し、approval の行は候補版の SHA で照合し、checklist.md と ticket.md の変更は approval の行のあとなら直す前の版でも許している）。なお GitHub issue 165 の本文は監督が書いたもので、依頼者の言葉ではない。

## Q2 open | human | 2026-12-08T15:52:32Z#question | PDH（GitHub issue 165）: AC1・AC2 に「返事のあとに人宛ての依頼を新しく開いていないとき」を足す再合意を選んでください。
    PDH（GitHub issue 165）: AC1・AC2 に「返事のあとに人宛ての依頼を新しく開いていないとき」を足す再合意を選んでください。
    
    ## 何が起きていて、何を決めてほしいか
    
    完了承認の返事のあとに `checklist.md` か `ticket.md` を commit しても承認を聞き直させない直しは、実装と試験が済みました。全体試験（`scripts/test-all.sh`）は候補版 b40f532 で通り、差分の読み手の指摘はありません。
    
    反例の読み手が、AC1 の文に反する場面を1つ見つけました。PM も同じ手順で再現しました。
    
    - 場面: 完了承認の依頼 Q1 への返事を記録したあと、`approval` の行の前に、人宛ての別の依頼 Q2 を開いて取り下げる。変わったファイルは `requests.md`・`progress.md` だけなのに、`status` と `next` は `waiting=human` を返し、承認を聞き直すよう案内します。
    - Q2 を開いたままなら `waiting=human`（返事待ち）、Q2 を閉じると `waiting=agent` ですが、反映する返事として Q2 の返事を挙げます。完了承認の番で開いた人宛ての依頼は、どれも完了承認の依頼の印（`for=approval`）が付くためです。
    - AC2 にも同じ穴があります。返事のあとに `evidence.md` を変えてから Q2 を開いて閉じると、`waiting=agent` になります。
    - 3つとも直す前の版（初回合意の版 8cdfaf7）でも同じ動きです。今回の変更で壊したものではありません。取り下げを「聞き直しの印」にするのは今の決まりどおりです（`scripts/README.md` の `open` の段落、SKILL.md「合意・承認を聞き直すときは取り下げ、新しい番号で開く」）。
    
    AC1・AC2 の文は「返事のあとに人宛ての依頼を新しく開いた場面」を除いていないので、文のままでは完了を示せません。known-limits の行で AC の約束を打ち消さない決まりがあるので、AC を変えるかコードを変えるかを選んでもらう必要があります。
    
    ## 依頼者の言葉と、監督・PM が足したこと
    
    - 依頼者の言葉: 会話の Q373「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。12/08 の Q466=1（GitHub issue 165〜168 を並行して進める）。
    - 監督が書いたもの: GitHub issue 165 の本文（直す形「製品か、承認の依頼に書いた内容が変わったときだけ、聞き直しに戻るべき」）と、初回合意の Q500=1（監督の Claude が依頼者に代わって選んだ）。
    - PM が足したこと: 下の2つの案と推奨。
    
    ## 選択肢
    
    - Q2=1（推奨）AC1・AC2 に「返事を記録したあと、人宛ての依頼を新しく開かずに」を足して再合意する。コードは今のまま。
      - 得るもの: AC の範囲が、コードが見分ける範囲と同じになる。issue 165 の場面（返事のあとに記録だけを commit する）は直ったまま、今の実装・試験・全体試験の結果で完了の承認に進める。
      - 失うもの: 返事のあとに人宛ての別の問いを開くと、取り下げたら承認を聞き直し、閉じたらその問いの返事を反映する番になる。これは直す前と同じで、承認していない版で閉じることにはならない。Stop hook は1回止めて `request open` を求める。
    - Q2=2 AC はそのままにして、コードを直す。返事のあとに開いた人宛ての依頼があっても、最後の完了承認の返事を反映する番にする。
      - 得るもの: 返事のあとに別の問いを開いても、承認を聞き直さない。
      - 失うもの: 取り下げを聞き直しの印にしている今の決まりと、既存の試験（`test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`）を変えることになる。完了承認の番で開いた依頼は全部 `for=approval` になるので、別の問いと承認の聞き直しを分ける印を新しく足す必要もある。この issue の範囲を超えるので、もう一度実装・読み手・全体試験を回す時間がかかる。
    
    推奨の理由: Brief の費用の行「今のチケットの中で直すのは、満たしていない AC と、今のチケットの変更で壊したものだけ」と、許せない失敗「AC に要る以上のコードを書かれる」。この場面は直す前からある動きで、issue 165 の場面ではありません。返事のあとに別の問いを開いたときの扱いは、起票の候補として監督に報告します。
    
    ## 新しい AC の文面（Q2=1 のとき。AC3 は変えない）
    
    1. 完了承認の番で `pdh.py request open` が開いた人宛ての依頼への返事を `pdh.py request close` で記録したあと、人宛ての依頼を新しく開かずに、`approval` の行を書く前に、返事を記録したあとに変わったファイル（commit していない変更を含む）がそのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` だけで、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、どちらも1行目に `waiting=agent` を返し、`missing:` でその返事を記録に反映していないと知らせる（`checklist.md` か `ticket.md` を書き換えて commit したあとも、完了承認を聞き直させない）
    2. 同じ返事を記録したあと、人宛ての依頼を新しく開かずに、そのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` のほかのファイルが1つでも変わっていて（commit していない変更を含む）、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、直す前と同じく、どちらも1行目に `waiting=human` を返し、`needs:` で `pdh.py request open` で番号を取って聞くよう案内する
    
    ## 返し方
    
    Q2=1 か Q2=2 を返してください。Q2=1 なら scope.md を改訂して再合意を記録し、反例の判定を記録し直して完了の承認に進みます。Q2=2 なら実装に戻ります。

## Q2 closed | human | 2026-12-08T16:00:15Z@fed22a35a18aa4f1961b7e6c9c2860d3696250f2 | PDH（GitHub issue 165）: AC1・AC2 に「返事のあとに人宛ての依頼を新しく開いていないとき」を足す再合意を選んでください。
    Q501=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が反例の3つの場面を、直す前の版 8cdfaf7 と候補版 b40f532 のスクリプトで回し、status と next の出力が同じであることを確かめた。今回の変更で壊したものではないので、PM 共通の決まりの読み手の指摘の扱い (1) により、このチケットでは直さない。known-limits の行で AC の約束を打ち消さない決まりがあるので、AC の文をコードが見分ける範囲にそろえる。Brief の費用の行（今のチケットで直すのは満たしていない AC と壊したものだけ）と、許せない失敗（AC に要る以上のコード）により、2 は採らない。issue 165 の起きること（返事のあとに記録だけを commit すると承認を聞き直す）は直ったままである。狭める約束は、Q500=1 で監督が選んだこのチケットの AC にだけあり、製品がこれまで持っていた約束ではない。返事のあとに別の問いを開いたときの動きは GitHub #174 に起票した。

## Q3 open | human | 2026-12-08T16:03:31Z#approval | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない直しを、候補版 1297af9 で閉じてよいか決めてください。
    PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない直しを、候補版 1297af9 で閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    
    - 対象: PDH を使う人と、その PM（coding agent）。Claude Code でも Codex でも、`pdh.py status`・`pdh.py next` を通るところは同じです。
    - できるようになったこと: 完了承認の返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に `checklist.md` か `ticket.md` を書き換えて commit しても、`status` と `next` は「返事を記録に反映する番」（`waiting=agent`）のままになります。人が同じ承認に答え直す必要はありません。
    - 変わらないこと: 返事のあとに、ほかのファイル（`evidence.md`・`suite-pass`・known-limits・`workers.json`・製品のファイルなど）が変わったときは、今までどおり承認を聞き直させます（`waiting=human`）。初回合意の返事のあとの判定も変えていません。
    - 変えたもの: `scripts/pdh_status.py`（`settled` が、完了承認の番のときだけ `checklist.md` と `ticket.md` の変更も許す。13 行）、`scripts/README.md`（`open` の段落の1文）、`tests/gate/test_pdh_status.py`（試験3つ）。DB の変更はありません。
    
    ## 利用者が確かめる方法
    
    - 準備: このチケットの worktree（ブランチ `features/261208-144046-approval-answer-then-record-edit`）。
    - 操作: `bash tickets/261208-144046-approval-answer-then-record-edit/tests/gate-junit.sh "$PWD/out.xml" test_pdh_status.RequestTest.test_approval_answer_stays_the_agents_turn_after_checklist_or_ticket_edit test_pdh_status.RequestTest.test_approval_answer_returns_to_the_human_after_other_edits test_pdh_status.RequestTest.test_approval_can_record_the_original_candidate_after_checklist_edit`
    - 成功したと分かる結果: 3つとも `ok`（約2分）。頭に `GATE_SCRIPTS_REVISION=8cdfaf74dce1b2b421f030f38ac96bdd339f828d` を付けて直す前の scripts で回すと、1つ目の試験が `waiting=human` で落ちます。
    
    ## AC ごとの確かめ（`evidence.md` の各行。確かめた版は 369f415。製品は候補版と同じ）
    
    1. AC1（返事のあと、人宛ての依頼を新しく開かずに `checklist.md`・`ticket.md` だけを変えたら `waiting=agent`）: `test_approval_answer_stays_the_agents_turn_after_checklist_or_ticket_edit` で、`checklist.md`・`ticket.md`・その両方を commit した3つの場面とも、`status` と `next` が1行目に `step=PDH-close-ticket` と `waiting=agent` を返し、`missing:` が「人の返事（Q1: …）を記録に反映していない」で始まりました。直す前の scripts では6つの subTest がすべて `waiting=human` で落ちます。`requests.md`・`progress.md` だけの場面は、既存の試験が初回合意と完了承認の両方で通りました。
    2. AC2（ほかのファイルが変わったら直す前と同じく `waiting=human`）: `test_approval_answer_returns_to_the_human_after_other_edits` で確かめました。返事のあと `evidence.md`・`suite-pass`・`docs/known-limits.md`・`workers.json`・`checklist.md` と `evidence.md` の両方を commit した場面、`evidence.md` を作業ツリーか index に置いた場面の7つとも、`status` と `next` が `waiting=human` を返し、`needs:` で `request open` を案内しました。直す前の scripts でも同じ結果です。
    3. AC3（返事のあと `checklist.md` を commit してから、候補版の SHA で `approval` の行を書くと `next=./ticket.sh close`）: `test_approval_can_record_the_original_candidate_after_checklist_edit` で、`status` と `next` が1行目に `step=PDH-close-ticket`・`waiting=agent`・`next=./ticket.sh close` を返しました。直す前の scripts でも同じです。
    
    ## 読み手と全体試験
    
    - 全体試験（`scripts/test-all.sh`）: b40f532 で通りました。そのあとに変わったのはチケットの記録だけです。
    - 差分の読み手: 指摘なし（`diff-review` は `ok`）。
    - 反例の読み手: 返事のあとに人宛ての別の依頼を開くと、取り下げたら承認を聞き直す番、閉じたらその依頼の返事を反映する番になる場面を見つけました。直す前の版と同じ動きなのでコードは直さず、Q501=1（再合意）で AC1・AC2 を「人宛ての依頼を新しく開かずに」の場面に限りました。そのうえで反例の判定は `ok` です。
    
    ## 決めたことの出典
    
    - 依頼者の言葉: 会話の Q373「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」と、12/08 の Q466=1（GitHub issue 165〜168 を並行して進める）。
    - 監督が書いたもの・選んだもの: GitHub issue 165 の本文（監督が起票）、初回合意 Q500=1（記録の Q1）、再合意 Q501=1（記録の Q2）。どちらの合意も、監督の Claude が依頼者に代わって選びました（依頼者の答えではありません）。
    
    ## 起票した issue（このチケットでは直さない）
    
    - GitHub #171: 初回合意の返事のあとに `ticket.md` を commit すると、合意を聞き直す番に戻る（監督が起票）。
    - GitHub #174: 完了承認の返事のあとに人宛ての別の問いを開いたときの動き（監督が起票）。
    
    ## 確かめていないこと・引き継ぎ
    
    - 本物の Claude Code・Codex の会話では動かしていません。確かめたのは、試験の中で動かした `pdh.py` の CLI と Stop hook の試験だけです。
    - この repo の `pdh/`（配布物の写し）は、close のあとの入れ替えまで直す前の版のままです。このチケットの承認の返事を記録したら、ほかの記録を書き換える前に `approval` の行を書きます。
    - 合意のあとに known-limits に足した行はありません。
    
    ## 閉じてよいか
    
    候補版 `1297af91cc80c13b8d728d860112628913cd996b` を閉じてよいかを返してください。
    
    - Q3=1 この候補版で閉じてよい
    - Q3=2 差し戻す（理由を書いてください。理由に合うステップへ戻ります）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `1297af91cc80c13b8d728d860112628913cd996b`。初回合意の版 `8cdfaf74dce1b2b421f030f38ac96bdd339f828d`。再合意で改訂した版 `71a112777440a0175f362999380f46a02d6e746f`。
    - 全体試験を通した版（`suite-pass`）`b40f532445f4d45b08c9e7faa5e22a7916aa42d9`。その版から候補版までに変わったファイルは `tickets/261208-144046-approval-answer-then-record-edit/evidence.md`、`tickets/261208-144046-approval-answer-then-record-edit/progress.md`、`tickets/261208-144046-approval-answer-then-record-edit/requests.md`、`tickets/261208-144046-approval-answer-then-record-edit/scope.md`、`tickets/261208-144046-approval-answer-then-record-edit/suite-pass`、`tickets/261208-144046-approval-answer-then-record-edit/ticket.md`、`tickets/261208-144046-approval-answer-then-record-edit/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T16:17:00Z@b0de4a55df96452d8d4fa7f2d4d3253c0e09aec9 | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない直しを、候補版 1297af9 で閉じてよいか決めてください。
    Q502=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は scripts/pdh_status.py・scripts/README.md・tests/gate/test_pdh_status.py の3つで、依頼の文と合う。(2) git merge-tree で main とぶつからない。(3) github-bot/ の差分が無い。(4) チケットの tests/gate-junit.sh で AC の4つの試験を回すと、候補版の scripts ではすべて通り、初回合意の版 8cdfaf7 の scripts では AC1 の試験だけが落ちる（AC2・AC3 は直す前と同じ動きを守る試験で、どちらでも通る）。(5) suite-pass の版 b40f532 と候補版 1297af9 で、tickets の外が同じ。(6) known-limits に足した行が無い。(7) AC の文に「など」が無い。Brief の許せない失敗（確かめていない AC で完了と言う、合意していない AC で作る、承認していない版で閉じる、AC に要る以上のコード）のどれにも当たらない。

