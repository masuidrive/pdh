---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH から GitHub coding-bot 固有の部分（github-bot/、bot 用の tools と試験、承認の pr-merge の特例、文書の bot の記述）を削り、文書の agent が PDH の中の PM・worker・読み手を指すと明記する（GitHub issue 216）"
created_at: "2026-12-15T05:45:37Z"
started_at: 2026-12-15T08:07:07Z # Do not modify manually
closed_at: 2026-12-15T08:47:49Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# PDH から GitHub coding-bot 固有の部分を削る

GitHub issue 216 は依頼者が自分で書いた issue（作者は依頼者）。12/15 に依頼者が「216に書いているので進めて」と指示した（監督から受け取った）。issue の本文と追記（6〜8）が依頼の全文。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」。

issue の背景（要約）: GitHub の Issue から実装を任せる役は PDH の外の製品が持つようになった。外の bot は PDH の進め方（`skills/pdh/SKILL.md`・`USAGE.md`）を runner の agent にそのまま使わせ、bot 固有の確かめと設定は自分で持つ。PDH の中に bot 固有の部分が残ると、文書の agent を外の bot と読む余地が残り、検査に特例（`approval | pr-merge` は版を照らさずに通る）が残り、使われない workflow・script・試験の保守が続く。

このチケットに限る決まり（監督から受け取った）: 依頼者の決まり「coding botは触らなくていい」は、このチケットでは当てはまらない（issue 216 は依頼者が `github-bot/` を消すよう頼んだもの）。`.ticket-config.yaml` の `github_bot` の節は製品と ticket.sh の設定なので触らない。root の `ticket.sh` と `pdh/`（入れ替えで入る写し）はこのチケットで直さない。`tickets/done` の過去の記録は直さない。

依頼者の答え（監督から受け取った）: 会話の Q960（記録の Q1）=2。人のいない環境で動かす説明は残し、`PDH_STOP_HOOK` を消す。issue の «移行の注意» の «PDH を入れた製品のうち `.github/coding-bot/` を使う製品が残っていないか» には「残っていない」と答えた。

[完了条件](scope.md)
