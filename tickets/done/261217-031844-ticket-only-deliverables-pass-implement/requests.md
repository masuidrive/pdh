## Q1 open | human | 2026-12-17T03:26:41Z#human-agreement | Q1. pdh（GitHub issue 247）: 成果物がチケットのディレクトリの下だけにあるチケット（調べ物・監査）が、実装のあと PDH-implement-change から先へ進めない件です。Brief を変えるかどうかと、AC 1〜9 で進めてよいかを決めてください。
    Q1. pdh（GitHub issue 247）: 成果物がチケットのディレクトリの下だけにあるチケット（調べ物・監査）が、実装のあと PDH-implement-change から先へ進めない件です。Brief を変えるかどうかと、AC 1〜9 で進めてよいかを決めてください。
    
    ## 背景と理由
    - 起きていること: 決まりの監査のチケット（`tickets/261216-160931-rule-reason-audit`）は、AC が「`tickets/` の外を変えない」で、表（`audit.tsv`）と報告（`report.md`）をチケットのディレクトリに commit しました。それでも `pdh.py status` は `PDH-implement-change` と「初回合意からの製品の差分」を返し続け、読み手・全体試験・完了の承認へ進めません。判定は「`tickets/` と `work/` の外の差分が空なら止める」です。依頼者の決まりでは PDH を調べる・監査する作業も PDH の流れで進めるので、同じ形のチケットは毎回ここで止まります。
    - 誰が何をできるようになるか: 依頼者は、表や報告だけを作らせる依頼（調べ物・監査）も、製品を変える依頼と同じ流れで進められるようになります。合意、実装、AC ごとの証拠、読み手、全体試験、承認、close の順です。成果物を直したら、証拠と読み手もその版で取り直されます。
    - 今聞く理由: Brief が製品を変えない依頼を範囲に含むかは、文面から1つに決まりません。Brief を変えるかどうかは依頼者にしか決められません（監督の指示により、この合意は監督が代わらずに依頼者に聞きます）。
    
    ## Brief の範囲について PM が確かめたこと
    - 範囲に入ると読める文: 完成時の操作と結果の「依頼すると、作る範囲と完了の条件（AC）を示されるので、それに答える。…戻ってきたときには、AC ごとに何を確かめたかと、どの版かがそろっていて、それを見て完了を決める。」は、依頼の中身を製品のコードの変更に限っていません。困り事の「作るものがずれる。AC が抜けたまま作り、意図と違うものを作り、確かめていないのに「できました」と言う。」も、表や報告を作らせる依頼に当てはまります。
    - 範囲を限ると読める文: 使う人は「coding agent に自分の製品を作らせる人」です。PDH の手順（`skills/pdh/SKILL.md`）は「Product Brief にある製品の利用場面を実装し」と書いています。調べ物や監査を製品づくりの一部と読むかは、文面だけでは決まりません。
    
    ## AC（scope.md の全文）
    1. 初回合意のあとに、製品のファイル（`tickets/` と `work/` の外）を変えず、チケットの成果物のファイル（チケットのディレクトリの中で、チケットの記録の9つ〈`scope.md`・`evidence.md`・`checklist.md`・`suite-pass`・`progress.md`・`decision.json`・`coverage-results.json`・`workers.json`・`requests.md`〉、`ticket.md`、`note.md`、`tests/` の下のどれでもないファイル。例: `audit.tsv`、`report.md`）を commit したチケット（以下、成果物だけのチケット）では、`pdh.py status` と `pdh.py next` が `PDH-implement-change` と「製品の差分」を返さず、次に欠けている記録のステップを返す（AC ごとの証拠が無ければ `PDH-verify-behavior`）。`tests/gate` の試験の使い捨ての repo で確かめ、同じ試験が直す前の版では `PDH-implement-change` と「製品の差分」で落ちる
    2. 成果物だけのチケットで、AC ごとの証拠・`counterexample` の行・coverage の結果を取った版のあとに成果物のファイルだけを変えて commit すると、`status` はそれらを今の版の記録として数えず、取り直しを求める（製品のファイルを変えたときと同じ）。差分全体の読み手が読んだ版のあとに成果物のファイルだけを変えて commit すると、`next` は修正の差分の読み手を起こし、`status` は前の読み手の `diff-review` の行を今の版を読んだ記録として数えない。修正の差分の読み直しの上限も、製品のファイルを直したときと同じに数える。`tests/gate` の試験の使い捨ての repo で確かめ、同じ試験が直す前の版では落ちる
    3. 成果物だけのチケットは、製品を変えるチケットと同じ記録（AC ごとの証拠、coverage、`counterexample` と `diff-review` の行、`suite-pass`、`approval`）がそろうと、`status` が `PDH-close-ticket` まで進み、`./ticket.sh close` の gate（`pdh.py ready`）が通る。全体試験は、製品を変えるチケットと同じく `next` が起こす。差分全体の読み手と反例の読み手に渡す資料の差分に、成果物のファイルが入る。`tests/gate` の試験の使い捨ての repo で確かめる
    4. 製品のファイルを変えたチケットの振る舞いは変わらない。チケットのディレクトリの記録の9つ・`ticket.md`・`tests/` の外のファイル（例: `demo/record.ts`）だけを変えても、AC ごとの証拠・反例・coverage を取り直さない今の振る舞い（`tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`）は、その2つの試験を変えずに通る
    5. 初回合意のあとに、チケットの `tests/` の下・記録の9つ・`ticket.md`・`note.md` だけを変えたチケット（製品のファイルも成果物のファイルも変えていない）は、今までどおり `PDH-implement-change` と「製品の差分」を返す。`tests/gate` の試験の使い捨ての repo で確かめる
    6. きっかけのチケット（`tickets/261216-160931-rule-reason-audit`、成果物は `audit.tsv` と `report.md`、`evidence.md` は無い）の枝を新しいディレクトリに clone し（ローカルの `main` を元の repo の `main` と同じ commit に置く）、その clone の `tmp/scripts/` に写した候補版の `scripts/` で `pdh.py status --ticket-dir tickets/261216-160931-rule-reason-audit` を打つと `step=PDH-verify-behavior` を返す。同じ clone で、このチケットの初回合意の版の `scripts/` を写して打つと `PDH-implement-change` と「製品の差分」を返す。元のチケットのファイルと記録は書き換えない
    7. `skills/pdh/SKILL.md` の PDH-implement-change の成果物の文と、`scripts/README.md` の `status` の表の「製品の差分」の行に、製品の差分が無いときはチケットの成果物のファイルを数えることと、`tests/` の下だけの変更は数えないことが書いてある。`docs/known-limits.md` の付随ファイルの行（今の 23 行、GitHub issue 182）に、成果物だけのチケットでは成果物のファイルの変更で証拠を取り直すことが書いてある
    8. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/` の下（`scripts/README.md` を含む）・`tests/` の下・`skills/pdh/SKILL.md`・`docs/known-limits.md` だけ。`product-brief.md`・`checks/`・この repo に入れた写しの `pdh/` は変わらない
    9. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 実物で確かめた前提
    - 監査のチケットの worktree で `status` を打つと、今も「製品の差分」で止まる。読むだけで、ファイルは変えていない。
    - 監査のチケットの枝の clone に今の main の `scripts/` を写して `status` を打っても、同じく止まる（AC 6 の確かめ方は成り立つ）。
    - 読み手に渡す資料の差分には、今も `audit.tsv`・`report.md` が入る。
    - 閉じた 103 件のチケットのうち、記録の9つ・`ticket.md`・`tests/` の外のファイルを持つのは1件で、そのチケットは製品も変えている。製品を変えるチケットは、この直しで進み方が変わらない。
    
    ## 直し方として検討した形
    - A（AC はこの形）: 製品の差分が無いチケットに限り、チケットの成果物のファイルを製品の差分の代わりに数える。実装の判定、証拠・反例・coverage の取り直し、差分の読み手と読み直しの上限、のすべてで同じに扱う。製品を変えるチケットは今のまま。
      - 良い点: 新しい記録の書式が要らない。製品を変えるチケットは何も変わらない。issue 182 で受け入れた振る舞いも保つ（導入先がチケットの `demo/` に置いた動画の台本を変えても、課金 API を使う証拠を取り直さない）。
      - 悪い点: 製品を変えるチケットでも、製品より先にチケットのディレクトリにメモや表を commit すると、実装を通り越して証拠の番になる（証拠・読み手・全体試験は求められるので、すぐ完了にはならない）。製品と成果物の両方を変えるチケットでは、成果物を直しても証拠は取り直さない（今の known-limits の制約のまま）。
    - B: 成果物のファイルを、製品の差分があるチケットでも製品と同じに数える。
      - 悪い点: issue 182 の取り直し（`demo/` の台本の変更で、課金 API の証拠を取り直す）が戻る。
    - C: チケットに「成果物はチケットの下」という印を書いて合意し、その印があるときだけ数える。
      - 良い点: 意図がはっきりする。
      - 悪い点: 記録の書式と検査が増え、PM が印を書き忘れると今と同じく止まる。
    
    ## 今回やらないこと
    - Brief と `skills/pdh/SKILL.md` の説明文（「製品の利用場面を実装し」）の書き換え（下の 2 を選んだときは Brief だけ変える）。
    - 製品と成果物の両方を変えるチケットで、成果物の変更でも証拠を取り直すこと（known-limits の今の制約のまま）。
    - 実装の worker が成果物を commit し忘れたときの note（`uncommitted_work`）。実装で製品と同じ扱いにそろえるかは worker に任せる。
    - きっかけの監査のチケットの記録の書き換え。直した PDH がこの repo に入ったあと、そのチケットは `status` に従って続ける。
    
    ## 確かめられなかった前提と、知っておいてほしいこと
    - 成果物だけのチケットでも、全体試験（`bash scripts/test-all.sh`、この repo では約 25 分）を回す。製品が変わっていなくても回すのは、PDH 原則 4「通常の試験が通ることは、どのチケットにも付く AC」による。
    - 導入先の製品で `note.md` 以外の名前のメモをチケットのディレクトリに置いていると、製品の差分が無いうちはそのメモで実装を通り越す。閉じた 103 件にはその例が無い。
    
    ## PM が決まりで選んだこと（ac-read の読み手の指摘への処置）
    - (a) 成果物を証拠の後に変えても証拠・反例・coverage が取り直しにならない → AC 2 を足した。製品の差分が無いチケットに限って、製品と同じに扱う。製品を変えるチケットは、issue 182（12/09 の Q631 で依頼者が受け入れた）の振る舞いを保つ（AC 4）。
    - (b) known-limits を直せない → AC 7・8 に `docs/known-limits.md` を足した。
    - (c) AC 6 の「初回合意の版」が曖昧で、結果が否定の形だけ → このチケットの初回合意の版と書き、結果を `step=PDH-verify-behavior` にした。
    - (d) 資料の差分は今も成り立つ → 壊さない確認として AC 3 に残した。
    - (e) `note.md` のメモでも実装を通る → `note.md` を成果物から外した（AC 1・5）。
    - 読み直しの上限 → AC 2 に入れた。pdh-update のあとの導入先 → 変わるのは製品の差分が無いチケットだけで、それらは今も先へ進めないので、進めなくなるチケットは無い。AC にはしない。
    - 読み手が挙げた場面のうち AC に入れなかったものは `uncommitted_work` の note だけで、起票も known-limits への記載もしていない（実装でそろえるかを worker に任せる）。
    
    ## 決めてほしいこと
    1. (推奨) Brief を変えずに、AC 1〜9 で進める。理由: Brief の完成時の操作と結果と困り事は、依頼の中身をコードの変更に限っていません。表や報告を作らせる依頼も、「依頼すると AC を示され、戻ってきたら AC ごとの確かめを見て完了を決める」場面に入ると読めます。Brief に PDH の中の仕組みを書かない決まり（`skills/pdh/references/brief.md`）とも合います。
    2. Brief の完成時の操作と結果に、下の1文を足してから AC 1〜9 で進める。選ぶと、PM が Brief を変えた版を commit し、その差分を載せて合意を聞き直します（もう1回返事が要ります）。
       足す文: 「製品を変えずに、調べた結果や監査の表と報告を作らせる依頼も、同じように AC を示され、AC ごとに何を確かめたかを見て完了を決める。」
       良い点: 調べ物・監査が範囲に入ることが Brief に残り、読み手や agent が範囲を狭く読む余地が無くなる。悪い点: 返事がもう1回要る。
    3. 直さない。調べ物・監査の成果物はチケットの外（`docs/` など）に置く決まりにして、known-limits に書く。悪い点: 監査のチケットは成果物を移す形に AC を変えて合意を聞き直すことになる。調べ物のたびに、製品の repo のチケットの外に成果物の置き場を作り、製品の差分として読み手と全体試験にかけることになる。
    直し方を A 以外（B・C や別の形）にしたいときは、その旨を自由に書いてください。返事（例: `Q1=1`）を受けたら、初回合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-17T03:35:08Z@4a2cbae1c2531ceee17016a08f6ab0dfbdf93bcf | Q1. pdh（GitHub issue 247）: 成果物がチケットのディレクトリの下だけにあるチケット（調べ物・監査）が、実装のあと PDH-implement-change から先へ進めない件です。Brief を変えるかどうかと、AC 1〜9 で進めてよいかを決めてください。
    Q1=1（会話の Q1270=1。12/17、依頼者の答え（監督が伝えた）。Brief を変えずに AC 1〜9 で進める）

## Q2 open | human | 2026-12-17T04:34:26Z#approval | Q2. pdh（GitHub issue 247）: 候補版 0afc14e3d545bd1554696f28b9afae61b3484315 で、このチケットを閉じてよいか決めてください。
    Q2. pdh（GitHub issue 247）: 候補版 0afc14e3d545bd1554696f28b9afae61b3484315 で、このチケットを閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    - 対象: PDH を使う依頼者と PM。表や報告だけを作らせる依頼（調べ物・監査）で、成果物がチケットのディレクトリの下だけにあるチケット。
    - できるようになったこと: そのようなチケットは、実装のあと `PDH-implement-change`「初回合意からの製品の差分」で止まらなくなった。AC ごとの証拠、反例と差分の読み手、全体試験、完了の承認、close へ進める。成果物を直すと、証拠・反例・coverage・差分の読み手を、製品を直したときと同じようにその版で取り直す。読み直しの上限も同じに数える。
    - 「成果物のファイル」の定義: チケットのディレクトリの中で、記録の9つ・`ticket.md`・`note.md`・`tests/` の下のどれでもないファイル（例: `audit.tsv`、`report.md`）。説明の文書も含めて製品のファイル（`tickets/` と `work/` の外）を変えていないときだけ、成果物を数える。
    - 変わらないこと: 製品のファイルを変えたチケットの振る舞いは、直す前と同じ。チケットのディレクトリの付随ファイル（例: `demo/record.ts`）を変えても、証拠を取り直さない（GitHub issue 182 で受け入れた制約のまま）。`tests/` の下・記録・`ticket.md`・`note.md` だけを変えたチケットも、今までどおり止まる。
    - Brief は変えていない（初回合意 Q1270=1、依頼者の答え）。
    - 変えたファイル（`tickets/` の外）: `scripts/pdh.py`、`scripts/pdh_status.py`、`scripts/pdh_next.py`、`scripts/pdh_coverage.py`、`scripts/README.md`、`skills/pdh/SKILL.md`、`docs/known-limits.md`、`tests/gate/test_pdh_status.py`（試験を4つ足し、1つ広げた）。
    
    ## 利用者が確かめる方法
    - きっかけの監査のチケット（`tickets/261216-160931-rule-reason-audit`）: この版の PDH をこの repo に入れたあと、その worktree で `python3 pdh/scripts/pdh.py status` を打つ。`step=PDH-verify-behavior`（AC ごとの証拠を書く番）が出れば成功。入れる前に確かめるなら、チケットの試験が同じことをする。監査のチケットの枝の clone に候補版の `scripts/` を写して `status` を打つと、`PDH-verify-behavior` が出る。
    - チケットの試験: このチケットの worktree で、claude・codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を打つ（約2分）。終了値0なら成功。足した3つの試験は、初回合意の版の `scripts/` では落ち、候補版では通る。
    
    ## AC ごとの確かめ（evidence.md の各行）
    1. 成果物だけのチケットが証拠の番へ進む: PM がチケットの試験を回した（2f74a234）。`test_ticket_deliverables_reach_verification` が候補版で通り、573f1a30 の `scripts/` では「製品の差分」で落ちた。ベースのブランチから取り込んだ製品の変更は数えないことも確かめた。
    2. 成果物を直すと取り直しになる: 同じ回（2f74a234）。`test_ticket_deliverables_follow_review_and_close` では、証拠の取り直し、古い反例と diff-review の行を数えないこと、diff-fix の読み手の起動、2回読ませたあとの人の番を確かめた。`test_ticket_deliverable_changes_invalidate_bound_coverage` では coverage の取り直しを確かめた。どちらも候補版で通り、573f1a30 では落ちた。
    3. 記録がそろうと close の番まで進み、`ready` が通る。読み手の資料に成果物が入る: 同じ回（2f74a234）の同じ試験。
    4. 製品を変えたチケットは変わらない: issue 182 の見張りの試験2つは差分に無く、候補版で通った（2f74a234）。反例の場面（説明の文書と付随ファイルを変えたチケット）を見張る `test_prose_change_with_a_ticket_attachment_keeps_the_previous_gate` も通った。
    5. `tests/` の下・記録・`ticket.md`・`note.md` だけの変更は止まる: `test_no_product_change_since_the_agreement` を広げ、候補版で通った（2f74a234）。
    6. きっかけのチケットの clone: 573f1a30 の `scripts/` では `PDH-implement-change`、候補版の `scripts/` では `step=PDH-verify-behavior` を返した（2f74a234）。元の worktree は変わっていない。
    7. 3つの文書: `skills/pdh/SKILL.md`・`scripts/README.md`・`docs/known-limits.md` に、成果物の数え方と `tests/` の下を数えないことを書いた（2f74a234）。
    8. `tickets/` の外の差分は、許した範囲（`scripts/`・`tests/`・`skills/pdh/SKILL.md`・`docs/known-limits.md`）に収まっている（2f74a234）。
    9. 全体試験: `next` が起こした suite-2（b3eb9c55）が終了値0で終わった（388 tests、0 skipped）。
    
    AC 1〜8 を確かめた 2f74a234 から候補版 0afc14e3 までに変わったのは、チケットの記録だけ（`evidence.md`、`checklist.md`、`coverage-results.json`、`progress.md`、`suite-pass`、`workers.json`）。
    
    ## 読み手と、途中で直したこと
    - 反例の読み手 review-1 が違反を見つけた。説明の文書（`docs/known-limits.md` など）と付随ファイルを変えたチケットが、成果物だけのチケットとして扱われていた。そのため、付随ファイルを変えるだけで証拠の取り直しを求めていた（AC 4 違反）。PM が試験で再現して needs-fix とし、実装を直した。直したあとの版では、直す前と同じく `PDH-implement-change` で止まることを PM が確かめた（counterexample は ok）。
    - 差分全体の読み手 review-2 も、修正の差分の読み手 review-3 も、指摘なし。review-3 は、前の回にこの点を見落としていたと書いている。
    - `skills/pdh/SKILL.md` には文字数の上限（8642 文字、既存の試験）がある。そのため、PDH-implement-change の節の「作業」「次へ」の文を短く言い換えて、成果物の文を足した。意味は残している。
    
    ## 承認の前に知っておいてほしいこと
    - 合意のあとに known-limits の1行を書き換えた（下の機械の節に全文がある）。issue 182 の付随ファイルの制約を「説明の文書も含めて製品の差分があるチケット」に限り、成果物だけのチケットでは取り直すことを足した。制約は狭くなるだけで、新しい制約は足していない。
    - 範囲の外で見つけたこと（起票するかは監督が決める）: 直す前から、説明の文書（`pdh-prose.txt` に載るもの）だけを変えたチケットは `PDH-implement-change` で止まる。このチケットでは変えていない。
    - 成果物だけのチケットでも全体試験（この repo では約25分）を回す。
    - 合意の依頼の案 A の悪い点に書いたとおり、製品を変えるつもりのチケットでも、製品より先にチケットのディレクトリへメモや表を commit すると、実装を通り越して証拠の番に進む（説明の文書も変えていないとき）。証拠・読み手・全体試験は求められるので、すぐ完了にはならない。
    - 読み手の worker が、自分の一時ディレクトリを削除のコマンドで消した件は、監督に報告済み。
    
    ## 決めてほしいこと
    候補版 0afc14e3d545bd1554696f28b9afae61b3484315 で、このチケットを閉じてよいか。
    1. 閉じてよい（推奨）。AC 1〜9 を候補版の記録で確かめた。
    2. 閉じない。直してほしい点を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 説明の文書も含めて製品の差分があるチケットで、製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。成果物だけのチケットでは、成果物のファイルを変えたらこれらの記録を取り直す。このチケットの `scope.md` と `tests/` は従来の規則で照合する（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても以前の証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `0afc14e3d545bd1554696f28b9afae61b3484315`。初回合意の版 `573f1a3077c70b338e57e3c39cd69d9c9bbb36f1`。
    - 全体試験を通した版（`suite-pass`）`b3eb9c558ed37d49fb3a738b247e0c6ecc6be283`。その版から候補版までに変わったファイルは `tickets/261217-031844-ticket-only-deliverables-pass-implement/checklist.md`、`tickets/261217-031844-ticket-only-deliverables-pass-implement/coverage-results.json`、`tickets/261217-031844-ticket-only-deliverables-pass-implement/evidence.md`、`tickets/261217-031844-ticket-only-deliverables-pass-implement/progress.md`、`tickets/261217-031844-ticket-only-deliverables-pass-implement/suite-pass`、`tickets/261217-031844-ticket-only-deliverables-pass-implement/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T04:37:56Z@c533d165c947798cf1fc4b58b9c4547c1d8f8be2 | Q2. pdh（GitHub issue 247）: 候補版 0afc14e3d545bd1554696f28b9afae61b3484315 で、このチケットを閉じてよいか決めてください。
    Q2=1（会話の Q1271=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 0afc14e3d545bd1554696f28b9afae61b3484315 で閉じてよい。監督が確かめたこと: merge-base からの差分は scripts の5ファイル・tests/gate/test_pdh_status.py・skills/pdh/SKILL.md・docs/known-limits.md で AC 8 の範囲、main と merge-tree でぶつからない、初回合意から scope.md と product-brief.md は変わっていない、suite-pass の版 b3eb9c55 と候補版は tickets の外で差が無い、成果物は説明の文書を含む製品の差分が無いときだけ数える、監督の clone でチケットの試験が rc=0）

