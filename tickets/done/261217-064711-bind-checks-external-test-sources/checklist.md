## 利用場面の試験計画

- [x] チケットの worktree で、候補版の gate の写し（`tools/test-shared-gate.sh` と同じ並べ方）を使い、製品の差分があるチケットで C1 を auto の試験に結び付け、`--source` を別のチケットのディレクトリ・自分のチケットの `tests/` の外・`docs/known-limits.md` のそれぞれに置いて collect・bind・commit し、そのファイルだけを変えて commit して `bind` を打つ。照合: 終了値1で、理由の行に `<ファイル> differs from the observed revision` と試験の名前があり、`coverage-results.json` にその試験の結果が無い。同じ手順を初回合意の版（e1918b3b）の `scripts/` で打つと `bind` が終了値0。失敗の兆し: 候補版でも終了値0
  basis: チケットの試験 test-ticket-local.sh の2回目（終了値0）で、test_bind_rejects_changed_external_auto_sources が3つの場所すべてで候補版の bind 終了値1・differs の理由・結果の除外を確かめて通り、初回合意の版 e1918b3b の scripts では3つの subTest とも落ちた
- [x] 同じ場面で、今の版で collect をやり直して bind し、`coverage-results.json` を commit してから `status` と `pdh.py ready` を打つ。照合: coverage を理由に `PDH-verify-behavior` を返さず、ほかの記録がそろっていれば `ready` が終了値0。失敗の兆し: coverage の理由で止まる
  basis: 同じ回で test_recollecting_changed_external_source_restores_readiness が初回合意の版と候補版の両方で通った（status・next が PDH-close-ticket、ready が終了値0）
- [x] チケットの worktree で `bash scripts/test-all.sh` を `next` から回す。照合: 終了値0、AC 3 に挙げた既存の試験の関数がこのチケットで変わっていない（初回合意の版と ast で比べる）。失敗の兆し: gate の試験の失敗か、既存の試験の書き換え
  basis: suite-1 が 1dfa2c5f で終了値0。チケットの試験の ast の比べで test_pdh_coverage.py の20件・test_pdh_status.py の415件の関数が初回合意の版と同じ
