---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、製品の checkout とその worktree の外で動いたコマンドが触ったチケットを、会話が触ったチケットに数えない（GitHub issue 183）"
created_at: "2026-12-09T00:53:29Z"
started_at: 2026-12-09T01:00:16Z # Do not modify manually
closed_at: 2026-12-09T02:49:55Z # Do not modify manually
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

## AC のほかにすること

- `docs/known-limits.md` に、次の制約を今の行と同じ形で1行足す（AC の読み手 ac-read-1 が挙げた場面のうち、AC に入れなかったもの。今の版でも同じ動き）。依頼者が初回合意で issue の案の2つ目を AC に入れることを選んだら、この行は足さない。
  - Stop hook は、会話が製品の checkout かその worktree で前に触ったチケットを、会話が自分のチケットを `./ticket.sh close` で閉じたあとも、会話が触ったチケットに数える。見つけたチケットが2件以上で、触ったチケットが候補のうち1つだけなら、そのチケットを調べる / resume や compaction を重ねて長く続く会話で、前の作業で触って閉じずに残したチケットのために、関係の無い終了を3回まで止める。PM が `next:` に従うと、そのチケットの記録を書き換えるか、そのチケットについて人に聞く / 前の作業のチケットを閉じるか、新しい会話で始める / 閉じる前に製品で触ったチケットで止めた会話が1件報告されたら、`./ticket.sh close` より前に触ったチケットを数えない形（GitHub issue 183 の案の2つ目）を入れる / `scripts/pdh-stop-hook.py` の `session_tickets`・`chosen` / 見張り: `tests/test_stop_hook.py` の試験（名前は実装で決める）

## 範囲の外

- issue の案の2つ目（`./ticket.sh close` より前に触ったチケットを数えない）。上の known-limits の行にする。
- `github-bot/` は変えない。

## 関連

- GitHub issue 112（GitHub issue 116 で閉じた）: 会話で一度も触っていないチケットで止める誤り。この直しを壊さない。
