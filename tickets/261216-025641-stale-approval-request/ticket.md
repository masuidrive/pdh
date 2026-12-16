---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わず、取り下げて開き直す番を返す（GitHub issue 204）"
created_at: "2026-12-16T02:56:41Z"
started_at: 2026-12-16T03:03:03Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わない

GitHub issue 204（本文は監督が書いたもので、依頼者の言葉ではない）: 完了承認の依頼を出したあと、依頼者が答える前に main が進むことがある。PM は main を取り込み、証拠と全体試験を取り直して依頼を出し直す。12/10 に PM は前の依頼を `pdh.py request close` で閉じ、本文に「取り下げ。承認ではない」と書いた。すると `pdh.py next` は閉じた依頼を人の返事と見なして `reason=answered` を返し、`approval` の行を書くよう求めた。案内のとおりに書けば、依頼者が答えていない依頼が承認として記録される（Brief の許せない失敗「承認していない版で閉じられる」）。

issue は「PDH には依頼を取り下げたと記録する形が無い」と書くが、`pdh.py request cancel` は 12/07 から有り（4a1e02ca）、SKILL の「質問と引き継ぎ」に「合意・承認を聞き直すときは取り下げ、新しい番号で開く」とある。取り下げで記録すれば、今の main でも人の番に戻る（progress.md の ac-check）。PDH の案内が足りないのは、承認の依頼を開いたあとに候補版が変わっても、`status` と `next` が「返事を待ち、受けたら `request close` で残す」と言い続ける所と、変わる前に開いた依頼の返事を、変わったあとの版の承認として記録させる所。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
