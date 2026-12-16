## Q1 open | human | 2026-12-12T10:21:15Z#human-agreement | pdh（GitHub issue 187）: 再合意を求める番の status・next が、依頼を pdh.py request open で開くよう案内するチケットの完了条件（AC）を決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が、依頼を pdh.py request open で開くよう案内するチケットの完了条件（AC）を決めてください
    
    ## 背景と理由
    
    PDH を入れた製品で、PM が合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。このとき `needs:` には問いの書き方の1行しか出ず、初回合意を聞く番にある「`pdh.py request open --file <質問のファイル>` で番号を取り、返された `<request>` を会話に出す」の行が出ません。案内のとおりに動く PM は、再合意の問いを会話に直接書くことがあります。そうなると問いと返事が `requests.md` に残らず、会話が切れたあとに何を聞いて何と答えたかを記録からたどれません（Brief の困り事「会話が切れると、何を合意したかが分からなくなる」）。
    
    今の main（0ec09752）で PM が確かめたこと:
    
    - 場面は今も起きます。gate の試験と同じ形の一時ディレクトリで、合意のあとに scope.md を変えたチケットに `status`・`next` を打つと、`needs:` に `request open` の行が出ませんでした。初回合意を聞く番では出ました。
    - コードでは、`request open` の行を足すのは人の番（`waiting=human`）のときだけです（`scripts/pdh_status.py` の `human_turn`）。再合意を求める番は agent の番なので、この行が出ません。
    - done のチケットの `re-agreement` の行 15 件（13 チケット）を調べました。15 件とも、変更を選ぶ問い（または、そのとき開いていた完了承認の依頼）が `requests.md` に残っていました。issue の「いつ見直すか」のうち、`requests.md` に無いチケットが見つかる条件はまだ来ていません。もう1つの条件の「GitHub issue 174・176 のチケットが閉じたとき」は 12/09 に来ています。
    - 12/11 の GitHub issue 202 のチケットでは、PM が再合意の問いを `request open` で開いていました。そのときの版の status・next にも、この案内はありません。PM は SKILL.md の「返事を待つ依頼は `pdh.py request open` に渡す」に従って、自分で開いたものです。
    - Stop hook は、agent の番で返答を終えようとする PM を3回まで止め、「続けられないなら `pdh.py request open` で人に聞く」と言います。hook を入れた製品では、ここでも気づけます。ただし、再合意を求める番で何をすればよいかは言いません。
    
    ## 依頼者が決めた向き（監督が渡した 12/12 の会話の答え Q800=1）
    
    - GitHub issue 199・203・185・187 を並行して進める（閉じるのは 199 が最初）。
    - 依頼者の大きな目標「pdhをsimpleにすることです。性能をおとさずに。」に沿い、足す仕組みとコードは AC に要る最小にする。
    
    GitHub issue 187 の本文（監督が書いたもので、依頼者の言葉ではない）は、直し方として「初回合意と同じく、`request open` で開くよう案内する」と書いています。
    
    ## PM が解釈して足したこと
    
    - 人宛ての依頼がすでに開いているときは、この行を出しません。今の status・next はそのとき `waiting=human` と「返事を待つ」を返すので、「開く」と言うと同じ問いを二重に開くことになるためです。初回合意を聞く番も同じ動きです（2つ目の AC）。
    - 変更を選ぶ返事をすでに受けているかは、コードで見分けません。行の文で「返事を `request close` で残してあるなら開かずに、その番号と選んだ内容を `re-agreement` の行に書く」と言います。USAGE.md は「先に聞き、返事のあとに scope.md を変える」順を書いています。この順だと、scope.md を変えてから `re-agreement` の行を commit するまでの間も、この番が返ります。その返事は記録の上で、ほかの問いの返事と見分けられません。見分けるコードを足すより、行の文で言うほうが足すものが少なくて済みます。
    - 行は、status が同じ書き出しの `missing:` で返す番の全部に出します。再合意したあとにもう一度変えたとき、`re-agreement` の行の形が崩れたときなどもこの番に入ります（AC の読み手の指摘）。status はこれらを1つの番として返し、今の `next:` の文もそのすべてで「人間（依頼者）に変更を選んでもらって」と言っています。分けるにはコードが要るので、分けません。
    - `など` で範囲が開いた AC を再合意したあとに見つけた番は、AC に入れません。AC を直すのが先で、直すと1つ目の AC の番に入るためです。
    
    ## 完了条件（AC）
    
    - 初回合意（`first-agreement` の行）を記録したチケットで、`pdh.py status` と `pdh.py next` が、1行目に `step=PDH-agree-scope` と `waiting=agent` を、`missing:` の行に `合意した版の Brief・scope・ac-check（` で始まり `` `など` で範囲が開いている AC `` を含まない文を返す番（再合意を求める番。初回合意のあとに `product-brief.md` か `scope.md` を変えて `re-agreement` の行を commit していないときと、合意した版の記録の検査がほかの理由で通らないときに返る）で、`requests.md` に人宛ての開いている依頼が無いとき、`pdh.py status` と `pdh.py next` は、`needs:` に次の行を1行出す。その行は、変更を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開き、返された `<request>` を会話に出すよう言い、変更を選ぶ人の返事をすでに `pdh.py request close` で残してあるなら、開かずに、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書くよう言う
    - 1つ目の AC の再合意を求める番で、`requests.md` に人宛ての開いている依頼があるとき、`pdh.py status` と `pdh.py next` は、今と同じく1行目に `waiting=human` を返し、1つ目の AC の行を出さない
    
    ## 今回やらないこと
    
    - `github-bot/` は変えません（依頼者の決まり「coding botは触らなくていい」）。
    - 反例・差分の読み手が `rescope` と判定した番（AC を変える問いを聞く番。これも agent の番）にも `request open` の行は出ません。issue に書かれていない場面なので、このチケットでは扱わず、起票の候補として報告します。
    - SKILL.md・USAGE.md の文と Stop hook は変えません。
    
    ## 確かめられなかった前提
    
    - 再合意を求める番に入る場合のうち、実際に出力を出させて確かめたのは「合意のあとに scope.md を変えて commit した」場合と「さらに人宛ての依頼を開いた」場合だけです。ほかの場合（再合意のあとにもう一度変えた、`re-agreement` の行の形が崩れた、など）は、コードを読んで同じ番になると確かめました。
    
    ## AC の読み手の指摘と扱い
    
    会話を引き継がない読み手（ac-read-1）の指摘で AC の文を直しました。(1) 番の説明がコードより狭いと指摘されました。そこで、検査がほかの理由で通らないときにもこの番が返ると書き足しました。行はこの番の全部に出します（上の「PM が解釈して足したこと」の3つ目）。(2) 回答の欄に書くものを「質問番号と本人が選んだ内容」にそろえ、欄の名前 `人の明示回答` を書きました。(3) 行が言うコマンドと記録の名前を AC に書きました。
    
    直さなかったもの: bot の決まり（Issue のコメントを `<request>` で囲まない）と「`<request>` を会話に出す」の言い方が合わない、という指摘です。人の番の今の行も同じ言い方で、bot では bot の決まりが先に効きます。`github-bot/` は変えません。読み手が挙げた AC の扱わない場面（Stop hook の流れ、依頼が閉じたあとの番、`など` の番、bot、導入と engine の選択）は、どれも今の版で正しく動くか、この issue の場面に入らないので、AC に足さず、起票も known-limits への記入もしません。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）この AC で進める。理由: 案内のとおりに動く PM が、再合意の問いと返事を `requests.md` に残せるようになります（Brief の「会話が切れても、何を合意したかが分かる」）。足すのは `needs:` の1行と、その行を出す条件だけです。
    - Q1=2 直さずに閉じる（チケットを cancel する）。理由になりうること: 調べた 15 件の再合意は、どれも `requests.md` に残っていました。Stop hook も `request open` を言います。失うもの: hook の無い使い方で、案内のとおりに動く PM が会話に直接書く道は残ります。
    - Q1=3 直してほしい所を書く（自由記述）。たとえば `rescope` の番にも同じ行を出したい、など。
    
    Q1=1 と返していただければ、記録して `./ticket.sh start` し、worktree で試験の計画と実装に進みます。

