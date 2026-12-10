## Q1 open | human | 2026-12-10T09:13:20Z#human-agreement | pdh: gate の試験の雛形に PDH の pre_close_command の行を足すチケットの完了条件（AC）を選んでください
    pdh: gate の試験の雛形に PDH の pre_close_command の行を足すチケットの完了条件（AC）を選んでください
    
    ## 何が起きているか（背景）
    
    main に #194（GitHub issue 194）と #195（GitHub issue 195）を入れた版（27225a5）で、全体試験の gate の試験が落ちます。unittest の表示は `Ran 310 tests`、`FAILED (failures=45)` です（落ちる試験メソッドは 26）。
    
    - #195 の試験の直しで、試験の中に作る製品の `.ticket-config.yaml` を `default_branch: main` の1行だけで書く雛形が3か所に入りました。
    - #194 で入った検査は、`.ticket-config.yaml` があって `pre_close_command` が PDH の1行でなければ ready を止めます。そのため、この雛形を使う試験が #194 の文（「このままでは ./ticket.sh close が PDH の検査を通りません」）で止まります。
    - #194 も #195 も単独では全体試験が通っていました。合わせた版は誰も試験していませんでした（GitHub issue 199）。
    - PM が使い捨ての clone で確かめました。3か所に `pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` の1行を足すと、落ちた試験がすべて通りました。全体試験も「test-all: all checks passed」で終わりました。`scripts/` と `checks/` は変えていません。
    
    このままでは main の全体試験が落ち続けます。そのため、#195 の `pdh/` の入れ替えもできません。
    
    ## 依頼者が決めたこと（出典つき）
    
    - 12/10 の会話の Q740=1: gate の試験の雛形を直す小さなチケットを pdh flow で進める。#195 の `pdh/` の入れ替えは、このチケットを閉じてから、このチケットの squash でやり直す。
    
    ## PM が解釈して足したこと
    
    - 直すのは、#194 の検査で落ちる試験の雛形の3か所だけにします。`pre_close_command` の行が無いこと・違うことを確かめる3つの試験は、行が無いのがその試験の目的なので変えません。
    - 新しい試験は足しません。壊れた試験を直すだけで、守る振る舞いは増えないためです。
    - `.ticket-config.yaml` を同じ形で書く試験はもう1つあります（`test_counterexample_and_suite_start_for_an_agreement_without_diff_review`）。この試験は落ちていないので変えません。
    - AC の読み手の指摘で、AC1 の数え方（試験メソッドの数と subTest の数）と、AC2 の範囲（`tickets/` の外）を書き直しました。
    
    ## 完了条件（AC。scope.md の全文）
    
    - AC1: このチケットの候補版で `bash scripts/test-all.sh` が通り、gate の試験（`tools/test-shared-gate.sh`）の失敗が 0 件になる。直す前の版（main の 27225a5、#195 の squash）では、gate の試験は unittest の表示で `Ran 310 tests`、`FAILED (failures=45)` になり（落ちる試験メソッドは 26、subTest を数えて 45 件）、45 件すべてが「このままでは ./ticket.sh close が PDH の検査を通りません」の文で落ちる。
    - AC2: `tickets/` の外で変えるのは、`tests/gate/test_pdh.py` の `GateTest.setUp` と、`tests/gate/test_pdh_status.py` の `test_approval_reads_the_prompt_from_the_product_on_each_run` と `install_inventory` が書く `.ticket-config.yaml` の中身だけで、どれも `default_branch: main` の行のあとに `pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` の1行を足す。`scripts/`、`checks/` と、`pre_close_command` の行が無い・違う設定を試す3つの試験（`test_ready_requires_a_single_top_level_pdh_pre_close_command`、`test_changed_pre_close_command_blocks_status_and_next_before_approval`、`test_invalid_pre_close_command_is_reported_before_deferred_evidence`）は変えない。
    
    ## 誰が何をできるようになるか
    
    配布元で PDH を直す人と agent は、main で全体試験が通る状態に戻ります。次のチケットで試験が落ちたときに、自分の変更で壊したのか、元から壊れていたのかを切り分けずに済みます。PDH を入れた製品の利用者に配るものは変わりません。
    
    ## 今回やらないこと
    
    - #194 と #195 が、合わせた版を試験しないまま main に入った流れの穴。監督が GitHub issue 199 に起票済みです。
    - 雛形を1つの関数にまとめること。
    
    ## 確かめられなかった前提
    
    ありません。直す前の 45 件の失敗は PM と AC の読み手がそれぞれ確かめました。3か所を直したあとの全体試験が通ることは、PM が使い捨ての clone で確かめました。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手は、AC2 が結果ではなく手段を書いていると指摘しました。AC2 は直していません。差分で確かめられ、AC の文に照らして足りないとは言えないためです（コードレビューの定義の5）。
    - AC の読み手は、製品に PDH を入れる・入れ替える場面を挙げました。AC には足していません。AC2 が `tickets/` の外で変える所を `tests/gate` の3か所に限るので、配るものは変わりません。今の版で正しく動く場面なので、起票も known-limits への記入もしていません。
    
    ## 選択肢
    
    1. （推奨）AC 2つで合意する。
       - 得: #194 と #195 を合わせた main で全体試験が通ります。そのあと、このチケットの squash で `pdh/` を入れ替えられます。
       - 失: 同じ組み合わせの見落としが次に起きるのを防ぐ仕組みは入りません（GitHub issue 199 で別に扱います）。
    2. 雛形を1つの関数にまとめ、`.ticket-config.yaml` を書く所をすべてそれに通す。
       - 得: 設定の決まりがまた増えたときに、直す所が1か所になります。
       - 失: 変える行が増え、落ちていない試験にも手が入ります。AC に要る以上のコードを書くことになります（Brief の許せない失敗）。
    
    `Q1=1` のように番号で返してください。

