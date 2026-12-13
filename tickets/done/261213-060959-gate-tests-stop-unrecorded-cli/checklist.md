## 利用場面の試験計画

- [x] AC1（macOS）: 配布元で開発する人がこのチケットの worktree の候補版を引き継いで始める。チケットの試験（`tests/` の再現）が、候補版から gate の試験と同じ並べ方の一時 root を作り、写しの `scripts/spawn-worker.sh` に隙間（子を起こしてから `child-pid.txt` を書くまで `sleep 1`、子が CLI を起こす前に `sleep 0.5`）を、写しの `stop_workers` の頭に `time.sleep(0.3)` を入れ、PATH から本物の `claude`・`codex` を外して呼ばれたら記録する見張りを置いて、`WorkerTest` の `test_claude_worker_reads_stdin_and_returns_the_last_event_as_the_result`・`test_second_worker_of_a_running_role_is_not_started`・`test_implementation_is_not_started_before_the_human_agreed` を回す。照合: 3試験が通り、試験が終わって3秒待ったあとも見張りの記録が空。失敗の印: 見張りに1行でも記録がある。同じ手順を直す前の試験ファイル（初回合意の版）で回すと、見張りが呼ばれる（直す前に落ちることの確かめ）
  basis: 候補版 458f1521 で tests/test-ticket-local.sh を macOS で回し、WorkerTest の3試験が通り見張り0行、終了値 0（coverage の workertest-window）。直す前の版 f408f835 では見張り3行（claude 2、codex 1）、終了値 1（implement-1 の記録）
- [x] AC1（Linux）: 上と同じ手順を ubuntu のコンテナ（`setsid` のある道）で回す。照合と失敗の印は上と同じ。直す前の試験ファイルでは見張りが呼ばれる
  basis: 候補版 458f1521 で tests/test-ticket-local.sh --linux（ubuntu のコンテナ、非 root）を回し、WorkerTest の3試験が通り見張り0行、終了値 0。直す前の版では見張り3行（implement-1 の記録）
- [x] AC2（macOS と Linux）: 上と同じ隙間を入れた写しで `NextTest` の全試験を回す。照合: 見張りの記録が空。失敗の印: 見張りに1行でも記録がある。Linux のコンテナでは `test_write_that_the_sandbox_refuses_is_named_with_its_place` が root で動かすために落ちる（手を入れない写しでも落ちる）ので、その1件は照合から外し、ほかの試験が通ることを見る。直す前の試験ファイルでは見張りが呼ばれる
  basis: 候補版 458f1521 で NextTest の96試験が macOS と Linux（非 root で回したので sandbox の試験も通った）で通り、見張りは各0行（coverage の nexttest-window）。直す前の版では macOS 5行・Linux 11行（implement-1 の記録）
- [x] AC3: 初回合意の版からの差分を `git diff --stat` で見て、`tickets/` の外で変わったのが `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけであること、`git diff` の足した行に `def test_` が無いことを見る。失敗の印: ほかのファイルが変わっている、または `def test_` の行が足されている
  basis: start の commit 553c60ca から 458f1521 への差分で、tickets/ の外は tests/gate/test_pdh_worker.py と tests/gate/test_pdh_status.py だけ、足した def test_ は0行（coverage の diff-scope）
- [x] 通常の試験: 隙間を入れない候補版で `WorkerTest` と `NextTest` を回して通り、全体試験（`scripts/test-all.sh`）が通る。全体試験の見張り（`test-all: unexpected … invocation`）が出ない
  basis: 隙間を入れない候補版で WorkerTest と NextTest の計114試験が macOS で通り、見張り0行（implement-1 の記録）。全体試験は next が最後の版で回し、suite-pass の記録で照らす
- [x] 仮定（測った）: CLI の子 process とその子孫は supervisor と同じ process group にいる（macOS は `set -m`、Linux は `setsid` で supervisor が group の先頭になる）。偽の CLI は process group を変えない。初回合意の前に、直す形の見込みを入れた写しで見張りが0回になったことで確かめた（`progress.md` の `ac-check` の行）
  basis: 初回合意の前の ac-check と、上の3つの行で、直す形を入れた写しで見張りが0行になったことで確かめた
