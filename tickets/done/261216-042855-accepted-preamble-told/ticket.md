---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "accepted の処置の欄で impact: の前に前置きの文があると、status と ready は impact: が欄の先頭に無いことと直し方を言う（GitHub issue 221）"
created_at: "2026-12-16T04:28:55Z"
started_at: 2026-12-16T04:35:13Z # Do not modify manually
closed_at: 2026-12-16T09:51:57Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# accepted の処置の欄の前置きの文を、欄の先頭に無いと言う

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 221（依頼者が起票した issue の本文の要約）

- PM が `evidence.md` の `## diff-review`（または `## counterexample`）に `accepted` の行を書き、処置の欄に `impact: … / workaround: … / revisit: …` を書く。その前に別の文（例「そのまま受け入れる。」）を置くと、`pdh.py status` は「accepted requires impact: … / workaround: … / revisit: …」と返して通さない。欄にその 3 つは書いてあるので、何を直せばよいのかがこの文からは分からない。
- 本来は、`deferred:` の誤りのときの「欄の先頭に無い」と同じく、欄の先頭から書く必要があることが分かる文になるはず。
- 頻度: `accepted` の処置の欄に前置きの文を書いたとき。12/16 に別の製品のチケットで1回（2 回目も直し方が分からず、PDH の文書を読んで分かった）。
- 1回の損失: PM が直し方を調べる数分と、余分な commit 1〜2 個。データは失わない。

### 依頼

- 依頼者の言葉:「バグチケは全部進めて」（監督から受け取った）。issue に書かれたバグを直す。
- 依頼に付いた決まり（監督から受け取った）: 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。issue が書いた製品の repo は読まず、再現は使い捨ての repo で行う。

## 今の main で確かめたこと

- 今の main（5b7f16c2 の時点の配布元）で、issue の書いた再現が起きる。`tools/test-shared-gate.sh` と同じ配置の使い捨ての repo で `tests/gate/test_pdh_status.py` の `Fixture` を継ぎ、`## counterexample` と `## diff-review` のそれぞれに `accepted` の行を書いて `pdh.py status` と `pdh.py ready` を打った。
  - 処置の欄が「そのまま受け入れる。impact: 履歴のみ / workaround: 再読込 / revisit: 再発時」のとき、`status` の `missing:` は「今の版を覆い、判定が通る `counterexample` の行（…evidence.md:4: accepted requires impact: … / workaround: … / revisit: …）」、`ready` は「pdh: …evidence.md:4: accepted requires impact: … / workaround: … / revisit: …」を返した（`diff-review` も同じ文）。
  - 前置きを ` / ` で区切った「受け入れる / impact: … / workaround: … / revisit: …」も同じ文を返した。
  - 前置きの無い「impact: 履歴のみ / workaround: 再読込 / revisit: 再発時」は通った。
  - 名前の順を変えた「revisit: … / workaround: … / impact: …」も同じ文を返した（この形は前置きの誤りではない）。
- 検査は `scripts/pdh.py` の `check_counterexample` の1か所で、`status`（`scripts/pdh_status.py` の `section_record`）と `ready` が同じ関数を呼ぶ。
