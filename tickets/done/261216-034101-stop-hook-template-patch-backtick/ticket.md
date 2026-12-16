---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、実際の改行で書いたテンプレート文字列の apply_patch で *** End Patch の直後が ` のときも、patch の本文を伏せて読む（GitHub issue 217）"
created_at: "2026-12-16T03:41:01Z"
started_at: 2026-12-16T03:48:13Z # Do not modify manually
closed_at: 2026-12-16T08:36:39Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# Stop hook は、`*** End Patch` の直後が `` ` `` のテンプレート文字列の apply_patch の本文を伏せて読む

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 217（依頼者が起票した issue の本文の要約）

- Codex の exec の道具に、JavaScript のテンプレート文字列（`` ` `` で囲み、改行は実際の改行で書いたもの）で apply_patch を渡し、`*** End Patch` の直後に閉じの `` ` `` が来るとき、`scripts/pdh-stop-hook.py` は patch の本文を伏せずにコマンドとして読む。`SHELL_DOCUMENT` の終わりの先読みが `` ` `` を許していないため。
- 本文にある `pdh.py … --ticket-dir tickets/<名前>`・`./ticket.sh start <名前>`・`./ticket.sh close` の文は、会話がそのチケットを指定した・閉じたと数えられ、関係の無い run の終了を止めることがある。本来は、shell の道具に実際の改行で渡した patch と同じく本文を伏せる。
- GitHub issue 189 のチケット（main の d8668014）で見つけた。そのチケットは改行を `\n` の2文字で書いた形だけを直した。
- 1回の損失: Stop hook が関係の無い終了を1回止め、PM か利用者が理由を読んで続ける手間。

### 依頼

- 依頼者の言葉:「バグチケは全部進めて」（監督から受け取った）。issue に書かれたバグを直す。
- 依頼に付いた決まり（監督から受け取った）: 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。GitHub issue 218（同じファイルの別件）はこのチケットでは扱わない。

## 今の main で確かめたこと

- 今の main（f30bf4f の時点の配布元、`scripts/pdh-stop-hook.py` は d8668014 のまま）で、issue の書いた再現が起きる。`CheckoutScopeTest` を継いだ使い捨ての試験で、本物の hook を記録に当てた（`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外した）。
  - exec の道具に `` `*** Begin Patch\n…\n*** End Patch` ``（改行は実際の改行、`*** End Patch` の直後が `` ` ``）で渡した patch の本文に `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<X>`、`./ticket.sh start <X>`、`git status; cd <X の worktree> && python3 pdh/scripts/pdh.py next` があると、hook は X を調べて関係の無い終了を止めた（同じ patch を shell の道具に渡すと通す）。本文に `./ticket.sh close` があると、会話がチケットを閉じたと数えて通した（shell の道具では「どのチケットの作業か決められません」で止める）。
  - 本文に `cd <製品の外>` の文があると、そのあとの相対パスの書き先 `tickets/<X>/progress.md` を製品の外と数え、hook は X を調べずに通した（shell の道具では X で止める）。
  - `*** End Patch` のあとに改行を置いて `` ` `` で閉じた形は、どの場面も shell の道具と同じに判断した。
  - 本文の書き先のパス（`*** Update File:`）は、この形でも今の版で書き先どおりに数える（相対パス、製品・worktree・製品の外の絶対パス）。
- 利用者の手元の本物の Codex CLI の記録（12/16 まで）で、exec の道具の入力にある実際の改行の patch 471 件のうち、`*** End Patch` の直後が `` ` `` のものが 343 件。そのうち本文に `pdh.py` か `ticket.sh` の文があるものが 54 件、`--ticket-dir` か `ticket.sh start`・`ticket.sh close` の文があるものが 9 件（誤判定になったかは数えていない）。
