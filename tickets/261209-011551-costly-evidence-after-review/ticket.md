---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "高い確認の証拠を読み手と全体試験のあとに取れるようにし、tickets/ の下で製品でない差分では証拠を無効にしない（GitHub issue 182）"
created_at: "2026-12-09T01:15:51Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 高い確認の証拠を読み手と全体試験のあとに取れるようにし、製品でない差分で証拠を無効にしない

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 182（依頼者が起票した issue の本文の要約）

- 導入先の製品の1つのチケットで、AC に実 provider の API を呼ぶ確認（1回で13呼び出し、約0.5 USD）があった。verify のあと、verify で見つけた不具合の直し、反例の読み手の場面の直し、差分の読み手の指摘と close の前の CI で落ちた試験の直しのたびに取り直し、合わせて約1.5 USD かかった。3回目の承認を待つ間、約3時間20分止まった。上限を使い切ったあとは、差分の読み手が挙げた不具合を直さずに `accepted` にした（後で直した）。
- 全体試験でだけ走る製品の検査（全部の試験ファイルを読む検査）が、証拠の後まで見つからなかった。main では全体試験は証拠の後に読み手と同じ回で始まるが、証拠より後なので、証拠に高い確認が含まれると同じことが起きる。
- チケットの `demo/` の2ファイル（製品のコードも試験も読まない、PR の動画の台本）だけを変えた版で、`status` が証拠を «validated files differ» で無効にした。ほかのチケットのディレクトリも照合に入るので、base を取り込んでほかのチケットの記録だけが変わったときも、証拠は無効になる（issue ではコードを読んで分かったこと）。
- issue の末尾の «案» には、依頼者が「参考です。直し方は PDH で決めてください」と書いている。

### 依頼者が決めた向き（12/09 の会話の問い Q631 への答え「推奨」= Q631=1）

- 案A: `tickets/` の下を証拠の照合から外す。自分のチケットの `tests/` は今までどおり照合に入れる。失うもの: 製品のコードや試験が `tickets/` の下を読んでいると、変わったことに気づけない（PDH を入れた製品は `tickets/` を読まない前提）。
- 案B: 高い確認の証拠だけ、読み手と全体試験のあとに取れるようにする。`evidence.md` の行の観察の欄に `deferred:` と、かかる費用を書くと、その AC の証拠は後で取るものとして読み手と全体試験に進める。`deferred:` の行は、完了の承認の前（PDH-check-readiness）に本物の証拠に書き換えないと進めない。失うもの: 印が1つ増える。PM が安い確認にも `deferred:` を付けると証拠の検査が遅れる。
- 選ばなかった案C（証拠の行ごとに無効になる範囲を決める）は入れない。
- 依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」: 印は `deferred:` の1つだけにし、新しいステップや記録のファイルを足さない。

## AC のほかにすること

- `docs/known-limits.md` に、案A で受け入れる制約を今の行と同じ形で1行足す（製品のコードか通常の試験が `tickets/` の下を読んでいると、そこだけを変えた版で AC ごとの証拠を取り直さない）。

## 範囲の外

- 案C。
- 全体試験の記録 `suite-pass` と完了承認の照合（3つ目の AC のとおり変えない。PDH 自身の全体試験は `tools/check-links.py` で `tickets/` の下の Markdown を読む）。
- `github-bot/` は変えない。
