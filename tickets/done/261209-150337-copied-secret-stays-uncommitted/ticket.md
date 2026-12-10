---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "worktree_copy_files で写した、Git が無視していないファイルを、PDH は名指しで止め、commit を勧めない（GitHub issue 196）"
created_at: "2026-12-09T15:03:37Z"
started_at: 2026-12-09T16:15:00Z # Do not modify manually
closed_at: 2026-12-10T14:19:28Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# worktree_copy_files で写した、Git が無視していないファイルを、PDH は名指しで止め、commit を勧めない

GitHub issue 196: 製品が `.ticket-config.yaml` の `worktree_copy_files` に、Git が無視していない秘密のファイル（例: `.env.local`）を載せると、`./ticket.sh start` はそのファイルを worktree に写す。PDH の検査（`pdh.py ready` など）は、そのファイルを commit していないファイルとして `uncommitted paths must be committed before validation` で止め、commit を勧める。案内のとおりに commit すると、秘密が repo の記録に入る（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。PDH の導入は `.env` と `CLAUDE.local.md` だけを `.gitignore` に足し、ほかの名前と導入のあとに足した名前は確かめない。12/09 に依頼者が会話で Q693=1（Brief の許せない失敗に触れる4件を並行して始める）と答えて、このチケットを始めると決めた。直し方は合意で決める。

[完了条件](scope.md)
