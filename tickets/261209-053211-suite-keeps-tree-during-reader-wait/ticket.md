---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験が走っているあいだに読み手を worker wait で受け取っても、作業ツリーの workers.json を書き換えない（GitHub issue 190）"
created_at: "2026-12-09T05:32:11Z"
started_at: 2026-12-09T07:30:41Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験が走っているあいだに読み手を受け取っても、作業ツリーを書き換えない

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 190（監督か PM が書いた issue の本文の要約。依頼者の言葉ではない）

- `pdh.py next` が反例の読み手・差分の読み手・全体試験を同じ回に起こすと、全体試験の最中に PM が `pdh.py worker wait` で読み手の終わりを受け取ることがある。そのたびに PDH はチケットの `workers.json`（作業ツリーの中）に終了コードと時刻を書く。
- 製品の `scripts/test-all.sh` が、試験の前と後で作業ツリー全体（未 commit の変更を含む）の tree を比べ、違えば失敗にしていると、試験が全部通っても失敗で終わる。導入先の製品で 12/09 に1回起き（14 段すべて通ったあとに rc 1、差は `workers.json` の3行だけ）、約 30 分の全体試験を回し直した。
- issue の本文の «案»（参考。依頼者の決定ではない）: 全体試験のあいだの `workers.json` への書き込みを worktree の Git ディレクトリに置いて後でまとめる／全体試験を専用の checkout で回す／製品の検査で `tickets/` を外すと INSTALL.md に書く。

### 依頼者が決めた向き

- 直し方の指定は無い（監督の依頼: 依頼者が決めた直し方は無い。issue の «案» は issue を書いた人の参考）。
- 依頼者の決まり: 「レビューは製品の範囲を広げない」「coding botは触らなくていい」。ステップや読み手や検査を減らさない。`github-bot/` は変えない。

### PM が解釈して足したこと

- 直し方の案を3つ比べ、合意の依頼で依頼者に選んでもらう。AC は推奨の案（PDH が全体試験のあいだは作業ツリーに書かず、読み手の終わり方を全体試験のあとに記録する）で書いた。
- 全体試験のあいだに PM が自分でチケットの記録を書くと（evidence.md・progress.md の編集、`pdh.py request` の操作、commit）、同じ製品の全体試験はやはり落ちる。変更の前からある制約で、issue の起きることではないので、AC に入れず known-limits に書く。

## 今回やらないこと

- 全体試験を専用の checkout で回すこと（案2を選ばれたときだけ AC を書き直す）。
- 全体試験のあいだに PM が自分で書くチケットの記録を止めること。
- `github-bot/` の変更。
