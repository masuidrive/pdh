---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、製品の checkout とその worktree の外で動いたコマンドが触ったチケットを、会話が触ったチケットに数えない（GitHub issue 183）"
created_at: "2026-12-09T00:53:29Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# Stop hook は、製品の外で触ったチケットを会話が触ったチケットに数えない

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 183（依頼者が起票した issue の本文の要約）

- Stop hook は、会話が触ったチケットを、会話の記録からチケットの名前だけで集め、コマンドがどの checkout で動いたかを見ない。製品を一時ディレクトリに clone し、その中で同じ名前のチケットに触っただけでも、製品のそのチケットを会話が触ったチケットと数える。
- 導入先の製品で、1か月続けた会話が、11-30 に clone の中で触ったチケット（製品では合意の前で止まっている、頼まれていないもの）のために、12-08 の関係の無い終了を7回止めた。hook の `next:` に従えば、PM は頼まれていないチケットの記録を書き換えるか、そのチケットについて人に聞いていた。
- issue の末尾の «案» には、依頼者が「参考です。直し方は PDH で決めてください」と書いている。案は2つ: (1) 製品の checkout とその worktree の外へ `cd` したコマンド（Codex では `workdir`）は触ったチケットに数えない。(2) この会話が `./ticket.sh close` を実行したら、それより前に触ったチケットを数えない。

### 依頼

- 12/09 の会話で依頼者が「183なおしてpush」と言った（push はこのチケットの外）。

## 関連

- GitHub issue 112（GitHub issue 116 で閉じた）: 会話で一度も触っていないチケットで止める誤り。この直しを壊さない。
