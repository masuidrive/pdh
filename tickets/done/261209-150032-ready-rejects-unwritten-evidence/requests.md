## Q1 open | human | 2026-12-09T15:07:37Z#human-agreement | PDH（GitHub issue 192）: close の検査（`ready`）が、書きかけの証拠と、書き損じた `deferred:` を通さないようにする直しについて、完了条件（AC）に合意してください。
    PDH（GitHub issue 192）: close の検査（`ready`）が、書きかけの証拠と、書き損じた `deferred:` を通さないようにする直しについて、完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    `evidence.md` の AC の行は `- AC | 観察した commit | 観察` の形です。close のときの検査（`./ticket.sh close` が呼ぶ `pdh.py ready`）は、観察の欄の中身をほとんど見ていません。そのため、次の形のまま close できます。確かめていない AC があるのに完了と記録されるので、Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」に当たります。
    
    使い捨ての repo で、main 8278b41 のコードで確かめた結果です（`ready` の終了コードと `status` の1行目）。
    
    | evidence.md の形 | ready | status |
    |---|---|---|
    | AC の行の観察の欄が雛形のまま（`TODO: 観察を書く: …`） | 通る | 止める |
    | 観察の欄がバッククォートで囲んだ `` `deferred:` 課金 API 約0.5 USD`` | 通る | **通る**（完了承認の番まで進む） |
    | 観察の欄が `deferred: 課金 API 約0.5 USD`（今の正しい書き方） | 止める | 後で取る AC として扱う |
    | 反例・差分レビューの判定の行で、判定は ok、間の欄が雛形のまま（`TODO: 操作を書く` など） | 通る | 止める |
    
    issue の本文には「`status` に従わずに close したときだけ起きる」とありますが、バッククォートで囲んだ `deferred:` だけは `status` も証拠と数えます。そのため、`next` に従って進めても、後で取るはずの AC を確かめないまま完了承認の番に来ます。issue の本文より、影響の範囲が広いと分かりました。
    
    ### 依頼者がすでに決めたこと（出典つき）
    
    - このチケットを始めること（12/09 の会話の Q693=1「Brief の許せない失敗に触れる4件を並行して始める」）。直し方は決めていません。
    - 依頼者の決まり（AGENTS.md、12/09 に足した行）:「PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、製品のファイルや製品の人に頼らない」。直す場所は PDH の `ready` と `status` で、製品の検査スクリプトには頼りません。
    
    issue の本文（監督か PM が書いたもので、依頼者の言葉ではありません）にある直し方の案は、「`ready` でも、`TODO:` で始まる欄の行と、観察の欄に `deferred:` を含む行を拒む」です。AC1・AC2 はこの案のとおりです。
    
    ### PM が解釈して足したこと
    
    1. **`status` も同じ行を証拠と数えないようにする（AC3）。** バッククォートで囲んだ `deferred:` は `status` も通すので、`ready` だけを直すと、完了承認を頼んだあとの close で初めて止まります。`status` が証拠の番で止め、直し方（後で取るなら欄の先頭に囲まずに書く、今の版の証拠なら `deferred:` の文字を除く）を返すようにします。
    2. **判定の行の雛形の欄も `ready` で止める（AC4）。** issue の件名の「TODO: の雛形の行」には、`pdh.py evidence-lines` が出す反例・差分レビューの判定の行の雛形も当たります。`ready` が通すと、反例や差分を読んでいない版で完了と記録されます。issue の本文の「起きること」は AC の行だけを挙げているので、PM が足したものとして分けて示します（Q の 2 で外せます）。
    3. **`deferred:` は「欄に含むか」で見分ける（AC2・AC3）。** 欄の頭の記号を外して「`deferred:` で始まるか」を見る案もあります。ただしその案では、「後で取る（deferred: 課金…）」のように欄の途中に書いた形を、証拠として通してしまいます。代わりに、今の版の証拠の文に `deferred:` と書いた行も止まります。この repo の閉じたチケット 50 件の AC の行 216 行のうち、当たるのは 3 行です。どれも `deferred:` を作ったチケットで、その動きを確かめたと書いた行でした。閉じたチケットは `ready` を通し直さないので、この 3 行で止まるものはありません。これから同じ書き方をすると `status` が止めるので、言い換える必要があります。
    4. **known-limits に1行足す（AC8）。** 3 の費用（証拠の文に `deferred:` と書けない）を書きます。もう1つ、`TODO:` は今と同じく欄の先頭だけを見るので、バッククォートで囲んだ `` `TODO:` `` で始まる欄は証拠と数えます（`evidence-lines` は囲まずに出すので、雛形をそのまま残した行は止まります）。Brief の「許せる失敗」は、頼んだ人が受け入れて known-limits に書いたものに限るため、この合意で受け入れを聞きます。
    
    ### AC の全文（scope.md、8 行）
    
    1. `evidence.md` の AC の行の観察の欄（3つ目の欄）が `TODO:` で始まると、その行の SHA の欄が今の版を覆っていても、`pdh.py ready`（`./ticket.sh close` の pre_close が呼ぶ）は 0 でない終了コードで終わり、標準エラーの最後の行に、その行の場所（ファイルと行番号）と、観察の欄が雛形のままであることを出す
    2. `evidence.md` の AC の行の観察の欄が `deferred:` の文字列を含むと（欄の先頭か途中か、バッククォートで囲んであるかによらない）、その行の SHA の欄が今の版を覆っていても、`pdh.py ready` は 0 でない終了コードで終わり、標準エラーの最後の行に、その行の場所と、今の版の証拠に書き換えることを出す
    3. `evidence.md` の AC の行の観察の欄が `deferred:` の文字列を含み、欄が `deferred:` で始まらないと（バッククォートで囲んだ `` `deferred:` `` で始まる欄を含む）、ほかの記録が AC ごとの証拠の番までそろっていて、その行の SHA の欄が今の版を覆っていても、`status` と `next` の出力の1行目は `step=` が `PDH-verify-behavior`、`waiting=` が `agent` になり、`missing:` に、その AC の行の観察の欄の `deferred:` が欄の先頭に無いことを出し、後で取る確認なら欄の先頭に `deferred:` を囲まずに書くこと、今の版の証拠なら欄から `deferred:` の文字列を除くことを案内する。観察の欄が `deferred:` で始まる行の扱いは今と同じ
    4. `evidence.md` の `## counterexample` と `## diff-review` の判定の行で、`TODO:` で始まる欄が1つでもあると、判定の欄が通る値で SHA の欄が今の版を覆っていても、`pdh.py ready` は 0 でない終了コードで終わり、標準エラーの最後の行に、その行の場所と、欄が雛形のままであることを出す
    5. GitHub issue 192 の場面: PDH を入れた製品で、`suite-pass` と `approval` が今の版を指し、`evidence.md` に、観察の欄が `pdh.py evidence-lines` の雛形のままの AC の行か、観察の欄がバッククォートで囲んだ `` `deferred:` `` で始まる AC の行か、`TODO:` で始まる欄のある判定の行のどれかがあるチケットの worktree で `./ticket.sh close` を実行すると、close は止まり、チケットのディレクトリは `tickets/done/` に移らず、ベースブランチに merge されない
    6. 観察の欄が `TODO:` で始まらず `deferred:` の文字列を含まない AC の行と、`TODO:` で始まる欄の無い判定の行だけのチケットでは、`pdh.py ready` の終了コードと、`status` と `next` の出力の1行目の `step=` と `waiting=` は今と同じ
    7. `scripts/README.md` の evidence-lines の説明の「（`ready` は、判定の欄のほかは中身を見ていません）」を、`ready` も `TODO:` で始まる欄のある行を通さないことに書き換える。`USAGE.md` の「シナリオと実行結果」の `deferred:` の段落に、`deferred:` は観察の欄の先頭に囲まずに書くことと、今の版の証拠の観察の欄には `deferred:` の文字列を書かないことを足す
    8. `docs/known-limits.md` の「受け入れた制約」に、AC の行の観察の欄は `deferred:` の文字列を含むかで見分けるので、今の版の証拠の文に `deferred:` と書くと証拠と数えないことと、`TODO:` は欄の先頭だけを見るので、バッククォートで囲んだ `` `TODO:` `` で始まる欄は証拠と数えることを、1行で足す
    
    ### 今回やらないこと
    
    - `skills/pdh/SKILL.md` と、証拠の番の `needs:` の `deferred:` の説明は変えません。今の「観察欄の `deferred:` の後に費用を書く」は直したあとも食い違わず、書き損じたら `status` が直し方を返します。
    - GitHub の bot（`github-bot/`）は変えません（依頼者の決まり「coding botは触らなくていい」）。bot の close も同じ pre_close で `ready` を呼ぶので、直したあとは同じく止まります。
    - DB のスキーマ、サブコマンド、記録の行の形（欄の数と区切り）は変えません。
    
    ### 確かめられなかった前提
    
    - AC5 の `./ticket.sh close` が止まることは、ticket.sh のコード（pre_close が 0 でない終了で、何も commit する前に close を止める）と既存の試験（`ready` が止めると close も止まる）で確かめました。今のコードで、3つの形のまま close まで通す再現はしていません（`ready` の終了コードまでは再現しました）。実装のあと、証拠の番で close まで通して確かめます。
    
    ### 読み手（会話を引き継がない AC の読み手 ac-read-1）の指摘の扱い
    
    - AC3 の書き方（`next` の1行目には間に `did=` が入る。前のステップの記録がそろっている前提）と、AC6 の範囲（`needs:` まで変えられなくなる）を直しました。
    - 正しい証拠も止める件と、囲んだ `TODO:` の件は、制約として AC8 の known-limits の行にしました（上の「PM が解釈して足したこと」の 3・4）。
    - SKILL.md、bot の close の形、止まったあとの案内は、今の版で正しく動くので AC に足していません。起票したものはありません。
    
    ## 依頼と返し方
    
    - `Q1=1`（推奨）: 上の AC 8 行で合意する。known-limits の行（AC8）も受け入れる。推奨の理由: Brief の許せない失敗「確かめていない AC があるのに完了と言われる」を、`ready` と `status` の両方で、AC の行と判定の行の両方について防げます。費用は、証拠の文に `deferred:` と書けないこと（今までの 216 行のうち 3 行に当たる書き方）だけです。
    - `Q1=2`: AC4（判定の行の雛形の欄）を外して、7 行で合意する。得るもの: issue の本文の「起きること」だけに範囲を絞れます。失うもの: 反例や差分レビューの判定の行を雛形のまま commit して close すると、今と同じく通ります（Brief の許せない失敗が残ります。別に起票します）。
    - `Q1=3`: `deferred:` の見分け方を「欄の頭のバッククォート・`*`・`_` と空白を外して `deferred:` で始まるか」に変え、AC2・AC3・AC8 をそれに合わせて書き直す（書き直した AC で合意を聞き直します）。得るもの: 証拠の文の途中に `deferred:` と書けます。失うもの: 「後で取る（deferred: …）」のように欄の途中に書いた形は、今と同じく `ready` と `status` を通ります。
    
    自由な返答も受け付けます。返事を受けたら、`first-agreement` の行に記録してチケットを start し、実装に進みます。

