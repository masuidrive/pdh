## 利用場面の試験計画
- [x] 取り込みで引き継ぐ場面（AC 2）: gate の一時リポジトリで main を close の先にした設定から feature の枝を切り、承認まで記録して close の番にしてから、main に別のチケットのファイルを commit し、枝で `git merge --no-edit main` を2回（間に main をもう1回進める）行い、そのたびに証拠と `suite-pass` を取り込んだ版で書き直す。照合する事実: `status` の1行目が `step=PDH-close-ticket waiting=agent next=./ticket.sh close`、`next` の1行目が `waiting=agent reason=nothing-missing`、`approval` の行の SHA は承認した版のまま。取り込んだあとに `docs/known-limits.md` を変えても同じ。失敗: `今の版への完了の承認` が出る
  basis: `test_approval_survives_two_base_merges_after_refreshing_records` が collect で通過（取り込み2回、known-limits の変更あり、status は close の番、next は nothing-missing、approval の行はそのまま）。
- [x] 取り直すまで close に進まない（AC 3）: 上の取り込みの直後（記録を取り直す前）と、証拠だけ取り直して `suite-pass` が古いとき。照合する事実: `status` が `step=PDH-verify-behavior`、次に `step=PDH-check-readiness` を返す。失敗: PDH-close-ticket の番が出る
  basis: 同じ試験の1回目で verify→counterexample→check-readiness の順に止まり、close の番は出なかった（collect）。
- [x] 引き継がない場面（AC 4）: 取り込みで `app.txt` がぶつかりこのチケットの側に直して commit、取り込みの merge commit に `app.txt` の変更を `git commit --amend --no-edit` でまとめる、承認のあとにベースで `product-brief.md` を変えて取り込む、の3つ。それぞれ記録を取り直す。照合する事実: `status` が `step=PDH-close-ticket waiting=human` と `今の版への完了の承認（記録は別の版への承認: …）`、`next` が `waiting=human reason=needs-human`。既存の `test_approval_of_an_earlier_product_waits_for_the_human`（取り込まずに製品を変える）と `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` が通る。失敗: close の番が出る
  basis: ぶつかりは modify/delete の形で試験にした（`test_approval_does_not_cover_resolving_a_base_conflict_to_the_ticket_side`。中身のぶつかりは比べる木に衝突の印が残るので人の番になることを合意の前の試しの写しで確かめた）。amend と Brief の試験、既存の2つの試験も collect で通過。
- [x] 手元のベースが無い・古いとき（AC 5）: `.ticket-config.yaml` が無いリポジトリと、手元の main を古いまま別の枝（origin 役）を取り込んだリポジトリで AC 2 と同じ操作。照合する事実: 人の番（`今の版への完了の承認`）。`docs/known-limits.md` に文案どおりの1行がある。失敗: close の番が出る
  basis: `test_constraint_approval_without_ticket_config`・`test_constraint_approval_without_a_current_local_base` が collect で通過。known-limits に1行（coverage の known-limits-line）。
- [x] 依頼の判定と既存の試験（AC 6・10）: `tests/gate/test_pdh_status.py` の `RequestTest` の `test_stale_*`・`test_approval_request_*` を変えずに回し、閉じる版で `bash scripts/test-all.sh` が終了値0。失敗: どれかが落ちる、または試験を書き換えた差分がある
  basis: RequestTest の test_stale_* 8件・test_approval_request_* 3件を変えずに collect で通過。全体試験 suite-2（8281a6d1）が終了値0（coverage の suite-run）。
- [x] 直す前の版で落ちること（AC 7）: 足した試験を、直す前の版 31bc23c2 の `scripts/` を置いた gate の一時ディレクトリで回す。照合する事実: AC 2 の場面の試験が `waiting=human` で落ちる。失敗: 直す前の版でも通る
  basis: ticket test を before で回し、31bc23c2 の scripts では取り込み2回とも人の番で落ちた（coverage の before-fix-fails）。
- [x] 文書と差分の範囲（AC 1・8・9）: `git diff 31bc23c2 HEAD -- product-brief.md` が許せない失敗の1文だけ、`scripts/README.md` の取り込みの段落と表の `approval` の行が引き継ぐ条件を書き、取り直す記録の文が残る、`git diff main...HEAD` の tickets/ の外が AC 9 の5種に収まる。失敗: ほかのファイルや行が変わる
  basis: coverage の brief-line・readme-text・diff-files。
