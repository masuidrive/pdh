## Q1 open | human | 2026-12-08T07:04:45Z#human-agreement | pdh の GitHub issue 149 を直すチケットの完了条件（AC）に合意してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    pdh の GitHub issue 149 を直すチケットの完了条件（AC）に合意してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    
    **背景と理由**
    
    - 起きていること: PDH のチケットで、AC ごとの証拠、全体試験の記録（`suite-pass`）、完了承認を記録したあとに `ticket.md` へ結果のまとめを書いて commit すると、`pdh.py status` と `next` が PDH-verify-behavior に戻り、証拠と全体試験（約 12〜18 分）の取り直しを求めます。close の前の `pdh.py ready` も止まります。ticket.sh の AI 向けの手引き（`./ticket.sh prompt`）は閉じる前に結果をまとめるよう求めているので、手引きどおりに進めた PM がこの場面に当たります。12/08 に GitHub issue 141 のチケットで起きました。
    - 原因（main 699bb77 の写しで status・next・ready を打って確かめました）: 記録が指す版から変わったファイルを調べるとき、許すのはチケットの記録のファイル（`progress.md` など 9 つ）と説明の文書だけで、`ticket.md` が入っていません。`progress.md` にまとめを書いた場合は取り直しになりません。
    - このチケットで、誰が何をできるようになるか: PDH を使う人の agent が、証拠・全体試験・完了承認を記録したあとに `ticket.md` へ結果のまとめを書いて commit しても、取り直しを求められずに `./ticket.sh close` まで進めます。`ticket.md` と一緒に製品のファイルも変えたときは、今までどおり取り直しを求められます。
    
    **AC（全文）**
    
    1. 証拠（`evidence.md` の AC ごとの行、`## counterexample` の行、`## diff-review` の行）、`suite-pass`、完了承認（`progress.md` の `approval` の行）を記録したあとに、そのチケットの `ticket.md` を書き換えて commit したとき、ほかに変えたファイルが直す前の pdh（このチケットの初回合意の版）でも取り直しの理由にならないものだけなら、`pdh.py status` と `pdh.py next` はそれらの記録を今の版を覆う記録として数える（取り直しを求めない）
    2. 同じ場面で、`./ticket.sh close` が close の前に呼ぶ `pdh.py ready` も、証拠と `suite-pass` を今の版を覆う記録として数える
    3. 同じく記録したあとに、`ticket.md` と一緒に、直す前の pdh（このチケットの初回合意の版）が取り直しの理由に挙げるファイルも書き換えて commit したときは、`pdh.py status` と `pdh.py ready` は直す前の pdh と同じく、それらの記録を今の版を覆う記録として数えず、理由にそのファイルの名前を挙げる
    
    **判断していただきたい点（AC1 に完了承認を入れたこと）**
    
    AC1 では、完了承認のあとに `ticket.md` を書き換えても、承認を聞き直しません。今も `progress.md` と `evidence.md` は承認のあとに変えてよく、`approval` の行そのものも承認した版のあとに commit します。照合が守っているのは製品の版なので、`ticket.md` も同じ扱いにしました。そのため、人が承認したときに見ていない結果のまとめが、閉じたチケットの `ticket.md` に入ることがあります。AC の読み手は、これを Brief の「承認していない版で閉じられる」に当たるとみなすかどうかに、依頼者の判断が要ると指摘しました。
    
    **今回やらないこと**
    
    - 完了承認の返事を `pdh.py request` で記録したあと、`approval` の行を書く前に `ticket.md` を commit すると、status が承認を聞き直す番（`waiting=human`）に戻ります。直したあとの形の写しで確かめました。これは証拠と全体試験の取り直しではなく、直す前の版でも同じ場面で聞き直しに戻るので、このチケットでは直しません。起票の候補として監督への報告に並べます（PM は GitHub に起票しない決まりです）。
    - `note.md`: PDH のチケットでは、ticket.sh は `note.md` を作りません。PM が自分で作った `note.md` を証拠のあとに書き換える場面は直しません。これも起票の候補です。
    - `ticket.md` の frontmatter（`started_at` など）を書き換えたときに、status がチケットを見つける方法が変わることは扱いません。記録の照合とは別の仕組みで、変えません。
    - GitHub の bot（`github-bot/`）は変えません。ticket.sh の手引きの文も変えません（上流のものを改変しない決まり）。
    - `docs/known-limits.md` に足した行はありません。Brief も変えません。
    
    **確かめられなかった前提**
    
    ありません。3 つの AC の前提は、main 699bb77 の写しで status・next・ready を打って確かめました。
    
    **PM が決まりで選んだこと**
    
    - 読み手の指摘のうち、承認の返事を聞き直す場面（「今回やらないこと」の 1 つ目）と、GitHub の bot の場面（`pr-merge` で記録した承認は版を照合しない、ベースブランチ上の close では `ready` が動かない）は、AC に足しませんでした。監督の決まり「AC の外の場面は、この issue の起きることを直すのに要るものだけを AC に入れる」と「直す前の版でも同じ動きなら、起票の候補か known-limits にする」で決まります。前者は起票の候補です。後者は `docs/known-limits.md` と `scripts/README.md` に今すでに書いてある動きです。
    - 読み手の指摘を受けて、AC を書き直しました。約束を「同じステップと番を返す」から「記録を今の版を覆う記録として数える」に替えました。比べる基準を「直す前の pdh（このチケットの初回合意の版）」と決めました。`ticket.md` と記録のファイルを同じ commit で変える場面も AC1 に含めました。
    
    **依頼と返し方**
    
    1. **この AC で進める (推奨)**。`ticket.md` を `progress.md` と同じチケットの記録として扱い、証拠・反例・差分レビュー・全体試験・完了承認のどのあとに書き換えても、取り直しを求めません。手引きどおりに結果をまとめた PM が、記録を取り直さずに閉じられます。Brief の許せない失敗「AC に要る以上の時間をかけられる」を防ぎ、人が答えるのを合意と承認だけにする費用の行にも合うので推奨します。人が承認したときに見ていないまとめが閉じたチケットに入ることはあります（`progress.md`・`evidence.md` と同じ）。
    2. **AC1 から完了承認を外し、承認のあとに `ticket.md` を書き換えたら承認を聞き直す**。人が承認する版に、`ticket.md` のまとめが必ず入ります。そのかわり、承認のあとにまとめを書くと承認をもう一度聞くことになり、承認だけを分けて扱うコードが増えます。証拠と全体試験の取り直しは、どちらを選んでも無くなります。
    3. **ほかの形にする**（変えたい所を書いてください）。
    
    `Q1=1`、`Q1=2`、`Q1=3`（内容を添えて）のどれかで返してください。返事を受けたら、合意を記録してチケットを始め、実装へ進みます。

