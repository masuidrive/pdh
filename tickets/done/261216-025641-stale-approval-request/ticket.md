---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わず、取り下げて開き直す番を返す（GitHub issue 204）"
created_at: "2026-12-16T02:56:41Z"
started_at: 2026-12-16T03:03:03Z # Do not modify manually
closed_at: 2026-12-16T04:19:42Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の依頼を開いたあとに候補版が変わったら、その依頼の返事を承認として扱わない

GitHub issue 204（本文は監督が書いたもので、依頼者の言葉ではない）: 完了承認の依頼を出したあと、依頼者が答える前に main が進むことがある。PM は main を取り込み、証拠と全体試験を取り直して依頼を出し直す。12/10 に PM は前の依頼を `pdh.py request close` で閉じ、本文に「取り下げ。承認ではない」と書いた。すると `pdh.py next` は閉じた依頼を人の返事と見なして `reason=answered` を返し、`approval` の行を書くよう求めた。案内のとおりに書けば、依頼者が答えていない依頼が承認として記録される（Brief の許せない失敗「承認していない版で閉じられる」）。

issue は「PDH には依頼を取り下げたと記録する形が無い」と書くが、`pdh.py request cancel` は 12/07 から有り（4a1e02ca）、SKILL の「質問と引き継ぎ」に「合意・承認を聞き直すときは取り下げ、新しい番号で開く」とある。取り下げで記録すれば、今の main でも人の番に戻る（progress.md の ac-check）。PDH の案内が足りないのは、承認の依頼を開いたあとに候補版が変わっても、`status` と `next` が「返事を待ち、受けたら `request close` で残す」と言い続ける所と、変わる前に開いた依頼の返事を、変わったあとの版の承認として記録させる所。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

人宛ての完了承認の依頼（`requests.md` の見出しが `#approval`）を開いた commit のあとに、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイルが変わると、`status` と `next` はその依頼を古いものとして扱うようにした。数えるファイルには、ほかのチケットのファイルと commit していない作業ツリーの変更も含む。
- 古い依頼が閉じてある場合: 返事を承認として反映する番（`reason=answered`）を返さない。取り下げたときと同じ人の番（`waiting=human`。`status` は `asked: none` も返す）を返し、`needs:` で新しい依頼を開くよう言う。
- 古い依頼が開いたままの場合: どのステップでも「返事を待つ／request close」を言わず、`needs:` で `request cancel <番号>` を案内する。完了承認の番では、人の番と `request open` の案内を返す。
- 開いた commit は、件名に `依頼 Qn を開く:` を含み、見出しを足した commit で探す。件名の先頭に文字を足す commit hook があっても見つかる。見つからないとき（open の commit が断られたとき）は、今と同じく閉じた commit からの変更で決める。

- 製品の変更: `scripts/pdh_status.py`（`human_requests`・`stale_request_needs`・`request_changes`・`stale_approval` を足し、`human_turn` と `settled` から使う）、`scripts/pdh_next.py`（同じ判定で、開いている依頼と cancel の案内を出す）、`scripts/README.md`（request の節に1項目）。試験は `tests/gate/test_pdh_status.py` に4つ足し、既存の1つを広げた。
- 確かめたこと: gate の5つの試験が候補版で通った。直す前の scripts では、新しい試験の subTest が計17件落ちた。ticket test は issue の場面（close で取り下げて next）を通し、直す前の scripts では `reason=answered` で落ちた。反例の読み手が、件名の先頭に文字を足す hook で開いた commit を見落とす場面を挙げ、直した（needs-fix のあと ok）。差分の読み手の指摘は2回とも無かった。main を2回取り込み、そのたびに試験と全体試験を取り直した（suite-4、5667e3f2 で通過）。
- 扱わなかったこと: 版が変わっていないのに `request close` で取り下げを書いた場合（決まりどおり `request cancel` を使う）。初回合意の依頼で同じことが起きる場面（開いたあとに scope と ac-check を書き換えて閉じると `reason=answered` になる）は、今の main で再現できたので監督に報告した（直していない）。
