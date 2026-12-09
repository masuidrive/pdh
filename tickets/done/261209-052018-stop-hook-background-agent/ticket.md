---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、Claude Code が background で subagent を動かしているあいだは止めない（GitHub issue 191）"
created_at: "2026-12-09T05:20:18Z"
started_at: 2026-12-09T06:53:29Z # Do not modify manually
closed_at: 2026-12-09T09:38:30Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# Stop hook は、Claude Code が background で subagent を動かしているあいだは止めない

GitHub issue 191: PM が PDH の worker ではない手段（Claude Code の Agent）で作業を任せて終わりを待つあいだも、Stop hook が «まだ止まれません» を 3 回ずつ返す。

[完了条件](scope.md)