## Q1 closed | human | 2026-12-09T16:14:28Z@3c2a2434ddb76f7b087795246453d2229d6cf352 | PDH（GitHub issue 192）: close の検査（`ready`）が、書きかけの証拠と、書き損じた `deferred:` を通さないようにする直しについて、完了条件（AC）に合意してください。
    Q700（記録 Q1）=1。依頼者が 12/10 に会話で答えた（原文:「推奨でいいよ。進めて」。会話の推奨は Q700=1）。AC 8 行で合意し、AC8 の known-limits の2つの制約（今の版の証拠の文に deferred: の文字があると止める。TODO: は欄の先頭だけを見るので、バッククォートで囲んだ TODO: で始まる欄は通す）も受け入れる

## Q2 open | human | 2026-12-09T18:12:13Z#approval | PDH（GitHub issue 192）: close の検査（`ready`）が書きかけの証拠と書き損じた `deferred:` を通さないようにする直しが終わりました。候補版 `09dee03d8f782f64a628d8ce057fa6515f1fdb36` を閉じてよいか決めてください。
    PDH（GitHub issue 192）: close の検査（`ready`）が書きかけの証拠と書き損じた `deferred:` を通さないようにする直しが終わりました。候補版 `09dee03d8f782f64a628d8ce057fa6515f1fdb36` を閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で、PM がチケットの worktree で `./ticket.sh close` を打ったとき（pre_close が `pdh.py ready` を呼ぶ）の話です。`evidence.md` に次のどれかが残っていれば、close は止まります。チケットは `tickets/done/` に移らず、ベースブランチにも merge されません。標準エラーの最後の行には、`evidence.md` の行番号と理由が出ます。
    
    - AC の行の観察の欄が、`pdh.py evidence-lines` の雛形のまま（`TODO: 観察を書く: …`）
    - 観察の欄が `deferred:` の文字列を含む（バッククォートで囲んだ形や、欄の途中に書いた形も含む）
    - `## counterexample`・`## diff-review` の判定の行に、`TODO:` で始まる欄がある（ほかの欄が空の場合や、欄の中の ` | ` で欄の数がずれた場合も含む）
    
    直す前（main 8278b41）は、1つ目と3つ目は `status` だけが止めていました。バッククォートで囲んだ `deferred:` は `status` も証拠と数えていたので、`next` に従って進めても、確かめていない AC のまま完了承認の番に来ていました。直したあとは、`deferred:` を欄の先頭以外に含む行を `status` と `next` が PDH-verify-behavior で止めます。そのとき `missing:` に、後で取る確認なら欄の先頭に囲まずに書くこと、今の版の証拠なら `deferred:` の文字を除くことが出ます。欄の先頭に正しく書いた `deferred:` の扱い（読み手と全体試験のあとに、今の版の証拠を求める）は今と同じです。
    
    変えたファイル: `scripts/pdh.py`（check_observation を足し、check_counterexample で雛形の欄を先に調べる）、`scripts/pdh_status.py`（同じ関数を使う）、`scripts/README.md`、`USAGE.md`、`docs/known-limits.md`、`tests/gate/test_pdh_status.py`、`tests/gate/test_pdh_ticket.py`。
    
    ### 利用者が確かめる方法
    
    - この worktree で `bash tickets/261209-150032-ready-rejects-unwritten-evidence/tests/gate-junit.sh tmp/out.xml` を実行します（約2分）。AC に当たる6つの試験を tools/test-shared-gate.sh と同じ置き方で回し、6件とも通れば成功です。
    - 直す前の scripts で同じ試験を回すには、`bash tickets/261209-150032-ready-rejects-unwritten-evidence/tests/gate-junit.sh tmp/before.xml 6a3f045` を実行します。足した3つの試験が落ち、もとからあった3つは通ります。
    - 手で確かめるなら、PDH を入れた製品で close の直前まで進めたチケットの `evidence.md` の観察の欄を `` `deferred:` 課金 API 約0.5 USD`` に書き換えて commit し、`./ticket.sh close` を打ちます。`Error: pre_close_command failed` と `evidence.md:<行>: … replace deferred: with current evidence` が出て、チケットが done に移らなければ成功です。
    
    ## AC ごとの確かめ（evidence.md。AC の行は e977254、判定の行は下に書いた版）
    
    1. 観察の欄の `TODO:` で ready が止まる: StatusTest::test_ready_rejects_evidence_placeholders_at_their_line（e977254。直す前の scripts では落ちる）
    2. 観察の欄が `deferred:` を含むと ready が止まる: StatusTest::test_constraint_evidence_marker_matching（囲んだ形と欄の途中の形）、test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks（欄の先頭の形。今と同じ）（e977254）
    3. 欄の先頭に無い `deferred:` で status と next が PDH-verify-behavior に止め、2つの案内を出す: test_constraint_evidence_marker_matching。欄の先頭の形は NextTest::test_constraint_deferred_evidence_is_requested_after_reviews_and_suite（今と同じ）（e977254）
    4. 判定の行の `TODO:` の欄で ready が止まる: test_ready_rejects_evidence_placeholders_at_their_line の line=4・7 と、反例の読み手が見つけた2つの形（e977254）
    5. issue の場面の `./ticket.sh close`: TicketIntegrationTest::test_close_rejects_unwritten_evidence_before_moving_or_merging_the_ticket。隔離した製品で3つの形とも close が exit 1 で終わり、done に移らず、ベースの HEAD が進まない（e977254。直す前の scripts では3つとも close が通る）
    6. それ以外のチケットは今と同じ: test_all_records_present_leaves_the_close_to_the_agent（ready が 0、status と next が PDH-close-ticket）と、全体試験（e977254）
    7. README と USAGE の文: PM が読んで、動きと食い違わないことを確かめた（coverage の docs-readme-usage、e977254）
    8. known-limits の1行: PM が読んで、6つの欄と見張りの試験を確かめた（coverage の known-limits-row、e977254）
    
    全体試験（`bash scripts/test-all.sh`）は f9f8cfd で通りました（suite-2）。f9f8cfd から候補版までに変わったのは、このチケットの記録だけです。
    
    ## 読み手とレビューの指摘と扱い
    
    - 反例の読み手 review-1（bd82f7e）: 判定の行に `TODO:` の欄と空の欄（または欄の中の ` | `）が同時にあると、ready は止まるものの、最後の行が「欄が雛形のまま」ではなく形の誤りの文になる、という指摘でした。AC4 の文を満たしていないので needs-fix とし、implement-2（20e659e）で雛形の欄の検査を先にしました。PM が直した版で同じ2つの行を試し、AC4 どおりの文が出ることを確かめました（counterexample は ok）。
    - 差分の読み手 review-2（差分全体）と review-3（修正の差分）は、どちらも指摘なしでした。
    - AC の読み手 ac-read-1 の指摘は、合意のときに扱いました（AC3・AC6 の書き直しと、AC8 の known-limits の行）。
    
    起票したものはありません。
    
    ## 懸念とメモ
    
    - `status` が判定の行の雛形の欄を見つける所が、check_counterexample の中に移りました。判定の値まで雛形の `## diff-review` の行では、今は「欄が雛形のまま」を先に返し、修正を読ませた回数の上限の案内（reread）は、欄を書いて commit したあとの `status` で出ます。返す step と waiting は変わりません（review-2 も読んだうえで指摘にしませんでした）。
    - 試験は macOS だけで回しました。
    
    ## 依頼と返し方
    
    - `Q2=1`: 候補版 `09dee03d8f782f64a628d8ce057fa6515f1fdb36` で閉じてよい（下の known-limits の行も受け入れる）
    - `Q2=2`: 差し戻す（理由を添えてください。理由に当たるステップに戻ります）
    
    返事を受けたら `approval` の行に記録します。close は監督から close の番を受け取ってからします。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - AC の観察欄は `deferred:` を含むかで見分け、`TODO:` は欄の先頭だけを見る（GitHub issue 192） / 今の版の証拠に `deferred:` と書くと証拠と数えず、バッククォートで囲んだ `` `TODO:` `` で始まる観察欄は証拠と数える / 証拠の文は `deferred:` を使わずに書き、観察欄の雛形は観察した結果に置き換える / 証拠に `deferred:` を書く必要があるか、囲んだ `` `TODO:` `` が書きかけの証拠を通した事例が1件出たら見分け方を見直す / `scripts/pdh.py` の `check_observation` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_evidence_marker_matching`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `09dee03d8f782f64a628d8ce057fa6515f1fdb36`。初回合意の版 `b1301159ad7f44b77149d20239eb24c4379dfb9f`。
    - 全体試験を通した版（`suite-pass`）`f9f8cfdc5226ac1541dba234b791c18611b21577`。その版から候補版までに変わったファイルは `tickets/261209-150032-ready-rejects-unwritten-evidence/evidence.md`、`tickets/261209-150032-ready-rejects-unwritten-evidence/progress.md`、`tickets/261209-150032-ready-rejects-unwritten-evidence/suite-pass`、`tickets/261209-150032-ready-rejects-unwritten-evidence/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-10T02:32:29Z@9544f5e540ea6d266e39d77be0a2ca510638e288 | PDH（GitHub issue 192）: close の検査（`ready`）が書きかけの証拠と書き損じた `deferred:` を通さないようにする直しが終わりました。候補版 `09dee03d8f782f64a628d8ce057fa6515f1fdb36` を閉じてよいか決めてください。
    Q701（記録 Q2）=1。依頼者が 12/10 に会話で答えた（原文:「閉じて良い」。会話で出した4つの問い Q701・Q711・Q721・Q731 への答え）。候補版 09dee03d8f782f64a628d8ce057fa6515f1fdb36 を承認する。known-limits に足した行（Q700=1 で受け入れた (a)(b)）も受け入れる

