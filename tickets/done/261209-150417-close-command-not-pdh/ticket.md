---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "製品の .ticket-config.yaml の pre_close_command が PDH の1行でないと、close は PDH の検査を通らずに squash し、PDH は知らせない（GitHub issue 194）"
created_at: "2026-12-09T15:04:17Z"
started_at: 2026-12-09T16:15:25Z # Do not modify manually
closed_at: 2026-12-10T03:02:38Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 製品の .ticket-config.yaml の pre_close_command が PDH の1行でないと、close は PDH の検査を通らずに squash し、PDH は知らせない

GitHub issue 194: 製品の `.ticket-config.yaml` から `pre_close_command` の行を消すか別のコマンドに書き換えると（チケットの枝の commit で変えた場合も）、feature ブランチでの `./ticket.sh close` は PDH の close の前の検査（`ready`）を通らずに squash merge する。`pdh.py status`・`next` はこの行を見ないので、PM にも依頼者にも知らせが出ない。あとのチケットの全体試験の前に回る検査（`checks/closed-with-acceptance.sh`）は、閉じたチケットに `suite-pass` があるかだけを見る。

12/09 に依頼者が会話で Q693=1（Brief の許せない失敗に触れる4件を並行して始める）と答えて、このチケットを始めると決めた。直し方は合意で決める。`ticket.sh`（`integration/ticket.sh`）と `github-bot/` は変えない。

[完了条件](scope.md)
