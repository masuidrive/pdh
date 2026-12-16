---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱い、返事を承認として反映しない（GitHub issue 231）"
created_at: "2026-12-16T10:30:15Z"
started_at: 2026-12-16T10:42:01Z # Do not modify manually
closed_at: 2026-12-16T11:15:42Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う

GitHub issue 231（本文は監督が書いたもので、依頼者の言葉ではない）: 完了承認の依頼を `pdh.py request open` で開いたあと、依頼を開いた commit に製品の変更を `git commit --amend` でまとめてから依頼を閉じると、PDH はその依頼を古いものとして扱わない見込み、と書かれている（issue は「確かめていない」と書く）。GitHub issue 204 の直し（main の 5fb62a94）は、開いた commit を件名（`依頼 Qn を開く:`）で探し、その commit からの変更で依頼が古いかを決める。amend した commit も同じ件名を持つので、amend でまとめた変更は数えられない。依頼者が見ていない製品の変更を含む版で完了承認が記録されうる（Brief の許せない失敗「承認していない版で閉じられる」）。

初回合意の依頼の同じ形は GitHub issue 222 のチケット（main の eb7c2215）で、開いた commit の親から比べることで直してある。このチケットは、同じ起点を完了承認の依頼にも当てる。`request open` の commit は `requests.md` と `progress.md` だけを入れる（`scripts/pdh_request.py` の `committed` が `git commit --only` で2つを渡す）ので、起点を親にしても、amend でまとめた変更のほかは今と同じに数える。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

人宛ての完了承認の依頼（`requests.md` の見出しが `#approval`）も、初回合意の依頼と同じく、開いた commit の親から比べて古いかを決めるようにした。件名の `依頼 Qn を開く:` を残す `git commit --amend` で、開いた commit にこのチケットの4つの記録以外の変更をまとめても、別の commit で入れたときと同じく古い依頼として扱う。
- 閉じた古い依頼: 返事を承認として反映する番（`reason=answered`）を返さない。人の番（`waiting=human`。`status` は `asked: none` も返す）を返し、`needs:` で新しい依頼を開くよう言う。
- 開いたままの古い依頼: どのステップでも「返事を待つ／request close」を言わず、`needs:` で今の文面のまま `request cancel <番号>` を案内する。製品のファイルをまとめて PDH-verify-behavior に戻る番の1行目は、別の commit のときと同じ `waiting=agent`。
- 4つの記録だけを amend した場合、別の commit・作業ツリー・未追跡の変更、open の commit が断られたとき、初回合意の判定は今と同じ。`request open` の commit は requests.md と progress.md だけを入れるので、起点を親にして新たに数えるのは amend でまとめた変更だけになる。

- 製品の変更: `scripts/pdh_status.py`（`stale_request` で、開いた commit の親を起点にする処理を初回合意と完了承認で共通にした）、`scripts/README.md`（request の節の 166 行を、amend を数えるのが両方の依頼に当たると読めるようにした）。試験は `tests/gate/test_pdh_status.py` の `RequestTest` に3つ足した。`scripts/pdh_next.py` と `scripts/pdh_request.py` は変えていない。
- 確かめたこと: 今の main（8bd2577a）で issue の場面を再現した（known-limits の行を amend でまとめて閉じると `reason=answered`）。gate の関わる16の試験が候補版で通った。直す前の 8bd2577a の scripts では、足した2つの試験の subTest が計6件落ちた。ticket test は候補版で rc=0、8bd2577a では `reason=answered` で落ちた。差分の読み手は指摘なし（ok）。全体試験 suite-1（a55995f6）は通過した。
- 反例の読み手は、件名を書き換える amend（`--amend -m`）では開いた commit を件名で見つけられず、`reason=answered` のままになる場面を挙げた（PM も再現）。合意のとき範囲の外としていたが、AC の文が書き落としていたので、Q2=1（会話の Q1151=1）で AC 1・2 を件名を保つ amend に絞って再合意した。件名を書き換える amend は、初回合意の依頼にも当たる別のバグとして GitHub issue 234 に起票された（監督）。
- 扱わなかったこと: 件名を書き換える amend・reword（GitHub issue 234）。古い返事で書いた `approval` の行を `ready` で止めること（`docs/known-limits.md` に受け入れ済みの制約がある）。
