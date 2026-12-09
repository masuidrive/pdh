---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験の途中で tickets/ の外の作業ツリーが変わったら、PDH は成功を記録せず失敗で終える（GitHub issue 193）"
created_at: "2026-12-09T09:41:54Z"
started_at: 2026-12-09T10:45:47Z # Do not modify manually
closed_at: 2026-12-09T12:57:20Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験の途中で tickets/ の外の作業ツリーが変わったら、PDH は成功を記録せず失敗で終える

GitHub issue 193: 全体試験（`scripts/test-all.sh`）の途中で `tickets/` の外の作業ツリーが変わっても、PDH は試験を始めた commit で通ったと記録する（suite-pass）。PDH が作業ツリーを見るのは試験を始める前の1回だけ。直し方の向きは、12/09 に依頼者が会話で Q682=1 と答えて決めた（試験の前と後の比較は PDH がする。試験の後に `tickets/` の外が変わっていたら suite-pass を書かず、理由を出して失敗で終える。試験の前から変更があるときは今と同じ。GitHub issue 190 で INSTALL.md に足した1文は「この検査は PDH がするので、製品の test-all.sh には書かなくてよい」に書き換える）。

[完了条件](scope.md)
