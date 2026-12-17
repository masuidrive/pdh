- [x] AC 1: 候補版を写した木（tools/test-shared-gate.sh と同じ並び）で、チケットの tmp/ の再現の script（repro.py。SIGINT の既定の扱いを端末と同じに戻し、unittest を別の process group で起こす）で、名前の挙がった2つの試験をそれぞれ回し、偽の読み手が見えたら group に SIGINT を送る。照合する事実: unittest の終了値が 0 以外で 60 秒以内、終わって 10 秒後の ps と lsof（cwd）で写した木のパスを含むプロセスが 0。直す前の版（初回合意の版 e5120e49 の tests/gate と tools）で同じ script を回すと残ることも見る。残る、unittest が 60 秒で終わらない、終了値が 0 なら失敗
  basis: 3768b4c9 でチケットの試験 tests/test-ticket-local.sh の C1 が interrupt 2 回・cleanup 1 回とも ok（-2 で 60 秒以内に終わり、10 秒後に残り 0）。初回合意の版の木では interrupt が 9 件と 5 件残って NG、cleanup の場面は 2d1bb728 で 5・5・4 件残った
- [x] AC 2: issue 257 の直しが main に入り取り込んだ候補版で、`PDH_SUITE_RERUN=1 bash scripts/test-all.sh` を別の process group で起こし（SIGINT の既定の扱いは端末と同じ）、shared gate の試験の偽の読み手が 1 秒以上動いたら（Q2=1 で 3 秒から改めた） group に SIGINT を送る。照合する事実: scripts/test-all.sh の終了値が 0 以外で 180 秒以内、終わって 10 秒後に、その回の試験の木（run-shared-gate.py の cwd）のパスを command line か cwd に含むプロセスが 0。全体を回す回数は1回に絞る。残る、180 秒で終わらない、終了値が 0 なら失敗
  basis: 3768b4c9 で tests/interrupt_shared_gate.py が 1.10 秒動いた読み手で SIGINT を送り、scripts/test-all.sh は 0.25 秒後に -2 で終わり、10 秒後に残り 0。直す前の main 3091a782 の clone では 1.06 秒の読み手で送って 7 つ残った
- [x] AC 3: 候補版を写した木で2つの試験を SIGINT を送らずに最後まで回し、OK と、終わって 10 秒後に写した木のパスを含むプロセスが 0 を照合する。通らない、残るなら失敗
  basis: 3768b4c9 でチケットの試験の C3 が 2 回とも ok（OK で、10 秒後に残り 0）
- [x] AC 4: `git diff --name-only main...HEAD` の tickets/ の外が tests/gate/ の下、tools/test-shared-gate.sh・tools/run-shared-gate.py・tools/test-all.sh、docs/known-limits.md（受け入れる制約の行だけ）に収まることを照合する。scripts/・checks/・skills/・pdh/ に差分があれば失敗
  basis: git diff --name-only main...HEAD の tickets/ の外は tests/gate/test_pdh_cleanup.py・tests/gate/test_pdh_status.py・tools/run-shared-gate.py の 3 つ
- [x] AC 5: 閉じる版で next が起こす全体試験（bash scripts/test-all.sh）の終了値が 0 であることを suite-pass で確かめる
  basis: next が起こした全体試験 suite-2 が 32e1ed57 で終了値 0（suite-pass に記録）
- [x] 仮定: tests/gate/test_pdh_worker.py を変えずに AC を満たせる。変える必要があれば、issue 257 のチケットが main に入って取り込んでから実装する
  basis: tests/gate/test_pdh_worker.py は差分なし（git diff main...HEAD に出ない）。issue 257 の直しは main から取り込んだ（512bed8f）
- [x] 仮定: 直したあと、repo の中で tests/gate を直に回して SIGINT で止めたとき、git が無視する tmp/ に tmp/pdh-status-*-fake が残るかを1回見る。残るなら docs/known-limits.md に1行書き（pdh-file-issue の「起票の代わりに known-limits に書く」）、残らなければ書かない
  basis: worktree の tests/gate で試験を直に回すと setUp が 0.2 秒で失敗し tmp/ を作らない。手順どおりの入口では残らないので known-limits には書かない（progress.md）
