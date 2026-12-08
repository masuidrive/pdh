---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意・承認の返事のあとに開いた別の問いと、初回合意の返事のあとのほかのチケットのファイルの変更で、返事を取り違えたり聞き直させたりしない（GitHub issue 174・176）"
created_at: "2026-12-08T22:39:08Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意・承認の返事のあとの別の問いと、ほかのチケットのファイルの変更で、返事を取り違えたり聞き直させたりしない

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 174（issue の本文。監督か PM が書いたもので、依頼者の言葉ではない）

- 完了承認の依頼への返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に、人宛ての別の依頼を `pdh.py request open` で開くと、取り下げれば `status` と `next` は `waiting=human` を返して完了承認を聞き直させ、閉じれば `waiting=agent` を返すが、記録に反映する返事として別の依頼の返事を挙げる。
- 初回合意の番でも同じ仕組みで起きる。合意の依頼（Q1）と人宛ての別の問い（Q2）を開き、Q2 を先に閉じてから Q1 を閉じると、記録に反映する返事として Q2 の返事を挙げる。
- 1回の損失: 取り下げたときは、依頼者がもう答えた承認か合意にもう一度答える。閉じたときは、PM が案内のとおりに別の依頼の返事を `approval` か `first-agreement` の行に写すと、記録に残る返事が、依頼者が承認や合意の依頼に返した言葉と違うものになる。

### GitHub issue 176（issue の本文。同上）

- 初回合意の返事を `request close` で記録したあと、`first-agreement` の行を書く前に、ほかのチケットのファイルが変わると（`./ticket.sh new` で別のバグを起票したとき、main で並行するほかの PM が自分のチケットの記録を commit したとき）、`status` と `next` は `step=PDH-agree-scope waiting=human` に戻り、合意を新しい番号で聞き直すよう案内する。
- 1回の損失: 人がもう一度 AC の合意に答える手間と、その返事を待つ時間。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/09 の会話の Q469=1: 「GitHub issue 174 と 176 は、GitHub issue 170 が閉じたあと1つのチケットで直す」（監督から受けた答え）。直し方は依頼者は決めていない。
- 12/09 の会話の Q469=1 で、返事のあとに人に見せた `progress.md` の行を書き換えても聞き直さない制約（GitHub issue 177）を受け入れ、`docs/known-limits.md` に書いてある。このチケットは、その制約が当たる場面を広げない。
- 依頼者の決まり「coding botは触らなくていい」: `github-bot/` は変えない。

## 今のコードで分かったこと（main a002de1）

- 返事を反映する番かどうかは `scripts/pdh_status.py` の `human_turn`（288〜329 行）が決める。人宛てで閉じた依頼のうち番号の最も大きいもの（`last`）の `reason` が今の番の語（`human-agreement` か `approval`）と同じで、`settled`（332〜344 行）が真で、`last` より後の番号の人宛ての依頼に取り下げたもの（`cancelled_followup`）が無ければ、`waiting=agent` にして `last` の返事を挙げる。
- `reason` は `request open` が開くときに決める（`scripts/pdh_request.py` の `write_opening` 203〜252 行）。依頼の記録を見ない番（`pdh_status.judge`）が `waiting=human` なら、その番の語を付ける。合意・承認の返事を記録したあとも、`judge` は `waiting=human` のままなので、そのあとに開いた人宛ての依頼はどれも `for=human-agreement` か `for=approval` になる（`tests/gate/test_pdh_status.py` の `test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible` がこれを確かめている）。合意の依頼を開いているあいだに開いた別の問いも同じ。だから、記録からは、合意・承認を聞き直した依頼と、別の問いを見分けられない。
- `cancelled_followup` は GitHub issue 140 で足した。合意・承認の返事のあとに聞き直した依頼を取り下げたら人の番に残す（`test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`。Q1 の返事が「AC1 の確かめ方を先に説明してほしい」で、ファイルを変えずに Q2 で聞き直し、Q2 を取り下げる）。この場面と issue 174 の取り下げの場面は、記録の上で同じ形になる。
- `settled` が許すのは、そのチケットの `requests.md`・`progress.md` と、合意・承認の番だけ `checklist.md`・`ticket.md`（GitHub issue 165 と 171 で足した）。ほかのチケットのファイル（`tickets/` の下でそのチケットのディレクトリの外）が変わると偽になる。初回合意は `./ticket.sh start` の前で、チケットは main にあるので、ほかの PM の main への commit と作業ツリーの変更が入る。
- main a002de1 の scripts で、`tests/gate/test_pdh_status.py` の Fixture を使った使い捨ての repo で4つとも再現した: (A) 承認の返事のあとに開いた Q2 を取り下げると `waiting=human`。(B) 閉じると `waiting=agent` で `人の返事（Q2: …）`。(C) 合意の依頼 Q1 を開いたまま Q2 を開き（どちらも `for=human-agreement`）、Q2・Q1 の順に閉じると `人の返事（Q2: …）`。(D) 合意の返事のあとに `tickets/<ほかのチケット>/ticket.md` を commit するか、作業ツリーに置いて index に載せると `waiting=human`。

## 直し方（PM の案。依頼者は決めていない）

- 記録から見分けられないので、`request open` に、合意・承認の依頼ではない問いだと示す `--aside` と、返事を反映する番に合意・承認を聞き直すと示す `--reask` を足す。どちらとも決まらない場面（合意・承認の依頼が開いているとき、返事を反映する番のとき）で、どちらも付けずに開こうとすると断る。黙って取り違えることを、どちらの向きにも起こさないため。
- `human_turn` は、番の語の付いた依頼のうち最後に閉じたものの返事を挙げ、取り下げを数えるのも番の語の付いた依頼だけにする。
- 初回合意の番の `settled` は、`tickets/` の下でそのチケットのディレクトリの外のファイルの変更も許す。ほかのチケットのファイルは合意の依頼の材料（Brief、`scope.md`、`progress.md` の `ac-check`・`ac-read` の行、known-limits）に入らないので、GitHub issue 177 の制約が当たる場面は広がらない。完了承認の番は変えない。
