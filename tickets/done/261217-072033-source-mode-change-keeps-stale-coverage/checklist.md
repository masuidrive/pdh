## 利用場面の試験計画

- [x] チケットの worktree で、候補版の gate の写し（`tools/test-shared-gate.sh` と同じ並べ方）を使い、製品の差分がある初回合意のあとのチケットで C1 を auto の試験に結び付け、`--source` のファイルを別のチケットのディレクトリ・自分のチケットの `tests/` の外・`docs/known-limits.md` に置いて collect・bind・commit し、そのファイルの実行権限だけを変えて commit して `bind`・`verify-coverage.sh`・`status`・`ready` を打つ。成果物だけのチケットで別のチケットのディレクトリに置く場面も打つ。照合: `bind` が終了値1で理由の行に試験の名前と `<ファイル> differs from the observed revision`、`coverage-results.json` にその試験の結果が無い、`verify` も同じ理由で終了値1、`status` が `PDH-verify-behavior`、`ready` が終了値1。同じ手順を初回合意の版（bdb8ce4c）の `scripts/` で打つと `bind` と `verify` が終了値0。失敗の兆し: 候補版でも終了値0
  basis: チケットの試験 test-ticket-local.sh の3回目（main の取り込みのあと、終了値0）で、test_mode_changes_invalidate_external_auto_coverage（7つの場面）・test_mode_change_invalidates_deliverables_only_coverage・test_bind_rejects_mode_change_before_agreement が候補版で通り、初回合意の版 bdb8ce4c の scripts では落ちた
- [x] 同じ場面（runner が `sh` でファイルを起こす形）で、今の版で collect をやり直して bind し、`coverage-results.json` を commit してから `status`・`next`・`pdh.py ready` を打つ。照合: coverage を理由に `PDH-verify-behavior` を返さず、ほかの記録がそろっていれば `ready` が終了値0。失敗の兆し: coverage の理由で止まる
  basis: 同じ回で test_recollecting_after_mode_change_restores_readiness が初回合意の版と候補版の両方で通った（status・next が PDH-close-ticket、ready が終了値0）
- [x] 後回しの AC だけに結び付けた試験で、`--source` の実行権限だけを変えて `bind` を打つ。照合: 終了値0で、その試験の結果が `coverage-results.json` に無い
  basis: 同じ回で test_bind_omits_deferred_auto_result_after_mode_change が候補版で通り、初回合意の版では古い結果が残って落ちた
- [x] チケットの worktree で `bash scripts/test-all.sh` を `next` から回す。照合: 終了値0、`tests/gate/test_pdh_coverage.py` と `tests/gate/test_pdh_status.py` の既存の試験の関数がこのチケットで変わっていない（初回合意の版と ast で比べる）。失敗の兆し: gate の試験の失敗か、既存の試験の書き換え
  basis: suite-2 が main を取り込んだ 30304fbf で終了値0（取り込む前の suite-1 も 144f366c で終了値0）。チケットの試験の3回目の ast の比べで test_pdh_coverage.py の26件・test_pdh_status.py の415件の関数が main との共通の祖先 1a1aabb7 と同じ
