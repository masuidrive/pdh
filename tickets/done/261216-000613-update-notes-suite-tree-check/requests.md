## Q1 open | human | 2026-12-16T00:11:26Z#human-agreement | Q1. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出す完了条件（AC）3件に合意してください
    Q1. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出す完了条件（AC）3件に合意してください
    
    ## 背景と理由
    
    GitHub issue 193 の直し（5d09514）から、`scripts/test-all.sh` に PDH の1行がある製品の全体試験は、本体が終わったときに `tickets/` の外が変わっていると失敗で終わります。試験が gitignore していないファイルを作る製品は、5d09514 より前の版から更新すると、更新後の最初の全体試験が、試験は通っても失敗で終わります。導入・更新（`install.py`、`pdh-update`）の出力はこれを知らせません。
    
    12/16 に使い捨ての製品で再現しました（5d09514 の親の版を入れ、試験が `generated.txt` を作る製品）。今の `install.py` の `--check` と適用の出力にこの知らせは無く、更新前の全体試験は終了コード 0、更新後は `suite-tree-changed: 試験のあいだに tickets/ の外が変わった（'generated.txt'）` で終了コード 1 でした。
    
    ### 依頼者の言葉から写した向き
    
    - 「バグチケは全部進めて」（依頼。監督から受け取った）
    - issue 197 の本文:「本来は、更新したときに製品の持ち主か agent が、全体試験を回す前にこの変化を知れるはずです。」
    
    ### PM が解釈して足した部分
    
    - 知らせ方は `install.py` の `note` の1行にします。`pdh-update` は `note` の行をそのまま報告に写す規則（`skills/pdh-update/SKILL.md`）なので、`pdh-update` の手順は変えません。
    - 出す条件は「製品の `scripts/test-all.sh` に PDH の1行があり、入れてある `pdh/scripts/pdh.py` が比較をしない版」です。入れてある版は `pdh/scripts/pdh.py` の中身で見分けます（`.pdh-install.lock` の commit を配布元の履歴と比べる形は、lock の commit が clone に無い製品で使えないため採りません）。
    - note には、追跡しているファイルを書き換える試験の回避（作業ツリーの外の一時ディレクトリに写す）も入れます。`.gitignore` だけでは防げない場面があると AC の読み手が指摘したためで、回避の文は docs/known-limits.md の issue 193 の行と同じです。
    
    ## AC（全文）
    
    - 製品の `scripts/test-all.sh` に PDH の1行（`pdh.suite_entry(` を呼ぶ行）があり、製品に入れてある `pdh/scripts/pdh.py` が全体試験の後に作業ツリーを比べない版（5d09514 より前の版。5d09514 の親の版で試す）のとき、直した版の `install.py --target <製品> --check` の出力と、適用（`--check` なし）の出力のそれぞれに、次の note が1行ずつ出る: `note<TAB>scripts/test-all.sh: この版から、起動時に tickets/ の外に commit していない変更が無い全体試験は、本体が終わったときに tickets/ の外が変わっていると（試験の中の commit を含む）、変わったパスを表示し、成功を記録せずに失敗で終わる。試験が作るファイルは .gitignore に入れ、追跡しているファイルを書き換える試験は作業ツリーの外の一時ディレクトリに写して書き換える`
    - 1つ目の条件の適用と commit のあとに、直した版の `install.py --target <製品> --check` を実行すると、出力に1つ目の条件の note が出ない
    - 製品に入れてある `pdh/scripts/pdh.py` がすでに全体試験の後に作業ツリーを比べる版のとき、製品に `pdh/scripts/pdh.py` が無いとき（初めて入れるとき）、製品の `scripts/test-all.sh` に PDH の1行が無いときは、直した版の `install.py` の `--check` と適用の出力に1つ目の条件の note が出ず、出力の `note` の行は、同じ製品に直す前の版（c347d311）の `install.py` を実行したときの `note` の行と同じになる
    
    ## 今回やらないこと
    
    - `pdh-update` の手順と INSTALL.md は変えない（INSTALL.md は PDH の1行の段落で比較と `.gitignore` をすでに説明している）。
    - 知らせに従ったあとに製品の全体試験が通るかは確かめない（製品の試験の中身で決まる）。
    - `scripts/test-all.sh` を消した製品に雛形が置かれる場面では note を出さない（今も INSTALL.md の説明どおりに動く）。
    - `pdh/`（この repo に入れた写し）は直さない。
    
    ## 確かめられなかった前提
    
    なし（3件とも使い捨ての製品と、今の `install.py`・`scripts/pdh.py` のコードで確かめた。記録は progress.md の ac-check の行）。
    
    ## 依頼と返し方
    
    - `Q1=1`（推奨）: この AC 3件で進める。更新した人と agent が、全体試験を回す前に `install.py` の出力で変化と回避を知れ、issue 197 の「全体試験を回す前にこの変化を知れるはず」に当たるため。
    - `Q1=2`: AC を直す（直す点を書いてください）。
    
    `Q1=1` なら worktree でチケットを始め、実装に進みます。

