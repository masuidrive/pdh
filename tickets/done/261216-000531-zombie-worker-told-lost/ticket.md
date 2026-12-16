---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "--init なしのコンテナで kill された worker を、worker wait が RUNNING でなく LOST と言う（GitHub issue 205）"
created_at: "2026-12-16T00:05:31Z"
started_at: 2026-12-16T00:51:29Z # Do not modify manually
closed_at: 2026-12-16T03:52:03Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# --init なしのコンテナで kill された worker を LOST と言う（GitHub issue 205）

依頼者の依頼は「バグチケは全部進めて」（監督から受け取った）。このチケットは GitHub issue 205 を直す。

## 起きること

PID 1 が終わった子の process を回収しないコンテナ（`docker run` を `--init` なしで起こしたものなど）で worker が kill されると、worker の supervisor は zombie として残る。`kill -0` は zombie にも成功するので、`pdh.py worker wait` は終了コードを残さずに消えた worker を LOST と言わず、RUNNING と言い続ける。PM はもう動いていない worker を待ち続け、コンテナで全体試験を回すと gate の `test_pdh_worker.WorkerTest.test_running_killed_and_lost_workers_are_told_apart` が落ちる。

## 今の main で確かめたこと（12/16）

- ubuntu 24.04 のコンテナ（root でない利用者、`--init` なし）で、main 0bf201be の gate の `test_pdh_worker` を回すと、20件のうち上の1件だけが「RUNNING のまま 10 秒」で落ちる。`--init` を付けると通る。
- 同じコンテナで、PID 1 の子になった process を SIGKILL すると、`/proc/<pid>/stat` の状態は `Z`（親は 1）になり、`kill -0` は成功する。root でない利用者でも `/proc/<pid>/stat` を読める。

依頼に付いた決まり（監督から受け取った）:

- 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。
- `pdh/`（この repo に入れた写し）はこのチケットで直さない。

[完了条件](scope.md)
