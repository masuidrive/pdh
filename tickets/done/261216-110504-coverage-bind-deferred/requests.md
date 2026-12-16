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

## Q2 open | human | 2026-12-16T12:20:12Z#approval | pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 80bce7e4 で閉じてよいか決めてください（会話の Q1171）
    pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 80bce7e4 で閉じてよいか決めてください（会話の Q1171）
    
    ## このチケットで達成したこと
    
    PDH で動く PM は、coverage の検査（`verify-coverage.sh`）を置いた製品で、全体試験のように取り直しに費用のかかる AC を `evidence.md` で後回し（`deferred:`）にしても、次のようにできます。
    - `pdh_coverage.py bind` が終了値 0 で終わり、結果を commit すれば PDH-check-readiness の番に進めます。後回しの AC の対応の行は全体試験の前から書いておけます。製品が変わって後回しに戻したときも、行を外して足し直す回避は要りません。後回しの AC ごとに、あとでやることが標準出力に出ます。
    - 後回しでない AC の対応か結果が足りないときは、`bind` は今までどおり終了値 1 です。`status`・`next` も、読み手と全体試験の前に PDH-verify-behavior で止まります（合意の Q1=1）。今までは `ready` まで気づけませんでした。
    - 後回しが無いときと `ready` は変わりません。
    
    利用者が確かめる方法: worktree の `tickets/261216-110504-coverage-bind-deferred/tests/test-ticket-local.sh` を `bash pdh/scripts/test-ticket-local.sh` で回します（claude・codex を PATH から自動で外します。約80秒）。終了値 0 で `after: 8 tests, 0 expected coverage failures` と `before: 8 tests, 15 expected coverage failures` が出れば成功です。
    
    ## AC ごとの確認（evidence.md。AC 1〜7 は c7d6e901、AC 8 は cbcd6045 で確かめた）
    
    1. bind は後回しの AC だけの不足で失敗しない: gate の試験4つ（対応なし・先に書いた・製品が変わって古い・invalid と kind 違い・チケットの外の source が変わった・結び付けられる結果は残す）が通過。
    2. bind のあとの status・next は後回しの証拠の番。古い結果を手で戻すと今と同じく止まる: 同じ試験が通過。
    3. 後回しでない不足では bind は終了値 1・今と同じ理由。status・next は PDH-verify-behavior: 試験2つが通過。
    4. 後回しが無いときと ready は変わらない: 既存の ready の試験（期待を足した）、NextTest の流れの試験、test_pdh_coverage の14件が通過。
    5. USAGE.md に3点を書いた: 104 行を目で確かめた。
    6. チケットの試験: 閉じる版で8件通過。直す前の版 13844d79 では、AC 1・2 と AC 3 の status の場面の15の判定だけが落ちた。
    7. `git diff main...HEAD` の tickets/ の外は USAGE.md、scripts/pdh.py・pdh_coverage.py・pdh_status.py、tests/gate/test_pdh_status.py。pdh/ は変わらない。
    8. 全体試験 suite-1（cbcd6045）は exit 0。
    
    書き換えた既存の試験（Q1=1 で受け入れたもの。詳細は evidence.md の AC 6 の行）:
    - `test_deferred_coverage_only_allows_omitting_the_deferred_mapping`: C1 の対応が無くても先へ進む期待と、bind が後回しの不足で失敗する期待を組み直した。
    - `NextTest.test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`: 後回しのあいだ bind が失敗する期待の2か所を、終了値 0 と案内に変えた。
    - `test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks`: 期待を足しただけ。
    
    読み手: 反例の読み手 review-1 が、後回しだけの auto 試験の source をチケットの外に置いて変えると、bind が結果を残し status が止まる場面を見つけました。implement-3 で直し、試験を足しました（counterexample は ok）。差分の読み手は2回とも、製品のコードの指摘なしでした（diff-review は ok）。main を2回取り込み、そのたびに証拠を取り直しました。
    
    ## 未確認・懸念・引き継ぎ
    
    - 範囲の外のバグ（起票していない。監督に報告する）: 後回しでない auto の試験でも、bind は source の変化を `check_revision` でしか見ず、verify は source の中身を比べます。そのため、自分のチケットの外に置いた試験の部品が変わると、bind は通って status・ready が止まります。直す前の版からある食い違いで、起きるのは部品をほかのチケットのディレクトリに置いたときだけです。
    - この repo の `pdh/` の写しは直す前の版です。このチケット自身では、AC 8 の対応の行を全体試験のあとに足しました（写しの bind で issue 228 の場面が起きた）。
    - DB と外部の API の変更はありません。`coverage-results.json` の形も変えていません。
    
    ## 依頼と返し方
    
    - Q2=1 候補版 80bce7e443cdaff4a6db3175e8d7824d8938f990 で閉じてよい。
    - Q2=2 差し戻す（理由を添えてください。対応するステップに戻ります）。
    
    番号で返してください。Q2=1 なら approval を記録し、監督の指示を待って close します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `80bce7e443cdaff4a6db3175e8d7824d8938f990`。初回合意の版 `ad674981f5136956a2635b45665f25ecfd7cccee`。
    - 全体試験を通した版（`suite-pass`）`cbcd60457a2bc78d9cc1a3cf2c743a38c2c0627d`。その版から候補版までに変わったファイルは `tickets/261216-110504-coverage-bind-deferred/checklist.md`、`tickets/261216-110504-coverage-bind-deferred/coverage-results.json`、`tickets/261216-110504-coverage-bind-deferred/evidence.md`、`tickets/261216-110504-coverage-bind-deferred/suite-pass`、`tickets/261216-110504-coverage-bind-deferred/tests/coverage.tsv`、`tickets/261216-110504-coverage-bind-deferred/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T12:25:23Z@494f247d2bc9daa1480ab945763867d27cd984b5 | pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 80bce7e4 で閉じてよいか決めてください（会話の Q1171）
    Q2=1（会話の Q1171=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 80bce7e443cdaff4a6db3175e8d7824d8938f990 で閉じる。監督の理由: AC がすべて候補版で確かめられ、反例の読み手の場面も直っている。書き換えた既存の試験が合意で伝えた1つでなく3つになった点は、1つは期待を足しただけ、2つは Q1170=1 で決めた後回しの扱いに合わせて期待を組み直したもので、理由が evidence の AC 6 の行にあるので受け入れる。監督の確認: main との分かれ目からの差分は USAGE.md・scripts/pdh.py・pdh_coverage.py・pdh_status.py・tests/gate/test_pdh_status.py、merge-tree は衝突なし、suite-pass の版 cbcd6045 と候補版の tickets の外の差は無し、AC の文は初回合意から変わっていない、監督の clone でチケットの試験が rc=0。範囲の外の件は監督が起票する）

## Q3 open | human | 2026-12-16T12:48:10Z#approval | pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 5605d044 で閉じてよいか、承認を取り直してください（会話の Q1172）
    pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 5605d044 で閉じてよいか、承認を取り直してください（会話の Q1172）
    
    前の承認（会話の Q1171=1、候補版 80bce7e4）のあと、close の番の前に main（c764130b、GitHub issue 230 のチケットの close と pdh/ の入れ替え）を取り込んだので、候補版が変わりました。取り込みはぶつからず、このチケットの5つのファイルの差分は変わっていません。取り込んだ版で gate の22の試験、チケットの試験、AC ごとの証拠、反例の行、全体試験（suite-2）を取り直しました。
    
    ## このチケットで達成したこと
    
    PDH で動く PM は、coverage の検査（`verify-coverage.sh`）を置いた製品で、全体試験のように取り直しに費用のかかる AC を `evidence.md` で後回し（`deferred:`）にしても、次のようにできます。
    - `pdh_coverage.py bind` が終了値 0 で終わり、結果を commit すれば PDH-check-readiness の番に進めます。後回しの AC の対応の行は全体試験の前から書いておけます。製品が変わって後回しに戻したときも、行を外して足し直す回避は要りません。後回しの AC ごとに、あとでやることが標準出力に出ます。
    - 後回しでない AC の対応か結果が足りないときは、`bind` は今までどおり終了値 1 です。`status`・`next` も、読み手と全体試験の前に PDH-verify-behavior で止まります（合意の Q1=1）。今までは `ready` まで気づけませんでした。
    - 後回しが無いときと `ready` は変わりません。
    
    利用者が確かめる方法: worktree の `tickets/261216-110504-coverage-bind-deferred/tests/test-ticket-local.sh` を `bash pdh/scripts/test-ticket-local.sh` で回します（claude・codex を PATH から自動で外します。約80秒）。終了値 0 で `after: 8 tests, 0 expected coverage failures` と `before: 8 tests, 15 expected coverage failures` が出れば成功です。
    
    ## AC ごとの確認（evidence.md。AC 1〜7 は 7ff73d79、AC 8 は 0abba5b6 で確かめた。どちらも main を3回目に取り込んだ版）
    
    1. bind は後回しの AC だけの不足で失敗しない: gate の試験4つ（対応なし・先に書いた・製品が変わって古い・invalid と kind 違い・チケットの外の source が変わった・結び付けられる結果は残す）が通過。
    2. bind のあとの status・next は後回しの証拠の番。古い結果を手で戻すと今と同じく止まる: 同じ試験が通過。
    3. 後回しでない不足では bind は終了値 1・今と同じ理由。status・next は PDH-verify-behavior: 試験2つが通過。
    4. 後回しが無いときと ready は変わらない: 既存の ready の試験（期待を足した）、NextTest の流れの試験、test_pdh_coverage の14件が通過。
    5. USAGE.md に3点を書いた: 104 行を目で確かめた。
    6. チケットの試験: 閉じる版で8件通過。直す前の版 13844d79 では、AC 1・2 と AC 3 の status の場面の15の判定だけが落ちた。
    7. `git diff main...HEAD` の tickets/ の外は USAGE.md、scripts/pdh.py・pdh_coverage.py・pdh_status.py、tests/gate/test_pdh_status.py。pdh/ は変わらない。
    8. 全体試験 suite-2（0abba5b6）は exit 0。
    
    書き換えた既存の試験（Q1=1 で受け入れたもの。詳細は evidence.md の AC 6 の行）:
    - `test_deferred_coverage_only_allows_omitting_the_deferred_mapping`: C1 の対応が無くても先へ進む期待と、bind が後回しの不足で失敗する期待を組み直した。
    - `NextTest.test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`: 後回しのあいだ bind が失敗する期待の2か所を、終了値 0 と案内に変えた。
    - `test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks`: 期待を足しただけ。
    
    読み手: 反例の読み手 review-1 が、後回しだけの auto 試験の source をチケットの外に置いて変えると、bind が結果を残し status が止まる場面を見つけました。implement-3 で直し、試験を足しました（counterexample は ok）。差分の読み手は2回とも、製品のコードの指摘なしでした（diff-review は ok）。main を3回取り込み、そのたびに証拠を取り直しました。
    
    ## 未確認・懸念・引き継ぎ
    
    - 範囲の外のバグ（起票していない。監督に報告する）: 後回しでない auto の試験でも、bind は source の変化を `check_revision` でしか見ず、verify は source の中身を比べます。そのため、自分のチケットの外に置いた試験の部品が変わると、bind は通って status・ready が止まります。直す前の版からある食い違いで、起きるのは部品をほかのチケットのディレクトリに置いたときだけです。
    - この repo の `pdh/` の写しは直す前の版です。このチケット自身では、AC 8 の対応の行を全体試験のあとに足しました。写しの bind で issue 228 の場面が起き、取り込みのたびに行を外して足し直しました。
    - DB と外部の API の変更はありません。`coverage-results.json` の形も変えていません。
    
    ## 依頼と返し方
    
    - Q3=1 候補版 5605d044f2f346479ae8a4780ddacb5f5368efe1 で閉じてよい。
    - Q3=2 差し戻す（理由を添えてください。対応するステップに戻ります）。
    
    番号で返してください。Q3=1 なら approval を記録し、監督の指示を待って close します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `5605d044f2f346479ae8a4780ddacb5f5368efe1`。初回合意の版 `ad674981f5136956a2635b45665f25ecfd7cccee`。
    - 全体試験を通した版（`suite-pass`）`0abba5b6e4fa967eb1467d4aaca208fdaed4fa8e`。その版から候補版までに変わったファイルは `tickets/261216-110504-coverage-bind-deferred/checklist.md`、`tickets/261216-110504-coverage-bind-deferred/coverage-results.json`、`tickets/261216-110504-coverage-bind-deferred/evidence.md`、`tickets/261216-110504-coverage-bind-deferred/suite-pass`、`tickets/261216-110504-coverage-bind-deferred/tests/coverage.tsv`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-16T12:48:48Z@9209661fa6ff90bcc9bf1267b26770917d1cc184 | pdh（GitHub issue 228）: coverage の bind を status の後回しの AC の扱いと合わせたチケットを、候補版 5605d044 で閉じてよいか、承認を取り直してください（会話の Q1172）
    Q3=1（会話の Q1172=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 5605d044f2f346479ae8a4780ddacb5f5368efe1 で閉じる。監督の理由: Q1171 で承認した変更と同じで（5ファイル、同じ行数）、増えたのは main から取り込んだ分だけ。監督の確認: merge-tree は衝突なし、suite-pass の版 0abba5b6 と候補版の tickets の外の差は無し、AC の文は初回合意から変わっていない、main に tickets の外の新しい commit は無い、main の作業ツリーは clean）

