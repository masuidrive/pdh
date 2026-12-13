---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh.py status・next・request open は verify-checklist.sh と verify-coverage.sh を ready と二重に起こさない（GitHub issue 206）"
created_at: "2026-12-13T06:07:22Z"
started_at: 2026-12-13T14:27:24Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh.py status・next・request open は verify-checklist.sh と verify-coverage.sh を ready と二重に起こさない

[完了条件](scope.md)

## 背景

GitHub issue 206。`pdh.py status`（`next`・`request open` も同じ処理を通る）は、PDH-verify-behavior の番で `scripts/pdh_status.py` の `run_check` が `verify-checklist.sh` と `verify-coverage.sh` を起こし、止まればその番の理由を返す。通ると PDH-check-readiness の番で `run_ready` が同じ process の中で `pdh.ready(quiet=True)` を呼び、`ready` が `pdh/checks/` の検査のスクリプトを（閉じたほかのチケットの検査を除いて）すべて起こす。その中に同じ2本が入っており、同じ版に同じ検査を2回回している。

issue の本文の「status 1回あたり約 0.3 秒」は GitHub issue 203 の直しの前の値。12/13 に今の main（2e511b3e）で測り直した結果は `progress.md` にある。

## 依頼者が決めたこと

- 12/12: 起票を決め、「GitHub issue 203 のチケットが閉じたあと、status の時間を測り直すときに見直す」と決めた。issue 203 は 12/13 に閉じ（main の squash ccafb95a）、監督が着手を決めた。
- 依頼者の大きな目標（そのまま）:「pdhをsimpleにすることです。性能をおとさずに。」
- 依頼者の決まり（そのまま）:「coding botは触らなくていい」。`github-bot/` は変えない。
