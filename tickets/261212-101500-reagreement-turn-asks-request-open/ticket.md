---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "再合意を求める番の status と next は、needs で依頼を pdh.py request open で開くよう案内する（GitHub issue 187）"
created_at: "2026-12-12T10:15:00Z"
started_at: 2026-12-12T10:44:28Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 再合意を求める番の status と next は、needs で依頼を pdh.py request open で開くよう案内する

GitHub issue 187（本文は監督が書いたもので、依頼者の言葉ではない）: PM が合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返す。そのとき `needs:` には、依頼の書き方（依頼者がすでに決めた向きと PM の解釈を分ける）の行だけが出て、依頼を `pdh.py request open --file <質問のファイル>` で開いて番号を取る行は出ない。初回合意を聞く番には、この行がある。案内に従うだけでは、PM が再合意の問いを `request open` を通さずに会話へ直接書き、依頼と返事が `requests.md` に残らないことがある。

依頼者は 12/12 に会話で Q800=1 と答えて、GitHub issue 199・203・185・187 を並行して進めると決めた（監督が渡した依頼者の答え）。issue の「いつ見直すか」のうち、返事の記録の issue（GitHub issue 174・176）のチケットが閉じる条件は 12/09 に来ている。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果
