## 利用場面の試験計画

- [x] AC1（macOS）: 配布元で開発する人がこのチケットの worktree の候補版を引き継いで始める。チケットの試験（`tests/test-ticket-local.sh`）が、引数の版から gate の試験と同じ並べ方の一時 root を作り、`rc.txt` の無い worker を2つ、`.git/pdh-workers/workers.json` にこの順に書き（`WorkerTest` では `started` にも同じ順に入れる）、1つ目の `pid.txt` を試験の process が回収しない zombie を先頭にした process group に、2つ目を `bash` とその子の `sleep` の生きている process group にして、`NextTest` と `WorkerTest` の `stop_workers` を呼ぶ。照合: 2つとも例外を出さず、呼んだあと2つ目の process group に `killpg(…, 0)` を送ると `ProcessLookupError` になる（2つ目も止まった）。失敗の印: 例外が出る、または2つ目の group が残る。同じ手順を直す前の版（初回合意の版）で回すと2つとも `PermissionError` を出し、2つ目の group が残る（直す前に落ちることの確かめ）。試験は自分で作った process を最後に必ず止めて回収する
  basis: 候補版 a078f47b でチケットの試験を macOS で回し、2つの stop_workers とも例外なし、2つ目の group は止まり終了値0。初回合意の版 e8afc76e では2つとも PermissionError、2つ目の group が残り終了値1（coverage の zombie-cleanup）。試験は ExitStack で作った process を止めて回収する
- [x] AC2（macOS と Linux）: 候補版を commit したあと、GitHub issue 208 のチケットの試験 `tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh <候補版>` を macOS で、`--linux <候補版>` を `pdh144-ubuntu-py:local` のコンテナで回す。照合: `WorkerTest` の3試験と `NextTest` の全試験が通り、見張りの行が各0行、終了値0。失敗の印: 試験の失敗か、見張りに1行でも記録がある。直す前の版では macOS・Linux とも同じく通り見張り0行だった（progress.md の ac-check）
  basis: 候補版 d435c3a3 で macOS と Linux（--linux、非 root）の両方で WorkerTest 3試験と NextTest 96試験が通り、見張り各0行、終了値0（coverage の issue208-probe）
- [x] AC3: 初回合意の版からの差分を `git diff --stat` で見て、`tickets/` の外で変わったのが `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけであること、`git diff` の足した行に `def test_` が無いことを見る。失敗の印: ほかのファイルが変わっている、または `def test_` の行が足されている
  basis: 初回合意の版 e8afc76e からの差分で、tickets/ の外は tests/gate/test_pdh_status.py と tests/gate/test_pdh_worker.py だけ、足した def test_ は0行（coverage の diff-scope）
- [x] 通常の試験: 候補版で `WorkerTest` と `NextTest` を回して通り、全体試験（`scripts/test-all.sh`）が通る。全体試験の見張り（`test-all: unexpected … invocation`）が出ない
  basis: 候補版 0c7cb621（製品の差分は今の版と同じ）で WorkerTest と NextTest の計114試験が macOS で通った（implement-1 の記録。本物の CLI を PATH から外した）。全体試験は next が最後の版で回し、suite-pass の記録で照らす
- [x] 仮定（初回合意の前に測った）: macOS は zombie だけの process group への `killpg` に `PermissionError` を返し、生きている process が1つでもあれば成功する。Linux は zombie だけの group にも成功を返す（progress.md の ac-check）
  basis: 初回合意の前の ac-check で測った。チケットの試験も、zombie だけの group への killpg が PermissionError を返すことを先に確かめてから stop_workers を呼ぶので、macOS で仮定が成り立つことを毎回確かめている
