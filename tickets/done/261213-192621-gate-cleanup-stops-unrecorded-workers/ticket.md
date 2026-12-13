---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の WorkerTest と NextTest の後始末は、記録に載らない worker も試験のディレクトリの pid.txt から見つけて止め、試験が途中で落ちても本物の claude・codex を起こさない（GitHub issue 214）"
created_at: "2026-12-13T19:26:21Z"
started_at: 2026-12-13T19:35:44Z # Do not modify manually
closed_at: 2026-12-13T20:34:19Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の WorkerTest と NextTest の後始末は、記録に載らない worker も試験のディレクトリの pid.txt から見つけて止め、試験が途中で落ちても本物の claude・codex を起こさない

GitHub issue 214（本文は監督が書いたもので、依頼者の言葉ではない）: gate の試験 `tests/gate/test_pdh_worker.py` の `WorkerTest.test_spawn_goes_on_with_a_given_conversation` が、起こした worker の終わりを待つ前に落ちると、試験の後始末がその worker を止めず、worker が PATH の後ろにある本物の `claude` か `codex` を権限の確認なしで起こす。issue の「いつ見直すか」は「すぐ」（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」に触れる）。

12/14、GitHub issue 213 のチケットの反例の読み手が見つけ、監督が起票して着手を決めた（依頼者の答えではない）。同じ類の直しが GitHub issue 208・211・210・213 で閉じている。監督の頼みにより、この試験だけを塞ぐ形と、「後始末が記録（`self.started`、`workers.json`）で worker を追う」形の穴をまとめて閉じる形を比べ、Brief の許せない失敗を防ぐ力と足すコードの量で選んだ（progress.md）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」。GitHub issue 208・210・211・213 のチケットの試験は壊さない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
