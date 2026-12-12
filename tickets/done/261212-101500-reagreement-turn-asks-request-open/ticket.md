---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "再合意を求める番の status と next は、needs で依頼を pdh.py request open で開くよう案内する（GitHub issue 187）"
created_at: "2026-12-12T10:15:00Z"
started_at: 2026-12-12T10:44:28Z # Do not modify manually
closed_at: 2026-12-12T20:44:59Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 再合意を求める番の status と next は、needs で依頼を pdh.py request open で開くよう案内する

GitHub issue 187（本文は監督が書いたもので、依頼者の言葉ではない）: PM が合意のあとに AC か Brief を変えると、`pdh.py status`・`pdh.py next` は再合意を求める番（`step=PDH-agree-scope waiting=agent`）を返す。そのとき `needs:` には、依頼の書き方（依頼者がすでに決めた向きと PM の解釈を分ける）の行だけが出て、依頼を `pdh.py request open --file <質問のファイル>` で開いて番号を取る行は出ない。初回合意を聞く番には、この行がある。案内に従うだけでは、PM が再合意の問いを `request open` を通さずに会話へ直接書き、依頼と返事が `requests.md` に残らないことがある。

依頼者は 12/12 に会話で Q800=1 と答えて、GitHub issue 199・203・185・187 を並行して進めると決めた（監督が渡した依頼者の答え）。issue の「いつ見直すか」のうち、返事の記録の issue（GitHub issue 174・176）のチケットが閉じる条件は 12/09 に来ている。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

再合意を求める番（初回合意のあとに Brief か scope.md を変えたときなど、`missing:` が「合意した版の Brief・scope・ac-check（」で始まる agent の番。`など` の番を除く）で、人宛ての開いている依頼が無いとき、`pdh.py status` と `pdh.py next` は `needs:` に1行を出すようにした。その行は、変更を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開いて `<request>` を会話に出すよう言い、返事をすでに `pdh.py request close` で残してあるなら開かずに質問番号と選んだ内容を `re-agreement` の行の `人の明示回答` に書くよう言う。人宛ての依頼が開いているときは今と同じく人の番を返し、この行を出さない。

- 製品の変更: `scripts/pdh_status.py`（`reagreement_request_needs` を足し、`human_turn` から呼ぶ）と `scripts/pdh_next.py`（人宛ての開いている依頼が無いときに同じ行を出す）。試験は `tests/gate/test_pdh_status.py` の既存の4つを広げた。
- 確かめたこと: 直したあとの版で4つの試験が通り、直す前の scripts では再合意の番の6つの subTest が落ちた。反例の読み手は `--to 依頼者` で開いた依頼が人宛てと扱われない場面を挙げた。PDH の記録が人宛てと扱うのは `to=human` だけで、直す前から同じなので ok とした。差分の読み手の指摘は無かった。全体試験は 12/12 の2回目（4ab77975）で通った。1回目は `tests/gate/test_pdh_worker.py` の worker が全体試験の偽の `claude` に届いて止まった（GitHub issue 208 で起票済み）。12/13 に GitHub issue 199 のチケットが閉じた main（2be78f7e）を取り込み（773e37a2）、証拠・反例の確かめ・全体試験（90f128c0、通過）を取り直した。同じ日に GitHub issue 185 のチケットが閉じた main（9074343c）も取り込み（9644c6a6）、もう一度取り直した（全体試験 ed28c28c、通過）。
- 扱わなかったこと: 反例・差分の読み手が `rescope` と判定した番の案内（監督が扱う）。宛先の名前で人宛てと扱われない件と、`request open` が引用の中の `{Q}` も置き換える件は、依頼者が起票しないと決めた（会話の Q853=1）。`test_pdh_worker.py` の揺れは GitHub issue 208 で起票済み。
