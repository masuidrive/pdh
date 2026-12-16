---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh.py status・next・request open は verify-checklist.sh と verify-coverage.sh を ready と二重に起こさない（GitHub issue 206）"
created_at: "2026-12-13T06:07:22Z"
started_at: 2026-12-13T14:27:24Z # Do not modify manually
closed_at: 2026-12-13T15:46:18Z # Do not modify manually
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

## 結果

- `status`・`next`・`request open` が呼ぶ quiet の `ready`（`scripts/pdh.py` の `run_ticket_checks`）は、`inspect` が検査した HEAD と lock の中で読んだ HEAD が同じで、lock を待たずに取れたときだけ、`verify-checklist.sh` と（coverage が要るときの）`verify-coverage.sh` を飛ばす。close の `ready` は今までどおり4本すべてを回す。`request open` の lock の取り方を `pdh.validation_lock` にまとめ、`scripts/` は差し引き 6 行減った。
- gate の fixture の close の番で `status` 1回が 1.801 秒から 1.353 秒、git の process が 155 から 114（12/14、main d5b15366 を取り込んだ版）。
- 合意の依頼では、lock の外で検査する窓を「0.5〜1 秒ほど」と説明したが、lock を待つあいだも窓になることを反例の読み手と PM が見つけ、このチケットで直した（HEAD が違うか lock を待ったら2本も回す）。
- 完了の承認は Q882=1（記録の Q3）で、監督の Claude が依頼者に代わって選んだ（progress.md の approval の行）。
