---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "並行して進めるチケットで、ベースのブランチとぶつかる版では完了承認を聞かず、別のチケットからベースのブランチ経由で入った変更をこのチケットの変更に数えない（GitHub issue 152・153）"
created_at: "2026-12-08T04:03:18Z"
started_at: 2026-12-08T04:24:07Z # Do not modify manually
closed_at: 2026-12-08T06:00:11Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 並行して進めるチケットで、ベースのブランチとぶつかる版では完了承認を聞かず、別のチケットからベースのブランチ経由で入った変更をこのチケットの変更に数えない

[完了条件](scope.md)

## 解決したいこと（GitHub #152・#153）

同じ repo で2つ以上のチケットを並行して進めるときの穴が2つある。依頼者は 12/08 に、この2つを1つのまとまりとして始めると決めた（会話の Q372=1）。

- GitHub #152: `pdh.py status` と `pdh.py ready` は、候補版がベースのブランチ（`./ticket.sh close` が squash merge する先。pdh 自身は main）とぶつかるかを調べない。先に閉じたチケットとファイルがぶつかる版で、あとのチケットの PM が完了承認を聞く。ぶつかりは、依頼者が「閉じてよい」と答えたあと、`./ticket.sh close` の merge で初めて分かる。そこから取り込み、証拠・読み手・全体試験を取り直し、同じ承認をもう一度聞くことになる。12/08 に pdh 自身で2回起き、2回とも監督が承認の前に `git merge-tree` で見つけて依頼を取り下げた。
- GitHub #153: 初回合意を記録してから `./ticket.sh start` するまでに、別のチケットの close（squash merge）がベースのブランチに入ると、start した worktree はその変更を含む。`pdh.py status` と `pdh.py next` は、初回合意の版からの差分にある別のチケットの変更を、このチケットの製品の変更として数える。実装の worker を起こす前に PDH-implement-change を飛ばして PDH-verify-behavior に進み、差分の読み手に渡す差分にも別のチケットの変更が入る。12/08 に GitHub #145 のチケットで1回起き、監督が初回合意の記録の SHA を、別のチケットの squash を含む版に書き換えて進めた。

依頼者は 12/08 に会話の Q370=1 で、機械で分かる確かめを `ready` に入れる向き（#152）を選んでいる。直す形のほかの所は決めていない。

## 今のコードで分かったこと

`progress.md` の `ac-check` の行と、このチケットの `tests/` の再現に書く。
