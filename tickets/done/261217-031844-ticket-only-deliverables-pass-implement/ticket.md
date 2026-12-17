---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "成果物が tickets/ の下だけのチケット（調べ物・監査）は、実装のあと PDH-implement-change から先へ進めない（GitHub issue 247）"
created_at: "2026-12-17T03:18:44Z"
started_at: 2026-12-17T03:35:13Z # Do not modify manually
closed_at: 2026-12-17T04:38:15Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（12/17 に確かめた）

- 決まりの監査のチケット（`tickets/261216-160931-rule-reason-audit`）は、AC が「`tickets/` の外を変えない」で、成果物（`audit.tsv`・`report.md`）とチケットの試験をチケットのディレクトリに commit した。その worktree で `pdh.py status` は `step=PDH-implement-change` と「初回合意 e73e29ae… からの製品の差分」を返し続ける。
- 判定は `scripts/pdh_status.py` の PDH-implement-change で、`pdh.product_paths`（`scripts/pdh.py`）が返す製品の差分が空なら止める。`product_paths` は `tickets/` と `work/` の下を数えない。同じ関数が、差分の読み手が今の版を読んだか（`scripts/pdh_next.py` の `diff_turn`、`scripts/pdh.py` の diff-review の照合）にも使われる。
- 読み手に渡す資料の差分（`scripts/pdh_next.py` の `diff_section`）は、チケットの記録の9つを除くだけなので、`audit.tsv`・`report.md`・チケットの試験は今も入る（監査のチケットの版で `diff_section` を呼んで確かめた）。
- 閉じた 103 件のチケットのうち、記録の9つ・`ticket.md`・`tests/` の外のファイルを持つのは1件（`261210-080631-gate-keeps-representatives` の `gate-moves.tsv`・`gate-times.tsv`）で、そのチケットは製品も変えている。

## Brief の範囲（AC を作る前に確かめた）

Brief は「依頼すると、作る範囲と完了の条件（AC）を示されるので、それに答える。…戻ってきたときには、AC ごとに何を確かめたかと、どの版かがそろっていて、それを見て完了を決める。」と書き、依頼の中身を製品のコードの変更に限っていない。困り事の「作るものがずれる。AC が抜けたまま作り、意図と違うものを作り、確かめていないのに「できました」と言う。」は、表や報告を作らせる依頼にも当たる。「コードの変更ごとに、なぜ変えたかが…残り」は結果の1つで、範囲を限る文ではない。一方、使う人は「coding agent に自分の製品を作らせる人」で、調べ物や監査を製品づくりの一部と読むかは文面から1つに決まらない。そのため、Brief を変えない案と1行足す案を合意の依頼に並べ、依頼者に選んでもらう。
