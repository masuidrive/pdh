## 利用場面の試験計画

- [x] gate の試験の一時ディレクトリ（`tools/test-shared-gate.sh` の並べ方）で、main で合意と記録をそろえたチケットを `feature` の枝で進め、main で Brief に1行足して commit したあと、`feature` で `git merge main` し、AC ごとの証拠・`counterexample`・`suite-pass` を取り込んだ版で取り直す。`status`・`next` が `step=PDH-close-ticket` を返し、`ready` が終了値0で通ることを照合する。`missing: 合意した版の Brief・scope・ac-check` が出たら失敗
  basis: `test_base_brief_merge_keeps_agreement` で `status`・`next` は `step=PDH-close-ticket`、`ready` は終了値0。`missing: 合意した版の Brief・scope・ac-check` は出なかった。coverage の検査を置いた場面は `test_base_brief_merge_keeps_agreement_with_refreshed_coverage` で、coverage の結果も取り直すと同じ結果（gate の collect、0272c8d0 と同じ scripts）
- [x] 同じ並べ方で、チケットが合意の版で Brief の1行を変え（合意の commit を枝に置き、main の祖先でない形）、main が別の行を変えてから取り込む。HEAD の Brief が両方の変更を含むことを `git show HEAD:product-brief.md` で照合し、`status`・`next`・`ready` が AC 1 のとおり通ることを見る。再合意の番か `ready` の停止が出たら失敗
  basis: `test_base_brief_merge_combines_agreed_edits` で、合意の版を枝に置き別の行を変えた Brief が main の変更と合わさり、`status`・`next`・`ready` が通った
- [x] 再合意を記録したあとに main の Brief の変更を取り込み、`status` が再合意の番を返さないことを見る。再合意の版の Brief と比べ直していなければ（合意の版の Brief との違いで止まれば）失敗
  basis: `test_base_brief_merge_keeps_reagreement` で、再合意のあとに取り込んでも `status` は `step=PDH-close-ticket`（review-2 は `next`・`ready` も確かめた）
- [x] AC 2 の場面（取り込んだあとに枝で Brief を書き換える、取り込みでぶつかった Brief を手で直す、手元のベースのブランチを消した形、`.ticket-config.yaml` が無い形）で、`status`・`next` が `step=PDH-agree-scope` と `missing: 合意した版の Brief・scope・ac-check（…）` を返し、`ready` が `product-brief.md differs from the agreement` で止まることを照合する。どれかで通ったら失敗
  basis: `test_base_brief_edited_after_merge_needs_reagreement`・`test_base_brief_conflict_resolution_needs_reagreement`・`test_constraint_base_brief_without_local_base_or_config_needs_reagreement` で、どれも `step=PDH-agree-scope` と `missing: 合意した版の Brief・scope・ac-check（product-brief.md differs from the agreement …` と `ready` の終了値1
- [x] `status` が比べる木を作るときに Git の object を残さないことを、`git count-objects` か object のディレクトリの一覧を `status` の前後で比べて確かめる（既存の `test_status_writes_nothing_and_ignores_uncommitted_records` も通す）。増えていたら失敗
  basis: `test_base_brief_merge_combines_agreed_edits` が `status` の前後の `git count-objects -v` を比べて同じ。既存の `test_status_writes_nothing_and_ignores_uncommitted_records` は全体試験 suite-2 で通った
- [x] チケットの試験 `tests/test-ticket-local.sh` で、足した gate の試験を閉じる版の `scripts/` と直す前の版（main との共通の祖先）の `scripts/` の両方で回し、閉じる版で全部通り、直す前の版で AC 1 の場面（Brief を変えていない場合とぶつからずに合わさる場合の `status`・`next`・`ready`、再合意のあとの `status`）が落ちることを照合する。`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外して回す
  basis: `test-ticket-local.sh` は終了値0: `after: 7 tests, 0 expected Brief failures`、`before: 7 tests, 13 expected Brief failures`（直す前の版 544ac1ff の scripts）
