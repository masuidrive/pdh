## Q1 open | human | 2026-12-16T11:11:03Z#human-agreement | pdh（GitHub issue 228）: coverage の bind を、status の後回しの AC の扱いと合わせる AC で進めてよいか決めてください（会話の Q1170）
    pdh（GitHub issue 228）: coverage の bind を、status の後回しの AC の扱いと合わせる AC で進めてよいか決めてください（会話の Q1170）
    
    ## 背景と理由
    
    製品に coverage の検査（`verify-coverage.sh`）があり、全体試験のように取り直すと費用のかかる AC を `evidence.md` で後回し（`deferred:`）にすると、`pdh.py status` は全体試験より前の段階でその AC を後回しにしてよいとします。一方、`pdh_coverage.py bind` は、すべての AC の対応と結果を求めて終了値 1 を返します。そのため PM は、全体試験のあとにその AC の対応の行を足し、製品が変わるたびに行を外しては足し直す形で回避しています。12/16 に GitHub issue 224 のチケットの PM が報告しました。そのチケットの枝には、行を外す commit が3回、足す commit が2回あります。
    
    今の main（13844d79）の scripts で、gate の試験と同じ並べ方の一時ディレクトリで再現しました。
    - 後回しの AC の対応の行が無いとき: `bind` は `missing scenarios for C2` を出して終了値 1 で終わります。ただしほかの結果はファイルに書いていて、それを commit すると `status` は先へ進みます（終了値が誤った案内になる）。
    - 対応の行を全体試験の前に書いておいたときと、製品が変わったあとに後回しに戻して行を残したとき: `bind` は終了値 1、`status` も `PDH-verify-behavior` で止まります。そのため行を外すしかありません。
    
    ### 依頼者の言葉（写したもの）
    
    - 「バグチケは全部進めて」（監督が渡した依頼の原文）。
    - issue 228 の本文は監督が書いたもので、直し方は書いていません。監督は、「後回しの AC を載せないと bind が exit 1 を返しながら結果は書き、status は通す」振る舞いも、この issue の範囲に入れました。
    
    ### PM が解釈して足したこと
    
    - 「後回しの AC」は、`status` と同じく、作業ツリーの `evidence.md` で観察欄の先頭が `deferred:` の行の AC とします。
    - `bind` が許す不足は、後回しの AC だけに当たるものに限ります。後回しでない AC の不足は、今までどおり終了値 1 で知らせます。
    - `ready`（close の門）は変えません。
    
    ## 誰が何をできるようになるか
    
    PDH で動く PM は、coverage の検査がある製品で費用のかかる AC を後回しにしても、`bind` が終了値 0 で終わり、結果を commit すれば PDH-check-readiness の番に進めます。対応の行は先に書いておいてよく、行を外したり足したりする回避は要らなくなります。後でどの AC を記録するかは `bind` の出力で分かります。後回しでない AC の不足は、読み手と全体試験の前に `bind` と `status` が知らせます（AC 3。下の Q の 2 を選ぶと `status` は今のまま）。
    
    ## AC の全文
    
    1. coverage の検査（`pdh/checks/verify-coverage.sh`）を置いた製品で、チケットの作業ツリーの `evidence.md` に、`pdh.py status` が後回しと数える AC の行（観察欄の先頭が `deferred:` で、その後に費用がある行）があるとき、`pdh_coverage.py bind` は、後回しの AC だけに当たる不足を理由に失敗しない。後回しの AC だけに当たる不足とは、(a) 後回しの AC の `tests/coverage.tsv` の対応の行が無いこと、(b) 対応させた AC がすべて後回しの AC である試験の結果を `bind` が結び付けられないこと（理由は問わない。観察も実行の記録も無い、最後の実行で通らなかった、kind が合わない、結果の版から今の版までに照合するファイルが変わった、を含む）の2つ。ほかに不足が無ければ、`bind` はほかの試験の結果を `coverage-results.json` に書いて終了値 0 で終わり、(b) の試験の結果は `coverage-results.json` に残さず、標準出力に、後回しの AC ごとに、その AC の番号（`C2` の形）と、PDH-check-readiness でその AC を確かめて結果を記録してから `bind` をやり直すことを出す
    2. AC 1 の場面で `bind` のあとに `coverage-results.json` を commit すると、`pdh.py status` と `pdh.py next` は coverage を理由に `step=PDH-verify-behavior` を返さず、ほかの記録がそろっていれば、後回しの AC の証拠を求める PDH-check-readiness の番（`missing: 後回しにした AC の証拠（…）`）を返す。後回しの AC の対応の行を書いていない場合、全体試験より前から対応の行を書いておいた場合、製品が変わったあとに AC を後回しに戻して対応の行を残した場合のそれぞれで、こうなる。`coverage-results.json` に (b) の試験の結果が残っているときは、`status` と `next` は今と同じくその結果を照合し、今の版で数えられなければ `step=PDH-verify-behavior` を返す
    3. 後回しでない AC の対応の行か、後回しでない AC に対応させた試験の結果が足りないときは、`bind` は今と同じく、ほかの試験の結果を `coverage-results.json` に書いて終了値 1 で終わり、今と同じ理由（`missing scenarios for …` か `<試験の名前>: …`）を出す。後回しの AC だけに当たる不足は、その理由に挙げない。同じとき、`evidence.md` に後回しの AC があっても、`pdh.py status` と `pdh.py next` は coverage の理由（後回しでない AC の対応の行が無いこと、または対応させた試験の結果が無いこと）で `step=PDH-verify-behavior` を返す（今は、後回しの AC があると、どの AC の対応の行が無くても先へ進む）
    4. `evidence.md` に後回しの AC が無いときの `bind`・`status`・`next` の結果と、`pdh.py ready` の結果（すべての AC の対応と、今の版で数えられる結果を求め、`deferred:` の証拠があれば止まる）は、直す前の版と変わらない
    5. `USAGE.md` の後回しの説明に、後回しの AC の対応の行は全体試験の前に書いておいてもよいこと、後回しのあいだ `bind` はその AC の結果を除いて終了値 0 で終わること、後回しでない AC の対応と結果は後回しのあいだも要ることを書く
    6. AC 1〜4 の場面を `tests/gate/` の試験で見張る。足した試験と書き換えた試験は、閉じる版の `scripts/` ではすべて通り、直す前の版（起票の commit 13844d79）の `scripts/` では AC 1・2 の場面と AC 3 の `status` の場面で落ち、AC 4 の場面と AC 3 の `bind` の場面では通る。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    7. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_coverage.py`・`scripts/pdh_status.py`・`scripts/pdh.py`・`scripts/README.md`・`USAGE.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。この repo に入れた写しの `pdh/` は変わらない
    8. 閉じる版で、`bash scripts/test-all.sh` が終了値 0 で終わる
    
    ## 今回やらないこと
    
    - issue 227（取り込みのあとの coverage の取り直し）。監督が not planned で閉じました。
    - `ready` と `coverage-results.json` の形の変更。
    - `status` の後回しの番の案内文の変更（直したあとの手順とも合うため）。
    
    ## 確かめられなかった前提
    
    - なし。AC の前提は、今の main の scripts と既存の試験で確かめました（`progress.md` の `ac-check` の行）。
    
    ## AC の読み手の指摘と処置
    
    読み手（ac-read-1）の指摘を受けて、次のように直しました。
    - AC 1 の (b) を「`bind` が結び付けられないこと（理由は問わない）」にしました。
    - AC 2 に、古い結果が残っていれば `status` は今と同じく止めることを足しました。
    - AC 3 に、後回しでない不足のときの `bind` の振る舞いを書きました。
    - 出力の先は標準出力としました。直す前の版は、起票の commit で固定しました。
    - `USAGE.md` の説明を AC 5 に足しました。
    
    読み手は「`status` は後回しがあると、後回しでない AC の対応の行が無くても通すので、bind との食い違いが逆向きに残る」とも指摘しました。これは記録からも Brief からも1つに決まらないので、AC 3 の後半として下で選んでもらいます。起票と known-limits への記入はありません（どれも、今の版で正しく動く場面か、この AC で直す場面です）。`pdh-update` で作業途中のチケットを持つ製品も、記録の形が変わらないので続けられます。
    
    ## 依頼と返し方
    
    - Q1170=1 (推奨) AC 1〜8 で進める。`status` の後回しの扱いも、後回しの AC だけに狭めます（AC 3 の後半）。理由: 後回しは「取り直すたびに費用のかかる確認」を後に回すためのもので（SKILL.md の PDH-verify-behavior）、ほかの AC の対応まで後に回す理由はありません。後回しでない AC の不足に、読み手と全体試験の前に気づけます。今は `ready` で初めて分かり、記録を足すと読み手と全体試験を回し直すことがあります（Brief の「AC に要る以上の時間をかけられる」）。`bind` と `status` の判定もそろいます。失: 作業途中の製品のチケットで、今は先へ進む `status` が、後回しでない AC の対応の行を書くまで止まります。既存の試験の期待を1つ書き換えます。
    - Q1170=2 AC 3 の後半を外す。`status` は今のまま、後回しの AC があればどの AC の対応の行が無くても先へ進みます。`bind` は後回しでない不足を終了値 1 で知らせます。得: `status` の振る舞いの変化が小さい。失: `bind` と `status` の食い違いが逆向きに残ります。後回しでない AC の不足に気づくのは `ready` になります。
    - Q1170=3 `bind` も `status` に合わせ、後回しがあれば、どの AC の対応の行が無くても終了値 0 にする（AC 3 の対応の行の部分を外す）。得: コードが最も少ない。失: 後回しでない AC の不足を `bind` も `status` も知らせず、`ready` で初めて分かります。
    
    番号で返してください（AC の文の直しなど、自由な返事も受けます）。返事を受けたら first-agreement を記録して、`./ticket.sh start` から実装に進みます。

## Q1 closed | human | 2026-12-16T11:11:42Z@ca81f5a0d4fcee8110b8f9610913e690d787fffb | pdh（GitHub issue 228）: coverage の bind を、status の後回しの AC の扱いと合わせる AC で進めてよいか決めてください（会話の Q1170）
    Q1=1（会話の Q1170=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜8 で進め、status の後回しの扱いも後回しの AC だけに狭める。監督の理由: 依頼者の決め方（12/05）は「まず AC がヌケモレなく定義され実装されることを守り、そのうえで無駄なループや直しを減らす」。案 1 は後回しでない AC の対応の不足に読み手と全体試験の前に気づけるので両方に合う。案 3 は bind も status も不足を知らせなくなるので外れ、案 2 は issue 228 の食い違いを逆向きに残す。既存の試験の期待を1つ書き換えることは受け入れる（書き換える試験と理由を evidence に書く））

