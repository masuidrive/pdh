---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AC か合意の行がある done のチケットを base で close --no-merge しても、後のチケットの全体試験と close を、直せない案内で止めない（GitHub issue 188）"
created_at: "2026-12-16T00:07:44Z"
started_at: 2026-12-16T00:57:28Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# base で閉じた、AC か合意の行がある done のチケットで、後のチケットが止まること（GitHub issue 188）

依頼者の言葉は「バグチケは全部進めて」。監督がこの issue をこのチケットに割り当てた。

## issue に書かれていること（監督が起票したもの）

- 起きること: AC の行（`scope.md` の `- ` で始まる行）か `first-agreement` の行があるチケットを、base branch の上で `./ticket.sh close --no-merge <名前>` で `tickets/done/` に入れると、そのあと start したすべてのチケットで、`pdh.py next` は全体試験を起こさず `needs:` に `tickets/done/<名前>: suite-pass がありません。./ticket.sh reopen <名前> で戻し、…` を出す。`./ticket.sh close` の `ready` も同じ理由で止まる。案内の `./ticket.sh reopen` は、base branch の上でも、ほかのチケットの worktree でも断られる。
- 本来は: 案内どおりに打てば直せるか、後のチケットが止まらないはず（GitHub issue 178 と同じ起点）。
- 頻度: 手順に無い操作（start せずに、または `ready` を通さずに、base で `close --no-merge`）をしたときだけ。AC か合意の行があるチケットでは未観察。似た発生は 12/09 の1回（GitHub issue 178。AC も合意の行も無いチケット）。
- 1回の損失: 後のすべてのチケットが、記録が直るまで全体試験と close に進めない。作業中のチケットの PM はほかのチケットの記録を直す立場になく、直し方は案内に無い。
- コメント（12/10）: `suite-pass` の無い閉じたチケットに `reopen` を案内するが、ticket.sh の reopen はベースのブランチの上では断るので、案内どおりには直せない。

## 今の main で確かめたこと（main 0bf201be の gate の試験と同じ配置の使い捨ての repo）

- AC の行だけがあるチケットと、合意の行だけがあるチケットを、start せずに base で `./ticket.sh close --no-merge` で閉じると、`pdh/checks/closed-with-acceptance.sh` は2件とも `suite-pass がありません。./ticket.sh reopen <名前> で戻し、…` を出して exit 1 で終わる。そのあと start したチケットの worktree でも同じ。
- `./ticket.sh reopen --dry-run <名前>` は、base の上では「Refusing to reopen on the base branch」（base に届いたチケットは戻さず、続きは新しいチケットにする）、後のチケットの worktree では「Not on the ticket's branch」で断る。後者が案内する `git checkout features/<名前>` の枝は、start していないので無い。
- 上流の ticket.sh の help: base の上の `close --no-merge` は gate を回さない（merge が済んだあとなので、止めても誰にも打てる手が無い）。reopen はチケットの枝の上だけで動き、base の上では断る。
- この検査は、`pdh.py next` が全体試験を起こす前の検査（`scripts/pdh_next.py` の `ticket_validation("test")` → `scripts/pdh.py` の `run_ticket_checks`）と、`ready` で回る。`status` の `ready` だけはこの検査を外す（`PRODUCT_WIDE`）。
- feature の枝の上の close は必ず `pre_close_command`（`ready`）を回し、`ready` は自分のチケットの `suite-pass` を求める。このため `suite-pass` の無い done のチケットができるのは、base の上の close だけ。

## この issue の範囲（監督から受けたもの）

- 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず、報告に書く。
- ticket.sh 自体（`integration/ticket.sh`）の動きは変えない（AGENTS.md）。
- `pdh/`（この repo に入れた写し）はこのチケットで直さない。

[完了条件](scope.md)
