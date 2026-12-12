---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh.py status・next・request open は ready の検査を子の process で起こさず、自分の process の中で行う（GitHub issue 203）"
created_at: "2026-12-12T10:19:30Z"
started_at: 2026-12-12T10:44:24Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh.py status・next・request open は ready の検査を子の process で起こさず、自分の process の中で行う

[完了条件](scope.md)

## 背景

GitHub issue 203。`pdh.py status`・`next`・`request open` は、完了の承認の番の前に `ready` の検査をするとき、`scripts/pdh_status.py` の `run_ready` で `pdh.py ready` を子の process として起こしている。子に lock を渡すために環境変数（`_PDH_READY_LOCK_FD`）と `pass_fds` を使い、閉じたほかのチケットの検査を飛ばすことも環境変数（`PDH_STATUS_READY`）で伝え、止まった理由は子の標準エラーの最後の行から読む。

issue の本文は、12/10 に `status` の1回 1.23 秒のうち 0.76 秒（約6割）が子の `ready` だったと書き、同じ process の中で呼べば `status` の時間の約 25% が減る見込みとしていた。12/12 に今の main（0ec09752）で測り直した結果は `progress.md` にある。

## 依頼者が決めたこと

- 12/12 の Q800=1: GitHub issue 199・203・185・187 を並行して進める（199 を最初に閉じる）。
- 依頼者の大きな目標（そのまま）:「pdhをsimpleにすることです。性能をおとさずに。」
