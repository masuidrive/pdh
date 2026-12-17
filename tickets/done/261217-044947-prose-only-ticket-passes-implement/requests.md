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

## Q2 open | human | 2026-12-17T05:26:48Z#approval | Q2. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 cabe0db4d48f0b1334bb1f1c9614df319e6e35e6 で閉じてよいかを決めてください。
    Q2. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 cabe0db4d48f0b1334bb1f1c9614df319e6e35e6 で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    - PDH を使う人が、説明の文書（`pdh-prose.txt` に載るファイル。配布元では `docs/known-limits.md`）だけを変えるチケットを、`PDH-implement-change` で止まらずに証拠・読み手・全体試験・完了の承認へ進め、`./ticket.sh close` の gate（`pdh.py ready`）まで通せるようになりました。チケットの配置が `tickets/<名前>` でも旧配置の `work/<名前>` でも同じです。
    - 説明の文書だけのチケットでは、文書が成果物なので、文書を直すと AC ごとの証拠・反例・coverage・差分レビュー・`suite-pass`・承認を取り直します。修正の差分の読み手も起こし、読み直しの上限も同じに数えます。承認した版のあとに文書を書き換えると、承認を取り直すまで閉じられません（close の gate の `ready` も、このチケットに限って今の版への承認を照合します）。
    - 説明の文書の外の製品も変えたチケットは今のままです。known-limits の行を足しても、証拠と全体試験を取り直しません。
    - 利用者が確かめる方法: 配布元の worktree で、claude と codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を実行します。初回合意の版の scripts では新しい試験 4 件が落ち、候補版の scripts では 12 件が通り、最後に `issue 248 ticket checks passed` と出ます（約 3 分）。
    
    ## AC ごとの確かめ（evidence.md の行。版は f838a5c4〜cabe0db4、製品のファイルは f838a5c4 から変わっていない）
    1. 説明の文書だけのチケットが `PDH-verify-behavior` へ進む: チケットの試験の `test_prose_only_ticket_reaches_verification`（直す前の版では「製品の差分」で落ちる）。
    2. 文書を直すと記録を取り直す: `test_prose_only_ticket_refreshes_records_and_reaches_close` と、反例の読み手が見つけた旧配置の場面を見張る `test_legacy_prose_only_ticket_requires_fresh_coverage`。
    3. 記録がそろうと `PDH-close-ticket` まで進み `ready` が通り、読み手の資料に文書の差分が入る: 2 と同じ試験。
    4. 製品も変えたチケットと成果物だけのチケットの見張りの試験 6 件が、変えずに通る（試験の関数は初回合意の版と同じ）。
    5. `tests/` と記録だけの変更は今までどおり止まる: `test_no_product_change_since_the_agreement` が変えずに通る。
    6. issue 247 で足した `test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate` の期待を改めた。製品のファイルを加えた形では、今の期待のまま通る。
    7. SKILL.md・README（56 行、357 行）・known-limits の issue 182 の行を書き直した。SKILL.md は 8642 文字で、上限の試験が通る。
    8. known-limits に「説明の文書か成果物だけを commit すると実装の判定を通る」という制約の行を足した。
    9. `tickets/` の外で変わったのは `scripts/` の 5 ファイル、`tests/gate/` の 2 ファイル、`skills/pdh/SKILL.md`、`docs/known-limits.md` の 9 ファイル。`product-brief.md`・`checks/`・`scripts/pdh-prose.txt`・写しの `pdh/` は変わっていない。
    10. 全体試験: `next` が起こした suite-2 が f838a5c4 で終了値 0（391 tests, 0 skipped）。
    
    ## SKILL.md で縮めた所（監督の指示により明記。意味は変えていない）
    - 「新規の実装は `PDH-agree-scope` から始める。実行履歴についての質問なら、記録を読んで答える。」→「新規実装は `PDH-agree-scope` から。実行履歴の質問は記録を読んで答える。」
    - PDH-implement-change の成果物の「観察する版を特定する。」→「観察する版を特定。」
    - 直した文: 「初回合意と製品・説明文書が同じならチケットの成果物の差分を数える」→「初回合意から説明文書以外の製品に差分が無ければ、説明文書とチケットの成果物の差分を数える」
    
    ## 読み手の結果と直したこと
    - 反例の読み手 review-1: 旧配置（`work/<名前>`）の説明の文書だけのチケットでは、文書を直しても coverage の結果が残ると指摘しました。PM も再現し、needs-fix で直しました（`scripts/pdh_coverage.py` の条件）。直した版では、どちらの配置でも取り直しを求めます。
    - 差分全体の読み手 review-2: 指摘はありませんでした。気づきとして、known-limits の「close の gate は承認を調べない」の行が説明の文書だけのチケットに当たらなくなったと挙げたので、その行も書き直しました。修正の差分の読み手 review-3 も、指摘はありませんでした。
    
    ## 知っておいてほしいこと
    - close の gate（`ready`）が承認を照合するのは、説明の文書だけのチケットだけです。ほかのチケットは今までどおり `status` だけが承認を見ます（known-limits の行のとおり）。
    - 実装の判定は、説明の文書か成果物だけの commit でも通るようになりました。コードを変えるはずのチケットで実装を飛ばしても、AC ごとの証拠と読み手が差分と AC を照らします（known-limits に足した行）。
    - このチケットで起票した issue はありません。
    
    返事（例: `Q2=1`）を受けたら承認を記録し、監督の指示を待って close します。
    1. 候補版 cabe0db4d48f0b1334bb1f1c9614df319e6e35e6 で閉じてよい
    2. 閉じない（直してほしい所を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 説明の文書の外にも製品の差分があるチケットで、製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。成果物だけのチケットと説明の文書だけのチケットでは、成果物や説明の文書を変えたらこれらの記録と `suite-pass`・`approval` を取り直す。このチケットの `scope.md` と `tests/` は従来の規則で照合する（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても以前の証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    - 製品コードを変える予定のチケットでも、実装に着手する前に説明の文書かチケットの成果物だけを commit すると `PDH-implement-change` を通る / コードの実装前に候補版の検証を案内される / コードの変更を含む版で各 AC を確かめる / コードの実装前に検証へ進んで手戻りした事例が1件出たら判定を見直す / `scripts/pdh.py` の `implementation_changes`、`pdh.py status` / 見張り: `tests/gate/test_pdh_status.py` の `test_prose_only_ticket_reaches_verification` と `test_ticket_deliverables_reach_verification`
    - 製品の差分が説明の文書だけのチケットを除き、close の gate（`ready`）は `approval` の行を調べない / agent が承認の記録なしに `./ticket.sh close` を実行しても gate は通る / 無し。`status` と Stop hook が、承認の前は人の番を返す / 承認なしに閉じたチケットが報告されたら、`ready` に検査を足す / `scripts/pdh.py` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `cabe0db4d48f0b1334bb1f1c9614df319e6e35e6`。初回合意の版 `5ae18be75e6eb2e5b82e18df2651d230aee9f935`。
    - 全体試験を通した版（`suite-pass`）`f838a5c4ea44ed290555a1638b0b90da129b2721`。その版から候補版までに変わったファイルは `tickets/261217-044947-prose-only-ticket-passes-implement/checklist.md`、`tickets/261217-044947-prose-only-ticket-passes-implement/coverage-results.json`、`tickets/261217-044947-prose-only-ticket-passes-implement/evidence.md`、`tickets/261217-044947-prose-only-ticket-passes-implement/suite-pass`、`tickets/261217-044947-prose-only-ticket-passes-implement/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-17T06:16:06Z | Q2. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 cabe0db4d48f0b1334bb1f1c9614df319e6e35e6 で閉じてよいかを決めてください。
    候補版 cabe0db4 は、main の #245 の squash 6c056a60 と pdh/ の入れ替え 8649f970 を取り込んだ（e1af6d67）ので古くなった。取り込んだ版で記録を取り直し、新しい依頼を開く

## Q3 open | human | 2026-12-17T06:28:44Z#approval | Q3. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 b924a50e795f8319c2e3e56c361ce8026e1b67e0 で閉じてよいかを決めてください。
    Q3. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 b924a50e795f8319c2e3e56c361ce8026e1b67e0 で閉じてよいかを決めてください。
    
    ## 前の依頼との違い
    - 前の完了承認の依頼（会話の Q1291、記録の Q2）の候補版 cabe0db4 は古くなったので、`request cancel` で取り下げました。main の #245 の squash 6c056a60 と pdh/ の入れ替え 8649f970 を e1af6d67 で取り込み、その版で、チケットの試験（3回目）・AC ごとの証拠・反例の行・coverage・全体試験を取り直しました。取り込みで変わった `tickets/` の外のファイルは、#245 の `tests/gate/test_pdh_status.py`・`pdh/tests/gate/test_pdh_status.py`・`.pdh-install.lock` だけで、このチケットの差分（main との共通の祖先からの 9 ファイル）は変わっていません。差分の読み手は、取り込みの差分を数えないので起き直していません。
    
    ## このチケットで達成したこと
    - PDH を使う人が、説明の文書（`pdh-prose.txt` に載るファイル。配布元では `docs/known-limits.md`）だけを変えるチケットを、`PDH-implement-change` で止まらずに証拠・読み手・全体試験・完了の承認へ進め、`./ticket.sh close` の gate（`pdh.py ready`）まで通せるようになりました。チケットの配置が `tickets/<名前>` でも旧配置の `work/<名前>` でも同じです。
    - 説明の文書だけのチケットでは、文書が成果物なので、文書を直すと AC ごとの証拠・反例・coverage・差分レビュー・`suite-pass`・承認を取り直します。修正の差分の読み手も起こし、読み直しの上限も同じに数えます。承認した版のあとに文書を書き換えると、承認を取り直すまで閉じられません（close の gate の `ready` も、このチケットに限って今の版への承認を照合します）。
    - 説明の文書の外の製品も変えたチケットは今のままです。known-limits の行を足しても、証拠と全体試験を取り直しません。
    - 利用者が確かめる方法: 配布元の worktree で、claude と codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を実行します。初回合意の版の scripts では新しい試験 4 件が落ち、候補版の scripts では 12 件が通り、最後に `issue 248 ticket checks passed` と出ます（約 3 分）。
    
    ## AC ごとの確かめ（evidence.md の行。証拠の版は main を取り込んだ e1af6d67、全体試験は 42f48c1a。その後に変わったのはチケットの記録だけ）
    1. 説明の文書だけのチケットが `PDH-verify-behavior` へ進む: チケットの試験の `test_prose_only_ticket_reaches_verification`（直す前の版では「製品の差分」で落ちる）。
    2. 文書を直すと記録を取り直す: `test_prose_only_ticket_refreshes_records_and_reaches_close` と、反例の読み手が見つけた旧配置の場面を見張る `test_legacy_prose_only_ticket_requires_fresh_coverage`。
    3. 記録がそろうと `PDH-close-ticket` まで進み `ready` が通り、読み手の資料に文書の差分が入る: 2 と同じ試験。
    4. 製品も変えたチケットと成果物だけのチケットの見張りの試験 6 件が、変えずに通る（試験の関数は初回合意の版と同じ）。
    5. `tests/` と記録だけの変更は今までどおり止まる: `test_no_product_change_since_the_agreement` が変えずに通る。
    6. issue 247 で足した `test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate` の期待を改めた。製品のファイルを加えた形では、今の期待のまま通る。
    7. SKILL.md・README（56 行、357 行）・known-limits の issue 182 の行を書き直した。SKILL.md は 8642 文字で、上限の試験が通る。
    8. known-limits に「説明の文書か成果物だけを commit すると実装の判定を通る」という制約の行を足した。
    9. `tickets/` の外で変わったのは `scripts/` の 5 ファイル、`tests/gate/` の 2 ファイル、`skills/pdh/SKILL.md`、`docs/known-limits.md` の 9 ファイル。`product-brief.md`・`checks/`・`scripts/pdh-prose.txt`・写しの `pdh/` は変わっていない。
    10. 全体試験: `next` が起こした suite-3 が、main を取り込んだ 42f48c1a で終了値 0（391 tests, 0 skipped）。
    
    ## SKILL.md で縮めた所（監督の指示により明記。意味は変えていない）
    - 「新規の実装は `PDH-agree-scope` から始める。実行履歴についての質問なら、記録を読んで答える。」→「新規実装は `PDH-agree-scope` から。実行履歴の質問は記録を読んで答える。」
    - PDH-implement-change の成果物の「観察する版を特定する。」→「観察する版を特定。」
    - 直した文: 「初回合意と製品・説明文書が同じならチケットの成果物の差分を数える」→「初回合意から説明文書以外の製品に差分が無ければ、説明文書とチケットの成果物の差分を数える」
    
    ## 読み手の結果と直したこと
    - 反例の読み手 review-1: 旧配置（`work/<名前>`）の説明の文書だけのチケットでは、文書を直しても coverage の結果が残ると指摘しました。PM も再現し、needs-fix で直しました（`scripts/pdh_coverage.py` の条件）。直した版では、どちらの配置でも取り直しを求めます。
    - 差分全体の読み手 review-2: 指摘はありませんでした。気づきとして、known-limits の「close の gate は承認を調べない」の行が説明の文書だけのチケットに当たらなくなったと挙げたので、その行も書き直しました。修正の差分の読み手 review-3 も、指摘はありませんでした。review-3 は、自分で作った一時的なディレクトリを回したあと消したと結果に書いています（repo のファイルは変えていない）。
    
    ## 知っておいてほしいこと
    - close の gate（`ready`）が承認を照合するのは、説明の文書だけのチケットだけです。ほかのチケットは今までどおり `status` だけが承認を見ます（known-limits の行のとおり）。
    - 実装の判定は、説明の文書か成果物だけの commit でも通るようになりました。コードを変えるはずのチケットで実装を飛ばしても、AC ごとの証拠と読み手が差分と AC を照らします（known-limits に足した行）。
    - このチケットで起票した issue はありません。
    
    返事（例: `Q3=1`）を受けたら承認を記録し、監督の指示を待って close します。
    1. 候補版 b924a50e795f8319c2e3e56c361ce8026e1b67e0 で閉じてよい
    2. 閉じない（直してほしい所を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 説明の文書の外にも製品の差分があるチケットで、製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。成果物だけのチケットと説明の文書だけのチケットでは、成果物や説明の文書を変えたらこれらの記録と `suite-pass`・`approval` を取り直す。このチケットの `scope.md` と `tests/` は従来の規則で照合する（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても以前の証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    - 製品コードを変える予定のチケットでも、実装に着手する前に説明の文書かチケットの成果物だけを commit すると `PDH-implement-change` を通る / コードの実装前に候補版の検証を案内される / コードの変更を含む版で各 AC を確かめる / コードの実装前に検証へ進んで手戻りした事例が1件出たら判定を見直す / `scripts/pdh.py` の `implementation_changes`、`pdh.py status` / 見張り: `tests/gate/test_pdh_status.py` の `test_prose_only_ticket_reaches_verification` と `test_ticket_deliverables_reach_verification`
    - 製品の差分が説明の文書だけのチケットを除き、close の gate（`ready`）は `approval` の行を調べない / agent が承認の記録なしに `./ticket.sh close` を実行しても gate は通る / 無し。`status` と Stop hook が、承認の前は人の番を返す / 承認なしに閉じたチケットが報告されたら、`ready` に検査を足す / `scripts/pdh.py` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `b924a50e795f8319c2e3e56c361ce8026e1b67e0`。初回合意の版 `5ae18be75e6eb2e5b82e18df2651d230aee9f935`。
    - 全体試験を通した版（`suite-pass`）`42f48c1afb21fef01b0125d4baba6ad5bd9778a4`。その版から候補版までに変わったファイルは `tickets/261217-044947-prose-only-ticket-passes-implement/checklist.md`、`tickets/261217-044947-prose-only-ticket-passes-implement/coverage-results.json`、`tickets/261217-044947-prose-only-ticket-passes-implement/evidence.md`、`tickets/261217-044947-prose-only-ticket-passes-implement/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-17T06:32:48Z@b3f8051d0b5d136880a55eacc2e4e3cd317f2b3a | Q3. pdh（GitHub issue 248）: 説明の文書だけを変えたチケットが PDH-implement-change から先へ進めない件の直しです。候補版 b924a50e795f8319c2e3e56c361ce8026e1b67e0 で閉じてよいかを決めてください。
    Q3=1（会話の Q1292=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 b924a50e795f8319c2e3e56c361ce8026e1b67e0 で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」）