## Q1 closed | human | 2026-12-10T10:00:23Z@268af252b8774fa420748ff1e79baa1b6164e4d9 | pdh: gate の試験の雛形に PDH の pre_close_command の行を足すチケットの完了条件（AC）を選んでください
    Q750=1（12/10、依頼者が会話で「推奨」と答えた。AC 2つで合意）

## Q2 open | human | 2026-12-10T11:04:55Z#approval | pdh: gate の試験の雛形を直したチケットを、候補版 044d2890 で閉じてよいかを決めてください
    pdh: gate の試験の雛形を直したチケットを、候補版 044d2890 で閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    - 対象: 配布元（この repo）で PDH を直す人と agent。
    - できるようになったこと: GitHub issue 194 と 195 を合わせた main で、全体試験（`bash scripts/test-all.sh`）が通るようになりました。直す前（27225a5）は、gate の試験が `Ran 310 tests`、`FAILED (failures=45)` で落ちていました（落ちる試験メソッドは 26）。
    - 直し方: 試験の中に作る製品の `.ticket-config.yaml` を書く雛形3か所に、`pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` の1行を足しました。
      - `tests/gate/test_pdh.py` の `GateTest.setUp`
      - `tests/gate/test_pdh_status.py` の `test_approval_reads_the_prompt_from_the_product_on_each_run`
      - `tests/gate/test_pdh_status.py` の `install_inventory`
    - 変えていないもの:
      - `scripts/`、`checks/`、製品に配るもの
      - `pre_close_command` の行が無いこと・違うことを確かめる3つの試験
    - 新しい試験は足していません。
    - 利用者が確かめる方法: この枝の worktree のルートで `bash scripts/test-all.sh` を打ちます。gate の試験の最後に `Ran 310 tests` と `OK` が出て、最後に「test-all: all checks passed」が出れば成功です（この機械では 45 分ほどかかります）。
    
    ## AC ごとの証拠
    
    - AC1（全体試験が通り、gate の試験の失敗が 0 件）:
      - `pdh.py next` の全体試験 suite-1 を ff726f7 で回しました。gate の試験は `Ran 310 tests` と `OK`、続く 134 件と 26 件も `OK` で、「test-all: all checks passed」で exit 0 でした（`suite-pass`）。
      - 直す前に落ちた 26 メソッドは、候補版の試験ですべて PASS しました（`coverage-results.json`）。試験のファイルだけを 27225a5 に戻すと、26 件すべてが #194 の文で落ちます（PM の observe と、差分の読み手 review-2 が別々に確かめました）。
    - AC2（変えた範囲）: start の版（0607abb）から候補版までの `tickets/` の外の差分を読みました。変わったのは2ファイルの3行の置き換えだけで、`scripts/` と `checks/` の差分は 0 行です。名前を挙げた3つの試験にかかる差分もありません（observe diff-read、差分の読み手 review-2）。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手 review-1 は、26 メソッドの外の gate の試験が雛形の変更で落ちる場面を選びました。全体試験の全件が通ったので、再現しませんでした（`ok`）。
    - 差分の読み手 review-2 は、5つの観点のどれにも当てはまる指摘は無いとしました（`ok`）。
    - AC の読み手の指摘の扱いは合意の依頼（Q750）で示したとおりです。
    
    ## 起票したもの
    
    - このチケットでは起票していません。合わせた版を試験しないまま main に入った流れの穴は、監督が GitHub issue 199 に起票済みです。
    
    ## 未確認のことと引き継ぎ
    
    - 全体試験の gate の部分は、ほかの PM の試験と同時に走ったため、44 分ほどかかりました。結果には響いていません。
    - 閉じたあと、#195 の `pdh/` の入れ替えを、このチケットの squash でやり直します（Q740=1 のとおり）。
    
    ## 選択肢
    
    1. （推奨）候補版 `044d2890db3b7700a345bc9a79fa25c148a13629` で閉じてよい。
       - 得: main の全体試験が通る状態に戻り、`pdh/` の入れ替えに進めます。
       - 失: ありません。
    2. 閉じない（直してほしい所を書いてください）。
       - 得: 気になる点を直してから閉じられます。
       - 失: 直すまで main の全体試験は落ちたままで、`pdh/` の入れ替えもできません。
    
    `Q2=1` のように番号で返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `044d2890db3b7700a345bc9a79fa25c148a13629`。初回合意の版 `803701c56b31fb7b556ee24e85fc893950178318`。
    - 全体試験を通した版（`suite-pass`）`ff726f7c39206556a449755f01f73610776b0b1b`。その版から候補版までに変わったファイルは `tickets/261210-075534-gate-fixtures-pre-close-line/evidence.md`、`tickets/261210-075534-gate-fixtures-pre-close-line/suite-pass`、`tickets/261210-075534-gate-fixtures-pre-close-line/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-10T11:24:20Z@0c6aeccd07c549584021160a04dd9425c88ada0e | pdh: gate の試験の雛形を直したチケットを、候補版 044d2890 で閉じてよいかを決めてください
    Q751=1（12/10、依頼者が会話で「751=1」と答えた。候補版 044d2890 で閉じてよい）

