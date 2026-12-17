- [x] AC 1: チケットの試験 tests/test-ticket-local.sh を claude・codex を PATH から外して候補版で回す。場面 a（2 つの試験、読み手が見えた直後に group へ SIGTERM）、b（前の試験、後始末が1つ目の読み手を止めた瞬間に group へ。kqueue で捉える）、c（2 つの試験、unittest のプロセスだけへ）の 5 行がすべて ok（読み手を見てから送った、60 秒以内に 0 以外で終わった、10 秒後に写した木のパスを command line か cwd に含むプロセスが 0）。直す前の版（初回合意の版の木）では 5 行とも NG になることも見る。NG が1行でもあれば失敗
  basis: 36cd6c8c で tests/test-ticket-local.sh が 5 行とも C1 ok（a 2 回・b 1 回・c 2 回）。直す前の 0ca91746 の木では 5 行とも NG（5・4・5・15・4 個）
- [x] AC 2: 候補版で `SEND=SIGTERM python3 -I tests/interrupt_shared_gate.py <repo> <新しいディレクトリ>` を回す（PDH_SUITE_RERUN=1 bash scripts/test-all.sh を新しい group で起こし、1 秒以上動いた偽の読み手で group に SIGTERM）。照合する事実: 終了値 0 以外で 180 秒以内、10 秒後に試験の木のパスを含むプロセスが 0（スクリプトの終了値 0）。全体を止める回数は直す前と後で1回ずつに絞る。残る、180 秒で終わらない、終了値 0 なら失敗
  basis: 36cd6c8c で SEND=SIGTERM の tests/interrupt_shared_gate.py が終了値 0（1.09 秒の読み手で送り、test-all.sh は -15 ですぐ終わり、10 秒後に残り 0）。直す前の main be7f56d8 では 10 個残った
- [x] AC 3: tests/test-linux.sh（Docker の Ubuntu 24.04。Dockerfile はチケットの tests/）を候補版で回し、C3 ok（コンテナの中で数えて残り 0、PID 1 の shell は数えない）。直す前の版では NG になることも見る
  basis: 36cd6c8c で tests/test-linux.sh が C3 ok（コンテナの中で残り 0）。直す前の 0ca91746 の木では NG（10 個）
- [x] AC 4: 候補版で `bash tickets/done/261217-105916-ctrl-c-leaves-fake-reader/tests/test-ticket-local.sh "$PWD"` が 5 行とも ok で終了値 0、`python3 -I tickets/done/261217-105916-ctrl-c-leaves-fake-reader/tests/interrupt_shared_gate.py "$PWD" <新しいディレクトリ>` が終了値 0
  basis: 36cd6c8c で #255 の test-ticket-local.sh に repo のルートを渡して 5 行とも ok、#255 の interrupt_shared_gate.py は終了値 0（1.12 秒の読み手で SIGINT、残り 0）
- [x] AC 5: `git diff --name-only main...HEAD` の tickets/ の外が tests/gate/ の下、tools/test-shared-gate.sh・tools/run-shared-gate.py・tools/test-all.sh、docs/known-limits.md（受け入れる制約の行だけ）に収まる
  basis: git diff --name-only main...HEAD の tickets/ の外は tests/gate/ の 2 つと tools/ の 3 つ（test-shared-gate.sh・run-shared-gate.py・test-all.sh）
- [x] AC 6: 閉じる版で next が起こす全体試験の終了値が 0 であることを suite-pass で確かめる
  basis: next が起こした全体試験 suite-1 が e901b31a で終了値 0（suite-pass に記録）
- [x] 仮定: scripts/ を変えずに、試験の側（tests/gate/ と tools/run-shared-gate.py）で SIGTERM を受けて後始末を走らせれば AC を満たせる
  basis: scripts/ は差分なしで AC 1〜4 を満たした
