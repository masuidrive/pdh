## Q1 open | human | 2026-12-07T23:15:32Z#human-agreement | Q1. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit 0b6beee（チケット `tickets/261207-230952-no-needless-reagreement/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を今のコードと使い捨ての製品で確かめた `ac-check` 2行、AC の読み手（ac-read-1、claude）の答えと指摘と処置を書いた `ac-read` の行。
    
    今の main（scripts は 6375771 と同じ）で起きていること（使い捨ての製品で `status` と `next` を回して再現した）:
    
    - 合意の前に `ac-check` か `ac-read` の行が足りないと、`missing:` が「合意した版の Brief・scope・ac-check・ac-read（… at the agreement <今の HEAD> has no ac-check line for: …。合意の前に AC の前提を実物で確かめた記録が要る。後から足すには再合意が要る）」になる。まだ合意していないので、行を足して commit すれば済む（`next:` と `needs:` はそう言っている）。このチケットを起票したときにも、この文が出た。
    - 合意の行（`first-agreement`）の SHA を、末尾1文字を変えた SHA、別の branch の commit、起票する前の commit にすると、どれも `re-agreement` の行を記録し人間（依頼者）に変更を選んでもらうよう案内する。末尾1文字を変えた SHA の `missing:` は `fatal: Needed a single revision` だけで、SHA も出ない。案内のとおりに `re-agreement` の行を記録しても、同じ誤りで止まる（`check_tree` は、再合意があっても合意の SHA が HEAD の祖先かを調べ、その版の `scope.md` を読む）。
    
    案内のとおりに PM が再合意を記録すると、依頼者に要らない合意の依頼が行き、答えるまでチケットが止まります（Brief の困り事「聞かなくてよいことを聞き」）。
    
    誰が何をできるようになるか: PDH を入れた製品で、agent は、合意の前に記録が足りないときは行を書き足して初回合意を求めに進み、合意の行の SHA を書き違えたときは SHA を直して commit するだけで済む。依頼者には、どちらの場面でも再合意の依頼が来なくなる。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の PDH を入れた製品で、チケットの `progress.md` に `first-agreement` の行が無く、`ac-check` の行が無い AC があるか `ac-read` の行が無いとき、`pdh.py status` と `pdh.py next` が返す `missing:` の行は、再合意が要るとも、合意した版があるとも書かず（「at the agreement」「合意した版」「再合意」のどれも含まない）、`ac-check` の行が無い AC があればその原文を、無ければ `ac-read` の行が無いことを示す。ただし、`missing:` の行が worker の終了、worker の結果を受け取った記録、起こせる worker、人間（依頼者）の返事を示すときは、そのときの番と案内は今のままとする（GitHub issue 142 の1つ目）。
    - このチケットの版の PDH を入れた製品で、チケットの `progress.md` に `first-agreement` の行が1つだけあり、その SHA が40桁か64桁の小文字の16進で、この repo の commit を指さないとき、HEAD の祖先でない commit を指すとき、またはチケットの `scope.md` を含まない commit を指すとき、`pdh.py status` と `pdh.py next` は agent の番を返し、`re-agreement` の行を記録することも人間（依頼者）に変更を選んでもらうことも案内せず、`first-agreement` の行の SHA を合意を聞いた版の完全な SHA に直して commit するよう案内する。`missing:` の行には、その SHA と、この3つを書いた順に調べて最初に当たったものを出す。ただし、`missing:` の行が worker の終了、worker の結果を受け取った記録、起こせる worker、人間（依頼者）の返事を示すときは、そのときの番と案内は今のままとする（GitHub issue 142 の2つ目）。
    
    PM が決まりで選んだこと（理由の決まりは `progress.md` にある）:
    
    - SHA の誤りとして案内を変えるのは、`re-agreement` の行を記録しても通らない3つの形（commit を指さない、HEAD の祖先でない、チケットの `scope.md` を含まない）だけにしました。SHA がチケットの `scope.md` を含む HEAD の祖先を指し、その版に `ac-check` か `ac-read` の行が足りない形は入れていません。記録からは、合意のあとに行を足したときと見分けられず、そこで「SHA を直せば済む」と案内すると、合意の前に確かめていない AC で作られるためです（Brief の許せない失敗「合意していない AC で作られる」）。この形の案内は今のまま再合意です。
    - 合意の前の `missing:` から「合意した版」も外すことを1つ目の AC に入れました。issue の「at the agreement」と同じく、まだ無い合意があるように読める語だからです。
    - AC の読み手の指摘のうち、AC の文が閉じていないもの5つ（3つの語を禁じるだけで意味を書いていない、worker や人の番で `missing:` が差し替わる、大文字の16進、依頼が開いているときの番、3つの形が重なるときにどれを出すか）は、AC の文を直しました。
    - 読み手が挙げた「AC が扱っていない場面」は AC に入れていません（依頼者の決まり「この issue の起きることを直すのに要るものだけを AC に入れる」）。合意のあとに scope や Brief を変えたときの再合意の案内は、今の通常の試験が見張ります。ほかは下の「今回やらないこと」と起票の候補に回しました。
    - 別の進め方（`next --alternatives`）は回していません。変えるのは `missing:` と案内の文だけで、1行目の形、番、終了コードは変えないためです。
    
    変わること: 合意の前に行が足りないときの `missing:` の文と、合意の行の SHA が上の3つの形のときの `missing:` と案内（`status` の `next:`、`next` の `needs:`）。番（agent）と終了コードは今と同じです。合意のあとに行が足りないときと、scope や Brief を変えたときの再合意の案内、`pdh.py ready` の文は変わりません。
    
    確かめられなかった前提: 直したあとの動きは、まだ実装していないので確かめていません。今の動きは、使い捨ての製品で `status` と `next` を回して確かめました（合意の前に `ac-read` の行が無いときの `next` は、AC の読み手を起こすので、このチケットの起票のときの出力で確かめました）。
    
    今回やらないこと:
    
    - 合意の行の SHA が、チケットの `scope.md` を含む HEAD の祖先を指し、その版に `ac-check` か `ac-read` の行が足りないとき（上の理由。回答の欄が空の `first-agreement` の行を `ac-read` の行より先に書いたときもここに当たり、`docs/known-limits.md` に1行ある。12/08 に依頼者が受け入れた）。
    - 人宛ての依頼を2つ開いて後の番号を取り下げたときの `status`（`docs/known-limits.md` に1行ある。12/08 に依頼者が受け入れた）。
    - `pdh.py ready` と全体試験の前の検査の誤りの文（合意の SHA を渡して呼ぶので、合意のあとの文のままでよい）。
    - 起票の候補（起票していない）: 履歴の書き換えで合意を聞いた版が消えたときの案内（直す前も再合意を記録して通らない）。書き違えた SHA を最初の合意として書いた `re-agreement` の行が、SHA を直したあとに止まること（直す前の版の案内どおりに記録したチケットにだけ起きる）。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。このチケットの読み手と全体試験は、入れ替える前の `pdh/` が起こします。チケットの中で入れ替えない理由は #113・#134 と同じです（close は squash merge で、ブランチの commit は main に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。
    
    **依頼と返し方**
    
    1. (推奨) **この AC（commit 0b6beee の `scope.md`）と、閉じたあとにすることで合意する**。得るもの: 合意の前に行が足りないときと、合意の行の SHA が commit を指さない・HEAD の祖先でない・`scope.md` を含まないときに、`status` と `next` が再合意を案内しなくなり、PM が依頼者に要らない合意の依頼を出さなくなる。失うもの: SHA が `scope.md` を含む祖先で行が足りない形は、今のまま再合意を案内する。推す理由: Brief の困り事「聞かなくてよいことを聞き」を issue の2つの場面で無くしつつ、Brief の許せない失敗「合意していない AC で作られる」を防ぐ案内（合意のあとに行を足したときの再合意）を残せるため。
    2. **SHA が `scope.md` を含む祖先で行が足りない形も、SHA を直す案内にする**。得るもの: その形の書き違いでも再合意を案内しなくなる。失うもの: 合意のあとに `ac-check` か `ac-read` の行を足したときも「SHA を直す」と案内され、PM が行のある版に SHA を書き換えると、合意の前に確かめていない AC で作られる。回答の欄が空の行を先に書いたときの扱い（依頼者が 12/08 に受け入れた known-limits の行）も変わる。
    3. **ほかの直し**。直してほしい所をそのまま書いてください。
    
    `Q1=1` のように番号で返してください。1 なら、返事を `first-agreement` の行に記録して commit し、`./ticket.sh start` で実装に進みます。2 か 3 なら、`scope.md` を直して前提を確かめ直し、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-07T23:16:39Z@c49db888fe4021a78ddc50b1c5fd2081e7585a2d | Q1. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1（会話の Q320）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言い、#142 を進めると決めた。選んだ理由: AC は2つとも閉じた言い方で、SHA の誤りの形を3つに限り、番と案内を今のままにする場合も4つに限っている。2 は、合意のあとに行を足した場合にも「SHA を直す」と出し、Brief の許せない失敗「合意していない AC で作られる」に当たるので選ばない。AC の外の場面を起票の候補にした扱いは、依頼者の決まり（起きることを直すのに要るものだけを AC に入れる）のとおり

