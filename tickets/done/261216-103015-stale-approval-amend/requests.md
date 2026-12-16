## Q1 open | human | 2026-12-16T10:40:59Z#human-agreement | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    
    ## 何が起きているか（今の main 8bd2577a で再現した）
    
    完了承認の依頼を `pdh.py request open` で開いたあと、開いた commit に `docs/known-limits.md` の1行を `git commit --amend` でまとめ、依頼を「Q1=1 閉じてよい」で閉じると、`status` は `waiting=agent`（返事を記録に反映する番）、`next` は `reason=answered` を返した。依頼者が見ていない known-limits の行を含む版で完了承認が記録されうる（Brief の許せない失敗「承認していない版で閉じられる」）。同じ変更を別の commit で入れれば、GitHub issue 204 の直しが働き、古い依頼として取り下げを案内する。製品のファイルを amend でまとめた場合は、証拠が古くなるので承認までは進まないが、開いたままの依頼について「返事を待つ／request close」と誤って案内する。
    
    原因: 204 の判定は開いた commit を件名で探し、その commit 自身から比べる。amend した commit も同じ件名なので、まとめた変更が数えられない。初回合意の依頼の同じ形は GitHub issue 222（main の eb7c2215）が「開いた commit の親から比べる」ことで直した。
    
    ## 依頼者がすでに決めた向き（写し）
    
    - 依頼者の言葉「バグチケは全部進めて」（監督が渡した）。
    - issue 231 の本文（監督が書いた）: 「GitHub issue 222 のチケットが閉じたとき（初回合意の依頼での直し方を、完了承認の依頼にも当てられるか確かめる）」。
    - 監督の指示: 222 と同じく開いた commit の親から比べる形を読んでから始める。変わるファイルは `git diff main...HEAD` で書く。
    
    ## PM が解釈して足したこと
    
    - 完了承認の判定の起点を、開いた commit の親にする。`request open` の commit は requests.md と progress.md だけを入れるので、amend でまとめた変更のほかは数え方が今と同じになる。数えるファイル（このチケットの4つの記録以外のすべて）は変えない。
    - 製品のファイルを amend した PDH-verify-behavior の番の1行目も、別の commit のときと同じ `waiting=agent` にそろえる（AC 2。AC の読み手の指摘で足した）。
    
    ## AC（scope.md の全文）
    
    - AC: 人宛ての完了承認の依頼（`pdh.py request open` が完了承認の番で開き、`requests.md` の見出しに `#approval` が付いたもの）を開いた commit（`request open` が作る commit）に、`git commit --amend` で、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイルの変更をまとめたとき（例: 製品の `pdh/scripts/pdh-prose.txt`（配布元では `scripts/pdh-prose.txt`）に載っていて証拠を取り直さなくてよい `docs/known-limits.md` の変更）、その依頼を `pdh.py request close` で閉じてあれば、完了承認の番の `pdh.py status` と `pdh.py next` は返事を記録に反映する agent の番（`next` の `reason=answered`）を返さず、同じ変更を開いた commit のあとの別の commit で入れたときと同じく、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う
    - AC: 同じ条件で、その依頼が開いたままなら、`pdh.py status` と `pdh.py next` は、どのステップでも（例: 製品のファイルの変更をまとめて証拠が古くなった PDH-verify-behavior の番、`docs/known-limits.md` の変更をまとめた PDH-close-ticket の番）、1行目に、同じ変更を開いた commit のあとの別の commit で入れたときと同じ `waiting=`（PDH-verify-behavior の番では `waiting=agent`）を返し、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で、その依頼の番号を挙げて `pdh.py request cancel <番号>` で取り下げるよう言う。この `needs:` の行の文面は、別の commit で変えたときの今の文面（「候補版が変わったので、完了承認の依頼を … request cancel <番号> <理由> で取り下げる」）と同じ。PDH-close-ticket の番では、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う
    - AC: 完了承認の依頼を開いた commit に amend でまとめたのがこのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` だけのときは、今と同じく依頼を古いものとして扱わない（開いたままなら「返事を待つ」と `request close` の案内、閉じてあれば `next` は `reason=answered`）。開いた commit のあとの別の commit・作業ツリー・未追跡の変更の判定、開いた commit が無いとき（`request open` の commit が断られたとき）の判定、初回合意の依頼の判定も今と同じ
    - AC: `scripts/README.md` の request の節の、依頼を古いものとして扱う項目に、完了承認の依頼でも、`git commit --amend` で開いた commit にまとめた変更を数えることを書く
    - AC: main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`scripts/pdh_next.py`・`scripts/pdh_request.py`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    - AC: 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 件名を変える amend（`--amend -m` など）や reword で開いた commit が見つからなくなる場合。初回合意の依頼でも前からある別の穴で、PM の手順では開いた commit を書き換えないので決まりどおりなら起きない。監督に報告する（起票するかは監督が決める）。
    - 古い返事で書いた `approval` の行を `ready` で止めること（`docs/known-limits.md` に受け入れ済みの制約がある）。
    - `scripts/pdh_next.py`・`scripts/pdh_request.py`・`skills/` の変更。
    
    ## 確かめられなかった前提
    
    無し（AC 1〜3 の今の振る舞いは main 8bd2577a で再現し、AC の読み手も別に再現した。AC 6 の全体試験は閉じる版で取る）。
    
    ## 選んでください
    
    - Q1150=1 (推奨) この AC 1〜6 で進める。Brief の許せない失敗「承認していない版で閉じられる」の穴を、222 と同じ起点の決め方で閉じる。数えるファイルは 204 のまま変えない。
    - Q1150=2 AC 1・2 のうち、`reason=answered` を止める AC 1 だけにする。開いたままの依頼の誤った案内（「返事を待つ」）は残る。
    - Q1150=3 直さず、docs/known-limits.md に制約として書く。PM の手順では開いた commit を書き換えないので決まりどおりなら起きないが、起きたときは見ていない版で承認が記録されうる。
    
    返事の例: `Q1150=1`。1 なら `./ticket.sh start` で実装に進む。

## Q1 closed | human | 2026-12-16T10:41:51Z@00dfc58d1b7e2ed6f47182e4c0cddb42b9d40ee0 | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    Q1=1（会話の Q1150=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 で進める。監督の理由: 今の main で再現し、許せない失敗（承認していない版で閉じられる）に当たる穴を、#222 と同じ起点の決め方で閉じる案で、変わるファイルも3つに収まる。範囲の外の件（件名を変える amend・reword で開いた commit を見つけられない）は試していないので今は起票しない。実装の途中で手間なく再現できたら報告に足す（直さない））

## Q2 open | human | 2026-12-16T11:07:32Z#question | 件名: pdh（GitHub issue 231）: 件名を書き換える amend を AC に含めるか決めてください（会話の Q1151。記録の番号は Q2）
    件名: pdh（GitHub issue 231）: 件名を書き換える amend を AC に含めるか決めてください（会話の Q1151。記録の番号は Q2）
    
    ## 何が起きたか
    
    候補版 a55995f6 で、件名を保つ amend（`git commit --amend --no-edit`）は AC どおりに扱えた。古い完了承認の依頼を、開いたままなら cancel の案内、閉じてあれば人の番として返す。差分の読み手は指摘なし（ok）、全体試験 suite-1 も通った（rc=0）。
    
    反例の読み手は、開いた commit に `git commit --amend -m "<別の件名>"` で件名を書き換えて変更をまとめる場面を挙げた。PM も同じ場面を再現した。PDH は開いた commit を件名（`依頼 Qn を開く:`）で探すので、件名を変えられると見つけられない。その結果、開いたままなら「返事を待つ／request close」と案内し、閉じれば `next` は `reason=answered` を返す。初回合意の依頼でも同じことが起きる。
    
    この場面は合意の依頼（Q1150）で「今回やらないこと」とし、監督も Q1150=1 で範囲の外とした。ただ、AC 1・2 の文は「`git commit --amend` でまとめたとき」とだけ書いていて、件名を保つかどうかの条件が無い。そのため、この場面も AC に含まれると読める。
    
    ## 選んでください
    
    - Q2=1 (推奨) AC 1・2 を「件名を保つ amend（`git commit --amend --no-edit` など、件名の `依頼 Qn を開く:` が残るもの）」に絞る。今の実装と試験のまま進め、AC を直して再合意を記録したあと、反例の判定を取り直す。件名を変える amend・reword は、初回合意の依頼にも当たる別のバグとして監督が起票する（Brief の許せない失敗「承認していない版で閉じられる」に触れるので、known-limits ではなく起票）。PM の手順では開いた commit を書き換えないので、決まりどおりなら起きない。
    - Q2=2 AC を保ち、件名を変える amend も直す。件名に頼らずに開いた時点の版を知る仕組みが要る。たとえば `request open` のときの HEAD を記録に残す。この場合は記録の形と `scripts/pdh_request.py` が変わり、AC 5 の「変わるファイル」に `pdh_request.py` を足す再合意が要る。open の commit が断られたときの今の振る舞い（閉じた commit から判定する）と区別する必要もある。後から保守するコードが増える。
    - Q2=3 AC を 1 と同じく絞り、件名を変える amend は `docs/known-limits.md` に制約として書く。AC 5 に `docs/known-limits.md` を足す再合意が要る。許せない失敗に触れるバグを起票せずに制約とすることになり、Brief の費用の行（「製品の Brief の許せない失敗に触れるバグは、まれでも起票する」）に合わない。
    
    返事の例: `Q1151=1`。1 なら scope.md の AC 1・2 を直して再合意を記録し、反例の判定を取り直してから、完了承認の依頼に進みます。

## Q2 closed | human | 2026-12-16T11:08:21Z@e0d02606df6561207e83577dbe51820d75462cc7 | 件名: pdh（GitHub issue 231）: 件名を書き換える amend を AC に含めるか決めてください（会話の Q1151。記録の番号は Q2）
    Q2=1（会話の Q1151=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1・2 を「件名を保つ amend（件名の `依頼 Qn を開く:` が残るもの）」に絞る。今の実装と試験のまま進め、再合意を記録して反例の判定を取り直す。監督の理由: Q1150 で件名を変える amend は範囲の外と決めていて、AC の文が書き落としていただけ。案 2 は範囲を広げ、案 3 は Brief の「許せない失敗に触れるバグは、まれでも起票する」に合わない。件名を変える amend は監督が GitHub issue 234 に起票した。known-limits には書かない）

## Q3 open | human | 2026-12-16T11:14:18Z#approval | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に件名を保つ amend で変更をまとめたら古い依頼として扱うようにしたチケットを、候補版 b31571fb で閉じてよいか決めてください（会話の Q1152。記録の番号は Q3）
    件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に件名を保つ amend で変更をまとめたら古い依頼として扱うようにしたチケットを、候補版 b31571fb で閉じてよいか決めてください（会話の Q1152。記録の番号は Q3）
    
    ## このチケットで達成したこと
    
    対象は、PDH で完了承認の依頼を出したあとに、PM の agent がその依頼を開いた commit を `git commit --amend` で書き換える場面。
    
    - 件名の `依頼 Qn を開く:` を残す amend で、開いた commit に製品の変更（`docs/known-limits.md` の行など）をまとめてから依頼を閉じても、`pdh.py next` は返事を承認として反映する番（`reason=answered`）を返さなくなった。別の commit で入れたときと同じく、人の番（`waiting=human`、`status` は `asked: none`）を返し、新しい依頼を開くよう案内する。依頼者が見ていない変更を含む版で、承認が記録されなくなる。
    - 開いたままの依頼には、どのステップでも「返事を待つ」と言わず、`request cancel <番号>` を案内する。製品のファイルをまとめて PDH-verify-behavior に戻った番の1行目も、別の commit のときと同じ `waiting=agent` になった。
    - このチケットの記録（progress.md・checklist.md・ticket.md）だけを amend した場合は、今と同じく依頼を古いものとして扱わない。
    
    直し方は、GitHub issue 222 が初回合意の依頼で入れたのと同じで、開いた commit の親から比べる。変更は `scripts/pdh_status.py` の数行、`scripts/README.md` の1項目、`tests/gate/test_pdh_status.py` に足した3つの試験。
    
    利用者が確かめる方法: 配布元の作業ツリーで `bash tickets/261216-103015-stale-approval-amend/tests/test-ticket-local.sh` を実行する（`claude`・`codex` を PATH から外す）。issue の場面（依頼を開く→known-limits の行を amend でまとめる→閉じる→next）を候補版で回し、rc=0 で終われば成功。`GATE_SCRIPTS_REVISION=8bd2577a` を付けると、直す前の版では `reason=answered` が出て落ちる。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. AC 1（件名を保つ amend で変更をまとめて閉じると人の番）: gate の `test_stale_approval_request_counts_prose_amended_into_the_opening_commit` と ticket test。a55995f6（製品は候補版と同じ）と候補版で確かめた。直す前の 8bd2577a では落ちる。
    2. AC 2（開いたままなら cancel の案内、verify の番は `waiting=agent`）: 同じ試験の開いたままの subTest と `test_stale_approval_request_counts_product_amended_into_the_opening_commit`。a55995f6 で確かめた。8bd2577a では落ちる。
    3. AC 3（記録だけの amend、別の commit、open が断られたとき、初回合意は今と同じ）: `test_approval_request_allows_ticket_records_amended_into_the_opening_commit` と、変えていない既存の13の試験。a55995f6 で確かめた。
    4. AC 4（README）: `scripts/README.md` の 166 行を読んだ。
    5. AC 5（変わるファイルは3つ）: `git diff main...HEAD --name-only` で確かめた。
    6. AC 6（全体試験）: suite-1 が a55995f6 で exit 0。そのあとの変更はチケットの記録だけ。
    
    ## 途中で決めたこと
    
    - Q1（会話の Q1150）=1: AC 1〜6 で進める。
    - Q2（会話の Q1151）=1: 反例の読み手が、件名を書き換える amend（`--amend -m`）では開いた commit を見つけられない場面を挙げた。合意のとき範囲の外としていたが、AC の文がそれを書き落としていたので、AC 1・2 を件名を保つ amend に絞って再合意した。どちらも監督の Claude が依頼者に代わって選んだ。
    
    ## このチケットで起票した issue と、残る懸念
    
    - GitHub issue 234（監督が起票）: 件名を書き換える amend・reword をすると、開いた commit が見つからず、古い依頼を見逃す。初回合意の依頼にも当たる。PM の手順では開いた commit を書き換えないので、決まりどおりなら起きない。
    - 古い返事で書いた `approval` の行を `ready` が止めないのは、`docs/known-limits.md` に受け入れ済みの制約で、今回は変えていない。
    
    ## 選んでください
    
    - Q3=1 候補版 b31571fb で閉じてよい。
    - Q3=2 差し戻す（理由を添える）。理由に応じて実装か合意へ戻る。
    
    返事の例: `Q1152=1`。1 なら approval を記録して、監督の指示を待って `./ticket.sh close` を打つ。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `b31571fb727687bce5dacfef962487ef1929300e`。初回合意の版 `032f85af18b7f5f954316be93696ef97cebf045d`。再合意で改訂した版 `5d9e24eb520da8da76c623cbc3277aca0a851ad2`。
    - 全体試験を通した版（`suite-pass`）`a55995f6707abbebd461bbbb83dafd5a3a6b3394`。その版から候補版までに変わったファイルは `tickets/261216-103015-stale-approval-amend/coverage-results.json`、`tickets/261216-103015-stale-approval-amend/evidence.md`、`tickets/261216-103015-stale-approval-amend/progress.md`、`tickets/261216-103015-stale-approval-amend/requests.md`、`tickets/261216-103015-stale-approval-amend/scope.md`、`tickets/261216-103015-stale-approval-amend/suite-pass`、`tickets/261216-103015-stale-approval-amend/ticket.md`、`tickets/261216-103015-stale-approval-amend/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-16T11:15:11Z@791fdf02f607457b8a99739866b5d5216eb3a08c | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に件名を保つ amend で変更をまとめたら古い依頼として扱うようにしたチケットを、候補版 b31571fb で閉じてよいか決めてください（会話の Q1152。記録の番号は Q3）
    Q3=1（会話の Q1152=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 b31571fb で閉じる。監督の理由: 絞った AC 1〜6 とも候補版で確かめられ、読み手の指摘も残っていない）

