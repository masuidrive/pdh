---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate の試験を Ctrl-C で途中で止めると、試験が起こした偽の読み手が手元に残る（GitHub issue 255）"
created_at: "2026-12-17T10:59:16Z"
started_at: 2026-12-17T11:30:35Z # Do not modify manually
closed_at: 2026-12-17T12:46:44Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（GitHub issue 255）

PDH を直す人が、配布元の shared gate の試験を手元で回している途中で Ctrl-C で止めると、試験が起こした偽の読み手（試験用の偽の `claude`）と、それを起こした `spawn-worker.sh` が止まらずに手元に残る。偽の読み手は、試験が後始末で止めるか印のファイルを置くまで終わらない作りになっている。依頼は依頼者の「バグチケは全部進めて」。

issue は「見込み」としていたので、12/17 に main 35501c6b で再現を確かめた（手順と結果は `progress.md` の `ac-check` の行）。

## 範囲の外

- GitHub issue 257（後始末の `stop_unended_workers` が、止めている最中に fork された子を残す）。後始末が走ったあとの件で、この issue は後始末そのものが走らない件。
- GitHub issue 258（製品の全体試験の時間切れで同じ止め方になる件）。