## Q2 open | human | 2026-12-07T23:26:51Z#question | Q2. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: AC の文を、今の振る舞いのとおりに2か所直した版（commit 3828715）に合意し直してください。実装は変えません。
    Q2. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: AC の文を、今の振る舞いのとおりに2か所直した版（commit 3828715）に合意し直してください。実装は変えません。
    
    **背景と理由**　実装の worker が作った候補（commit 6f68c11）を、使い捨ての製品で初回合意の版（0b6beee）と比べました。issue の2つの場面は直っています（agent の番で、合意の前は行の無い AC を示し、SHA の誤りは SHA と当たった形を示して SHA を直すよう案内する）。ただ、合意した AC の文の「ただし」の書き方が、次の2つの場面で候補の動きと食い違うと読めます。どちらも候補のほうが issue の求める動きで、直すのは文です。
    
    1. 人宛ての依頼が開いているときに、合意の行の SHA が誤っている場面（2つ目の AC）。
       - `next` は、どちらの版も human の番を返します（依頼が開いていれば human の番にする、今の作り）。`next` の `missing:` は替わらないので、合意した文の「ただし」に当たらず、「agent の番を返し」が求められると読めます。
       - `status` は、どちらの版も human の番で `missing:` は人間（依頼者）の返事です。`needs:` の「返事を待つあいだに進められる作業」は、初回合意の版が `re-agreement` の記録、候補が SHA を直すことです。合意した文の「ただし…そのときの番と案内は今のまま」は、ここに再合意の案内を残すと読めます。
    2. `ac-check` の行の形が誤っている場面（1つ目の AC。欄に縦棒を書いたなど）。どちらの版も `missing:` は行の形の誤り（「progress.md:1: expected ac-check」で始まる）を示し、行の無い AC の原文は出ません。合意した文は、この場面でも AC の原文を示すと読めます。
    
    合意した文のままにするには、上の1で、依頼が開いていても `next` だけ agent の番を返す分岐を足し、`status` の進められる作業に再合意の案内を残すことになります。どちらも issue と逆の向きの変更です。
    
    変える文（全文は commit 3828715 の `scope.md`）:
    
    - 1つ目の AC: 条件に「`ac-check` と `ac-read` の行がどれも形の誤り（欄の数の違いか空の欄）を持たず」を足す。ほかは同じ。
    - 2つ目の AC: 「ただし」の文を次のとおりに置き換える。
      - 前: 「ただし、`missing:` の行が worker の終了、worker の結果を受け取った記録、起こせる worker、人間（依頼者）の返事を示すときは、そのときの番と案内は今のままとする」
      - 後: 「ただし、走っている worker か受け取っていない worker の結果があるとき（`missing:` の行が worker の終了か worker の結果を受け取った記録を示す）は、番と案内は今のままとする。人宛ての依頼が開いているときは、番は今のまま人間（依頼者）とし、`status` の `missing:` の行は今のまま人間（依頼者）の返事を示す。このときも `re-agreement` の行の記録と人間（依頼者）に変更を選んでもらうことは案内せず、SHA を直して commit することを、返事を待つあいだに進められる作業として案内する」
      - 「起こせる worker」は、この番（合意の行の SHA の誤り）では出ないので外しました（続けて失敗した worker を数えるのは、合意の前の AC の読み手と、実装と読み手の番だけ）。
    
    変えた2つの AC の `ac-check` の行（使い捨ての製品で、初回合意の版と候補を比べた結果）は、同じ commit 3828715 に入れました。
    
    **依頼と返し方**
    
    1. (推奨) **直した文（commit 3828715 の `scope.md`）で合意し直す**。得るもの: AC の文が、issue の2つの場面と、依頼が開いているとき・行の形が誤っているときの振る舞いを、候補のとおりに言い表す。完了の承認のときに、文と動きの食い違いで差し戻すことが無くなる。失うもの: 無し（実装と試験は変えない）。推す理由: Brief の許せない失敗「満たしていない AC があるのに完了と言われる」を避けるため、文を動きに合わせる。
    2. **合意した文のままにする**。得るもの: AC の文は変わらない。失うもの: 文を満たすために、依頼が開いていても `next` だけ agent の番を返す分岐を足し、`status` の進められる作業に再合意の案内を残す。issue が直したい「要らない再合意の案内」が、依頼が開いているときに残る。
    3. **ほかの直し**。直してほしい所をそのまま書いてください。
    
    `Q2=1` のように番号で返してください。1 なら、`re-agreement` の行（最初の合意 0b6beee、改訂後 3828715）を記録して commit し、証拠を取って先に進みます。2 なら `scope.md` を初回合意の文に戻し、実装を直します。

