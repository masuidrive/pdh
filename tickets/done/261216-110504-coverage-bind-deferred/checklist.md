## 利用場面の試験計画

- [x] PM が coverage の検査を置いた製品のチケットの worktree で、AC 2 つ（C2 を `evidence.md` で `deferred:`）、C2 の対応の行を書かずに C1 を observe して `bind` を打つ。終了値 0、標準出力に `C2` と PDH-check-readiness で記録して bind し直す案内、`coverage-results.json` に C1 の結果だけ。commit 後の `status`・`next` は `PDH-check-readiness` の `後回しにした AC の証拠`。終了値 1 か `missing scenarios for C2` が出れば失敗（AC 1・2）
  basis: test_deferred_coverage_only_allows_omitting_the_deferred_mapping の unmapped で、bind は終了値 0、標準出力は C2 の案内1行、結果は list だけ。status・next は PDH-check-readiness の後回しの証拠の番（c7d6e901 で collect、PASS）
- [x] 同じチケットで、C2 の対応の行（manual の `suite-run`）を全体試験の前に書いておいてから `bind`。終了値 0、`suite-run` の結果は残らない。commit 後の `status`・`next` は `PDH-check-readiness`。`missing or unexpected tests` が出れば失敗（AC 1・2）
  basis: 同じ試験の pending で、bind は終了値 0、suite-run は残らず、status・next は PDH-check-readiness（PASS）
- [x] 全体試験のあと `suite-run` を observe・bind・C2 の証拠を書いて完了承認の番に進めてから、製品を変えて C2 を後回しに戻し行を残す。`bind` は終了値 0 で古い `suite-run` を落とし、`status` は `PDH-check-readiness`。古い `suite-run` の結果を手で `coverage-results.json` に戻して commit すると `status` は今と同じく `PDH-verify-behavior`（`validated files differ`）（AC 1・2。既存の試験 751〜762 行の場面）
  basis: 同じ試験の stale で、bind は終了値 0 で古い suite-run を落とし status は PDH-check-readiness。古い結果を手で戻すと PDH-verify-behavior（validated files differ）（PASS）
- [x] 後回しの試験の最後の実行が落ちた（`collect` の journal が `invalid`）場合と kind 違いの場合も、後回しだけに対応させた試験なら `bind` は終了値 0 で結果を落とす（AC 1 の (b)）
  basis: test_deferred_coverage_bind_omits_invalid_and_wrong_kind_results（invalid・kind 違い）と test_deferred_coverage_bind_omits_result_with_changed_external_source（反例: チケットの外の source が変わった）で、bind は終了値 0 で結果を除く（PASS）
- [x] 後回しがあるまま C1 の対応の行が無いとき、`bind` は終了値 1 で `missing scenarios for C1` を出し `C2` は理由に挙げない。`status`・`next` は `PDH-verify-behavior`（今は `PDH-check-readiness`。既存の試験 721〜734 行の期待を書き換える）。C1 に対応させた試験の結果が無いときも `bind` 終了値 1・`status` は `PDH-verify-behavior`（AC 3）
  basis: test_deferred_coverage_still_requires_ordinary_mappings_and_results で status・next は PDH-verify-behavior（missing scenarios for C1、missing or unexpected tests ['shared']）。test_deferred_coverage_bind_reports_ordinary_gaps_and_saves_other_results で bind は終了値 1、C2 は理由に挙げず list を書く（PASS）。既存の試験の書き換えは evidence.md の AC 6 の行に書いた
- [x] 後回しが無いときの `bind`・`status`・`next`、`ready`（後回しの証拠で止まる、全 AC の対応を求める）が直す前の版と同じ。既存の `tests/gate/test_pdh_coverage.py` と `test_pdh_status.py` の coverage の試験が通る（AC 4）
  basis: test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks、NextTest の ordering の試験、test_pdh_coverage の14件が PASS
- [x] `USAGE.md` の後回しの説明に3点（対応の行を先に書いてよい、後回しのあいだ bind は除いて終了値 0、後回しでない AC の対応と結果は要る）が書かれている（AC 5）
  basis: USAGE.md 104 行に3点がある（usage-text の観察）
- [x] チケットの試験（`tests/test-ticket-local.sh`）が、閉じる版の scripts で gate の足した試験を全部通し、13844d79 の scripts で AC 1・2 と AC 3 の status の場面が落ち、AC 3 の bind の場面と AC 4 が通る。claude/codex を PATH から外し OPENAI_API_KEY を外す（AC 6）
  basis: pdh/scripts/test-ticket-local.sh が終了値 0（after 8 件通過、before 15 の判定が期待どおり落ちた）
- [x] `git diff main...HEAD --stat` で tickets/ の外が AC 7 の一覧に収まり `pdh/` が無い（AC 7）
  basis: git diff --name-only main...HEAD の tickets/ の外は USAGE.md、scripts/pdh.py、scripts/pdh_coverage.py、scripts/pdh_status.py、tests/gate/test_pdh_status.py。pdh/ は無い
- [x] 全体試験 `bash scripts/test-all.sh` を `next` の worker で回し終了値 0（AC 8）
  basis: suite-2 が 0abba5b6（3回目の取り込みのあと）で test-all.sh を exit 0（test-all: all checks passed）
