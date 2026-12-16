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

