---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "初回合意の依頼を開いたあとに AC（scope.md）か Brief が変わったら、その依頼の返事を合意として扱わず、取り下げて聞き直す番を返す（GitHub issue 222）"
created_at: "2026-12-16T07:10:03Z"
started_at: 2026-12-16T07:39:23Z # Do not modify manually
closed_at: 2026-12-16T10:16:23Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 初回合意の依頼を開いたあとに AC が変わったら、その依頼の返事を合意として扱わない

GitHub issue 222（本文は監督が書いたもので、依頼者の言葉ではない）: PM が AC への初回合意の依頼を `pdh.py request open` で開いたあとに、`scope.md` の AC の文と `progress.md` の `ac-check` の行を書き換えて commit し、そのあとで依頼を `request close` で「Q1=1 進める」と閉じると、`pdh.py status` は `waiting=agent next=write-record` を、`pdh.py next` は `reason=answered` を返し、`first-agreement` の行を書くよう案内する。依頼者が読んだのは書き換える前の AC なので、依頼者が読んでいない AC で初回合意が記録される（Brief の許せない失敗「合意していない AC で作られる」）。

完了承認の依頼の同じ形は GitHub issue 204 のチケット（main の 5fb62a94）で直してある。開いた commit（件名に `依頼 Qn を開く:` を含み、見出しを足した commit）からの変更で依頼を古いものと見なし、閉じた古い依頼の返事は反映せず、開いたままの古い依頼には `request cancel` を案内する。このチケットは、同じ仕組みを初回合意の依頼にも当てる。数えるファイルは、初回合意のあとに `check_tree` が合意した版と比べる2つ（`product-brief.md` とこのチケットの `scope.md`）にする。初回合意の依頼は `./ticket.sh start` の前に main で開くことが多く、待つあいだにほかのチケットの commit が main に入るので、完了承認と同じく「4つの記録以外のすべてのファイル」を数えると、関係のない commit で依頼が古くなる。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

人宛ての初回合意の依頼（`requests.md` の見出しが `#human-agreement`）を開いた commit の親から、`product-brief.md` かこのチケットの `scope.md` に差分があると、`status` と `next` はその依頼を古いものとして扱うようにした。差分には commit 済みの変更、ステージ済み・作業ツリー・未追跡の変更、amend で開いた commit にまとめた変更を数え、変えて元に戻したものは数えない。
- 古い依頼が閉じてある場合: 返事を合意として反映する番（`reason=answered`）を返さない。取り下げたときと同じ人の番（`waiting=human`。`status` は `asked: none` も返す）を返し、`needs:` で新しい依頼を開くよう言う。
- 古い依頼が開いたままの場合: 「返事を待つ／request close」を言わず、`needs:` で「AC（scope.md）か Brief が変わったので、初回合意の依頼を … request cancel Qn」を案内する。
- ほかのファイル（progress.md の ac-check の行、ほかのチケット、main に入った scripts/ など）だけの変化では今と同じ。完了承認の判定は変えていない。開いた commit が見つからないとき（open の commit が断られたとき）は、閉じた commit からの従来の判定のまま。

- 製品の変更: `scripts/pdh_status.py`（`stale_approval` を `stale_request` にして初回合意にも当て、`agreement_inputs_changed` を足した。`stale_request_needs` の文面を依頼の種類で分けた）、`scripts/README.md`（request の節の 204 の項目に1文）。試験は `tests/gate/test_pdh_status.py` の `RequestTest` に6つ足した。`scripts/pdh_next.py` は変えていない。
- 確かめたこと: gate の14の試験が候補版で通った。直す前の版（4471f5df）では足した試験の subTest が落ちた（1回目16件、2回目18件）。ticket test は issue の場面（開く→scope と ac-check を書き換えて commit→close→next）を通し、直す前の版では `reason=answered` で落ちた。反例の読み手が、開いた commit に AC の書き換えを amend で足すと見逃す場面を挙げ、比べる起点を開いた commit の親にして直した（needs-fix のあと ok）。差分の読み手の指摘（未追跡の分岐を試験が確かめていない）も直した（修正の差分の読み手は ok）。main を2回取り込み、そのたびに試験と全体試験を取り直した（suite-2、53a6477d で通過）。完了承認は Q4=1（候補版 0410e2a8）のあと、main（GitHub issue 220・198・221 を含む）を取り込んで取り直し、Q5=1（候補版 6d7ba36c。どちらも監督の Claude が依頼者に代わって選んだ）。suite-3（72834838）で通過。
- 扱わなかったこと: 合意のあとの範囲変更を選んでもらう依頼（`#question`）、`ready` で古い依頼を引いた記録を止めること、Stop hook が古い依頼の出し直しを通すこと。完了承認の依頼でも amend で同じことが起きうる件は GitHub issue 231 に起票された（監督）。GitHub issue 220 のチケットとは `git merge-tree` でぶつかりがないが、このチケットのあとは AC が変わった初回合意の依頼だけが開いているとき 220 の `reason=open-request` は出ないので、後から入るほうで確かめる。
