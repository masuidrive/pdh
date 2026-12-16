## 利用場面の試験計画

- [x] AC1（macOS）: 配布元で開発する人がこのチケットの worktree の候補版を引き継いで始める。チケットの試験（`tests/test-ticket-local.sh`）が、引数の版から gate の試験と同じ並べ方の一時 root を作り、`NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` を `implement-1` を起こす `next` の直後で落とす写しと、`worker start review` の直後で落とす写しにする。本物の `claude`・`codex` が PATH にあれば始めずに止まり、呼び出しを記録して終了値1で終わる見張りの `claude`・`codex` を偽の CLI の後ろに置いて、それぞれ10回回し、3秒待って見張りの記録を数える。照合: 候補版では20回とも試験は FAILED（差し込んだ fail だけ）で、見張りの記録が0行。失敗の印: 見張りに1行でも記録がある、差し込んだ fail 以外で試験が落ちる。同じ手順を初回合意の版で回すと、どちらの写しでも見張りが1回以上呼ばれる（直す前に落ちることの確かめ）
  basis: macOS で各10回とも差し込んだ fail だけが発生。3秒後の見張りは初回合意版で各10行（終了値1）、候補版で各0行（終了値0）。claude・codex を個別に PATH に置いた場合はいずれも開始前に終了値2。
- [x] AC2（macOS と Linux）: 候補版を commit したあと、GitHub issue 208 のチケットの試験 `tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh <候補版>` を macOS で、`--linux <候補版>` を `pdh144-ubuntu-py:local` のコンテナで回し、GitHub issue 211 のチケットの試験 `tickets/done/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh <候補版>` を macOS で回す。照合: 208 は `WorkerTest` の3試験と `NextTest` の全試験が通り、見張りの行が各0行、終了値0。211 は2行とも `no exception; live group left running: False` で終了値0。失敗の印: 試験の失敗、見張りに1行でも記録がある、211 の終了値が0でない
  basis: issue 208 は macOS と Linux で各99試験が通り、見張り各0行、終了値0。issue 211 は macOS で両方の後始末が例外なく生きた group を止め、終了値0。候補版と同じ gate の写しを使用した（evidence.md の AC2）。
- [x] AC3: 初回合意の版からの差分を `git diff --stat` で見て、`tickets/` の外で変わったのが `tests/gate/test_pdh_status.py` だけであること、`git diff` の足した行に `def test_` が無いことを見る。失敗の印: ほかのファイルが変わっている、または `def test_` の行が足されている
  basis: 初回合意版からの差分は、tickets/ の外では tests/gate/test_pdh_status.py だけ。追加された def test_ の定義は0行。
- [x] 通常の試験（実装担当分）: 本物の CLI を PATH から外して候補版の NextTest を回す。
  basis: 候補版と同じ gate の写しで、本物の CLI を PATH から外し、PYTHONPATH=tests/gate で NextTest の全96試験が通った。全体試験は最終候補版で pdh.py next が回す。
- [x] 仮定（初回合意の前に測った）: 今の後始末は worktree の削除、`stop_workers`、偽の CLI の削除の順に走り、`stop_workers` は試験の repo の記録だけを探す。そのため今の main では、この試験が worker を待つ前に落ちると見張りが呼ばれる（progress.md の ac-check）
  basis: 初回合意前の progress.md の ac-check と、初回合意版で両方の故障位置から見張りが呼ばれた結果。
