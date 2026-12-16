## Q1 open | human | 2026-12-16T04:34:27Z#human-agreement | Q1. PDH（配布元。チケット 261216-042855-accepted-preamble-told「accepted の処置の欄の前置きの文を、欄の先頭に無いと言う」、GitHub issue 221）: 完了条件（AC）5件に合意してください（会話の Q1070）
    Q1. PDH（配布元。チケット 261216-042855-accepted-preamble-told「accepted の処置の欄の前置きの文を、欄の先頭に無いと言う」、GitHub issue 221）: 完了条件（AC）5件に合意してください（会話の Q1070）
    
    ## 背景と理由
    
    - 起きること: `evidence.md` の `## counterexample` か `## diff-review` に `accepted` の行を書き、処置の欄の `impact: … / workaround: … / revisit: …` の前に別の文（例「そのまま受け入れる。」）を置くと、`pdh.py status` と `pdh.py ready` は「accepted requires impact: … / workaround: … / revisit: …」とだけ返す。3つは書いてあるので、PM は何を直せばよいか分からない。
    - 今の main（5b7f16c2）で、使い捨ての repo（`tools/test-shared-gate.sh` と同じ配置）で再現した。`counterexample`・`diff-review` のどちらでも、前置きを句点で続けた形と ` / ` で区切った形の両方で、`status` の `missing:` と `ready` が上の文だけを返した。前置きの無い形は通った。
    - 検査は `scripts/pdh.py` の `check_counterexample` の1か所で、`status` と `ready` が同じ関数を呼ぶ。行を通さないという規則は変えず、エラーの文だけを変える。DB のスキーマも外部が使う API・CLI の契約も変えない。
    
    ### 依頼者の言葉から写した部分
    
    - 「バグチケは全部進めて」（監督から受け取った依頼者の言葉）。
    - GitHub issue 221 の本文: 「本来は、`deferred:` の誤りのときの「欄の先頭に無い」と同じく、欄の先頭から書く必要があることが分かる文になるはずである。」
    
    ### PM が解釈して足した部分
    
    - 前置きかどうかは「最初の `impact:` から後ろが今の形の検査を通るか」で見分ける。通らない誤り（名前の欠け・順の違い・空の欄・名前の無い形）は今の文のまま。名前の順を変えた「revisit: … / workaround: … / impact: …」は最初の `impact:` より前に文があるが、その後ろが形として通らないので前置きの誤りとは言わない。
    - 試験は `tests/gate/` に足し、直す前の版で AC 1 の場面が失敗し、AC 2 の場面が通ることをチケットの試験で確かめる。
    - 変えるのは `scripts/pdh.py` と `tests/gate/` の試験だけ。この repo の `pdh/` の写しの入れ替えは、ほかのチケットと同じく別の commit で行う。
    
    ## 終わると、誰が何をできるようになるか
    
    PM の agent（会話でも GitHub の bot でも）が `accepted` の処置の欄に前置きを付けたとき、`status` と `ready` の文で `impact:` が欄の先頭に無いことと直し方を知り、1回で直せる。
    
    ## AC の全文（合意を求める版 7a67fce79c3be816f4a2f8e4fd038be358654f58 の scope.md）
    
    1. 配布元の `scripts/` を `pdh/scripts/` に入れた製品（`tools/test-shared-gate.sh` が作る配置）で、`evidence.md` の `## counterexample` か `## diff-review` の `accepted` の行の処置の欄の最初の `impact:` より前に別の文があり、その文を除けば欄が `impact: … / workaround: … / revisit: …` の形として通るとき（例「そのまま受け入れる。impact: … / workaround: … / revisit: …」と、前置きを ` / ` で区切った「受け入れる / impact: … / workaround: … / revisit: …」。前置きの文に `workaround:`・`revisit:` の名前が入っていても、最初の `impact:` から後ろが形として通ればこの場面に入る）、`pdh.py status` の `missing:` と `pdh.py ready` のエラーは、今と同じく行を通さず、文に「`impact:` が処置の欄の先頭に無い」と「前置きの文を除き、欄の先頭から `impact: … / workaround: … / revisit: …` と書く」を含む
    2. 同じ配置で、前置きの無い `accepted` の処置（`impact: … / workaround: … / revisit: …`）は今と同じく通る。前置きを除いても形として通らない誤り（名前の欠け、名前の順の違い、空の欄、名前の無い形）は、今と同じく `accepted requires impact: … / workaround: … / revisit: …` を返して通さない
    3. AC 1・2 の場面は `tests/gate/` の試験で見張る。足した試験は閉じる版の `scripts/pdh.py` ではすべて通る。直す前の版（初回合意の版）の `scripts/pdh.py` では、AC 1 の場面の試験は失敗し、AC 2 の場面の試験は通る。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh.py` と `tests/gate/` の下の試験だけ。`pdh/`（この repo に入れた写し）は変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - `accepted` の処置の欄を前置きつきで通すこと（規則は変えない）。
    - 雛形（`TODO: 処置を書く。accepted なら impact: …`）と `needs:` の文、`scripts/README.md` の変更。書く形は正しく言っていて、雛形から「TODO: 処置を書く。」だけ消して残った「accepted なら …」は AC 1 の案内で拾える。
    - 全角のコロン「impact：」・全角のスラッシュ「／」の案内と、欄の末尾の後置きの文。全角の形は今の版でも行を通さず、後置きは `revisit:` の欄の中身として今の規則どおり通る。
    - この repo の `pdh/` の写しの入れ替え（別の commit）。
    
    ## 確かめられなかった前提
    
    - 無し。AC 1・2 の今の振る舞いは使い捨ての repo で確かめた。直したあとに通るかは実装で確かめる。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手（会話を引き継がない読み手）の指摘のうち、前置きに名前が入る形の扱い、どの `pdh.py` か、文の判定、AC 2 を直す前の版でも確かめることを AC に入れた（`progress.md` の `ac-read` の行）。
    - 読み手が挙げた全角の形と後置きの文は、今の版で正しく動く場面なので AC に入れず、起票も known-limits への記入もしない（`skills/pdh/SKILL.md` の «質問と引き継ぎ» の1つ目、依頼の「範囲を広げない」）。
    - 起票した issue と、合意のあとに known-limits に足す予定の行は無い。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この AC 5件で進める。issue が求めた「欄の先頭から書く必要があることが分かる文」を、行を通さない規則を変えずに `status` と `ready` の両方に出す。PM が前置きを書いたときに1回で直せる。
    - Q1=2 AC を直してから進める（どこをどう直すかを添えてください）。
    - Q1=3 このチケットを進めない（取り消す）。
    
    返事を受けたら `first-agreement` の行に記録し、`./ticket.sh start` で実装に進みます。

## Q1 closed | human | 2026-12-16T04:35:08Z@c0d63e399862c8576024412028c37e4c8e07bfc8 | Q1. PDH（配布元。チケット 261216-042855-accepted-preamble-told「accepted の処置の欄の前置きの文を、欄の先頭に無いと言う」、GitHub issue 221）: 完了条件（AC）5件に合意してください（会話の Q1070）
    Q1=1（会話の Q1070=1。この AC 5件で進める）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督の理由: issue の求めた「欄の先頭から書く必要が分かる文」を、通す・通さないの規則を変えずに出す案で、範囲は issue の中。AC 4 の差分の起点も main...HEAD になっている。範囲の外の2件（全角の形と後置きの文）は今の規則どおりなので起票しない

