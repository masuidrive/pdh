---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "チケットの枝で製品のルートの ticket.sh を変えたら、status・next・ready が PDH の入れたパスの変更として止める（GitHub issue 198）"
created_at: "2026-12-16T03:20:10Z"
started_at: 2026-12-16T03:26:38Z # Do not modify manually
closed_at: 2026-12-16T09:29:33Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# チケットの枝で製品のルートの ticket.sh を変えたら止める

GitHub issue 198（本文は依頼者の側が書いたもの）: PDH を入れた製品で、チケットの枝の上で製品のルートの `ticket.sh` を書き換え、`pre_close_command` を呼ばないようにすると、`./ticket.sh close` は PDH の検査（`ready`）を通らずに squash する。PDH は、`pdh-update` で `ticket.sh` が写しに戻るまで気づかない。GitHub issue 195 で、PDH が入れたパス（`pdh/` の下、`.pdh-install.lock`、lock が挙げるファイル）をチケットの枝で変えると `status`・`next`・`ready` が止まるようにしたが、製品のルートの `ticket.sh` は lock の `files` に入っていない（`install.py` の `PRODUCT_ONLY_FILES`）ため、この道は止まらない。

今の main で再現した（progress.md の ac-check）。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。足すコードは AC に要る最小にする。

[完了条件](scope.md)
