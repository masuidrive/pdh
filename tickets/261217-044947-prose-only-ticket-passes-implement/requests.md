## Q1 open | human | 2026-12-17T04:56:32Z#human-agreement | Q1. pdh（GitHub issue 248）: 説明の文書（`pdh-prose.txt` に載るファイル。この repo では `docs/known-limits.md`）だけを変えたチケットが、実装のあと PDH-implement-change から先へ進めない件です。直し方と AC 1〜10 で進めてよいかを決めてください。
    Q1. pdh（GitHub issue 248）: 説明の文書（`pdh-prose.txt` に載るファイル。この repo では `docs/known-limits.md`）だけを変えたチケットが、実装のあと PDH-implement-change から先へ進めない件です。直し方と AC 1〜10 で進めてよいかを決めてください。
    
    ## 依頼者がすでに決めた向き（写し）
    - issue 248 の本文: 「本来は、AC が説明の文書の変更だけを求めるチケット（known-limits の行を直す、など）も、変更を commit したあとは証拠・読み手・全体試験・完了の承認へ進めるはず。」
    - 監督の指示（12/17）: issue の「確かめていないこと」の2点を AC を作る前に確かめる。止まらないと分かったら AC を作らずに止める。
    
    ## 確かめた2点（PM が解釈して足した部分はここから下）
    - 本当に止まるか: 止まります。使い捨ての repo（`tests/gate` の試験の Fixture）で、製品を変えずに初回合意まで記録したチケットに `docs/known-limits.md` の1行を足して commit すると、`status` と `next` は `PDH-implement-change` と「初回合意 <SHA> からの製品の差分」を返し続けました。main の squash の 130 件（`tickets/` の外を変えたもの）には説明の文書だけのチケットは無く、実際に止まった記録はありません。
    - 説明の文書を実装の判定から除いている理由: 書かれた理由はありません。除外は配布を始めたとき（11/26）からあり、当時の手順の文は「独立した説明の修正は scripts/pdh-prose.txt に列挙されたファイルだけが対象で、同じ製品の結果を使える」で、証拠と全体試験の結果を使い続けるためのものでした。実装の判定は、状態の判定をスクリプトに移したとき（12/02、#98）に、同じ除外の一覧をそのまま使い始めました。その commit にも文書にも、実装の判定で除く理由はありません。
    - 除外が結果として守っていること: 製品のコードを変えるはずのチケットで、実装の前に説明の文書だけを commit しても PDH-implement-change を通らないこと。直すとこの場合も証拠の番へ進みます（issue 247 の直しのあと、チケットの成果物のファイルだけを commit した場合も同じく進みます）。AC ごとの証拠、反例の読み手、差分全体の読み手（差分と AC を照らす）は残ります。
    - 製品を変えるチケットで、known-limits の行を足しても証拠と全体試験を取り直さない振る舞いは、元の目的どおり保ちます（AC 4）。
    
    ## 誰が何をできるようになるか
    PDH を使う人が、known-limits の行を直すだけのような、説明の文書だけを変えるチケットを、`PDH-implement-change` で止まらずに `PDH-close-ticket` まで進め、`./ticket.sh close` できるようになります。途中は issue 247 の成果物だけのチケットと同じ扱いで、説明の文書を書き直したら、証拠・反例・coverage・差分レビュー・全体試験・承認を取り直します。
    
    ## AC（scope.md の全文）
    1. 初回合意のあとに、`tickets/` と `work/` の外のファイルのうち説明の文書（`pdh-prose.txt` に載るファイル。この repo と gate の試験では `docs/known-limits.md`）だけを変えて commit したチケット（チケットのディレクトリの成果物のファイルも変えたかどうかは問わない。以下、説明の文書だけのチケット）では、`pdh.py status` と `pdh.py next` が `PDH-implement-change` と「製品の差分」を返さず、次に欠けている記録のステップを返す（AC ごとの証拠が無ければ `PDH-verify-behavior`）。`tests/gate` の試験の使い捨ての repo で確かめ、同じ試験が直す前の版では `PDH-implement-change` と「製品の差分」で落ちる
    2. 説明の文書だけのチケットで、AC ごとの証拠・`counterexample` の行・coverage の結果・`suite-pass`・`approval` を取った版のあとに説明の文書だけを変えて commit すると、`status` と `pdh.py ready` はそれらを今の版の記録として数えず、取り直しを求める（成果物だけのチケットで成果物のファイルを変えたときと同じ。承認した版のあとに説明の文書を書き換えると、承認を取り直すまで閉じられない）。差分全体の読み手が読んだ版のあとに説明の文書だけを変えて commit すると、`next` は修正の差分の読み手を起こし、`status` は前の読み手の `diff-review` の行を今の版を読んだ記録として数えない。修正の差分の読み直しの上限も、成果物だけのチケットで成果物のファイルを直したときと同じに数える。`tests/gate` の試験の使い捨ての repo で確かめ、同じ試験が直す前の版では（`PDH-implement-change` で止まるため）落ちる
    3. 説明の文書だけのチケットは、製品を変えるチケットと同じ記録（AC ごとの証拠、coverage、`counterexample` と `diff-review` の行、`suite-pass`、`approval`）がそろうと、`status` が `PDH-close-ticket` まで進み、`./ticket.sh close` の gate（`pdh.py ready`）が通る。差分全体の読み手と反例の読み手に渡す資料の差分に、説明の文書の差分が入る（今もそうなっている。壊さない確認）。`tests/gate` の試験の使い捨ての repo で確かめる
    4. 説明の文書の外にも製品のファイル（`tickets/` と `work/` の外）を変えたチケットの振る舞いは変わらない。証拠を取った版のあとに説明の文書だけを変えても証拠を取り直さない今の振る舞い（`tests/gate/test_pdh_status.py` の `test_evidence_still_depends_on_existing_ticket_tests_and_product`）と、チケットの付随ファイルだけを変えても取り直さない振る舞い（同じファイルの `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`）は、その3つの試験を変えずに通る。成果物だけのチケットの試験（`tests/gate/test_pdh_status.py` の `test_ticket_deliverable_changes_invalidate_bound_coverage`・`test_ticket_deliverables_reach_verification`・`test_ticket_deliverables_follow_review_and_close`）も変えずに通る
    5. 初回合意のあとに、チケットの `tests/` の下・記録の9つ・`ticket.md`・`note.md` だけを変えたチケットは、今までどおり `PDH-implement-change` と「製品の差分」を返す（`tests/gate/test_pdh_status.py` の `test_no_product_change_since_the_agreement` が変えずに通る）
    6. GitHub issue 247 のチケットで足した `tests/gate/test_pdh_status.py` の `test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate`（説明の文書とチケットの付随ファイルを変えたチケットが `PDH-implement-change` に留まり、付随ファイルを変えても取り直さないことを見張る）は、この AC 1〜3 に合わせて期待を改める。説明の文書と付随ファイルだけを変えたチケットは `PDH-implement-change` を通り、付随ファイルだけを変えると AC 2 と同じ記録（証拠・`counterexample`・coverage・`diff-review`・`suite-pass`・`approval`）が取り直しになる。同じ変更に説明の文書の外の製品のファイルも加えたチケットでは、今の期待（付随ファイルを変えても取り直さない）のまま通る
    7. `skills/pdh/SKILL.md` の PDH-implement-change の成果物の文と、`scripts/README.md` の `status` の表で `PDH-implement-change` を返す行（今の 56 行。「初回合意の比べる木から、チケットと説明の文書を除いた製品の差分がある」で始まる）に、説明の文書の外の製品の差分が無いときは説明の文書とチケットの成果物の差分を数えることが書いてある。`scripts/README.md` の `pdh-prose.txt` の行（今の 357 行）に、同じ製品版のテスト結果を使えるのは説明の文書の外の製品も変えたチケットだけで、説明の文書だけのチケットでは説明の文書を変えると記録を取り直すことが書いてある。`docs/known-limits.md` の付随ファイルの行（今の 23 行、GitHub issue 182）は、説明の文書だけのチケットも成果物だけのチケットと同じに取り直すことに合わせて書き直す。`skills/pdh/SKILL.md` は文字数の上限の試験（`test_skill_describes_parallel_readers_and_suite`）を変えずに通る
    8. `docs/known-limits.md` に1行足す: 製品のコードを変えるはずのチケットでも、実装の前に説明の文書かチケットの成果物のファイルだけを commit すると `PDH-implement-change` を通る、という制約を、ほかの行と同じ形（何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り）で書く
    9. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/` の下（`scripts/README.md` を含む）・`tests/` の下・`skills/pdh/SKILL.md`・`docs/known-limits.md` だけ。`product-brief.md`・`checks/`・`scripts/pdh-prose.txt`・この repo に入れた写しの `pdh/` は変わらない
    10. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 直し方として検討した形
    - A（AC はこの形）: 説明の文書の外の製品の差分が無いチケットでは、変えた説明の文書を issue 247 の成果物と同じに数える（実装の判定、証拠・反例・coverage・`suite-pass`・承認の照合、差分の読み手と読み直しの上限）。説明の文書の外の製品も変えたチケットは今のまま。
      - 良い点: issue 247 で入れた仕組みに説明の文書を足すだけで、新しい記録の書式が要らない。製品を変えるチケットは変わらない。
      - 悪い点: 説明の文書だけのチケットでは、反例の読み手の `accepted` を受けて known-limits に行を足すと、その文書が成果物なので、証拠と読み手を取り直すことになる（読み直しの上限で止まり、人に聞く）。
    - B: 説明の文書を実装の判定でだけ数え、証拠・承認の照合は今のまま（説明の文書を変えても取り直さない）。
      - 悪い点: 説明の文書だけのチケットで、承認のあとに文書を書き換えても古い承認のまま閉じられる。差分の読み手が `needs-fix` と言ったあと文書を直しても、修正の差分の読み手が起きない。採らない。
    
    ## 今回やらないこと
    - 説明の文書の外の製品も変えたチケットで、承認や証拠のあとに説明の文書を足しても取り直さない今の振る舞い（承認の依頼に「合意のあとに known-limits に足した行」を見せる仕組みがある）。
    - `pdh-prose.txt` に載せる文書の変更、Brief の変更。
    - 更新の前に合意したチケットを合意の版で分けること（止まっているチケットが次へ進むだけで、進めなくなるチケットは無い）。
    
    ## 確かめられなかった前提と、知っておいてほしいこと
    - `skills/pdh/SKILL.md` の PDH-implement-change の成果物の文（「初回合意と製品・説明文書が同じならチケットの成果物の差分を数える」）を書き換えます（AC 7）。手順の規則を変えるのではなく、判定の数え方の説明を合わせる変更です。SKILL は今ちょうど文字数の上限（8642）なので、同じだけ縮める所が要ります。
    - AC 6 で、issue 247 のチケットで足した試験の期待を逆にします。issue 247 の AC 4（製品を変えるチケットは変わらない）の見張りは、製品のファイルを加えた形で残します。
    - 並行して #245 のチケットが `tests/gate/test_pdh_status.py` を変えているので、閉じるときに取り込みの衝突を直すことがあります。
    
    ## PM が決まりで選んだこと（ac-read の読み手の指摘への処置）
    - (a) 説明の文書を変えても `suite-pass` と承認が残り、承認していない版で閉じられる → AC 2 に `suite-pass`・`approval`・`ready` を足した（コードで確かめた）。
    - (b) 直す前の版で落ちる理由・読み直しの上限の比べ先が不明 → AC 2 に書き足した。
    - (c) 資料の差分は今もそうなっている → AC 3 に「壊さない確認」と書いた。
    - (d) AC 6 の取り直す記録が不明 → AC 2 と同じ記録を列挙した。
    - (e) README のどの行か曖昧 → AC 7 を `status` の表の 56 行と `pdh-prose.txt` の 357 行に決めた。
    - (f) 合意の前に PDH を入れ替えたときの振る舞い → AC にしない。止まっているチケットが進むだけで、起票も known-limits への記入もしない。
    
    ## 決めてほしいこと
    1. (推奨) 直し方 A で、AC 1〜10 で進める。理由: issue の本文の向き（説明の文書だけのチケットも証拠・読み手・全体試験・承認へ進める）どおりで、issue 247 と同じ仕組みに収まります。実装の判定が見張れることが減る点は、AC 8 で known-limits に書きます。
    2. 直し方 A で、AC 8（known-limits の新しい行）を外して進める。良い点: 文書の変更が減る。悪い点: issue 247 から続く「説明の文書か成果物だけで実装の判定を通る」ことがどこにも書かれない。
    3. 直さない。説明の文書だけを変えるチケットは流れの外で直す決まりにして、known-limits に書く。悪い点: known-limits を直すだけの依頼のたびに、流れの外で直すか、関係の無いファイルも変える AC にすることになる。
    返事（例: `Q1=1`）を受けたら、初回合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-17T04:57:11Z@7c60344bb598ef81bfbc5f6128517b3ac8ac49a7 | Q1. pdh（GitHub issue 248）: 説明の文書（`pdh-prose.txt` に載るファイル。この repo では `docs/known-limits.md`）だけを変えたチケットが、実装のあと PDH-implement-change から先へ進めない件です。直し方と AC 1〜10 で進めてよいかを決めてください。
    Q1=1（会話の Q1290=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。直し方 A、AC 1〜10 で進める。理由（監督）: issue 248 が書いた向きどおりで、依頼者が Q1270 で選んだ issue 247 の仕組みに説明の文書を入れるだけになっている。案 2 は AGENTS.md の、新しく制約を受け入れたら同じ形で1行足す決まりに反する。案 3 は known-limits を直す依頼のたびに流れの外で直すことになり、#239 で依頼者が決めた main で製品のファイルを変えない決まりとも合わない。SKILL.md の AC 7 は判定の説明を実装に合わせるもので手順の規則は変えず、#247 と同じ扱い。文字数の上限に収めるときはほかの文の意味を変えず、縮めた所は承認の依頼に書く）

