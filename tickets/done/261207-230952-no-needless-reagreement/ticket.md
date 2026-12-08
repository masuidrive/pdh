---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意の前の missing: の文と、合意の行の SHA の誤りで、status と next が要らない再合意を案内しないようにする（GitHub issue 142）"
created_at: "2026-12-07T23:09:52Z"
started_at: 2026-12-07T23:16:48Z # Do not modify manually
closed_at: 2026-12-08T01:32:17Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意の前の `missing:` と、合意の行の SHA の誤りで、`status` と `next` が要らない再合意を案内しないようにする

[完了条件](scope.md)

## 解決したいこと（GitHub #142）

PM は `pdh.py status` と `pdh.py next` の案内に従って記録を書く。次の2つの場面で、案内は再合意を言うが、本当は依頼者に聞かずに PM が直せば済む。案内のとおりに PM が再合意を記録すると、依頼者に要らない合意の依頼が行き、答えるまでチケットが止まる（Brief の困り事「聞かなくてよいことを聞き」）。

- 合意の前に `ac-check` か `ac-read` の行が足りないとき、`missing:` の行が「合意した版の …（… at the agreement <今の HEAD> has no ac-check line for: …。… 後から足すには再合意が要る）」と書く。まだ合意していないので、行を足して commit すれば済む。
- 合意の行（`first-agreement`）の SHA を書き間違えたとき、`status` と `next` は SHA を直すよう言わず、`re-agreement` の行を記録するよう案内する（`missing:` には git の誤りが出る）。案内のとおりに `re-agreement` の行を記録しても、同じ誤りで止まる。

どちらも 12/07 の GitHub #137 のチケットで PM と読み手が見つけた。前の版（b7c16f1、656497f）から同じ。

## 今のコードで分かったこと（main 6375771 の scripts。dcf6276 も scripts は同じ）

- 合意の前: `scripts/pdh_status.py` の `inspect`（895〜926 行）は、`first-agreement` の行が無いと `agreed` を None にし、913 行で `pdh.check_ac_confirmations(work, head, head)` を呼ぶ。`scripts/pdh.py` の `check_ac_confirmations`（227〜242 行）の誤りの文は、合意の前でも「at the agreement <SHA>」「後から足すには再合意が要る」と書く。923 行がこれを「合意した版の Brief・scope・ac-check・ac-read（…）」に入れて `missing:` にする。`scripts/pdh_next.py` は `missing:` に同じ文を出す。`next:`（status）と `needs:`（next）は、行を書いて commit するよう言い、再合意は言わない。
- 合意の前と後で同じ関数を使う: `pdh.py ready` と全体試験の前の検査（`ticket_validation`）は、合意の SHA を渡して `check_ac_confirmations` を呼ぶ。合意のあとに行が足りないときの「後から足すには再合意が要る」は正しい（合意の前に確かめた記録が要る）。
- 合意の行の SHA: `initial_agreement`（664〜680 行）は、SHA が40桁か64桁の16進でなければ `malformed` を返し、`inspect` は「完全な commit SHA を書いて commit する」と案内する（直す必要は無い）。形が合っていて commit を指さないときは `unanswered` と SHA を返し、`inspect` の 903〜922 行が `pdh.ancestor` と `pdh.check_tree` の誤りを受けて、`re-agreement` の行を記録するよう案内する。
- `check_tree`（340〜347 行）は、`re-agreement` の行があっても、合意の SHA が HEAD の祖先であることと、その版の `product-brief.md` とチケットの `scope.md` を読む。だから、SHA が commit を指さない、HEAD の祖先でない、チケットの `scope.md` を含まない、のどれかなら、`re-agreement` の行を記録しても通らない。
- 使い捨ての製品（main 6375771 の `scripts/` と `checks/` を `pdh/` に入れたもの）で再現した。合意の前の2つ（`ac-check` の行が無い、`ac-read` の行が無い）と、SHA の4つ（末尾1文字を変えた SHA、別の branch の commit、起票する前の commit、`ac-check` の行を書く前の commit）。SHA の4つはどれも `re-agreement` の行を記録するよう案内した。1つ目と3つ目は、案内のとおりに `re-agreement` の行を記録したあとも同じ誤りで止まった。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、#142 の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/`（6375771 の `pdh/`）が起こす。このチケットの版の `status` と `next` の動きは、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。PM は、読み手の指摘を直しに回す前に、1件ずつ上のコードレビューの定義と PDH 原則の4に照らす。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は #113・#134 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- 合意の行の SHA が、チケットの `scope.md` を含む HEAD の祖先の commit を指し、その版に `ac-check` か `ac-read` の行が足りないとき。合意のあとに行を足したときと記録から見分けられず、今の再合意の案内は合意のあとに行を足したときには正しい。回答の欄が空の `first-agreement` の行を `ac-read` の行より先に書いたときもここに当たり、`docs/known-limits.md` に1行ある（12/08 に依頼者が受け入れた）。
- 人宛ての依頼を2つ開いて後の番号を取り下げたときの `status`（`docs/known-limits.md` に1行ある。12/08 に依頼者が受け入れた）。
- `pdh.py ready` と全体試験の前の検査の誤りの文（合意の SHA を渡して呼ぶので、合意のあとの文のままでよい）。
- push、PR、GitHub への書き込み。
