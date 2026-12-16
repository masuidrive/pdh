---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "start の前のチケットで next と worker wait が書いた workers.json を PDH が commit し、ほかのチケットの close を止めない（GitHub issue 233）"
created_at: "2026-12-16T10:43:55Z"
started_at: 2026-12-16T10:52:38Z # Do not modify manually
closed_at: 2026-12-16T11:52:05Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# start の前に next が起こした worker の workers.json を PDH が commit する

GitHub issue 233（本文は監督が書いたもので、依頼者の言葉ではない）: チケットを `./ticket.sh start` する前（`PDH-agree-scope`）に `pdh.py next` が AC の読み手などの worker を起こすと、`tickets/<名前>/workers.json` を main の作業ツリーに書き、commit しない。`worker wait` が終わりを受け取るときも書き換える。そのあいだ、同じ repo の別のチケットの `./ticket.sh close` は、上流の ticket.sh の「Main repo has uncommitted changes」で止まる。12/16 に PDH 配布元で4回起き、1回で最長25分止まった。

上流の `ticket.sh` は改変しない（AGENTS.md）。直しは `scripts/` の側で行う。`workers.json` はチケットの記録として commit するファイル（`scripts/README.md` の worker の記録の表）で、`pdh.py request` は同じ main の作業ツリーで `requests.md` と `progress.md` を `git commit --only` で自分で commit している。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。

[完了条件](scope.md)
