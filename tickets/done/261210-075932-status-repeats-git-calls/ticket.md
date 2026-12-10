---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh.py status と next は、結果を変えずに git の呼び出しを減らし、AC の自動の試験の行の数で増やさない（GitHub issue 201）"
created_at: "2026-12-10T07:59:32Z"
started_at: 2026-12-10T10:00:50Z # Do not modify manually
closed_at: 2026-12-10T16:41:07Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh.py status と next は、結果を変えずに git の呼び出しを減らし、AC の自動の試験の行の数で増やさない

GitHub issue 201（本文は監督が書いたもので、依頼者の言葉ではない）: `pdh.py status` の1回に約5秒かかり、git のプロセスを約450回起こす。PM は1つのチケットで `status` と `next` を何十回も打ち、gate の試験も1件ごとに `status` や `next` を何度も呼ぶので、その時間がそのまま積もる。

依頼者は 12/10 に会話で Q741=1 と答えて起票を決め、続けて「着手して」と言った。直す方向（監督が渡した依頼者の決めた向き）: まず閉じたチケットの数を変えて `status` の時間と git の呼び出しの数を測り、比例しているか、どの検査が呼んでいるかを確かめる。直すなら、`status`・`next`・`ready` が返す結果（止まる場面、出す文、記録）を変えずに git の呼び出しを減らす。結果が変わる案は依頼者に聞く。

[完了条件](scope.md)
