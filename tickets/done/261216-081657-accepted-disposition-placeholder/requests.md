## Q1 open | human | 2026-12-16T08:43:31Z#human-agreement | Q1. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 完了条件（AC）6件に合意してください（会話の Q1130）
    Q1. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 完了条件（AC）6件に合意してください（会話の Q1130）
    
    ## 背景と理由
    
    - 起きること: `evidence.md` の `## counterexample` か `## diff-review` の `accepted` の行で、処置の欄を雛形の値のまま `impact: … / workaround: … / revisit: …` と書くと、`pdh.py status` も `pdh.py ready` も行を受け入れた制約として数える。影響・回避・見直す条件のどれも書いていないのに、完了の承認まで進む。
    - 今の main（ad0c75e7）と、GitHub issue 221 の承認された候補版（b6ef0713）で再現した。使い捨ての repo（`tools/test-shared-gate.sh` と同じ配置）で、`counterexample`・`diff-review` のどちらでも、3欄とも `…`・1欄だけ `…`・`……` の行で、`ready` は終了値0、`status` は行を通して完了の承認の番（`step=PDH-close-ticket waiting=human`）を返した。`diff-review` の行も同じ検査（`check_counterexample`）を通る。
    - b6ef0713 では、雛形のままの「TODO: 処置を書く。accepted なら impact: … / …」に issue 221 の「前置きの文を除き、欄の先頭から書く」だけが出る。案内のとおり前置きを消すと上の場面になって通る。issue の書いた道筋そのもの。
    - issue 221 のチケットが同じ検査（`valid_accepted_disposition`・`check_accepted_preamble`）を変えているので、その直しが main に入ってから、その上に重ねて実装する。合意はいま取る。
    - 変えるのは通す・通さないの規則のうち、値が `…` だけの欄を書いていないものとして扱う所だけ。DB のスキーマも外部が使う API・CLI の契約も変えない。
    
    ### 依頼者の言葉から写した部分
    
    - 「バグチケは全部進めて」（監督から受け取った依頼者の言葉）。
    - GitHub issue 230 の本文（監督が書いた）: 「本来は、`…` だけの欄は書いていないものとして通さないはず。」
    
    ### PM が解釈して足した部分
    
    - 値が `…` だけかは、名前のあとの値の前後の空白を除いた文字がすべて `…`（U+2026）かで見分ける。ASCII の `...` や `履歴のみ…` のように `…` 以外の文字があれば書いた値に数える（雛形が入れる印は `…` だけのため）。
    - 文は欄の名前と直し方を言う（「`workaround:` の値が雛形の `…` のまま」「`…` を影響・回避・見直す条件の文に書き換える」）。前置きもあるときは、issue 221 の2文と一緒に1回で言う。前置きだけを言うと、PM が前置きを消したあとにもう1回止まるため。
    - 処置のほかの欄にも `TODO:` が残る行は、今と同じ「欄が雛形のまま」のまま（AC の読み手の指摘で AC 1〜3 に書いた）。
    - 直す前の版は「issue 221 の直しを main に入れた commit」とし、実装の前にこの枝へ取り込んで SHA を `progress.md` とチケットの試験に固定する（main が進んでも崩れない形）。
    
    ## 終わると、誰が何をできるようになるか
    
    頼んだ人は、処置を書いていない `accepted` の行で完了の承認に進まれない。PM や worker は `status` と `ready` の文で、どの欄が `…` のままかと直し方を知り、前置きがあればそれも同時に知って1回で直せる。
    
    ## AC の全文（合意を求める版 e84c9a1826df92652a419e4b3ffb36d738de22d1 の scope.md）
    
    1. 配布元の `scripts/` を `pdh/scripts/` に入れた製品（`tools/test-shared-gate.sh` が作る配置）で、`evidence.md` の `## counterexample` か `## diff-review` の `accepted` の行で、処置の欄のほかに `TODO:` で始まる欄が無く、処置の欄が前置きの文なしに `impact: … / workaround: … / revisit: …` の形（名前がこの順にあり、どの値も空でない）で、3つの欄のうち1つ以上の値が `…`（U+2026）だけでできている（前後の空白を除く。`……` も含む）とき、`pdh.py status` はその行を受け入れた制約として数えず `missing:` にその節の行を挙げ、`pdh.py ready` は終了値1で止まる。どちらの文も、値が `…` だけの欄の名前を「`workaround:` の値が雛形の `…` のまま」の形ですべて挙げ（2つ以上は `・` でつなぐ。例「`impact:`・`workaround:`・`revisit:` の値が雛形の `…` のまま」）、「`…` を影響・回避・見直す条件の文に書き換える」を含む
    2. 同じ配置で、処置の欄のほかに `TODO:` で始まる欄が無い `accepted` の行の、処置の欄の最初の `impact:` より前に文があり（雛形の `TODO: 処置を書く。accepted なら ` が残った場合を含む）、その文を除いた残りが AC 1 の場面にあたるとき、`status` の `missing:` と `ready` のエラーは、行を通さず、GitHub issue 221 の直しの2文（「`impact:` が処置の欄の先頭に無い」「前置きの文を除き、欄の先頭から `impact: … / workaround: … / revisit: …` と書く」）と、AC 1 の2文をどちらも含む
    3. 同じ配置で、AC 1・2 の場面にあたらない行は、直す前の版と同じ結果になる。値に `…` 以外の文字が1つでもあれば（`履歴のみ…` も ASCII の `...` も）書いた値に数える。処置の欄のほかに `TODO:` で始まる欄がある行は、処置の値が `…` でも「欄が雛形のまま」を返す。値が `…` だけの欄が無い `accepted` の行では、前置きの無い通る形は通り、前置きを除けば通る形は issue 221 の2文を返し、形の誤り（名前の欠け、名前の順の違い、空の欄、名前の無い形）は `accepted requires impact: … / workaround: … / revisit: …` を返し、処置の欄が `TODO:` で始まり前置きを除いた残りが形として通らない行は「欄が雛形のまま」を返す
    4. AC 1〜3 の場面は `tests/gate/` の試験で見張る。足した試験は閉じる版ではすべて通る。直す前の版（GitHub issue 221 の直しを main に入れた commit。このチケットの枝は実装の前にその commit を取り込み、その SHA を `progress.md` に書いてチケットの試験に固定する）の `scripts/`・`checks/`・`skills/` を組にして置くと、AC 1・2 の場面の試験は失敗し、AC 3 の場面の試験は通る。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh.py` と `tests/gate/` の下の試験だけ。`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 雛形（`TODO: 処置を書く。accepted なら impact: …`）と `needs:` の文、`scripts/README.md` の変更（書く形を正しく言っている）。
    - ASCII の `...`、`TBD`、`未定` などを書いていない値として扱うこと（雛形の印ではなく、issue の範囲の外）。
    - `scripts/pdh_status.py` の文の変更と、この repo の `pdh/` の写しの入れ替え（別の commit）。
    
    ## 確かめられなかった前提
    
    - issue 221 の直しを main に入れた commit の SHA は、そのチケットが閉じるまで決まらない。AC 2・3 が引く issue 221 の2文の文言は、その枝の最終版と一致することを AC の読み手が確かめた。閉じる前に文言が変わったら、合意を聞き直す。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘のうち、処置のほかの欄に `TODO:` が残る行の扱いと、AC 3 の規則の重なりを AC に入れた（`progress.md` の `ac-read` の行）。
    - 読み手が挙げた「`pdh/` の入れ替えのあと、進行中のチケットの `…` のままの行で止まる」は意図した結果、「close を見張る AC が無い」は `pdh-ticket-ready.sh` が `ready` を呼ぶ今の道筋で正しく動く場面なので、どちらも AC に入れず、起票も known-limits への記入もしない（`skills/pdh/SKILL.md` の «質問と引き継ぎ»、依頼の「範囲を広げない」）。
    - 起票した issue と、合意のあとに known-limits に足す予定の行は無い。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この AC 6件で進める。雛形の `…` のままの処置を書いていない記録として止め、文で直す欄と直し方を言う。issue 221 の前置きの案内と組み合わさっても、前置きを消しただけの行が通らない。実装は issue 221 が main に入ってから始める。
    - Q1=2 AC を直してから進める（どこをどう直すかを添えてください）。
    - Q1=3 このチケットを進めない（取り消す）。
    
    返事を受けたら `first-agreement` の行に記録し、issue 221 が main に入ったあとに `./ticket.sh start` で実装に進みます。

