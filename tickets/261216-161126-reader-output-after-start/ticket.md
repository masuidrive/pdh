---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "start の前のチケットで読み手が走っているうちに ./ticket.sh start しても、start のあと PDH が読み手の出力を読み、終わりを受け取れるようにする（GitHub issue 241）"
created_at: "2026-12-16T16:11:26Z"
started_at: 2026-12-16T16:19:42Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手が走っているうちに start しても、PDH が worker の出力を読める

GitHub issue 241（本文は監督が書いたもので、依頼者の言葉ではない）: start の前のチケットで `pdh.py next` が起こした AC の読み手（`ac-read`）が走っているうちに `./ticket.sh start` を打つと、PDH が start のあとに読み手の出力を見つけられなくなる見込み、と書かれていた。issue は試していない見込みだった。

12/16 に使い捨ての製品の repo と偽の claude で再現した（`progress.md`）。読み手の出力は元の checkout（ベースのブランチ）の `tickets/<名前>/tmp/workers/<読み手>/` に書かれ、Git が無視するので worktree には無い。`workers.json` はその場所を checkout からの相対パスで持ち、start のあとの PDH は worktree の中だけを探す。そのため `worker wait` は「出力ディレクトリが無い」で止まり、`status` は状態を確かめられないと言い、`next` は同じ仕事の読み手（`ac-read-2`）を起こし直す。読み手の checkout（`.tree`）も `git worktree list` に残る。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。

[完了条件](scope.md)
