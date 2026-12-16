---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了の承認のあとにベースを取り込んでも、このチケットの変更が承認した版と同じで、取り込んだ版で記録がそろえば、承認を引き継いで人に頼み直させない（GitHub issue 237）"
created_at: "2026-12-16T13:52:07Z"
started_at: 2026-12-16T14:07:35Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ

GitHub issue 237（本文は監督が書いたもので、依頼者の言葉ではない）: 完了の承認を待つあいだにほかのチケットが閉じてベースのブランチが進むと、PM は close の前にベースを取り込む。取り込むと候補版の SHA が変わるので、PDH は `approval` の行を「別の版への承認」として古いものと扱い、人に完了の承認を頼み直させる。このチケット自身の変更が承認した版と同じで、取り込んだ版で AC の試験と全体試験が通っていても同じ。12/16 に PDH 配布元で7件以上がこの頼み直しをした。

監督によると、これはバグではなく、依頼者が 12/16 に自分で選んだ変更（「5C」: 試験は取り込んだ版で回し直すが、このチケット自身の変更が承認した版と同じなら承認を引き継ぐ）。取り込みのあとに AC ごとの証拠・counterexample・coverage・全体試験を取り直す今の決まり（scripts/README.md の取り込みの節、12/08 の合意）は変えない。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
