---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "依頼のタグを request の action 属性（open・update・close・cancel）の1つの形にし、update と cancel を記録できるようにする（GitHub issue 140）"
created_at: "2026-12-07T14:35:47Z"
started_at: 2026-12-07T14:52:34Z # Do not modify manually
closed_at: 2026-12-07T15:53:58Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 依頼のタグを `<request action="open|update|close|cancel">` の1つの形にする

[完了条件](scope.md)

## 解決したいこと（GitHub #140）

依頼者の言葉（2026-12-07）:「今は `<request id="q...">` のタグと `<request-close id="..."/>` タグを使ってるけど、`<request action="open">` の方がいいかな。action=update, close, cancel にして。」

- 依頼のタグを1つの形にし、`action` で何をしたかを表す。`close` は返事を受けて閉じたとき、`cancel` は返事が要らなくなって取り下げたとき、`update` は出した依頼の中身を変えたとき。
- 今は返事を受けたときも要らなくなったときも `pdh.py request close` を使い、出した依頼の中身を変えるコマンドとタグは無い。

## 今のコードで分かったこと（main 8c30a87）

- `scripts/pdh_request.py`: サブコマンドは `open`・`close`・`show` だけ。`open` は `<request id="Q1">`（`action` なし）、`close` は `<request-close id="Q1">` を返す。`requests.md` の見出しは `## Qn open` と `## Qn closed` の2つ。
- 取り下げのつもりで `close` すると、人の返事として読まれる。初回合意を聞く番に開いた依頼を「AC を直して聞き直すので要らなくなった」で `close` すると、`status` は `waiting=agent` で「人の返事（…要らなくなった）を記録に反映していない。合意なら first-agreement を記録」と返す（使い捨ての clone で再現）。`scripts/pdh_status.py` の `human_turn` と `reread_limit` が `state == "closed"` を返事に数えるため。読み直しの上限で開いた依頼を「不要」で閉じても、もう1回読ませる許可に数えられる。
- Stop hook（`scripts/pdh-stop-hook.py`）は `<request …>…</request>` を属性によらず返事待ちに数えるので、タグだけを変えると `action="close"`・`action="cancel"` も返事待ちと読む。記録の見出しは `open` と `closed` しか読まない。
- GitHub の bot は `<request>` を読むコードを持たず、Issue のコメントを `<request>` で囲まない決まり（`github-bot/_pdh.md`）で、Stop hook を切って動く。
