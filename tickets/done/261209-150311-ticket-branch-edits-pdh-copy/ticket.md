---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "チケットの枝で PDH が入れたファイル（pdh/ の写しなど）を変えたら、status・next・ready は止まる（GitHub issue 195）"
created_at: "2026-12-09T15:03:11Z"
started_at: 2026-12-09T16:15:05Z # Do not modify manually
closed_at: 2026-12-10T03:33:15Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# チケットの枝で PDH が入れたファイルを変えたら、status・next・ready は止まる

GitHub issue 195（本文は監督が書いたもので、依頼者の言葉ではない）: チケットの枝で、製品に入れた `pdh/` の写し（検査のスクリプトや `pdh.py`）を書き換えたり消したりすると、PDH はその版の `pdh/` で検査を回す。`pdh/` の下の変更は PDH の更新として扱われるので、差分の読み手にも渡らない。そのため、検査が緩んだ版でも ready が通り、読み手も気づかない。

依頼者は 12/09 に会話で Q693=1（Brief の許せない失敗に触れる4件を並行して始める）と答えて、このチケットを始めると決めた。直し方は合意の依頼で依頼者が選ぶ。

[完了条件](scope.md)
