---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の NextTest のチケットの worktree で worker を起こす試験が途中で落ちても、後始末はその worker を偽の CLI を消す前に止める（GitHub issue 210）"
created_at: "2026-12-13T17:20:45Z"
started_at: 2026-12-13T17:28:13Z # Do not modify manually
closed_at: 2026-12-13T17:54:43Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の NextTest のチケットの worktree で worker を起こす試験が途中で落ちても、後始末はその worker を偽の CLI を消す前に止める

GitHub issue 210（本文は監督が書いたもので、依頼者の言葉ではない）: gate の試験 `tests/gate/test_pdh_status.py` の `NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` が途中で落ちると、試験が起こした worker（`implement-1` か `review-1`）が終わる前に試験が終わり、試験用の偽の `claude`・`codex` を置いた一時ディレクトリが消える。その worker が残っていると、PATH の次にある本物の `claude` か `codex` を、権限の確認を飛ばす引数付きで起こすことがある。issue の「いつ見直すか」は「この試験が落ちて本物が起きたことが1回でも記録されたら。または `NextTest` の後始末を変えるときに」。

12/14、`NextTest` の後始末を変えた GitHub issue 211 のチケット（`tickets/done/261213-162159-gate-cleanup-zombie-group`）が閉じて「いつ見直すか」に当たったので、監督が着手を決めた（監督の決まり「見直しの時期が来た issue は監督が始めるかを決める」。依頼者の答えではない）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、直す形はコードを減らすものを優先する。GitHub issue 208・211 の AC（後始末が `child-pid.txt` によらず supervisor とその process group を止め、`PermissionError` で止まらない）は壊さない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