## Q1 closed | human | 2026-12-16T00:51:23Z@9122a23a30d0b9390d02469641fe41cb1c3a1d3d | Q1. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出す完了条件（AC）3件に合意してください
    Q1=1（会話の Q1000。この AC 3件で進める）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。理由: AC は issue の「全体試験を回す前に知れるはず」をそのまま観察する形で、足すのは note 1行と試験だけ、範囲も広がっていない（監督が伝えた）

## Q2 open | human | 2026-12-16T01:23:50Z#approval | Q2. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    Q2. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    対象は、5d09514（GitHub issue 193 の直し）より前の版の PDH を入れた製品を更新する人と、代わりに `pdh-update` を走らせる agent です。製品の `scripts/test-all.sh` に PDH の1行があれば、`install.py` の `--check` と適用の出力に次の note が1行ずつ出ます。全体試験を回す前に、動きの変化と回避が分かります。
    
    `note<TAB>scripts/test-all.sh: この版から、起動時に tickets/ の外に commit していない変更が無い全体試験は、本体が終わったときに tickets/ の外が変わっていると（試験の中の commit を含む）、変わったパスを表示し、成功を記録せずに失敗で終わる。試験が作るファイルは .gitignore に入れ、追跡しているファイルを書き換える試験は作業ツリーの外の一時ディレクトリに写して書き換える`
    
    - 適用して commit したあとの `--check` には出ません。
    - 比べる版をすでに入れた製品、初めて入れる製品、PDH の1行が無い製品では出ません。これらの製品の `note` の行は直す前の版と同じです。
    - `pdh-update` は `note` の行をそのまま報告に写す規則なので、手順は変えていません。
    
    利用者が確かめる方法: 使い捨ての Git の製品を作ります。`scripts/test-all.sh` に PDH の1行を入れ、試験が gitignore していないファイルを作るようにします。そこに 5d09514 の親の版（c2b2afd4）の `install.py` を実行して commit します。次に候補版の配布元の `install.py --target <製品> --check` を実行します。出力に上の note が1行あれば成功です。適用して commit したあと、もう一度 `--check` を打つと `PDH already up to date` だけが出ます。
    
    ## AC ごとの確かめ（evidence.md）
    
    - AC1（5d09514 より前の版から更新すると note が出る）: チケットの試験 `verify-update.py` と `test_update_from_before_suite_tree_check_warns_once` で確かめました。`verify-update.py` は scope.md の全文と照合し、更新後の全体試験が `suite-tree-changed:` で終了コード 1 になることも見ます。PM も手で使い捨ての製品を作って確かめました。確かめた版は e99dc68e 系（main を取り込んだ版。coverage-results.json）です。
    - AC2（適用と commit のあとに note が出ない）: 同じ試験と手の確認で、出力が `PDH already up to date` だけでした。
    - AC3（ほかの場面では note が出ず、`note` の行が c347d311 と同じ）: `verify-update.py` で3つの場面を c347d311 と比べ、一致しました。既存の試験も通りました。ただし下の制約の場面は AC3 の例外です。
    
    全体試験は da45b2be で通りました（suite-pass）。差分の読み手は、全体を読んだ回は指摘なしでした。修正の差分を読んだ回の指摘は1件で、反例と同じ場面です。
    
    ## 承認の前に知ってほしいこと
    
    反例の読み手が、AC3 の文面に反する場面を1つ見つけました。`scripts/test-all.sh` に PDH の1行が無いのに、行の途中のコメントや文字列に `pdh.suite_entry(` の文字がある製品です。この製品では、今回の note が出ます。
    
    - 原因は「PDH の1行がある」の見分け方です。直す前の版と同じ見分け方で、直す前の版もこの製品には PDH の1行を足す案内を出しません（前からある誤り）。
    - 起きるのは、行の途中にこの文字を書いた製品だけです。1回の損失は要らない note 1行で、全体試験の結果は変わりません。
    - 見分け方を今回の note だけで変えると、2つの note の見分け方が食い違います。そのため PM は直さず、docs/known-limits.md に1行と見張りの試験を足しました。下の節の行です。
    
    このチケットで起票した issue はありません。
    
    ## 依頼と返し方
    
    候補版 `abb945773def88fb39af8bd85cef202c20358497`（ブランチ features/261216-000613-update-notes-suite-tree-check）を閉じてよいかを返してください。
    
    - `Q2=1`（推奨）: この版で閉じる。下の known-limits の行の制約も受け入れる。更新する人と agent が全体試験の前に変化と回避を知れるようになり、issue 197 の「全体試験を回す前にこの変化を知れるはず」を満たします。残る制約は、行の途中に `pdh.suite_entry(` を書いた製品だけに要らない note が1行出るもので、Brief の許せる失敗に収まります。
    - `Q2=2`: 制約を受け入れず、見分け方を直す（PDH の1行の案内と今回の note の両方の見分け方を変えるため、AC を変える再合意が要ります）。
    - `Q2=3`: ほかの理由で差し戻す（理由を書いてください）。
    
    `Q2=1` なら approval を記録し、close の指示を待ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 導入・更新は `scripts/test-all.sh` で、先頭の空白を除いて `#` で始まらない行に `pdh.suite_entry(` の文字があれば、行の途中のコメントや文字列にある場合も PDH の1行があると見なす。12/16 に反例の読み手が見つけた。受け入れは完了の承認で依頼者に聞く（GitHub issue 197） / PDH の1行を足す案内が出ず、5d09514 より前の版から更新すると、全体試験の後に作業ツリーを比べない製品にも比較についての note が出る / `pdh.suite_entry(` の文字は行頭の `#` のコメントにだけ書く / この形の製品が報告されたら見直す / `install.py` の `build_plan` / 見張り: `tests/test_install_minimal.py` の `test_constraint_suite_entry_text_mid_line_counts_as_the_helper_line`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `abb945773def88fb39af8bd85cef202c20358497`。初回合意の版 `8efcea9608ae05bde70d1059c49a3ffb40c7efba`。
    - 全体試験を通した版（`suite-pass`）`da45b2bebb4fda5b5fd2fdf033000edc8dc71387`。その版から候補版までに変わったファイルは `tickets/261216-000613-update-notes-suite-tree-check/suite-pass`、`tickets/261216-000613-update-notes-suite-tree-check/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-16T01:24:09Z | Q2. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    確かめた版の書き方を直して聞き直す

## Q3 open | human | 2026-12-16T01:24:12Z#approval | Q3. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    Q3. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    対象は、5d09514（GitHub issue 193 の直し）より前の版の PDH を入れた製品を更新する人と、代わりに `pdh-update` を走らせる agent です。製品の `scripts/test-all.sh` に PDH の1行があれば、`install.py` の `--check` と適用の出力に次の note が1行ずつ出ます。全体試験を回す前に、動きの変化と回避が分かります。
    
    `note<TAB>scripts/test-all.sh: この版から、起動時に tickets/ の外に commit していない変更が無い全体試験は、本体が終わったときに tickets/ の外が変わっていると（試験の中の commit を含む）、変わったパスを表示し、成功を記録せずに失敗で終わる。試験が作るファイルは .gitignore に入れ、追跡しているファイルを書き換える試験は作業ツリーの外の一時ディレクトリに写して書き換える`
    
    - 適用して commit したあとの `--check` には出ません。
    - 比べる版をすでに入れた製品、初めて入れる製品、PDH の1行が無い製品では出ません。これらの製品の `note` の行は直す前の版と同じです。
    - `pdh-update` は `note` の行をそのまま報告に写す規則なので、手順は変えていません。
    
    利用者が確かめる方法: 使い捨ての Git の製品を作ります。`scripts/test-all.sh` に PDH の1行を入れ、試験が gitignore していないファイルを作るようにします。そこに 5d09514 の親の版（c2b2afd4）の `install.py` を実行して commit します。次に候補版の配布元の `install.py --target <製品> --check` を実行します。出力に上の note が1行あれば成功です。適用して commit したあと、もう一度 `--check` を打つと `PDH already up to date` だけが出ます。
    
    ## AC ごとの確かめ（evidence.md）
    
    - AC1（5d09514 より前の版から更新すると note が出る）: チケットの試験 `verify-update.py` と `test_update_from_before_suite_tree_check_warns_once` で確かめました。`verify-update.py` は scope.md の全文と照合し、更新後の全体試験が `suite-tree-changed:` で終了コード 1 になることも見ます。PM も手で使い捨ての製品を作って確かめました。確かめた版は 8766292a（main を取り込んだ版。coverage-results.json）です。反例の場面は e99dc68e で確かめました。
    - AC2（適用と commit のあとに note が出ない）: 同じ試験と手の確認で、出力が `PDH already up to date` だけでした。
    - AC3（ほかの場面では note が出ず、`note` の行が c347d311 と同じ）: `verify-update.py` で3つの場面を c347d311 と比べ、一致しました。既存の試験も通りました。ただし下の制約の場面は AC3 の例外です。
    
    全体試験は da45b2be で通りました（suite-pass）。差分の読み手は、全体を読んだ回は指摘なしでした。修正の差分を読んだ回の指摘は1件で、反例と同じ場面です。
    
    ## 承認の前に知ってほしいこと
    
    反例の読み手が、AC3 の文面に反する場面を1つ見つけました。`scripts/test-all.sh` に PDH の1行が無いのに、行の途中のコメントや文字列に `pdh.suite_entry(` の文字がある製品です。この製品では、今回の note が出ます。
    
    - 原因は「PDH の1行がある」の見分け方です。直す前の版と同じ見分け方で、直す前の版もこの製品には PDH の1行を足す案内を出しません（前からある誤り）。
    - 起きるのは、行の途中にこの文字を書いた製品だけです。1回の損失は要らない note 1行で、全体試験の結果は変わりません。
    - 見分け方を今回の note だけで変えると、2つの note の見分け方が食い違います。そのため PM は直さず、docs/known-limits.md に1行と見張りの試験を足しました。下の節の行です。
    
    このチケットで起票した issue はありません。
    
    ## 依頼と返し方
    
    候補版 `abb945773def88fb39af8bd85cef202c20358497`（ブランチ features/261216-000613-update-notes-suite-tree-check）を閉じてよいかを返してください。
    
    - `Q3=1`（推奨）: この版で閉じる。下の known-limits の行の制約も受け入れる。更新する人と agent が全体試験の前に変化と回避を知れるようになり、issue 197 の「全体試験を回す前にこの変化を知れるはず」を満たします。残る制約は、行の途中に `pdh.suite_entry(` を書いた製品だけに要らない note が1行出るもので、Brief の許せる失敗に収まります。
    - `Q3=2`: 制約を受け入れず、見分け方を直す（PDH の1行の案内と今回の note の両方の見分け方を変えるため、AC を変える再合意が要ります）。
    - `Q3=3`: ほかの理由で差し戻す（理由を書いてください）。
    
    `Q3=1` なら approval を記録し、close の指示を待ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 導入・更新は `scripts/test-all.sh` で、先頭の空白を除いて `#` で始まらない行に `pdh.suite_entry(` の文字があれば、行の途中のコメントや文字列にある場合も PDH の1行があると見なす。12/16 に反例の読み手が見つけた。受け入れは完了の承認で依頼者に聞く（GitHub issue 197） / PDH の1行を足す案内が出ず、5d09514 より前の版から更新すると、全体試験の後に作業ツリーを比べない製品にも比較についての note が出る / `pdh.suite_entry(` の文字は行頭の `#` のコメントにだけ書く / この形の製品が報告されたら見直す / `install.py` の `build_plan` / 見張り: `tests/test_install_minimal.py` の `test_constraint_suite_entry_text_mid_line_counts_as_the_helper_line`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `a91551e784795b431bbaecce668e28e0190fff42`。初回合意の版 `8efcea9608ae05bde70d1059c49a3ffb40c7efba`。
    - 全体試験を通した版（`suite-pass`）`da45b2bebb4fda5b5fd2fdf033000edc8dc71387`。その版から候補版までに変わったファイルは `tickets/261216-000613-update-notes-suite-tree-check/progress.md`、`tickets/261216-000613-update-notes-suite-tree-check/requests.md`、`tickets/261216-000613-update-notes-suite-tree-check/suite-pass`、`tickets/261216-000613-update-notes-suite-tree-check/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-16T01:28:31Z@6c9c36c2c56cf6aca03a407cd4fb1bc8ff02d4f8 | Q3. PDH（配布元。チケット 261216-000613-update-notes-suite-tree-check、GitHub issue 197）: 更新の知らせに全体試験の動きの変化を出した版を閉じてよいかを決めてください
    Q3=1（会話の Q1001。候補版 abb94577 で閉じる。known-limits の行の制約も受け入れる）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。理由: 反例は直す前からある見分け方の誤りで、まれ・損失は note 1行。原則 4 により今のチケットでは直さず、known-limits に書いて受け入れる形が規則から1つに決まる（監督が伝えた）