## Q2 closed | human | 2026-12-07T23:28:14Z@1c9be4e901600e856cb53032edf2bd84f536dc8c | Q2. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: AC の文を、今の振る舞いのとおりに2か所直した版（commit 3828715）に合意し直してください。実装は変えません。
    Q2（会話の Q321）=1: 監督が選んだ（依頼者の答えではない）。選んだ理由: 2 は、依頼が開いているときに `next` だけ agent の番を返す分岐と、`status` に再合意の案内を残すことを求め、issue 142 が無くしたい「要らない再合意の案内」を残す。1 は実装と試験を変えず、AC の文を、依頼が開いているときと行の形が誤っているときの候補の動き（どちらも直す前の版と同じ番）に合わせて閉じる。外した「起こせる worker」は、続けて失敗した worker を数える番（合意の前の AC の読み手、実装と読み手の番）で出るもので、合意の行の SHA の誤りの番では出ないと PM が確かめた

## Q3 open | human | 2026-12-08T00:32:35Z#approval | Q3. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 3defc64766586cfc2b8f1b1efee7590a0ad0632f でこのチケットを閉じてよいかを選んでください。
    Q3. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 3defc64766586cfc2b8f1b1efee7590a0ad0632f でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_next.py` と `scripts/README.md` の1行です。この repo に入っている `pdh/` の写しは入れ替えていません（閉じたあとに入れ替えます）。PDH を入れた製品の PM（coding agent）は、次の2つの場面で、依頼者に聞かずに記録を足すか SHA を直すだけで先へ進めるようになります。
    
    1. 合意の前（`progress.md` に `first-agreement` の行が無い）に `ac-check` か `ac-read` の行が足りないとき、`status` と `next` の `missing:` は「合意前の AC の記録（… に ac-check の行が無い AC: <AC の原文>）」か「合意前の AC の記録（… に ac-read の行が無い）」になります。
       - 前の版（0b6beee。main の 6375771 と scripts は同じ）は「合意した版の Brief・scope・ac-check・ac-read（… at the agreement <今の HEAD> has no ac-check line for: …。… 後から足すには再合意が要る）」と書いていました。
       - 合意のあと（`pdh.py ready` と全体試験の前の検査）の文は前の版のままです。合意のあとに行が足りないときは、再合意が要るのが正しいからです。
    2. `first-agreement` の行の SHA が、この repo の commit を指さない、HEAD の祖先でない、チケットの `scope.md` を含まない、のどれかのとき、`status` と `next` は agent の番で、`missing:` に「first-agreement の SHA <SHA>（<この3つを書いた順に調べて最初に当たったもの>）」を出し、「first-agreement の行の SHA を、合意を聞いた版の完全な SHA に直して commit する」と案内します。`re-agreement` の行の記録と、依頼者に変更を選んでもらうことは案内しません。
       - 前の版は `re-agreement` の行を記録するよう案内し、`missing:` には git の誤り（64桁の SHA では「fatal: Needed a single revision」）が出ていました。案内のとおりに記録しても、同じ誤りで止まりました。
       - `next --request`、`next --alternatives`、全体試験が終わって受け取っていないあいだに SHA を誤らせたときの1回目の `next` も、同じ案内を出します。
       - AC の「今のまま」のとおり、worker が走っているあいだと結果を受け取っていないとき、人宛ての依頼が開いているときの番は前の版と同じです。依頼が開いているときの `status` は、返事を待つあいだに進められる作業として SHA を直すことを案内します。
       - `first-agreement` の行の形の誤り（大文字の SHA、行が複数）の案内は前の版のままです。
    
    ## 確かめたことと、確かめる方法
    
    - 2つの AC は、製品のコードが今と同じ版（27f0bd7）で確かめました（`evidence.md` の AC ごとの行）。
      - 1つ目の AC: `tests/gate/test_pdh_status.py` の `test_missing_ac_records_before_agreement_do_not_call_for_reagreement` と、チケットの試験 `tests/test_unchanged_turns.py` の3件が通りました。チケットの試験は、使い捨ての製品で候補と 0b6beee の scripts の出力を並べて比べます。読み手が走っている・結果を受け取っていない・続けて失敗した、人宛ての依頼が開いている、の4つの場面で、`missing:` が worker や人の返事を示す回は出力が前の版と同じことを確かめました。`missing:` が記録を示す回は、3つの語（at the agreement、合意した版、再合意）を含まないことを確かめました。
      - 2つ目の AC: `test_invalid_first_agreement_sha_is_repaired_before_work_can_continue`（4つの SHA で `status`・`next`・`next --request`・`next --alternatives`、SHA を戻すと PDH-plan-tests に進む）と、全体試験を受け取る回の試験、形の誤りと製品を変えたときは今のままの試験3件、チケットの試験4件（worker の番と依頼が開いているときを前の版と比べる。SHA が正しいときと形が違うときの記録の案内、`ready` の文は前の版と同じ）が通りました。
      - 試験と AC の対応は `tests/coverage.tsv`（C1 が 9 行、C2 が 14 行）、結果は `coverage-results.json` にあります。
      - 確かめる方法: チケットの worktree で `bash tickets/261207-230952-no-needless-reagreement/tests/gate-junit.sh <JUnit の出力先の絶対パス> <試験の名前か .py のパス>...` を打ちます。試験の名前は `tests/coverage.tsv` の test の欄にあります（`::` を `.` に替えて渡す）。
      - 直す前の版と比べる方法: 同じコマンドに `GATE_SCRIPTS_REVISION=0b6beee91015477b2bc1e5911f33b6cf034b7b6d` を付けると、`scripts/` だけが前の版になります。`tests/gate/test_pdh_status.py` に足した6件のうち、直しを確かめる3件が落ち（23 の subTest）、今のままを確かめる3件は通ります。チケットの試験は、直しを確かめる3件が落ちて、今のままを確かめる4件は通ります（`coverage-results.json` の manual の行 `old-version` と `before-review-fix`）。
    - 全体試験は、この repo の `next`（直す前の `pdh/`）が f070b40 で回して通りました（約18分、「test-all: all checks passed」）。f070b40 から候補版までに変わったのは、チケットの記録（`suite-pass`、`workers.json`、`checklist.md`、`progress.md`）だけです。
    - 読み手と、その指摘への処置:
      - AC の読み手（ac-read-1、合意の前）: 指摘 11 件を、AC の書き直しか、起票の候補か、PM の決めた決まりで扱いました（`progress.md` の `ac-read` の行）。
      - 反例の読み手（review-1）: 全体試験が終わって受け取っていないあいだに SHA を誤らせると、1回目の `next` が SHA を直す案内を出さない、と示しました。PM が再現し、`next --alternatives` も同じだと確かめました。前の版も同じ `needs:` でしたが、2つ目の AC の文のとおりでないので直しました（ff54bca）。直す前の c21c8e5 の scripts で落ちる試験を足しました。
      - 差分の読み手（review-2、差分の全体）: 指摘は「AC より多いこと」の1件だけでした。上の直しで、`first-agreement` の行の形の誤りのときにも案内が付く、という指摘です。コードレビューの決まりで消しました（7afb727）。案内を付けてよいと書いたのは、PM の直しの依頼でした。
      - 差分の読み手（review-3、直しの差分）: 前の指摘は直った、直しが持ち込んだ指摘は無し、でした。
      - 実装の worker は3回（implement-1〜3、Codex。同じ会話を再開）起こしました。Codex の設定が変わっていないことを、毎回起こしたあとに確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（会話の Q320、記録の Q1）と AC の再合意（会話の Q321、記録の Q2）は、どちらも監督が選んだものです。依頼者が自分で答えたのではありません。再合意では、依頼が開いているときの番と、行の形が誤っているときの扱いを、候補の動きに合わせて AC の文を閉じました（実装は変えていません）。
    - 2つ目の AC の「ただし」は、括弧の中の `missing:` の行で見分ける読み方をとりました。括弧の外の文で読むと、全体試験が終わって受け取っていないときの `status` に再合意の案内を残すことになり、issue と逆の向きになるからです（`progress.md` に理由）。
    - 並行して GitHub issue 143 のチケットが `tests/gate/test_pdh_status.py` と `skills/pdh/` を変えます。このチケットは `skills/pdh/` を変えていません。`tests/gate/test_pdh_status.py` には、試験を `NextTest` の最後のまとまった場所に足しました。閉じる前の merge-tree での確かめは監督が行います。
    - 閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    - known-limits に足した行はありません。
    - 起票の候補（GitHub には書いていません）:
      1. 履歴の書き換え（rebase、squash など）で合意を聞いた版が消えたとき、このチケットの版は SHA を直すよう案内しますが、直す先がありません（前の版は `re-agreement` の行の記録を案内し、記録しても止まりました）。
      2. 前の版の案内どおりに、書き違えた SHA を最初の合意として `re-agreement` の行を記録したチケットでは、`first-agreement` の行の SHA を直したあと、`re-agreement` の行の形の誤りで止まり、再合意を案内します。
    
    ## 依頼と返し方
    
    1. (推奨) **候補版 3defc64 で閉じてよい**。返事を受けたら `approval` の行を記録して commit し、監督から close の番が来てから `./ticket.sh close` で閉じ、`pdh/` を入れ替えます。
    2. **閉じない**。直してほしい所か、確かめてほしい所をそのまま書いてください。
    
    `Q3=1` のように番号で返してください。

## Q3 cancelled | human | 2026-12-08T00:34:51Z | Q3. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 3defc64766586cfc2b8f1b1efee7590a0ad0632f でこのチケットを閉じてよいかを選んでください。
    main に入った 261207-231030-ac-range-closed-before-agreement（GitHub issue 143）と同じファイル（scripts/README.md、scripts/pdh.py、scripts/pdh_status.py）でぶつかり、取り込んだ版で証拠と全体試験を取り直すため（監督の指示）

## Q4 open | human | 2026-12-08T01:11:11Z#approval | Q4. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 62785b8dabba682f7b2435d8fe6ee1598f5f7ef8 でこのチケットを閉じてよいかを選んでください（前の承認の依頼 Q322 は、main に入った GitHub issue 143 のチケットと同じファイルでぶつかったので取り下げ、main を取り込んで証拠と全体試験を取り直した版です）。
    Q4. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 62785b8dabba682f7b2435d8fe6ee1598f5f7ef8 でこのチケットを閉じてよいかを選んでください（前の承認の依頼 Q322 は、main に入った GitHub issue 143 のチケットと同じファイルでぶつかったので取り下げ、main を取り込んで証拠と全体試験を取り直した版です）。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_next.py` と `scripts/README.md` の1行です。この repo に入っている `pdh/` の写しは入れ替えていません（閉じたあとに入れ替えます）。PDH を入れた製品の PM（coding agent）は、次の2つの場面で、依頼者に聞かずに記録を足すか SHA を直すだけで先へ進めるようになります。
    
    1. 合意の前（`progress.md` に `first-agreement` の行が無い）に `ac-check` か `ac-read` の行が足りないとき、`status` と `next` の `missing:` は「合意前の AC の記録（… に ac-check の行が無い AC: <AC の原文>）」か「合意前の AC の記録（… に ac-read の行が無い）」になります。
       - 前の版（0b6beee。main の 6375771 と scripts は同じ）は「合意した版の Brief・scope・ac-check・ac-read（… at the agreement <今の HEAD> has no ac-check line for: …。… 後から足すには再合意が要る）」と書いていました。
       - 合意のあと（`pdh.py ready` と全体試験の前の検査）の文は前の版のままです。合意のあとに行が足りないときは、再合意が要るのが正しいからです。
    2. `first-agreement` の行の SHA が、この repo の commit を指さない、HEAD の祖先でない、チケットの `scope.md` を含まない、のどれかのとき、`status` と `next` は agent の番で、`missing:` に「first-agreement の SHA <SHA>（<この3つを書いた順に調べて最初に当たったもの>）」を出し、「first-agreement の行の SHA を、合意を聞いた版の完全な SHA に直して commit する」と案内します。`re-agreement` の行の記録と、依頼者に変更を選んでもらうことは案内しません。
       - 前の版は `re-agreement` の行を記録するよう案内し、`missing:` には git の誤り（64桁の SHA では「fatal: Needed a single revision」）が出ていました。案内のとおりに記録しても、同じ誤りで止まりました。
       - `next --request`、`next --alternatives`、全体試験が終わって受け取っていないあいだに SHA を誤らせたときの1回目の `next` も、同じ案内を出します。
       - AC の「今のまま」のとおり、worker が走っているあいだと結果を受け取っていないとき、人宛ての依頼が開いているときの番は前の版と同じです。依頼が開いているときの `status` は、返事を待つあいだに進められる作業として SHA を直すことを案内します。
       - `first-agreement` の行の形の誤り（大文字の SHA、行が複数）の案内は前の版のままです。
    3. main に入った GitHub issue 143 の検査（AC の行のバッククォートの外の「など」を数えて agent の番を返す）と合わせました。合意の前に「など」の行と記録の欠けが両方あるとき、`missing:` は「`など` で範囲が開いている AC: <「など」の行>。… に ac-check の行が無い AC: <行の無い AC の原文>」のように両方を示します（ac-check がそろって ac-read の行が無いときは「… に ac-read の行が無い」）。案内は #143 のとおり「など」を消すものです。合意のあとと、記録の行の形が誤っているときは、#143 のとおり「など」の行だけを示します。
    
    ## 確かめたことと、確かめる方法
    
    - 2つの AC は、main を取り込んだあとの版（d41584f。製品のコードは今と同じ）で確かめ直しました（`evidence.md` の AC ごとの行）。直す前の版として比べる相手は、main の 0be9a05（初回合意の 0b6beee の scripts に #143 が入った版）です。
      - 1つ目の AC: `tests/gate/test_pdh_status.py` の `test_missing_ac_records_before_agreement_do_not_call_for_reagreement` と、「など」の行と記録の欠けが両方ある場面の試験、チケットの試験 `tests/test_unchanged_turns.py` の3件が通りました。チケットの試験は、使い捨ての製品で候補と 0be9a05 の scripts の出力を並べて比べます。読み手が走っている・結果を受け取っていない・続けて失敗した、人宛ての依頼が開いている、の4つの場面で、`missing:` が worker や人の返事を示す回は出力が前の版と同じことを確かめました。`missing:` が記録を示す回は、3つの語（at the agreement、合意した版、再合意）を含まないことを確かめました。
      - 2つ目の AC: `test_invalid_first_agreement_sha_is_repaired_before_work_can_continue`（4つの SHA で `status`・`next`・`next --request`・`next --alternatives`、SHA を戻すと PDH-plan-tests に進む）と、全体試験を受け取る回の試験、形の誤りと製品を変えたときは今のままの試験3件、チケットの試験4件（worker の番と依頼が開いているときを前の版と比べる。SHA が正しいときと形が違うときの記録の案内、`ready` の文は前の版と同じ）が通りました。
      - 試験と AC の対応は `tests/coverage.tsv`（C1 が 11 行、C2 が 14 行）、結果は `coverage-results.json` にあります。
      - 確かめる方法: チケットの worktree で `bash tickets/261207-230952-no-needless-reagreement/tests/gate-junit.sh <JUnit の出力先の絶対パス> <試験の名前か .py のパス>...` を打ちます。試験の名前は `tests/coverage.tsv` の test の欄にあります（`::` を `.` に替えて渡す）。
      - 直す前の版と比べる方法: 同じコマンドに `GATE_SCRIPTS_REVISION=0be9a056113fe6111e08116d66f69ff8058ae3c1` を付けると、`scripts/` だけが前の版になります。`tests/gate/test_pdh_status.py` に足した7件のうち、直しを確かめる4件が落ち（26 の subTest）、今のままを確かめる3件は通ります。チケットの試験は、直しを確かめる3件が落ちて、今のままを確かめる4件は通ります（`coverage-results.json` の manual の行 `old-version` と `before-review-fix`）。
    - 全体試験は、この repo の `next` が main を取り込んだ 477933e で回して通りました（約20分、「test-all: all checks passed」）。477933e から候補版までに変わったのは、チケットの記録（`suite-pass`、`workers.json`、`checklist.md`、`progress.md`）だけです。取り込む前の版でも f070b40 で通っていました。
    - `git merge-tree --write-tree main HEAD` はぶつかりません。main は取り込んだあとも進んでいて（3bcb5f8 まで）、`scripts/` と `tests/gate/` の外（USAGE.md、docs/known-limits.md、skills/pdh/SKILL.md、pdh/）が変わっています。
    - 読み手と、その指摘への処置:
      - AC の読み手（ac-read-1、合意の前）: 指摘 11 件を、AC の書き直しか、起票の候補か、PM の決めた決まりで扱いました（`progress.md` の `ac-read` の行）。
      - 反例の読み手（review-1）: 全体試験が終わって受け取っていないあいだに SHA を誤らせると、1回目の `next` が SHA を直す案内を出さない、と示しました。PM が再現し、`next --alternatives` も同じだと確かめました。前の版も同じ `needs:` でしたが、2つ目の AC の文のとおりでないので直しました（ff54bca）。直す前の c21c8e5 の scripts で落ちる試験を足しました。
      - 差分の読み手（review-2、差分の全体）: 指摘は「AC より多いこと」の1件だけでした。上の直しで、`first-agreement` の行の形の誤りのときにも案内が付く、という指摘です。コードレビューの決まりで消しました（7afb727）。案内を付けてよいと書いたのは、PM の直しの依頼でした。
      - 差分の読み手（review-3、直しの差分）: 前の指摘は直った、直しが持ち込んだ指摘は無し、でした。
      - 差分の読み手（review-4、main を取り込んだ差分）: merge の解き方と main との違いを読み、指摘は無しでした。反例の再現手順は、取り込んだ版で PM が回し直して同じ結果でした。
      - 実装の worker は3回（implement-1〜3、Codex。同じ会話を再開）起こしました。Codex の設定が変わっていないことを、毎回起こしたあとに確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（会話の Q320、記録の Q1）と AC の再合意（会話の Q321、記録の Q2）は、どちらも監督が選んだものです。依頼者が自分で答えたのではありません。再合意では、依頼が開いているときの番と、行の形が誤っているときの扱いを、候補の動きに合わせて AC の文を閉じました（実装は変えていません）。
    - 2つ目の AC の「ただし」は、括弧の中の `missing:` の行で見分ける読み方をとりました。括弧の外の文で読むと、全体試験が終わって受け取っていないときの `status` に再合意の案内を残すことになり、issue と逆の向きになるからです（`progress.md` に理由）。
    - main の取り込み（merge 9a790cf）は PM が合わせました。ぶつかったのは scripts/README.md・scripts/pdh.py・scripts/pdh_status.py です。合わせるため、#143 の試験 `test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked` の「バッククォートで囲んだ AC は数えない」の確かめを、`missing:` の「など」の部分に絞りました（行の無い AC の原文としてその AC が出るのは、2つのチケットの AC のとおりです）。ac-check がそろって ac-read の行が無いときにも両方を示すのは PM が選びました（このチケットの AC1 が ac-read の行が無いことを示すよう求めるため）。
    - 閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    - known-limits に足した行はありません。
    - 起票の候補（GitHub には書いていません）:
      1. 履歴の書き換え（rebase、squash など）で合意を聞いた版が消えたとき、このチケットの版は SHA を直すよう案内しますが、直す先がありません（前の版は `re-agreement` の行の記録を案内し、記録しても止まりました）。
      2. 前の版の案内どおりに、書き違えた SHA を最初の合意として `re-agreement` の行を記録したチケットでは、`first-agreement` の行の SHA を直したあと、`re-agreement` の行の形の誤りで止まり、再合意を案内します。
    
    ## 依頼と返し方
    
    1. (推奨) **候補版 62785b8 で閉じてよい**。返事を受けたら `approval` の行を記録して commit し、監督から close の番が来てから `./ticket.sh close` で閉じ、`pdh/` を入れ替えます。
    2. **閉じない**。直してほしい所か、確かめてほしい所をそのまま書いてください。
    
    `Q4=1` のように番号で返してください。

## Q4 closed | human | 2026-12-08T01:28:48Z@b611ef28f4fe3618a4f4e1ba2cfbfa39d00cdc59 | Q4. PDH #142（合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内する）: 候補版 62785b8dabba682f7b2435d8fe6ee1598f5f7ef8 でこのチケットを閉じてよいかを選んでください（前の承認の依頼 Q322 は、main に入った GitHub issue 143 のチケットと同じファイルでぶつかったので取り下げ、main を取り込んで証拠と全体試験を取り直した版です）。
    Q4=1（閉じてよい）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: 2つの AC の証拠と全体試験（477933e）がそろい、差分の読み手 review-2〜4 の指摘は処置済みか無し、反例の読み手の指摘は AC の文のとおりに直した、起票の候補2つは前の版からの動きなので起票で扱う。監督は 62785b8 の差分、merge-tree、AC の試験20件（候補版で通り、0be9a05 の scripts で落ちる）を自分の clone で確かめた

