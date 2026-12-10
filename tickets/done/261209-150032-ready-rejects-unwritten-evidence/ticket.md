---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "ready は evidence.md の雛形の欄と、先頭に無い deferred: を証拠として通さない（GitHub issue 192）"
created_at: "2026-12-09T15:00:32Z"
started_at: 2026-12-09T16:14:46Z # Do not modify manually
closed_at: 2026-12-10T02:32:42Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# ready は evidence.md の雛形の欄と、先頭に無い deferred: を証拠として通さない

GitHub issue 192: `evidence.md` の AC の行の観察の欄が `pdh.py evidence-lines` の雛形のまま（`TODO: 観察を書く: …`）か、バッククォートで囲んだ `` `deferred:` `` で始まっていても、SHA の欄が今の版を覆っていれば、`ready`（`./ticket.sh close` の pre_close が呼ぶ）は通り、close できる。確かめていない AC があるまま完了と記録される（Brief の許せない失敗）。依頼者は 12/09 に会話で Q693=1（Brief の許せない失敗に触れる4件を並行して始める）と答えて、このチケットを始めると決めた。直し方は合意で決める。

[完了条件](scope.md)