## Q1 closed | human | 2026-12-08T07:06:12Z@e6f8e693849f197bd9f16f95d7889a6e02543def | pdh の GitHub issue 149 を直すチケットの完了条件（AC）に合意してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    Q1=1（この AC で進める）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: Brief の許せない失敗『承認していない版で閉じられる』の版は、approval の行が指す候補版の製品のことで、照合（check_revision）が守るのは製品である。progress.md・evidence.md を承認のあとに変えてよい今の扱いと、ticket.md を同じにするだけで、承認した製品は変わらない。2 は承認だけを分けて扱うコードを足すので、Brief の費用の行『AC に要る以上のコード』に当たる。

## Q2 open | human | 2026-12-08T08:13:35Z#approval | pdh の GitHub issue 149 を直すチケットを、候補版 6b7b121 で閉じてよいか承認してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    pdh の GitHub issue 149 を直すチケットを、候補版 6b7b121 で閉じてよいか承認してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    
    **このチケットで達成したこと**
    
    - 対象: PDH を入れた製品で、coding agent（PM）がチケットの worktree で `pdh.py status`・`next` と `./ticket.sh close` を使う場面です。
    - できるようになったこと: 証拠（AC ごとの行・反例・差分レビュー）、全体試験の記録（`suite-pass`）、完了承認（`approval` の行）を記録したあとに、`ticket.md` へ結果のまとめを書いて commit しても、取り直しを求められません。status と next は同じステップのまま進み、`./ticket.sh close` の前の検査（`pdh.py ready`）も通ります。ticket.sh の手引き（`./ticket.sh prompt`）どおりに閉じる前にまとめを書いた PM が、証拠と全体試験（約 12〜18 分）を取り直さずに閉じられます。
    - 今までどおりのこと: `ticket.md` と一緒に製品のファイルも変えたときは、変えたファイルの名前を挙げて取り直しを求めます。commit していない `ticket.md` は、今までどおり `ready` が止めます。
    - 変えたコード: `scripts/pdh.py` だけです（`exclusions()` が、記録の版どうしを比べるときにそのチケットの `ticket.md` を外す。9 行）。試験は `tests/gate/test_pdh_status.py` に3つ足し、`tests/gate/test_pdh_ticket.py` の close の試験に、承認のあとにまとめを書く手順を足しました。読み手に渡す差分と、ステップの判定は変えていません。
    
    **AC ごとに確かめたこと（どれも版 f38b235 で確かめた。そのあとの commit はチケットの記録だけ）**
    
    1. AC1（status と next）: `test_committed_ticket_summary_keeps_the_recorded_step` で、`suite-pass` の手前・`approval` の手前・全部そろった状態のどの段階でも、まとめを commit したあとに status が同じステップ・番・欠けている記録を返しました。`test_next_keeps_the_approval_after_a_ticket_summary` では、`approval` の行と同じ commit にまとめを書いたときと、承認のあとに書き足したときのどちらも、next が `step=PDH-close-ticket waiting=agent next=./ticket.sh close` を返しました。直す前の pdh（初回合意の版 d8fa8ba）では、同じ試験が `ticket.md` を理由に PDH-verify-behavior に戻って落ちました。（evidence.md の AC1 の行）
    2. AC2（ready）: `test_ticket_worktree_restore_and_normal_close` で、ticket.sh の写しで start した worktree の承認のあとにまとめを commit し、本物の `./ticket.sh close` を打ちました。close の前の検査が通り、`tickets/done/` の `ticket.md` にまとめが残りました。直す前の pdh では、同じ close が `coverage: validated files differ since …: '…/ticket.md'` で止まりました。（evidence.md の AC2 の行）
    3. AC3（ほかのファイルも変えたとき）: `test_ticket_summary_with_a_product_change_still_requires_new_records` で、`ticket.md` と `app.txt` を一緒に commit すると、status は PDH-verify-behavior、ready は終了コード 1 で、どちらも `app.txt` を理由に挙げました。直す前の pdh でも、同じ試験が同じ結果で通りました。（evidence.md の AC3 の行）
    
    - 反例の読み手（review-1）は、AC を満たさない場面を見つけられませんでした（`ok`）。`ticket.md` と `docs/known-limits.md` を一緒に変える場面は PM も試し、status と ready が通りました。
    - 差分の読み手（review-2）は、コードレビューの5つに当たる指摘を挙げませんでした（`ok`）。
    - 全体試験: 790cab9 で `test-all: all checks passed`。候補版 6b7b121 は、そのあとに suite-pass を記録した commit です。
    - main 67d45f4 と `git merge-tree --write-tree main HEAD` でぶつからないことを確かめました。
    
    **利用者が確かめる方法**
    
    worktree（`features/261208-065547-ticket-md-summary-after-evidence`）で `bash tickets/261208-065547-ticket-md-summary-after-evidence/tests/gate-junit.sh <JUnit の出力先> test_pdh_status.StatusTest.test_committed_ticket_summary_keeps_the_recorded_step test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close` を打ち、`OK` が出れば通っています。`GATE_SCRIPTS_REVISION=d8fa8ba1db371bd8e660e1ef86d42c0ee2c92b66` を前に付けると、直す前の scripts で同じ試験が落ちることも見られます。
    
    **承認の前に知っておいてほしいこと**
    
    - この repo の直下の `pdh/`（導入済みの写し）は直す前のものです。閉じたあとの入れ替えまでは、この repo で進めるチケットにも issue の動きが残ります。そのため、このチケットの結果のまとめは `ticket.md` ではなく `progress.md` の最後に書きました。
    - 合意のときに示したとおり、`ticket.md` の frontmatter（`started_at`・`base_branch` など）を書き換えたときの動きは扱っていません。close 先とのぶつかりは、close のときに `ready` が作業ツリーの `ticket.md` で調べ直します。
    - 起票の候補（起票していません）: 完了承認の返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に `ticket.md` を commit すると、status が承認を聞き直す番に戻ります（合意のときに示した件）。PM が自分で作った `note.md` を証拠のあとに書き換えると、同じ取り直しになる見込みです（試していません）。
    - 合意のあとに `docs/known-limits.md` に足した行: ありません。DB の変更: ありません。このチケットで起票した issue: ありません。
    
    **依頼と返し方**
    
    候補版は 6b7b121034de00deeddba1287418465e9926aad6 です。
    
    1. この版で閉じてよい。
    2. 差し戻す（理由を添えてください）。理由に合うステップへ戻ります。
    
    `Q2=1` か `Q2=2`（理由を添えて）で返してください。1 なら承認を記録し、監督から close の番を受けて `./ticket.sh close` します。

## Q2 closed | human | 2026-12-08T08:24:29Z@3f2d8fbe5c0be715843ae74ad9bcf4dc75ff8632 | pdh の GitHub issue 149 を直すチケットを、候補版 6b7b121 で閉じてよいか承認してください（ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない）
    Q2=1（承認して閉じる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版 6b7b121 の製品の差分は scripts/pdh.py と試験2ファイル、main とぶつからない、初回合意の版 d8fa8ba から github-bot/ の差分が無い、coverage の4件は候補版で通り、初回合意の版の scripts（GATE_SCRIPTS_REVISION=d8fa8ba）では AC1 の2件と AC2 の1件が落ち、AC3 の1件は直す前と同じ動きを見る試験なので通る、suite-pass の 790cab9 と候補版で製品が同じ、known-limits に足した行は無い、AC は閉じている。

