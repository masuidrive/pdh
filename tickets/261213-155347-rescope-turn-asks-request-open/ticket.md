---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "読み手が rescope と判定したときに戻る先を言う status と next の文は、AC の変え方を選んでもらう依頼を pdh.py request open で開くよう案内する（GitHub issue 207）"
created_at: "2026-12-13T15:53:47Z"
started_at: 2026-12-13T15:58:57Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手が rescope と判定したときに戻る先を言う status と next の文は、AC の変え方を選んでもらう依頼を pdh.py request open で開くよう案内する

GitHub issue 207（本文は監督が書いたもので、依頼者の言葉ではない）: 反例の読み手か差分の読み手が `rescope`（AC の文を変える必要がある）と判定すると、`pdh.py status`・`pdh.py next` は agent の番を返し、`rescope` は PDH-agree-scope に戻るとだけ言う。AC の変え方を人に選んでもらう依頼を `pdh.py request open` で開くようには案内しない。USAGE.md の「実装中にACを見直すとき」の順では、AC を変える前に人に聞くので、実際に問いを開くのはこの番になる。案内のとおりに動く PM は問いを会話に直接書くことがあり、そうなると問いと返事が `requests.md` に残らない。GitHub issue 187（再合意を求める番に同じ案内が無い。12/13 に閉じた）と同じ形で、この番は issue 187 の番より前に来る。

依頼者は 12/12 に起票を決め、「GitHub issue 187 のチケットが閉じたときに見直す」とした。issue 187 は 12/13 に閉じ、監督が着手を決めた（監督の決まり「見直しの時期が来た issue は、監督が始めるかを決める」。依頼者の答えではない）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
