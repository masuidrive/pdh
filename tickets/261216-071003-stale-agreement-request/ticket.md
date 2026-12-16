---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "初回合意の依頼を開いたあとに AC（scope.md）か Brief が変わったら、その依頼の返事を合意として扱わず、取り下げて聞き直す番を返す（GitHub issue 222）"
created_at: "2026-12-16T07:10:03Z"
started_at: 2026-12-16T07:39:23Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 初回合意の依頼を開いたあとに AC が変わったら、その依頼の返事を合意として扱わない

GitHub issue 222（本文は監督が書いたもので、依頼者の言葉ではない）: PM が AC への初回合意の依頼を `pdh.py request open` で開いたあとに、`scope.md` の AC の文と `progress.md` の `ac-check` の行を書き換えて commit し、そのあとで依頼を `request close` で「Q1=1 進める」と閉じると、`pdh.py status` は `waiting=agent next=write-record` を、`pdh.py next` は `reason=answered` を返し、`first-agreement` の行を書くよう案内する。依頼者が読んだのは書き換える前の AC なので、依頼者が読んでいない AC で初回合意が記録される（Brief の許せない失敗「合意していない AC で作られる」）。

完了承認の依頼の同じ形は GitHub issue 204 のチケット（main の 5fb62a94）で直してある。開いた commit（件名に `依頼 Qn を開く:` を含み、見出しを足した commit）からの変更で依頼を古いものと見なし、閉じた古い依頼の返事は反映せず、開いたままの古い依頼には `request cancel` を案内する。このチケットは、同じ仕組みを初回合意の依頼にも当てる。数えるファイルは、初回合意のあとに `check_tree` が合意した版と比べる2つ（`product-brief.md` とこのチケットの `scope.md`）にする。初回合意の依頼は `./ticket.sh start` の前に main で開くことが多く、待つあいだにほかのチケットの commit が main に入るので、完了承認と同じく「4つの記録以外のすべてのファイル」を数えると、関係のない commit で依頼が古くなる。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
