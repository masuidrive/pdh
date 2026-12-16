## Q1 open | human | 2026-12-16T03:02:11Z#human-agreement | pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにする AC で進めてよいか決めてください（会話の Q1020）
    pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにする AC で進めてよいか決めてください（会話の Q1020）
    
    ## 背景と理由
    
    依頼者の言葉（監督が渡したもの）: 「バグチケは全部進めて」。issue 204 の本文（監督が書いたもの）: 承認の依頼を出したあとに main が進み、PM が依頼を出し直すとき、前の依頼を `request close` で「取り下げ。承認ではない」と閉じると、`next` が `reason=answered` を返して `approval` の行を書くよう求めた。
    
    確かめたこと（今の main、gate の試験と同じ並べ方の一時ディレクトリ）:
    - issue の場面はそのとおり起きる。
    - ただし issue の「取り下げを記録する形が無い」は誤り。`pdh.py request cancel` は 12/07 からあり、SKILL に「合意・承認を聞き直すときは取り下げ、新しい番号で開く」とある。cancel で取り下げれば人の番に戻る。
    - PDH の不足は2つ。(1) 承認の依頼を開いたあとに候補版が変わっても、`status` と `next` は「返事を待ち、受けたら `request close` で残す」と言い続け、取り下げを案内しない。(2) 変わる前に開いた依頼を閉じると、返事が依頼者の本当の答えでも、変わったあとの版の承認として記録させる（承認していない版で閉じられる）。
    
    ## PM の解釈（AC の全文）
    
    - AC1: 人宛ての完了承認の依頼（`request open` が完了承認の番で開き、`requests.md` の見出しに `#approval` が付いたもの）を開いた commit のあとに、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイル（ほかのチケットのファイルと、commit していない作業ツリーの変更も数える）が変わったとき、その依頼を `request close` で閉じてあれば、完了承認の番の `status` と `next` は返事を反映する agent の番（`reason=answered`）を返さず、取り下げたときと同じく `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `request open` で開くよう言う。変わっていないときと、開いた commit が無いとき（open の commit が断られたとき）は今と同じ。
    - AC2: 同じ条件で依頼が開いたままなら、`status` と `next` は、どのステップでも、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で番号を挙げて `request cancel <番号>` で取り下げるよう言う。完了承認の番では `waiting=human`（`status` は `asked: none`）を返し、取り下げてから新しい依頼を `request open` で開くよう言う。
    
    今回やらないこと: 版が変わっていないのに `close` で取り下げを書いた場合を見分けること（本文の言葉を読むことになるため。cancel を使う決まりのまま）。初回合意の依頼（下の起票の候補）。`github-bot/` は変えない。
    
    PM が決まりで選んだこと: AC の読み手の指摘（`asked:` は `status` だけ、ファイルの範囲、「開いたあと」の基準、ステップの係り方、途中のステップでも案内が残る件）は AC を書き直して入れた。読み手が挙げた「古い依頼を出し直して止まると Stop hook が通す」場面は、返事を閉じれば AC1 で人の番に戻るので記録しない。known-limits に足した行と起票は無い。
    
    起票の候補（監督が決める）: 初回合意の依頼でも、開いたあとに scope などを直してから閉じると、返事を反映する番になりそう（読み手がコードから読んだもので、未確認）。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この AC1・AC2 で進める。PM が古い依頼を取り下げる所で正しい手順（cancel）が案内され、取り下げを誤って close で書いても、依頼者が本当に古い版に答えても、見ていない版の承認が記録されない。Brief の許せない失敗「承認していない版で閉じられる」を記録の側で防ぐ。
    - Q1=2 AC1 だけで進める。見ていない版の承認は防げるが、版が変わったあとも「返事を待つ」と案内され続け、依頼者が古い版の依頼に答える手間が残る。
    - Q1=3 コードは変えず、issue を「cancel が既にある」として閉じる。案内の不足と、本当の答えが古い版の承認になる場面は残る。
    
    `Q1=1` のように返してください。1 なら合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-16T03:02:53Z@2076a2f1e7bab5b97e84f69d3dd5c282b417cc8f | pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにする AC で進めてよいか決めてください（会話の Q1020）
    Q1=1（会話の Q1020=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC1 + AC2 で進める。監督の理由: issue の失敗は取り下げの形を知らない PM が close で書き、next が承認の行を求める道で、AC1 は見ていない版の承認を止め、AC2 はその道の入口（cancel を案内しない）を塞ぐ。どちらも issue の場面の中で範囲は広げていない）

## Q2 open | human | 2026-12-16T04:13:26Z#approval | pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにしたチケットを、候補版 fdbcccf6 で閉じてよいか決めてください（会話の Q1021）
    pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにしたチケットを、候補版 fdbcccf6 で閉じてよいか決めてください（会話の Q1021）
    
    ## このチケットで達成したこと
    
    PDH を使う PM（agent）と依頼者の場面です。完了承認の依頼を出したあとに main を取り込んだり、証拠を取り直したりして候補版が変わったときの扱いを変えました。
    - 古い依頼を `pdh.py request close` で閉じても、`status` と `next` はその返事を承認として反映する番（`reason=answered`）を返しません。PM が取り下げのつもりで close した場合も、依頼者が本当に古い版に答えた場合も同じです。取り下げたときと同じ人の番（`waiting=human`、`status` は `asked: none`）を返し、新しい依頼を `request open` で開くよう言います。
    - 古い依頼が開いたままなら、どのステップでも「返事を待つ／request close」の案内を出しません。`needs:` で `request cancel <番号>` を案内します。
    - 古いかどうかは、依頼を開いた commit のあとに、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイルが変わったかで決めます。ほかのチケットのファイルと commit していない変更も数えます。開いた commit が見つからない（open の commit が断られた）ときは、今と同じく閉じた commit から決めます。
    
    利用者が確かめる方法: 候補版の配布元で `current-ticket/tests/test-ticket-local.sh` を実行します（claude・codex を PATH から外して回す）。issue の場面（承認の依頼を開く→製品を変えて証拠と suite-pass を取り直す→close で取り下げ→next）を通し、`next` の1行目が `waiting=human` で `reason=answered` を含まなければ成功です。gate の試験は `tests/gate/test_pdh_status.py` の `test_stale_approval_request_*`・`test_approval_request_*` です。
    
    ## AC ごとに確かめたこと（確かめた版はどれも fdbcccf6 の1つ前の dd2453c7。そこから変わったのは ticket.md の結果の節だけ）
    
    - AC1（閉じた古い依頼を承認として扱わない）: gate の試験で、開いたあと製品を変えて取り直し、本当の返事で close したら人の番になり、新しい依頼 Q2 の返事は反映されました。ほかのチケット・作業ツリー・未追跡の変更、件名の先頭に文字を足す commit hook の場面でも同じでした。4つの記録だけが変わった場面と open の commit が断られた場面は、今と同じく反映されました。ticket test は issue の場面を通しました。直す前の scripts では新しい試験の subTest が計17件落ち、ticket test は `reason=answered` で落ちました（evidence.md の1行目）。
    - AC2（開いたままの古い依頼に cancel を案内する）: 同じ試験で、check-readiness と verify-behavior の番では `waiting=agent` のまま `request cancel Q1` を出しました。完了承認の番では `waiting=human`・`asked: none` で、`request cancel Q1` と `request open` を出しました。どの番でも「返事を待つ」と `request close Q1` は出ませんでした（evidence.md の2行目）。
    
    読み手: 反例の読み手は、件名の先頭に文字を足す prepare-commit-msg hook があると開いた commit を見落とす場面を挙げました。PM が再現し、直してから試し直して ok にしました。差分の読み手は2回とも指摘なしでした。全体試験は main を取り込んだ版 5667e3f2 で通りました（test-all: all checks passed）。
    
    ## 未確認の条件と懸念
    
    - 件名を丸ごと書き換える commit hook（`依頼 Qn を開く:` が残らないもの）があると、開いた commit が見つからず、今の判定に戻ります。試していません。
    - 版が変わっていないのに `request close` で取り下げを書くと、今までどおり返事として扱います。取り下げには `request cancel` を使います（SKILL の決まりのとおり）。
    - Linux と古い Git では試していません。
    - このチケットで起票した issue はありません。初回合意の依頼でも同じことが起きる場面は、今の main で再現できたので監督に報告済みです（直していません）。開いたあとに scope と ac-check を書き換えて閉じると、`next` が `reason=answered` を返します。
    
    ## 依頼と返し方
    
    - Q2=1 候補版 fdbcccf637ad9e6d8da9777c8f22091c9de727d5 で閉じてよい。
    - Q2=2 閉じない（理由を添えてください。直す所に戻ります）。
    
    `Q2=1` のように返してください。1 なら承認を記録し、close の指示を待ってから `./ticket.sh close` を実行します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fdbcccf637ad9e6d8da9777c8f22091c9de727d5`。初回合意の版 `2a03eec8f5d56d73f46bec8660dc033b30b7cd5e`。
    - 全体試験を通した版（`suite-pass`）`5667e3f205195865fc7a748385e617a794ecd044`。その版から候補版までに変わったファイルは `tickets/261216-025641-stale-approval-request/progress.md`、`tickets/261216-025641-stale-approval-request/suite-pass`、`tickets/261216-025641-stale-approval-request/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T04:18:48Z@f975ff1951672acb5398e2333b5663bf1343a5df | pdh（GitHub issue 204）: 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わないようにしたチケットを、候補版 fdbcccf6 で閉じてよいか決めてください（会話の Q1021）
    Q2=1（会話の Q1021=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 fdbcccf637ad9e6d8da9777c8f22091c9de727d5 で閉じてよい。監督の理由: AC1・AC2 とも候補版で確かめられ、読み手の指摘も残っていない。懸念 (1)〜(3) は確かめていないことで AC の範囲の外。監督が自分の clone で gate の5試験と ticket test を候補版と直す前の版で確かめた）

