## 利用場面の試験計画
- [x] AC 1: `tests/gate/test_pdh_status.py` の Fixture で、合意のあとに製品のファイルを変えずチケットに `report.md` を commit したチケットを作り、`status` と `next` の1行目と `missing:` を照合する。`PDH-verify-behavior` なら成功、`PDH-implement-change`「製品の差分」なら失敗。同じ試験を初回合意の版の `scripts/` で回すと落ちる（チケットの試験で、初回合意の版の `scripts/` と閉じる版の `tests/gate` を組み合わせた写しで確かめる）
  basis: チケットの試験（2f74a234、2回目）で test_ticket_deliverables_reach_verification が閉じる版で通り、573f1a30 の scripts で製品の差分で落ちた（evidence.md の AC 1 の行）
- [x] AC 2: 同じ Fixture で、成果物だけのチケットに証拠・coverage・`counterexample`・`diff-review` を取ったあと成果物だけを変えて commit し、`status` が AC の証拠の取り直し（`validated files differ`）を返すこと、`next` が修正の差分の読み手（diff-fix）を起こすこと、前の `diff-review` の行が今の版の記録として通らないこと、読み直しの上限が数えられることを照合する。直す前の版では落ちる
  basis: test_ticket_deliverables_follow_review_and_close と test_ticket_deliverable_changes_invalidate_bound_coverage が閉じる版で通り、573f1a30 の scripts で落ちた。証拠・反例・diff-review・coverage の取り直し、diff-fix の起動、読み直しの上限を照合している（evidence.md の AC 2 の行）
- [x] AC 3: 同じ Fixture で、成果物だけのチケットに全部の記録をそろえ、`status` が `PDH-close-ticket` まで進み、`pdh.py ready` が終了値0で通ること、読み手の資料（`prompt.md`）の差分に成果物のファイルが入ることを照合する
  basis: 同じ試験で status が PDH-close-ticket、ready が終了値0、review-1・review-2 の prompt.md に report.md の差分が入った
- [x] AC 4: 閉じる版で `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `test_binding_and_verifying_keep_results_after_ticket_metadata_changes` が `git diff main...HEAD` に現れず、通る
  basis: 2つの試験は git diff main...HEAD に現れず、チケットの試験の回で閉じる版の scripts で ok
- [x] AC 5: 同じ Fixture で、合意のあとにチケットの `tests/` の下と記録と `ticket.md`・`note.md` だけを変えたチケットで、`status` が `PDH-implement-change`「製品の差分」を返す
  basis: test_no_product_change_since_the_agreement に ticket.md・checklist.md・note.md・tests/probe.sh だけを変えた版を足し、製品の差分で止まることを確かめて通った
- [x] AC 6: きっかけのチケットの枝を `tmp/` の下の新しいディレクトリに clone し、ローカルの `main` を元の repo の `main` に置き、候補版の `scripts/` を `tmp/scripts/` に写して `status --ticket-dir tickets/261216-160931-rule-reason-audit` を打つ。`step=PDH-verify-behavior` なら成功。同じ clone で初回合意の版（573f1a30）の `scripts/` に替えて `PDH-implement-change`「製品の差分」を返すことも照合する。元の worktree の `git status` が空のままか確かめる
  basis: チケットの試験の clone で、573f1a30 の scripts は PDH-implement-change と製品の差分、閉じる版は step=PDH-verify-behavior。元の worktree は git status が空、最後の commit は 6c64f011 のまま
- [x] AC 7: 閉じる版の `skills/pdh/SKILL.md` の PDH-implement-change の成果物の文、`scripts/README.md` の status の表の製品の差分の行、`docs/known-limits.md` の付随ファイルの行を読み、AC の3点が書いてあるか確かめる
  basis: 3つの文書に成果物の数え方と tests/ の下を数えないことがある（evidence.md の AC 7 の行）。SKILL.md は文字数の上限 8642 ちょうど
- [x] AC 8: 閉じる版で `git diff --stat main...HEAD -- . ':!tickets'` を読み、`scripts/`・`tests/`・`skills/pdh/SKILL.md`・`docs/known-limits.md` の外が並ばないことを確かめる
  basis: git diff --stat main...HEAD -- . ':!tickets' は scripts の5ファイル（README.md を含む）・tests/gate/test_pdh_status.py・skills/pdh/SKILL.md・docs/known-limits.md だけ
- [x] AC 9: 閉じる版で `next` が起こす全体試験（`bash scripts/test-all.sh`、claude・codex を PATH から外す）が終了値0で終わる
  basis: suite-2（b3eb9c55）の bash scripts/test-all.sh が終了値0、test-all: all checks passed、共有の gate 388 tests・0 skipped
- [x] 仮定: 製品の差分の有無で「成果物だけのチケット」を決める判定は、合意の版と今の版を比べる木で行い、ベースのブランチから取り込んだ変更を数えない。チケットの試験と差分の読み手で確かめる
  basis: test_ticket_deliverables_reach_verification は、ベースのブランチで製品を変えて取り込んだ版でも、成果物を commit する前は製品の差分で止まることを確かめている（取り込んだ変更を数えない）
