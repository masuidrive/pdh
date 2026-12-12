---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "ベースのブランチに全体試験を通していない変更があると、ready と close は枝とベースを合わせた版を squash せずに止まる（GitHub issue 199）"
created_at: "2026-12-12T10:16:33Z"
started_at: 2026-12-12T10:44:19Z # Do not modify manually
closed_at: 2026-12-12T15:02:51Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# ベースのブランチに全体試験を通していない変更があると、ready と close は枝とベースを合わせた版を squash せずに止まる

[完了条件](scope.md)

## 背景

GitHub issue 199。`./ticket.sh close` の前の `ready` は、全体試験を通した版（`suite-pass`）とチケットの枝の HEAD を照らし、ベースのブランチとはファイルがぶつかるかだけを見ている。全体試験のあとにベースのブランチが別のチケットの close で進んでも、ファイルがぶつからなければ close は止まらず、枝とベースを合わせた版が全体試験を通さないまま squash でベースに入る。12/10 に、続けて close した2つのチケット（GitHub issue 194 と 195）で起き、squash の版で gate の試験 310 件のうち 45 件が落ちた。
