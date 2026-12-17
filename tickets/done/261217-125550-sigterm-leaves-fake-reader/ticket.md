---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate の試験を SIGTERM で途中で止めると、試験が起こした偽の読み手が手元に残る（GitHub issue 259）"
created_at: "2026-12-17T12:55:50Z"
started_at: 2026-12-17T13:03:22Z # Do not modify manually
closed_at: 2026-12-17T13:38:23Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（GitHub issue 259）

PDH を直す人や agent が、配布元の shared gate の試験を回している途中で SIGTERM で止めると、試験が起こした偽の読み手（試験用の偽の `claude`）と、それを起こした `spawn-worker.sh` が止まらずに手元に残る。SIGTERM は、CI がジョブを止めるときや、agent の shell の時間切れ（`timeout` など）でコマンドを止めるときに送られる。依頼は依頼者の「バグチケは全部進めて」。

Ctrl-C（SIGINT）で止めたときの同じ件は GitHub issue 255 で直した（後始末を最後まで走らせ、後始末の最中の SIGINT は保留する）。12/17 に、それが入った main be7f56d8 で SIGTERM の場面を再現した（手順と結果は `progress.md` の `ac-check` の行）。

## 範囲の外

- SIGKILL（受け取った側が後始末をできない）。
- プロセスグループではなく、一番上のプロセスだけに SIGTERM を送る場面（`scripts/test-all.sh` の下の試験は止まらずに最後まで回り、自分で後始末する）。
- GitHub issue 258（製品の全体試験の時間切れ）。
