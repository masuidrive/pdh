---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の worker の試験の後始末は、supervisor が起こしてまだ child-pid.txt に書いていない CLI も止める（GitHub issue 208）"
created_at: "2026-12-13T06:09:59Z"
started_at: 2026-12-13T14:27:30Z # Do not modify manually
closed_at: 2026-12-13T15:30:44Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の worker の試験の後始末は、supervisor が起こしてまだ child-pid.txt に書いていない CLI も止める

GitHub issue 208（本文は監督が書いたもので、依頼者の言葉ではない）: gate の試験 `tests/gate/test_pdh_worker.py` が、試験用の偽の `claude` ではなく、PATH にある本物の `claude` を起こすことがある。12/12、GitHub issue 187 のチケットの全体試験（suite-1）で1回起き、全体試験が偽の CLI を PATH の先頭に置く見張り（GitHub issue 202）が `test-all: unexpected claude invocation` で止めた。gate の試験を全体試験を通さずに直接回すと見張りはなく、本物の claude が権限の確認なしで起こされる。

依頼者は 12/12 に起票を決め、「いま進んでいる4つのチケット（GitHub issue 185・187・199・203）が閉じたらすぐ見直す」と決めた。4つは 12/13 に閉じ、監督が着手を決めた（監督が渡した依頼者の答え）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、直す範囲は issue の場面に絞り、試験の数や全体試験の時間を増やさない形にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

- 原因: gate の試験の後始末 `stop_workers` は、`pid.txt`（supervisor）と `child-pid.txt`（CLI の子）の PID を別々に SIGKILL していた。supervisor が子を `&` で起こしてから `child-pid.txt` を書くまでの間に後始末が来ると、supervisor だけが止まって子が残り、偽の CLI を置いた一時ディレクトリが消えたあとで PATH の次の `claude`・`codex` を起こした。issue の見込み（`pid.txt` を書く前）とは止めそこねる所が違った。`pid.txt` は `pdh.py worker start` が返る前に必ず書かれる。
- 直したこと: `tests/gate/test_pdh_worker.py` の `WorkerTest` と `tests/gate/test_pdh_status.py` の `NextTest` の `stop_workers` は、`rc.txt` の無い worker について、`pid.txt` の PID に SIGKILL を送り、続けて同じ番号の process group に SIGKILL を送る。supervisor は macOS では `set -m`、Linux では `setsid` で自分の process group の先頭にいて、子とその子孫は同じ group にいる。製品のコード（`scripts/`）は変えず、試験も足していない。
- 確かめたこと: 子を起こしてから `child-pid.txt` を書くまでの間を広げた写しを使うチケットの試験（`tests/test-ticket-local.sh`）で、直す前の版は見張りが WorkerTest で3行、NextTest で5〜11行呼ばれ、直したあとは macOS と Linux のコンテナの両方で0行だった。全体試験 suite-1（cf61748a）は通った。反例の読み手は、今の WorkerTest に無い並び（同じ名前の worker をチケットの前と最中に起こす）を足すと `run_dir` が前の置き場を返して止めない場面を挙げた。直す前から同じなので ok とした。差分の読み手の指摘は無かった。
- 扱わなかったこと: NextTest の worktree の試験（`test_next_from_the_original_checkout_runs_in_the_worktree`）が途中で落ちたときに、worktree に記録した worker を止めない件と、上の `run_dir` の件は、起票の候補として報告した。