## Q1 closed | human | 2026-12-16T08:44:18Z@24a0e6499b042fa18627883712bd7adabfe7959f | Q1. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 完了条件（AC）6件に合意してください（会話の Q1130）
    Q1=1（会話の Q1130=1。この AC 6件で進める。`...`・TBD は含めない）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督の理由: issue の求め（雛形の `…` のままの欄を書いていないものとして通さない）にそのまま当たり、範囲は雛形が入れる印 `…` だけに絞ってある。実装は issue 221 が main に入ってから始める（close の順番は issue 217、220、198、221）。issue 221 の文言が変わったら合意を聞き直す

## Q2 open | human | 2026-12-16T12:19:14Z#approval | Q2. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 候補版 26ffbfcd861bf150475a80a5ec2c3663d625ef4e を閉じてよいか決めてください（会話の Q1131）
    Q2. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 候補版 26ffbfcd861bf150475a80a5ec2c3663d625ef4e を閉じてよいか決めてください（会話の Q1131）
    
    ## このチケットで達成したこと
    
    - 対象: PDH のチケットを進める PM・worker（会話でも bot でも）と、完了を承認する依頼者。`evidence.md` の `## counterexample` か `## diff-review` に `accepted` の行を書く場面。
    - 処置の欄の値が雛形の `…` のまま（`impact: … / workaround: … / revisit: …`、1欄だけ `…`、`……`）の行を、`pdh.py status` も `pdh.py ready`（close の検査）も受け入れた制約として数えなくなった。直す前は ready が通り、status は完了の承認の番まで進んでいた。
    - エラーの文は `…` のままの欄の名前を全部挙げ（例「`impact:`・`workaround:`・`revisit:` の値が雛形の `…` のまま」）、「`…` を影響・回避・見直す条件の文に書き換える」と続ける。前置き（「受け入れる。」や雛形の `TODO: 処置を書く。accepted なら `）もあれば、issue 221 の2文と一緒に1回で言う。issue の道筋（前置きだけ消すと通る）は塞がった。
    - 反例の読み手の指摘で、ほかの欄が空の行でも、形の誤りの文に続けて同じ文を出すようにした。
    - それ以外の行は、issue 221 を入れた版（bfb6c1e6）と同じ結果（`履歴のみ…`・ASCII の `...` は書いた値として通る）。
    - 変えたのは `scripts/pdh.py`（`check_counterexample` とその周り）と `tests/gate/` の試験だけ。この repo の `pdh/` は入れ替えていない（別の commit）。
    
    ## 利用者が確かめる方法
    
    - 試験の再実行: 候補版の worktree で `bash tickets/261216-081657-accepted-disposition-placeholder/tests/test-ticket-local.sh`（`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外す。数分）。今の版で9試験が通り、直す前の版 bfb6c1e6 で AC 1・2 の2試験が落ちて AC 3 の7試験が通れば成功（最後の行「Before the fix: placeholder tests failed for the expected reason, and compatibility tests passed」、終了値0）。
    - 手で見るなら: 進行中のチケットの `evidence.md` の `## counterexample` の行を `- accepted | <今の SHA> | 操作 | 観察 | impact: … / workaround: … / revisit: …` にして commit し、`python3 pdh/scripts/pdh.py status` を打つ。`missing:` に「… の値が雛形の `…` のまま」が出れば成功（この repo の `pdh/` は入れ替えたあとに効く）。
    
    ## AC ごとの確かめ（evidence.md の各行）
    
    1. AC 1（`…` のままの行を止め、欄の名前と直し方を言う）: 7001a1c8 で `test_ready_rejects_accepted_disposition_placeholders`・`test_status_rejects_accepted_disposition_placeholders` が通った。PM が使い捨ての repo で本物の ready・status に3形を通して文を見た（9b31e3a4）。ほかの欄が空の形は 7001a1c8 で PM が見た。
    2. AC 2（前置きと `…` を1回で言う）: 同じ2試験（7001a1c8）。PM が「受け入れる。」と雛形の TODO の前置きで文を見た。
    3. AC 3（それ以外は直す前と同じ）: AC 3 の7試験が 7001a1c8 と bfb6c1e6 の両方で通った。差分の読み手が 115,200 通りの行で比べ、違いは AC 1・2 の場面だけだった。
    4. AC 4（直す前の版 bfb6c1e6 で AC 1・2 の試験が落ち、AC 3 の試験が通る）: チケットの試験が 7001a1c8 で rc=0。bfb6c1e6 で AC 1・2 の2試験が各18の subTest で `…` の文が無いことで落ちた。
    5. AC 5（変わるファイル）: 7001a1c8 で `git diff --name-only main...HEAD` の `tickets/` の外は `scripts/pdh.py`・`tests/gate/test_pdh.py`・`tests/gate/test_pdh_status.py` だけ。
    6. AC 6（全体試験）: 83f20a2d で next の全体試験が exit 0（suite-pass）。
    
    ## 読み手と経緯
    
    - 反例の読み手（review-1）: ほかの欄が空の行で AC 1・2 の文が出ない → needs-fix で直し、PM が試し直して ok。
    - 差分の読み手（review-2）: 試験の書き換えで名前の欠けの見張りが消えた → needs-fix で直し、修正の差分の読み手（review-3）は指摘なし。
    - 作業中に main を3回取り込んだ（どれもぶつかりなし。別のチケットの変更）。そのたびに試験と証拠を取り直した。
    
    ## 未確認・懸念
    
    - 範囲の外で見つけたバグは無い。合意のあとに known-limits に足した行も無い。
    - 閉じたあとにこの repo の `pdh/` を入れ替えるまで、この repo のチケットには効かない（ほかのチケットと同じ手順）。
    
    ## 依頼と返し方
    
    - Q2=1 (推奨) 候補版 26ffbfcd861bf150475a80a5ec2c3663d625ef4e で閉じてよい。AC 6件を候補版の系列で確かめ、読み手の指摘も直っている。雛形の `…` のままの受け入れで完了と言われることがなくなる。
    - Q2=2 差し戻す（理由と、どこを直すかを添えてください）。
    
    返事を受けたら `approval` の行に記録し、監督の指示を待って `./ticket.sh close` を実行します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `26ffbfcd861bf150475a80a5ec2c3663d625ef4e`。初回合意の版 `e84c9a1826df92652a419e4b3ffb36d738de22d1`。
    - 全体試験を通した版（`suite-pass`）`83f20a2d353c6b06ea2fd03a45526a879563b11c`。その版から候補版までに変わったファイルは `tickets/261216-081657-accepted-disposition-placeholder/coverage-results.json`、`tickets/261216-081657-accepted-disposition-placeholder/evidence.md`、`tickets/261216-081657-accepted-disposition-placeholder/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T12:22:39Z@88d77cfdb9679fbdf6a913783591120ff62628fb | Q2. PDH（配布元。チケット 261216-081657-accepted-disposition-placeholder「accepted の処置の欄の値が雛形の … のままの行を通さない」、GitHub issue 230）: 候補版 26ffbfcd861bf150475a80a5ec2c3663d625ef4e を閉じてよいか決めてください（会話の Q1131）
    Q2=1（会話の Q1131=1。候補版 26ffbfcd861bf150475a80a5ec2c3663d625ef4e で閉じてよい）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督の理由: AC 1〜6 とも候補版の系列で確かめられ、読み手2人の指摘も直っている。監督の確認: main との分かれ目からの差分は scripts/pdh.py と tests/gate/ の試験、merge-tree は衝突なし、suite-pass の版 83f20a2d と候補版の tickets の外の差は無し、AC の文は初回合意 e84c9a18 から変わっていない、監督の clone でチケットの試験が rc=0

