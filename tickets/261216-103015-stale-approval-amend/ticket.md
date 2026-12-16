---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱い、返事を承認として反映しない（GitHub issue 231）"
created_at: "2026-12-16T10:30:15Z"
started_at: 2026-12-16T10:42:01Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う

GitHub issue 231（本文は監督が書いたもので、依頼者の言葉ではない）: 完了承認の依頼を `pdh.py request open` で開いたあと、依頼を開いた commit に製品の変更を `git commit --amend` でまとめてから依頼を閉じると、PDH はその依頼を古いものとして扱わない見込み、と書かれている（issue は「確かめていない」と書く）。GitHub issue 204 の直し（main の 5fb62a94）は、開いた commit を件名（`依頼 Qn を開く:`）で探し、その commit からの変更で依頼が古いかを決める。amend した commit も同じ件名を持つので、amend でまとめた変更は数えられない。依頼者が見ていない製品の変更を含む版で完了承認が記録されうる（Brief の許せない失敗「承認していない版で閉じられる」）。

初回合意の依頼の同じ形は GitHub issue 222 のチケット（main の eb7c2215）で、開いた commit の親から比べることで直してある。このチケットは、同じ起点を完了承認の依頼にも当てる。`request open` の commit は `requests.md` と `progress.md` だけを入れる（`scripts/pdh_request.py` の `committed` が `git commit --only` で2つを渡す）ので、起点を親にしても、amend でまとめた変更のほかは今と同じに数える。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