## Q1 closed | human | 2026-12-12T10:44:16Z@eb54b4f9cc89be52f4f72047dc65afe764c46f1a | pdh（GitHub issue 187）: 再合意を求める番の status・next が、依頼を pdh.py request open で開くよう案内するチケットの完了条件（AC）を決めてください
    Q840=1（記録の Q1。12/12、依頼者の原文「推奨」。Q810・Q820・Q830・Q840 の4つをまとめて推奨で答えた。この AC で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-12T11:05:52Z#approval | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で作業する PM（Claude Code・Codex CLI のどちらでも同じ）と、その依頼者です。
    
    PM が初回合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。直す前はこの番の `needs:` に問いの書き方の1行しかありませんでした。直したあとは、人宛ての依頼が開いていなければ次の1行も出ます（実際の出力をそのまま写します）。
    
    > needs: 変更を選んでもらう依頼を python3 pdh/scripts/pdh.py request open --file <質問のファイル> で開き、返された `<request>` を会話に出す。本文の中の番号は `Q2` と書く（例: `Q2=1`）。open が、取った番号に置き換える。変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く
    
    案内のとおりに動く PM は、再合意の問いを `request open` で開くので、問いと返事が `requests.md` に残ります。会話が切れても、次の会話で何を聞いて何と答えたかをたどれます（Brief の「会話が切れても、何を合意したかが分かる」）。人宛ての依頼がすでに開いているときは、今までどおり人の番（`waiting=human`）を返し、この行は出しません。同じ問いを二重に開く案内にならないためです。
    
    変えたのは `scripts/pdh_status.py` と `scripts/pdh_next.py` の2つで、製品のコードは 12 行を足し、1 行を書き換えました。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げました。`github-bot/`、SKILL.md・USAGE.md、Stop hook は変えていません。
    
    **利用者が確かめる方法**: この版の pdh を入れた使い捨ての製品で、チケットの初回合意を記録したあとに `scope.md` の AC を書き換えて commit し、`python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`needs:` に上の行が1行あれば成功です。続けて `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で依頼を開いて `status` を打ち直すと、1行目が `waiting=human` になり、上の行は消えます。試験で確かめるには、gate の4つの試験（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`・`test_brief_changed_after_the_agreement`・`test_no_recorded_agreement_waits_for_the_human`・`NextTest.test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`）を、チケットの `tests/gate-junit.sh` で回します。
    
    ## AC ごとの確かめ
    
    - AC1（再合意の番で、人宛ての開いている依頼が無いとき、上の行を1行出す）: 確かめた版は 54c8c25c です（その後の変更は記録だけ）。scope.md を変えた番、再合意のあとにもう一度変えた番、Brief を変えた番の3つで、status と next がこの行をちょうど1行出すことを試験で確かめました。行に AC の4つの言葉が入っていることも見ています。直す前の scripts（fb0adc6c）で同じ試験を回すと、行が0行で6つの subTest が落ちました。`など` の番と初回合意を聞く番では、この行は出ません。初回合意を聞く番の今の行は、1行のまま残っています。手でも、一時ディレクトリで再合意の番を作って出力を見ました（`evidence.md` の1行目）。
    - AC2（人宛ての依頼が開いているとき、今と同じく `waiting=human` で、この行を出さない）: 54c8c25c で、再合意の番に `request open` で依頼を開いたあと、status と next がどちらも終了コード 10・`waiting=human` を返し、行を出さないことを試験と手で確かめました（`evidence.md` の2行目）。直す前の版でも同じ動きです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1、27bb5b2a）: 依頼者への依頼を `--to 依頼者` か `--to Human` で開くと、人宛ての依頼と扱われません。そのため status・next は `waiting=agent` のままで、この行が出ます（案内に従うと同じ問いを2回聞きうる）。判定は ok にしました。PDH の記録が人宛てと扱うのは `to` が `human` の依頼だけで（`request open` の `--to` の既定値です）、直す前の版でも、この依頼は agent の番として扱われていたためです。決まりは PM 共通の決まりの「AC が言う範囲は、コードが見分ける範囲と同じにする」です。下の起票の候補に並べました。
    - 差分の読み手（review-2、27bb5b2a）: 指摘はありませんでした。
    
    ## 全体試験
    
    - 1回目（suite-1、27bb5b2a）は失敗しました。gate の試験 `tests/gate/test_pdh_worker.py` の中で、試験が作った product の worker（review-2）が、全体試験の置いた偽の `claude` を呼び、`test-all: unexpected claude invocation` で止まりました。このチケットで変えた行は、worker を起こす道に入りません。PM の見立てでは、`WorkerTest` の中に、worker を起こして待たずに終わる試験が2つあり、後片付けで試験の偽の `claude` が消えたあとに worker が `claude` を探すと、全体試験の偽の CLI（GitHub issue 202 で入れたもの）に届きます（測っていません）。
    - 2回目（suite-2、4ab77975）は通りました（shared gate: 8 processes, 321 tests, 0 skipped、`test-all: all checks passed`）。4ab77975 から候補版までに変えたのは記録（`progress.md`・`suite-pass`・`ticket.md`）だけです。
    
    ## 未確認のことと懸念
    
    - 再合意の番に入る場合のうち、試験で確かめたのは「scope.md か Brief を変えた」「再合意のあとにもう一度 scope.md を変えた」の2つです。ほかの理由で同じ番になる場合（`re-agreement` の行の形が崩れた、など）は、コードを読んで同じ道を通ると確かめただけです。
    - 実際の PM（LLM）がこの行に従って `request open` を使うかは、確かめていません。
    
    ## 起票の候補（起票していません）
    
    1. 宛先の名前で人宛てと扱われない（反例の読み手が挙げた）。`request open --to 依頼者` のように `human` 以外の名前で人に宛てた依頼は、status・next・Stop hook のどれも人宛てと扱いません。頻度: `--to` を既定のまま使えば起きません。今の記録では見つかっていません。1回の損失: その依頼のあいだ agent の番のままになり、この版からは「依頼を開く」行も出るので、同じ問いを2回聞きうる。見直す時期の案: `human` 以外の名前で人に宛てた依頼が記録に1件でも見つかったとき。
    2. `tests/gate/test_pdh_worker.py` が全体試験の偽の `claude` に届いて落ちることがある（このチケットの1回目の全体試験）。頻度: 12/12 に GitHub issue 202 が入ってから、PM が見た全体試験のうち1回。1回の損失: 全体試験を約6分取り直す。見直す時期の案: 同じ止まり方がもう1回見られたとき。
    
    ## 依頼と返し方
    
    候補版 `fa09f9e7`（fa09f9e7df1530720e61c35f5dee3825c4a0bac9）でこのチケットを閉じてよいかを決めてください。
    
    - Q2=1（推奨）候補版 fa09f9e7 で閉じてよい。理由: 2つの AC を候補版の製品のコードで確かめ、全体試験も通っています。再合意の問いと返事が `requests.md` に残る案内が、Brief の「会話が切れても、何を合意したかが分かる」を支えます。
    - Q2=2 差し戻す（直してほしい所を書いてください）。
    
    Q2=1 と返していただければ、承認を記録し、監督が close の番を渡したあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fa09f9e7df1530720e61c35f5dee3825c4a0bac9`。初回合意の版 `be02476ebc36f8bff076765d4cc41e3fbaf62355`。
    - 全体試験を通した版（`suite-pass`）`4ab77975b5cbc5dc8a2cddad4f39a2e3f1a93dc9`。その版から候補版までに変わったファイルは `tickets/261212-101500-reagreement-turn-asks-request-open/progress.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/suite-pass`、`tickets/261212-101500-reagreement-turn-asks-request-open/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-12T11:06:18Z | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    本文の引用の中の番号の書き方の説明を open が番号に置き換え、製品の出力と違う文になったので取り下げ、新しい番号で開き直す

## Q3 open | human | 2026-12-12T11:06:22Z#approval | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で作業する PM（Claude Code・Codex CLI のどちらでも同じ）と、その依頼者です。
    
    PM が初回合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。直す前はこの番の `needs:` に問いの書き方の1行しかありませんでした。直したあとは、人宛ての依頼が開いていなければ次の1行も出ます（実際の出力をそのまま写します）。
    
    > needs: 変更を選んでもらう依頼を python3 pdh/scripts/pdh.py request open --file <質問のファイル> で開き、返された `<request>` を会話に出す。…（本文の中の番号の書き方の説明。初回合意を聞く番の行と同じ文なので、ここでは省きます）…変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く
    
    案内のとおりに動く PM は、再合意の問いを `request open` で開くので、問いと返事が `requests.md` に残ります。会話が切れても、次の会話で何を聞いて何と答えたかをたどれます（Brief の「会話が切れても、何を合意したかが分かる」）。人宛ての依頼がすでに開いているときは、今までどおり人の番（`waiting=human`）を返し、この行は出しません。同じ問いを二重に開く案内にならないためです。
    
    変えたのは `scripts/pdh_status.py` と `scripts/pdh_next.py` の2つで、製品のコードは 12 行を足し、1 行を書き換えました。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げました。`github-bot/`、SKILL.md・USAGE.md、Stop hook は変えていません。
    
    **利用者が確かめる方法**: この版の pdh を入れた使い捨ての製品で、チケットの初回合意を記録したあとに `scope.md` の AC を書き換えて commit し、`python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`needs:` に上の行が1行あれば成功です。続けて `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で依頼を開いて `status` を打ち直すと、1行目が `waiting=human` になり、上の行は消えます。試験で確かめるには、gate の4つの試験（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`・`test_brief_changed_after_the_agreement`・`test_no_recorded_agreement_waits_for_the_human`・`NextTest.test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`）を、チケットの `tests/gate-junit.sh` で回します。
    
    ## AC ごとの確かめ
    
    - AC1（再合意の番で、人宛ての開いている依頼が無いとき、上の行を1行出す）: 確かめた版は 54c8c25c です（その後の変更は記録だけ）。scope.md を変えた番、再合意のあとにもう一度変えた番、Brief を変えた番の3つで、status と next がこの行をちょうど1行出すことを試験で確かめました。行に AC の4つの言葉が入っていることも見ています。直す前の scripts（fb0adc6c）で同じ試験を回すと、行が0行で6つの subTest が落ちました。`など` の番と初回合意を聞く番では、この行は出ません。初回合意を聞く番の今の行は、1行のまま残っています。手でも、一時ディレクトリで再合意の番を作って出力を見ました（`evidence.md` の1行目）。
    - AC2（人宛ての依頼が開いているとき、今と同じく `waiting=human` で、この行を出さない）: 54c8c25c で、再合意の番に `request open` で依頼を開いたあと、status と next がどちらも終了コード 10・`waiting=human` を返し、行を出さないことを試験と手で確かめました（`evidence.md` の2行目）。直す前の版でも同じ動きです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1、27bb5b2a）: 依頼者への依頼を `--to 依頼者` か `--to Human` で開くと、人宛ての依頼と扱われません。そのため status・next は `waiting=agent` のままで、この行が出ます（案内に従うと同じ問いを2回聞きうる）。判定は ok にしました。PDH の記録が人宛てと扱うのは `to` が `human` の依頼だけで（`request open` の `--to` の既定値です）、直す前の版でも、この依頼は agent の番として扱われていたためです。決まりは PM 共通の決まりの「AC が言う範囲は、コードが見分ける範囲と同じにする」です。下の起票の候補に並べました。
    - 差分の読み手（review-2、27bb5b2a）: 指摘はありませんでした。
    
    ## 全体試験
    
    - 1回目（suite-1、27bb5b2a）は失敗しました。gate の試験 `tests/gate/test_pdh_worker.py` の中で、試験が作った product の worker（review-2）が、全体試験の置いた偽の `claude` を呼び、`test-all: unexpected claude invocation` で止まりました。このチケットで変えた行は、worker を起こす道に入りません。PM の見立てでは、`WorkerTest` の中に、worker を起こして待たずに終わる試験が2つあり、後片付けで試験の偽の `claude` が消えたあとに worker が `claude` を探すと、全体試験の偽の CLI（GitHub issue 202 で入れたもの）に届きます（測っていません）。
    - 2回目（suite-2、4ab77975）は通りました（shared gate: 8 processes, 321 tests, 0 skipped、`test-all: all checks passed`）。4ab77975 から候補版までに変えたのは記録（`progress.md`・`suite-pass`・`ticket.md`）だけです。
    
    ## 未確認のことと懸念
    
    - 再合意の番に入る場合のうち、試験で確かめたのは「scope.md か Brief を変えた」「再合意のあとにもう一度 scope.md を変えた」の2つです。ほかの理由で同じ番になる場合（`re-agreement` の行の形が崩れた、など）は、コードを読んで同じ道を通ると確かめただけです。
    - 実際の PM（LLM）がこの行に従って `request open` を使うかは、確かめていません。
    
    ## 起票の候補（起票していません）
    
    1. 宛先の名前で人宛てと扱われない（反例の読み手が挙げた）。`request open --to 依頼者` のように `human` 以外の名前で人に宛てた依頼は、status・next・Stop hook のどれも人宛てと扱いません。頻度: `--to` を既定のまま使えば起きません。今の記録では見つかっていません。1回の損失: その依頼のあいだ agent の番のままになり、この版からは「依頼を開く」行も出るので、同じ問いを2回聞きうる。見直す時期の案: `human` 以外の名前で人に宛てた依頼が記録に1件でも見つかったとき。
    2. `tests/gate/test_pdh_worker.py` が全体試験の偽の `claude` に届いて落ちることがある（このチケットの1回目の全体試験）。頻度: 12/12 に GitHub issue 202 が入ってから、PM が見た全体試験のうち1回。1回の損失: 全体試験を約6分取り直す。見直す時期の案: 同じ止まり方がもう1回見られたとき。
    
    ## 依頼と返し方
    
    候補版 `fa09f9e7`（fa09f9e7df1530720e61c35f5dee3825c4a0bac9）でこのチケットを閉じてよいかを決めてください。
    
    - Q3=1（推奨）候補版 fa09f9e7 で閉じてよい。理由: 2つの AC を候補版の製品のコードで確かめ、全体試験も通っています。再合意の問いと返事が `requests.md` に残る案内が、Brief の「会話が切れても、何を合意したかが分かる」を支えます。
    - Q3=2 差し戻す（直してほしい所を書いてください）。
    
    Q3=1 と返していただければ、承認を記録し、監督が close の番を渡したあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `dc170bb1e2d2ca928f51ca2fb546a686962fe3d9`。初回合意の版 `be02476ebc36f8bff076765d4cc41e3fbaf62355`。
    - 全体試験を通した版（`suite-pass`）`4ab77975b5cbc5dc8a2cddad4f39a2e3f1a93dc9`。その版から候補版までに変わったファイルは `tickets/261212-101500-reagreement-turn-asks-request-open/progress.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/requests.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/suite-pass`、`tickets/261212-101500-reagreement-turn-asks-request-open/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 cancelled | human | 2026-12-12T11:06:45Z | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 fa09f9e7 で閉じてよいか決めてください
    本文の候補版（fa09f9e7）と、open が足す節の候補版（dc170bb1）が違うので取り下げ、開くときの版を本文に書いて開き直す

## Q4 open | human | 2026-12-12T11:06:49Z#approval | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 61008d92 で閉じてよいか決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 61008d92 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で作業する PM（Claude Code・Codex CLI のどちらでも同じ）と、その依頼者です。
    
    PM が初回合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。直す前はこの番の `needs:` に問いの書き方の1行しかありませんでした。直したあとは、人宛ての依頼が開いていなければ次の1行も出ます（実際の出力をそのまま写します）。
    
    > needs: 変更を選んでもらう依頼を python3 pdh/scripts/pdh.py request open --file <質問のファイル> で開き、返された `<request>` を会話に出す。…（本文の中の番号の書き方の説明。初回合意を聞く番の行と同じ文なので、ここでは省きます）…変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く
    
    案内のとおりに動く PM は、再合意の問いを `request open` で開くので、問いと返事が `requests.md` に残ります。会話が切れても、次の会話で何を聞いて何と答えたかをたどれます（Brief の「会話が切れても、何を合意したかが分かる」）。人宛ての依頼がすでに開いているときは、今までどおり人の番（`waiting=human`）を返し、この行は出しません。同じ問いを二重に開く案内にならないためです。
    
    変えたのは `scripts/pdh_status.py` と `scripts/pdh_next.py` の2つで、製品のコードは 12 行を足し、1 行を書き換えました。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げました。`github-bot/`、SKILL.md・USAGE.md、Stop hook は変えていません。
    
    **利用者が確かめる方法**: この版の pdh を入れた使い捨ての製品で、チケットの初回合意を記録したあとに `scope.md` の AC を書き換えて commit し、`python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`needs:` に上の行が1行あれば成功です。続けて `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で依頼を開いて `status` を打ち直すと、1行目が `waiting=human` になり、上の行は消えます。試験で確かめるには、gate の4つの試験（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`・`test_brief_changed_after_the_agreement`・`test_no_recorded_agreement_waits_for_the_human`・`NextTest.test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`）を、チケットの `tests/gate-junit.sh` で回します。
    
    ## AC ごとの確かめ
    
    - AC1（再合意の番で、人宛ての開いている依頼が無いとき、上の行を1行出す）: 確かめた版は 54c8c25c です（その後の変更は記録だけ）。scope.md を変えた番、再合意のあとにもう一度変えた番、Brief を変えた番の3つで、status と next がこの行をちょうど1行出すことを試験で確かめました。行に AC の4つの言葉が入っていることも見ています。直す前の scripts（fb0adc6c）で同じ試験を回すと、行が0行で6つの subTest が落ちました。`など` の番と初回合意を聞く番では、この行は出ません。初回合意を聞く番の今の行は、1行のまま残っています。手でも、一時ディレクトリで再合意の番を作って出力を見ました（`evidence.md` の1行目）。
    - AC2（人宛ての依頼が開いているとき、今と同じく `waiting=human` で、この行を出さない）: 54c8c25c で、再合意の番に `request open` で依頼を開いたあと、status と next がどちらも終了コード 10・`waiting=human` を返し、行を出さないことを試験と手で確かめました（`evidence.md` の2行目）。直す前の版でも同じ動きです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1、27bb5b2a）: 依頼者への依頼を `--to 依頼者` か `--to Human` で開くと、人宛ての依頼と扱われません。そのため status・next は `waiting=agent` のままで、この行が出ます（案内に従うと同じ問いを2回聞きうる）。判定は ok にしました。PDH の記録が人宛てと扱うのは `to` が `human` の依頼だけで（`request open` の `--to` の既定値です）、直す前の版でも、この依頼は agent の番として扱われていたためです。決まりは PM 共通の決まりの「AC が言う範囲は、コードが見分ける範囲と同じにする」です。下の起票の候補に並べました。
    - 差分の読み手（review-2、27bb5b2a）: 指摘はありませんでした。
    
    ## 全体試験
    
    - 1回目（suite-1、27bb5b2a）は失敗しました。gate の試験 `tests/gate/test_pdh_worker.py` の中で、試験が作った product の worker（review-2）が、全体試験の置いた偽の `claude` を呼び、`test-all: unexpected claude invocation` で止まりました。このチケットで変えた行は、worker を起こす道に入りません。PM の見立てでは、`WorkerTest` の中に、worker を起こして待たずに終わる試験が2つあり、後片付けで試験の偽の `claude` が消えたあとに worker が `claude` を探すと、全体試験の偽の CLI（GitHub issue 202 で入れたもの）に届きます（測っていません）。
    - 2回目（suite-2、4ab77975）は通りました（shared gate: 8 processes, 321 tests, 0 skipped、`test-all: all checks passed`）。4ab77975 から候補版までに変えたのは記録（`progress.md`・`suite-pass`・`ticket.md`）だけです。
    
    ## 未確認のことと懸念
    
    - 再合意の番に入る場合のうち、試験で確かめたのは「scope.md か Brief を変えた」「再合意のあとにもう一度 scope.md を変えた」の2つです。ほかの理由で同じ番になる場合（`re-agreement` の行の形が崩れた、など）は、コードを読んで同じ道を通ると確かめただけです。
    - 実際の PM（LLM）がこの行に従って `request open` を使うかは、確かめていません。
    
    ## 起票の候補（起票していません）
    
    1. 宛先の名前で人宛てと扱われない（反例の読み手が挙げた）。`request open --to 依頼者` のように `human` 以外の名前で人に宛てた依頼は、status・next・Stop hook のどれも人宛てと扱いません。頻度: `--to` を既定のまま使えば起きません。今の記録では見つかっていません。1回の損失: その依頼のあいだ agent の番のままになり、この版からは「依頼を開く」行も出るので、同じ問いを2回聞きうる。見直す時期の案: `human` 以外の名前で人に宛てた依頼が記録に1件でも見つかったとき。
    2. `tests/gate/test_pdh_worker.py` が全体試験の偽の `claude` に届いて落ちることがある（このチケットの1回目の全体試験）。頻度: 12/12 に GitHub issue 202 が入ってから、PM が見た全体試験のうち1回。1回の損失: 全体試験を約6分取り直す。見直す時期の案: 同じ止まり方がもう1回見られたとき。
    
    ## 依頼と返し方
    
    候補版 `61008d92`（61008d92e7d01cd06859fb9a1b445d07e71e60ec）でこのチケットを閉じてよいかを決めてください。
    
    - Q4=1（推奨）候補版 61008d92 で閉じてよい。理由: 2つの AC を候補版の製品のコードで確かめ、全体試験も通っています。再合意の問いと返事が `requests.md` に残る案内が、Brief の「会話が切れても、何を合意したかが分かる」を支えます。
    - Q4=2 差し戻す（直してほしい所を書いてください）。
    
    Q4=1 と返していただければ、承認を記録し、監督が close の番を渡したあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `61008d92e7d01cd06859fb9a1b445d07e71e60ec`。初回合意の版 `be02476ebc36f8bff076765d4cc41e3fbaf62355`。
    - 全体試験を通した版（`suite-pass`）`4ab77975b5cbc5dc8a2cddad4f39a2e3f1a93dc9`。その版から候補版までに変わったファイルは `tickets/261212-101500-reagreement-turn-asks-request-open/progress.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/requests.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/suite-pass`、`tickets/261212-101500-reagreement-turn-asks-request-open/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 cancelled | human | 2026-12-12T15:08:29Z | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 61008d92 で閉じてよいか決めてください
    GitHub issue 199 のチケットが閉じて main が進み、main を取り込んで証拠と全体試験を取り直すので取り下げる（会話の Q841 は依頼者に出していない）

## Q5 open | human | 2026-12-12T15:18:05Z#approval | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 a940e4bf で閉じてよいか決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 a940e4bf で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で作業する PM（Claude Code・Codex CLI のどちらでも同じ）と、その依頼者です。
    
    PM が初回合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。直す前はこの番の `needs:` に問いの書き方の1行しかありませんでした。直したあとは、人宛ての依頼が開いていなければ次の1行も出ます（実際の出力をそのまま写します）。
    
    > needs: 変更を選んでもらう依頼を python3 pdh/scripts/pdh.py request open --file <質問のファイル> で開き、返された `<request>` を会話に出す。…（本文の中の番号の書き方の説明。初回合意を聞く番の行と同じ文なので、ここでは省きます）…変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く
    
    案内のとおりに動く PM は、再合意の問いを `request open` で開くので、問いと返事が `requests.md` に残ります。会話が切れても、次の会話で何を聞いて何と答えたかをたどれます（Brief の「会話が切れても、何を合意したかが分かる」）。人宛ての依頼がすでに開いているときは、今までどおり人の番（`waiting=human`）を返し、この行は出しません。同じ問いを二重に開く案内にならないためです。
    
    変えたのは `scripts/pdh_status.py` と `scripts/pdh_next.py` の2つで、製品のコードは 12 行を足し、1 行を書き換えました。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げました。`github-bot/`、SKILL.md・USAGE.md、Stop hook は変えていません。
    
    **利用者が確かめる方法**: この版の pdh を入れた使い捨ての製品で、チケットの初回合意を記録したあとに `scope.md` の AC を書き換えて commit し、`python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`needs:` に上の行が1行あれば成功です。続けて `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で依頼を開いて `status` を打ち直すと、1行目が `waiting=human` になり、上の行は消えます。試験で確かめるには、gate の4つの試験（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`・`test_brief_changed_after_the_agreement`・`test_no_recorded_agreement_waits_for_the_human`・`NextTest.test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`）を、チケットの `tests/gate-junit.sh` で回します。
    
    ## AC ごとの確かめ
    
    12/13 に、GitHub issue 199 のチケットが閉じた main（2be78f7e）をこの枝に取り込み（773e37a2。ぶつかりなし）、下の確かめを取り直しました。取り込んだ変更は `scripts/pdh.py` などで、このチケットが変えた行には触れていません。`product-brief.md` も変わっていないので、再合意は要りませんでした。
    
    - AC1（再合意の番で、人宛ての開いている依頼が無いとき、上の行を1行出す）: 確かめた版は d48f20c9 です（その後の変更は記録だけ）。scope.md を変えた番、再合意のあとにもう一度変えた番、Brief を変えた番の3つで、status と next がこの行をちょうど1行出すことを試験で確かめました。行に AC の4つの言葉が入っていることも見ています。直す前の scripts（main の 2be78f7e）で同じ試験を回すと、行が0行で6つの subTest が落ちました。`など` の番と初回合意を聞く番では、この行は出ません。初回合意を聞く番の今の行は、1行のまま残っています。手でも、一時ディレクトリで再合意の番を作って出力を見ました（`evidence.md` の1行目）。
    - AC2（人宛ての依頼が開いているとき、今と同じく `waiting=human` で、この行を出さない）: d48f20c9 で、再合意の番に `request open` で依頼を開いたあと、status と next がどちらも終了コード 10・`waiting=human` を返し、行を出さないことを試験と手で確かめました（`evidence.md` の2行目）。直す前の版でも同じ動きです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1、27bb5b2a）: 依頼者への依頼を `--to 依頼者` か `--to Human` で開くと、人宛ての依頼と扱われません。そのため status・next は `waiting=agent` のままで、この行が出ます（案内に従うと同じ問いを2回聞きうる）。判定は ok にしました。PDH の記録が人宛てと扱うのは `to` が `human` の依頼だけで（`request open` の `--to` の既定値です）、直す前の版でも、この依頼は agent の番として扱われていたためです。決まりは PM 共通の決まりの「AC が言う範囲は、コードが見分ける範囲と同じにする」です。main を取り込んだあと、PM が同じ場面をこの版（1d80d193）で試し直し、同じ結果でした。この件は起票しないと決まっています（会話の Q853=1）。
    - 差分の読み手（review-2、27bb5b2a）: 指摘はありませんでした。取り込んだ main の変更はこのチケットの差分に入らないので、読み直しは求められませんでした。
    
    ## 全体試験
    
    - 取り込んだあとの版（suite-3、90f128c0）で通りました（shared gate: 8 processes, 322 tests, 0 skipped、`test-all: all checks passed`）。90f128c0 から候補版までに変えたのは記録だけです。
    - 12/12 の1回目（suite-1、27bb5b2a）は、gate の試験 `tests/gate/test_pdh_worker.py` の worker が全体試験の偽の `claude` に届いて止まりました。このチケットの変更は worker を起こす道に入りません。2回目（suite-2、4ab77975）は通りました。
    
    ## 未確認のことと懸念
    
    - 再合意の番に入る場合のうち、試験で確かめたのは「scope.md か Brief を変えた」「再合意のあとにもう一度 scope.md を変えた」の2つです。ほかの理由で同じ番になる場合（`re-agreement` の行の形が崩れた場合など）は、コードを読んで同じ道を通ると確かめただけです。
    - 実際の PM（LLM）がこの行に従って `request open` を使うかは、確かめていません。
    
    ## 起票の候補
    
    `tests/gate/test_pdh_worker.py` が全体試験の偽の `claude` に届く件は、GitHub issue 208 で起票済みです。
    
    ## 依頼と返し方
    
    候補版 `a940e4bf`（a940e4bf870b94c571460c8972b22992c47cf1ab）でこのチケットを閉じてよいかを決めてください。
    
    - Q5=1（推奨）候補版 a940e4bf で閉じてよい。理由: 2つの AC を候補版の製品のコードで確かめ、全体試験も通っています。再合意の問いと返事が `requests.md` に残る案内が、Brief の「会話が切れても、何を合意したかが分かる」を支えます。
    - Q5=2 差し戻す（直してほしい所を書いてください）。
    
    Q5=1 と返していただければ、承認を記録し、監督が close の番を渡したあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `a940e4bf870b94c571460c8972b22992c47cf1ab`。初回合意の版 `be02476ebc36f8bff076765d4cc41e3fbaf62355`。
    - 全体試験を通した版（`suite-pass`）`90f128c08925ade76acc3572b19fc50af696a47b`。その版から候補版までに変わったファイルは `tickets/261212-101500-reagreement-turn-asks-request-open/progress.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/suite-pass`、`tickets/261212-101500-reagreement-turn-asks-request-open/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q5 cancelled | human | 2026-12-12T15:27:23Z | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 a940e4bf で閉じてよいか決めてください
    GitHub issue 185 のチケットが閉じて main が進み、main を取り込んで証拠と全体試験を取り直すので取り下げる（会話の Q842 は依頼者に出していない）

## Q6 open | human | 2026-12-12T15:33:59Z#approval | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 0b432ae2 で閉じてよいか決めてください
    pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 0b432ae2 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で作業する PM（Claude Code・Codex CLI のどちらでも同じ）と、その依頼者です。
    
    PM が初回合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返します。直す前はこの番の `needs:` に問いの書き方の1行しかありませんでした。直したあとは、人宛ての依頼が開いていなければ次の1行も出ます（実際の出力をそのまま写します）。
    
    > needs: 変更を選んでもらう依頼を python3 pdh/scripts/pdh.py request open --file <質問のファイル> で開き、返された `<request>` を会話に出す。…（本文の中の番号の書き方の説明。初回合意を聞く番の行と同じ文なので、ここでは省きます）…変更を選ぶ人の返事をすでに python3 pdh/scripts/pdh.py request close で残してあるなら、依頼は開かず、その質問番号と本人が選んだ内容を `re-agreement` の行の `人の明示回答` の欄に書く
    
    案内のとおりに動く PM は、再合意の問いを `request open` で開くので、問いと返事が `requests.md` に残ります。会話が切れても、次の会話で何を聞いて何と答えたかをたどれます（Brief の「会話が切れても、何を合意したかが分かる」）。人宛ての依頼がすでに開いているときは、今までどおり人の番（`waiting=human`）を返し、この行は出しません。同じ問いを二重に開く案内にならないためです。
    
    変えたのは `scripts/pdh_status.py` と `scripts/pdh_next.py` の2つで、製品のコードは 12 行を足し、1 行を書き換えました。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げました。`github-bot/`、SKILL.md・USAGE.md、Stop hook は変えていません。
    
    **利用者が確かめる方法**: この版の pdh を入れた使い捨ての製品で、チケットの初回合意を記録したあとに `scope.md` の AC を書き換えて commit し、`python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`needs:` に上の行が1行あれば成功です。続けて `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で依頼を開いて `status` を打ち直すと、1行目が `waiting=human` になり、上の行は消えます。試験で確かめるには、gate の4つの試験（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`・`test_brief_changed_after_the_agreement`・`test_no_recorded_agreement_waits_for_the_human`・`NextTest.test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`）を、チケットの `tests/gate-junit.sh` で回します。
    
    ## AC ごとの確かめ
    
    12/13 に、GitHub issue 199 のチケットが閉じた main（2be78f7e、773e37a2 で取り込み）と、GitHub issue 185 のチケットが閉じた main（9074343c、9644c6a6 で取り込み）をこの枝に取り込み、下の確かめを取り直しました。どちらもぶつかりはありませんでした。取り込んだ変更は `scripts/pdh.py`・`tests/gate/test_pdh_status.py` などで、このチケットが変えた行には触れていません。`product-brief.md` も変わっていないので、再合意は要りませんでした。
    
    - AC1（再合意の番で、人宛ての開いている依頼が無いとき、上の行を1行出す）: 確かめた版は f305986c です（その後の変更は記録だけ）。scope.md を変えた番、再合意のあとにもう一度変えた番、Brief を変えた番の3つで、status と next がこの行をちょうど1行出すことを試験で確かめました。行に AC の4つの言葉が入っていることも見ています。直す前の scripts（main の 9074343c）で同じ試験を回すと、行が0行で6つの subTest が落ちました。`など` の番と初回合意を聞く番では、この行は出ません。初回合意を聞く番の今の行は、1行のまま残っています。手でも、一時ディレクトリで再合意の番を作って出力を見ました（`evidence.md` の1行目）。
    - AC2（人宛ての依頼が開いているとき、今と同じく `waiting=human` で、この行を出さない）: f305986c で、再合意の番に `request open` で依頼を開いたあと、status と next がどちらも終了コード 10・`waiting=human` を返し、行を出さないことを試験と手で確かめました（`evidence.md` の2行目）。直す前の版でも同じ動きです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1、27bb5b2a）: 依頼者への依頼を `--to 依頼者` か `--to Human` で開くと、人宛ての依頼と扱われません。そのため status・next は `waiting=agent` のままで、この行が出ます（案内に従うと同じ問いを2回聞きうる）。判定は ok にしました。PDH の記録が人宛てと扱うのは `to` が `human` の依頼だけで（`request open` の `--to` の既定値です）、直す前の版でも、この依頼は agent の番として扱われていたためです。決まりは PM 共通の決まりの「AC が言う範囲は、コードが見分ける範囲と同じにする」です。main を取り込むたびに、PM が同じ場面を試し直し（1d80d193 と 20310981）、同じ結果でした。この件は起票しないと決まっています（会話の Q853=1）。
    - 差分の読み手（review-2、27bb5b2a）: 指摘はありませんでした。取り込んだ main の変更はこのチケットの差分に入らないので、読み直しは求められませんでした。
    
    ## 全体試験
    
    - 2回目に取り込んだあとの版（suite-4、ed28c28c）で通りました（shared gate: 8 processes, 325 tests, 0 skipped、`test-all: all checks passed`）。ed28c28c から候補版までに変えたのは記録だけです。1回目に取り込んだあとの版（suite-3、90f128c0）も通っていました。
    - 12/12 の1回目（suite-1、27bb5b2a）は、gate の試験 `tests/gate/test_pdh_worker.py` の worker が全体試験の偽の `claude` に届いて止まりました。このチケットの変更は worker を起こす道に入りません。2回目（suite-2、4ab77975）は通りました。
    
    ## 未確認のことと懸念
    
    - 再合意の番に入る場合のうち、試験で確かめたのは「scope.md か Brief を変えた」「再合意のあとにもう一度 scope.md を変えた」の2つです。ほかの理由で同じ番になる場合（`re-agreement` の行の形が崩れた場合など）は、コードを読んで同じ道を通ると確かめただけです。
    - 実際の PM（LLM）がこの行に従って `request open` を使うかは、確かめていません。
    
    ## 起票の候補
    
    `tests/gate/test_pdh_worker.py` が全体試験の偽の `claude` に届く件は、GitHub issue 208 で起票済みです。
    
    ## 依頼と返し方
    
    候補版 `0b432ae2`（0b432ae2082278239668a734ad70a53e8fd6b35a）でこのチケットを閉じてよいかを決めてください。
    
    - Q6=1（推奨）候補版 0b432ae2 で閉じてよい。理由: 2つの AC を候補版の製品のコードで確かめ、全体試験も通っています。再合意の問いと返事が `requests.md` に残る案内が、Brief の「会話が切れても、何を合意したかが分かる」を支えます。
    - Q6=2 差し戻す（直してほしい所を書いてください）。
    
    Q6=1 と返していただければ、承認を記録し、監督が close の番を渡したあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `0b432ae2082278239668a734ad70a53e8fd6b35a`。初回合意の版 `be02476ebc36f8bff076765d4cc41e3fbaf62355`。
    - 全体試験を通した版（`suite-pass`）`ed28c28cd7756b19bb5d4bccc4dbe773d83aa982`。その版から候補版までに変わったファイルは `tickets/261212-101500-reagreement-turn-asks-request-open/progress.md`、`tickets/261212-101500-reagreement-turn-asks-request-open/suite-pass`、`tickets/261212-101500-reagreement-turn-asks-request-open/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q6 closed | human | 2026-12-12T20:44:40Z@53effabdd55140efa1fad60508e6ac87dc855efa | pdh（GitHub issue 187）: 再合意を求める番の status・next が依頼を pdh.py request open で開くよう案内するチケットを、候補版 0b432ae2 で閉じてよいか決めてください
    Q843=1（記録の Q6。12/13、依頼者の発言「おけ」。そのとき出ていた問いは Q843 だけ。候補版 0b432ae2 で閉じてよい。監督が伝えた依頼者の答え）

