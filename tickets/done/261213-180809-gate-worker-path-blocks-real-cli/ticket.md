---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "SHELLOPTS を export した shell から gate の試験を回して途中で落ちても、後始末が worker の子まで止め、本物の claude・codex を起こさないようにする（GitHub issue 213）"
created_at: "2026-12-13T18:08:09Z"
started_at: 2026-12-13T18:39:47Z # Do not modify manually
closed_at: 2026-12-13T19:10:59Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# SHELLOPTS を export した shell から gate の試験を回して途中で落ちても、後始末が worker の子まで止め、本物の claude・codex を起こさないようにする

GitHub issue 213（本文は監督が書いたもので、依頼者の言葉ではない）: `SHELLOPTS` を環境に export した shell（`set -o pipefail; export SHELLOPTS` など）から gate の試験（`tests/gate/test_pdh_status.py` の `NextTest`、`tests/gate/test_pdh_worker.py` の `WorkerTest`）を直接回し、試験が worker の終わりを待つ前に落ちると、試験の後始末が worker の子を止められず、子が PATH の後ろにある本物の `claude`・`codex` を権限の確認なしで起こす。issue の「いつ見直すか」は「すぐ」（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」に触れる）。

12/14、監督が着手を決めた（依頼者の答えではない）。同じ類の直しが GitHub issue 208・211・210 で閉じている（どれも「試験が偽の CLI を置いた一時ディレクトリを消したあとに、残った process が PATH の後ろの本物の CLI を起こす」で、後始末の穴を1つずつ塞いだ）。監督の頼みにより、この issue を1件として塞ぐ形と、この類をまとめて閉じる形を比べ、Brief の許せない失敗を防ぐ力と足すコードの量で選んだ（progress.md。チケットの名前は最初に選んだ形のときに付けた）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」。GitHub issue 208・210・211 のチケットの試験は壊さない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
