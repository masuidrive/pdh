## 利用場面の試験計画

- [x] AC1（直す前に落ちた試験）: このチケットの worktree の枝（main の 27225a5 のあとから start した版）で、`tools/test-shared-gate.sh` と同じ配置にした gate の試験のうち、27225a5 で落ちた 26 の試験メソッド（GateTest 16、CoverageTest 1、NextTest 8、StatusTest 1）を、チケットの `tests/gate-junit.sh` で回す。照合する事実: 直したあとの版で 26 メソッドすべてが PASS し、直す前の雛形（27225a5 の `tests/gate`）で同じ 26 メソッドを回すと落ちて、その出力に「このままでは ./ticket.sh close が PDH の検査を通りません」が出る。失敗の印: 直したあとにどれかが落ちる、または直す前に落ちないメソッドがある
  basis: 3a9d9ff で collect した 26 メソッドがすべて PASS（coverage-results.json）。試験のファイルを 27225a5 に戻すと 26 件すべて failure で #194 の文が出た（observe before-27225a5）。
- [-] AC1（全体試験）: 候補版で `bash scripts/test-all.sh`（`pdh.py next` が回す全体試験）が通り、gate の試験が `Ran 310 tests` と `OK` になる。照合する事実: suite-pass の記録と全体試験の出力の件数。失敗の印: gate の試験の件数が 310 より少ない、または失敗がある
  basis: 全体試験が通ったかは、この行ではなく suite-pass の記録と ready の検査が確かめる（PDH-check-readiness）。
- [x] AC2（変えた範囲）: merge-base（27225a5 のあとの main）から候補版までの `tickets/` の外の差分を `git diff --stat` と `git diff` で読む。照合する事実: 変わったファイルが `tests/gate/test_pdh.py` と `tests/gate/test_pdh_status.py` だけで、変わった行が `GateTest.setUp`、`test_approval_reads_the_prompt_from_the_product_on_each_run`、`install_inventory` の `.ticket-config.yaml` を書く3行だけ（どれも `default_branch: main` のあとに PDH の `pre_close_command` の1行が入る）。名前を挙げた3つの試験と `scripts/`・`checks/` に差分が無い。失敗の印: ほかのファイルか行に差分がある
  basis: merge-base 0607abb から 3a9d9ff までの tickets/ の外の差分は2ファイル3行の置き換えだけで、scripts/・checks/ は 0 行（observe diff-read）。
- [x] 仮定（実装の前に確かめる）: `test_pdh.py` からは `test_pdh_status.py` の `PRE_CLOSE_COMMAND` を import できない（`test_pdh_status.py` が `test_pdh` を import するので、逆にすると循環する）。`test_pdh.py` では同じ文字列をそのまま書き、`test_pdh_status.py` では定数を使う
  basis: start の版（0607abb）の tests/gate/test_pdh_status.py の20行目が `from test_pdh import …` で、31行目に PRE_CLOSE_COMMAND がある。test_pdh.py は test_pdh_status を import していない（grep で確かめた）。
