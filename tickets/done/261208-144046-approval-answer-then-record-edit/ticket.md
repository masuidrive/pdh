---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の返事を記録したあと、approval の行の前に checklist.md か ticket.md を commit しても、承認を聞き直させない（GitHub issue 165）"
created_at: "2026-12-08T14:40:46Z"
started_at: 2026-12-08T14:51:30Z # Do not modify manually
closed_at: 2026-12-08T16:17:21Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の返事のあとにチケットの記録を commit すると、承認を聞き直す番に戻る

[完了条件](scope.md)

## 解決したいこと（GitHub issue 165）

PM が完了承認を `pdh.py request open` で聞き、人の返事（承認）を `pdh.py request close` で記録した直後、`pdh.py status` は `step=PDH-close-ticket waiting=agent` を返し、返事を `approval` の行に写す番だと案内する。ところが `approval` の行を書く前に、チケットの記録のファイル（`checklist.md` や、閉じる前に結果をまとめた `ticket.md`）を書き換えて commit すると、`status` と `next` は `waiting=human next=ask-human` に戻り、`missing: 完了の承認の記録（対象の版と人間の返事）` を返す。案内どおりに進めた PM は承認を新しい番号でもう一度聞き、人が答え直す手間と、返事を待つ時間がかかる。

変わったのはチケットの記録だけで、製品も、証拠・全体試験の記録が指す版も変わっていない。本来は記録だけを commit したあとも返事を記録に反映する番（`waiting=agent`）のままで、製品か、承認の依頼に書いた内容が変わったときだけ聞き直しに戻る（issue の「本来は」）。

## 今のコードで分かったこと（main e520ae9）

- 返事を反映する番かどうかは `scripts/pdh_status.py` の `human_turn`（287〜328 行）が決める。最後に閉じた人宛ての依頼の `reason` が今の番（`approval`）と同じで、`settled`（331〜337 行）が真なら `waiting=agent` にする。`settled` は、依頼を閉じた commit（`requests.md` の見出しの `@<SHA>`）から HEAD までと、作業ツリー・index で変わったファイルが、そのチケットの `requests.md`・`progress.md` だけかを調べる。`checklist.md` や `ticket.md` が入ると偽になり、`waiting=human` に戻る。
- `pdh.py next` も同じ `human_turn` を呼ぶ（`scripts/pdh_next.py` 583〜589 行）。`status` と `next` は同じ判定になる。
- 完了承認の番（`inspect` 1208〜1231 行）に着くのは、証拠・反例・差分レビュー・`suite-pass`・`ready` がどれも今の版を覆うときだけ。製品のファイルを変えると証拠の照合（1154 行）が落ちて `PDH-verify-behavior` に戻るので、完了承認の番には着かない。証拠を取り直すと `evidence.md` が変わる。
- `approval` の行の照合（1225 行）は、承認した版から HEAD までの変更のうち、チケットの記録（`checklist.md`・`ticket.md` を含む）と `pdh-prose.txt` の文書を許す。返事のあとに `checklist.md` を commit し、承認の依頼が候補版として示した版の SHA で `approval` の行を書けば、今でも `status` は `next=./ticket.sh close` を返し、`ready` も通る（使い捨ての repo で確かめた）。
- 完了承認の依頼の本文は、PM が `scope.md`・`progress.md`・`evidence.md`・`requests.md`・`suite-pass` と合意からの差分を読んで書き（`approval_needs` 479〜498 行）、`request open` が known-limits に足した行・候補版・合意の版・`suite-pass` の版と変わったファイルを足す（`approval_sections` 448〜476 行）。`checklist.md` と `ticket.md` は依頼の本文の材料に入っていない。
- 返事を反映する番の決め方は `scripts/README.md` 162 行に「そのあと `requests.md` と `progress.md` のほかに何も変わっていないとき」と書いてある。
- main e520ae9 の scripts で作った使い捨ての repo（`tests/gate/test_pdh_status.py` の Fixture）で、承認の返事を記録したあと `checklist.md` か `ticket.md` に1行足して commit すると、`status` と `next` は `waiting=human` に戻った（issue の再現）。`evidence.md`・`suite-pass`・`docs/known-limits.md` を変えて commit したときも `waiting=human` に戻った。

## この issue の範囲（監督から受けたもの）

- 直すのは issue の「起きること」だけ。初回合意の返事のあとの判定（`human-agreement`）は変えない。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行している GitHub issue 101 のチケットも `scripts/pdh_status.py`・`scripts/pdh.py` を変えうる。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめる。
- このチケットの完了承認のあとは、承認の返事を記録したら、ほかの記録を書き換える前に `approval` の行を書く。

## 依頼者が決めたこと（このチケットで使うもの）

- 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373）。12/08 の Q466=1 で GitHub issue 165〜168 を並行して進める。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## 保証したいこと

完了承認の返事を記録したあと、返事を反映する番（`waiting=agent`）のままにするのは、人に見せた承認の依頼の材料（製品、`scope.md`・`evidence.md`・`suite-pass`、known-limits、チケットの試験）が変わっていないときだけ。返事のあとに変えてよいのは、依頼の材料に入らないチケットの記録（`checklist.md`・`ticket.md`）と、返事と承認を書く `requests.md`・`progress.md` だけ。それ以外が1つでも変わったら、これまでどおり人に聞き直す。

## 決めたことの出典

- 依頼者の言葉は、会話の Q373 と 12/08 の Q466=1 だけ。
- GitHub issue 165 の本文は監督が起票したもので、依頼者の言葉ではない。
- 初回合意（Q500 = 記録の Q1）と再合意（Q501 = 記録の Q2）は、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。

## 結果

- `scripts/pdh_status.py` の `settled` は、完了承認の番（`key == "approval"`）のときだけ、返事のあとに変わってもよいファイルに、そのチケットの `checklist.md` と `ticket.md` を足す。初回合意と `stuck` の判定は変えていない。`scripts/README.md` の `open` の段落も合わせて直した。
- 試験: `tests/gate/test_pdh_status.py` の `RequestTest` に3つ足した。AC1 の試験は直す前の版（8cdfaf7 の scripts）で6つの subTest とも落ち、この版で通る。AC2・AC3 の試験は直す前もこの版も通る。
- 全体試験は b40f532 で通った（`suite-pass`）。差分の読み手は指摘なし。
- 反例の読み手が、返事のあとに人宛ての別の依頼を開いた場面（取り下げると聞き直し、閉じるとその返事を反映する番）を見つけた。直す前の版と同じ動きなのでコードは直さず、Q501=1 の再合意で AC1・AC2 を「人宛ての依頼を新しく開かずに」の場面に限った。この動きは監督が GitHub #174 に起票した。
- 初回合意の返事のあとに `ticket.md` を commit すると合意を聞き直す番に戻る動きは、このチケットでは直さず、監督が GitHub #171 に起票した。
