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

