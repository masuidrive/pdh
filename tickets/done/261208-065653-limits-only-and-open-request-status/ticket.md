---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "読み手が挙げた正しく動く場面を known-limits に回さず、人宛ての依頼を開いているあいだも status が欠けている記録と案内を出す（GitHub issue 158・160）"
created_at: "2026-12-08T06:56:53Z"
started_at: 2026-12-08T07:07:18Z # Do not modify manually
closed_at: 2026-12-08T10:46:04Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手が挙げた正しく動く場面を known-limits に回さず、人宛ての依頼を開いているあいだも status が欠けている記録と案内を出す

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 158（読み手が挙げた場面が正しく動いているときも、known-limits に書くよう案内される）

AC の読み手の番と差分の読み手の番の `pdh.py status`・`pdh.py next` の `needs:` は、読み手が挙げた場面のうち AC に入れないもの（差分の読み手では直さない指摘）を「今の版でもおかしく動くバグなら起票し、バグでなければ known-limits に書く」と言う（GitHub issue 145 の直し、540dc8d から）。読み手が挙げた場面が今の版ですでに正しく動いているとき（バグでも制約でもないとき）も、この文のとおりなら known-limits に行が増える。あとから読む人と agent が、その場面を動かないものと読み違える（見込み）。本来は、known-limits に書くのは受け入れた制約（思いどおりに動かない場面）だけのはず（issue の本文）。

### GitHub issue 160（人宛ての依頼を開いているあいだ、読み手の番の起票の案内が status に出ない）

差分の読み手の番と反例の読み手の番で、PM が人宛ての依頼を開いたまま `pdh.py status` を打つと、`needs:` は「返事を待つあいだに進められる作業」の1行に置き換わり、読み手が挙げた今回直さないバグを起票して番号を `progress.md` に書く行が出ない。依頼を開く前と閉じたあとの `status` と、`next` には出る。依頼の返事を待つあいだに会話が切れて、次の PM が `status` だけを見て再開すると、起票を忘れる（見込み）。

issue のコメント（2026-12-08、GitHub issue 152・153 のチケットの PM が見つけた）: 人宛ての依頼が開いているあいだに `status` の番が agent の作業（たとえば PDH-check-readiness）に移ると、`missing:` が開いている依頼の文に置き換わり、`needs:` の「上の理由を担当するステップに戻って直す」の「上の理由」がどこにも出ない。完了承認の依頼を開いたあとにベースのブランチが動いてぶつかったとき、PM は `ready` が止まった理由を `status` から読めない。どちらも、依頼が開いているあいだ `scripts/pdh_status.py` の人の番の扱いが、返事によらない案内と理由を1行に置き換えることから起きる。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/08: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（監督の問い Q373 への答え。監督の説明ページで GitHub issue 158・160 は「ある条件のときだけ起きるもの」に入れていた）。
- 直すのは2つの issue の「起きること」（issue 160 のコメントの場面を含む）だけ。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める。決めたことは試験で確かめる。LLM が動く所（PM、worker、読み手）は保証できない。ゴールと要る資料を必ず渡す、頼む文を少なくする、ステップと戻り道を少なくする、の3つで決める。
- この repo（pdh の配布元）で PM が動くときは、PM は GitHub に書き込まない。このチケットの読み手が挙げたバグも、PM は起票せずに報告に並べ、監督が起票する。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/` が起こす。このチケットの版の `status` と `next` の文は、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる（このチケットの `tests/reader_turn_lines.py`）。

## AC のほかにすること

- `scripts/README.md` の「今のステップを進める」の表の `ac-read` の行と、`pdh.py request` の節の `status` の説明（人間宛ての依頼が開いているときに出すもの）を、新しい出力に合わせて書き直す。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は、これまでのチケットと同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- `github-bot/` の変更。
- 初回合意を聞く番と `ready` の「AC に入れなかった読み手の場面を known-limits に書いたか起票したか」を見せる文（`inspect` と `scripts/pdh.py` の `check_first_agreement`）。known-limits に行を足す案内ではなく、AC の読み手の番の行が処置の欄に書かせたものを見せる文なので、2つの issue の起きることに入らない。
- `next` の出力。2つの issue の起きることは `next` には無い（`next` は依頼が開いていても、欠けている記録と `needs:` の行を出す）。AC1・AC2 の文は `status` と `next` が同じ `forms` から返すので、`next` にも同じ文が出る。
