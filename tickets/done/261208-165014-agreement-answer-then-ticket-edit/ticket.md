---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "初回合意の返事を記録したあと、first-agreement の行の前に ticket.md か checklist.md を commit しても、合意を聞き直させない（GitHub issue 171）"
created_at: "2026-12-08T16:50:14Z"
started_at: 2026-12-08T17:03:27Z # Do not modify manually
closed_at: 2026-12-08T18:58:00Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 初回合意の返事のあとにチケットの記録を commit すると、合意を聞き直す番に戻る

[完了条件](scope.md)

## 解決したいこと（GitHub issue 171）

PM が AC の初回合意を `pdh.py request open` で聞き、人の返事を `pdh.py request close` で記録した直後、`pdh.py status` は `step=PDH-agree-scope waiting=agent` を返し、返事を `first-agreement` の行に写す番だと案内する。ところが `first-agreement` の行を書く前に、チケットの `ticket.md` を書き換えて commit すると、`status` と `next` は `waiting=human next=ask-human` に戻り、`missing: 初回合意の記録が無い` と `needs:` の `request open` の案内を返す。案内どおりに進めた PM は合意を新しい番号でもう一度聞き、人が答え直す手間と、返事を待つ時間がかかる（並行している仕事から戻ってくるまで、実装を始められない）。

完了承認の番で同じことが起きる件は GitHub issue 165 で直した（main 3ec363a）。そちらは完了承認の番だけを直し、初回合意の番は変えていない。

## 今のコードで分かったこと（main d71328d。scripts/ は 26de9cb と同じ）

- 返事を反映する番かどうかは `scripts/pdh_status.py` の `human_turn`（287〜328 行）が決める。最後に閉じた人宛ての依頼の `reason` が今の番（`human-agreement`）と同じで、`settled`（331〜340 行）が真なら `waiting=agent` にする。`settled` は、依頼を閉じた commit（`requests.md` の見出しの `@<SHA>`）から HEAD までと、作業ツリー・index で変わったファイルが、許したファイルだけかを調べる。許すのは、そのチケットの `requests.md`・`progress.md` と、完了承認の番（`key == "approval"`）だけ `checklist.md`・`ticket.md`（GitHub issue 165 で足した）。初回合意の番では `ticket.md` が入ると偽になり、`waiting=human` に戻る。
- `pdh.py next` も同じ `human_turn` を呼ぶ（`scripts/pdh_next.py`）。`status` と `next` は同じ判定になる。
- 初回合意の番（`inspect` 1056〜1063 行、`missing:` の `初回合意の記録が無い`）に着くのは、`scope.md` の AC の行と、AC ごとの `ac-check` の行と、`ac-read` の行がそろっているときだけ。返事のあとに `scope.md` に AC を足して commit すると、足した AC の `ac-check` の行が無いので、合意の番の手前（`ac-records`）に戻る。
- 合意の依頼の材料は、Brief、`scope.md` の AC の全文、`progress.md` の `ac-check`・`ac-read` の行と PM が決まりで選んだこと、known-limits に書いたことと起票した issue（`inspect` 1058〜1063 行の案内、`forms` の `human-agreement` 381〜389 行）。`request open` は Brief の差分の行が本文にあるかだけを調べ（`scripts/pdh_request.py` 223〜229 行）、完了承認の依頼のような節は足さない。`ticket.md` と `checklist.md` は合意の依頼の材料に入っていない。
- `first-agreement` の行の SHA は「Brief・scope・`ac-check`・`ac-read` の行を含む commit」（`forms` 382 行）。合意のあと、ゲートは HEAD の Brief と `scope.md` が合意の版と同じか（`scripts/pdh.py` の `check_tree` 529〜542 行）と、合意の版に `ac-check`・`ac-read` の行があるか（`check_ac_confirmations`）を調べる。返事のあとに `ticket.md` を commit し、合意の依頼を開く前の HEAD の SHA で `first-agreement` の行を書けば、今でも `status` は `next=./ticket.sh start <名前>` を返す（使い捨ての repo で確かめた）。
- `skills/pdh/SKILL.md` 53 行は「チケットの作業中に頼まれたことは、着手の前に `checklist.md` へ1依頼1行の `- [ ]` で足す」と書いている。合意の返事に別の頼みごとが入っていれば、PM は `first-agreement` の行の前に `checklist.md` を書き換えることがある。今はこれでも合意を聞き直す番に戻る。
- 返事を反映する番の決め方は `scripts/README.md` 162 行に「そのあとに変わったファイルがそのチケットの `requests.md` と `progress.md` だけなら（完了承認の番では `checklist.md` と `ticket.md` の変更も許す…）」と書いてある。
- main d71328d の scripts で作った使い捨ての repo（`tests/gate/test_pdh_status.py` の Fixture で、start 前のチケットを起票・`scope.md`・`ac-check`・`ac-read` まで作ったもの）で、合意の返事を記録したあと `ticket.md` か `checklist.md` に1行足して commit すると、`status` と `next` は `waiting=human` に戻った（issue の再現）。commit せずに作業ツリーに置いたときも同じ。Brief、`docs/known-limits.md`、製品のファイル、`scope.md`、ほかのチケットのファイル、`workers.json`、`tests/coverage.tsv` を変えたときも `waiting=human` に戻った。

## この issue の範囲（監督から受けたもの）

- 直すのは issue の「起きること」だけ。完了承認の番（GitHub issue 165 で直した）と `stuck` の判定は変えない。
- 初回合意の番で何を許すかは、issue の起きること（`ticket.md`）と、合意を求めた AC（`scope.md`）が変わったら聞き直すべきことから決める。
- GitHub issue 165 の反例の読み手が見つけた「返事のあとに人宛ての別の依頼を開いて取り下げたり閉じたりする」場面（GitHub issue 174）は、初回合意の番でも同じ動きになる。このチケットでは直さず、AC は最初から「人宛ての依頼を新しく開かずに」の場面で書く。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行している GitHub issue 102 のチケットが `scripts/pdh_status.py` を分けると、同じファイルでぶつかる。実装に入るときと、承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめ、ぶつかるときは止めて報告する。

## 依頼者が決めたこと（このチケットで使うもの）

- 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373）。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。

## 保証したいこと

初回合意の返事を記録したあと、返事を反映する番（`waiting=agent`）のままにするのは、人に見せた合意の依頼の材料（Brief、`scope.md`、known-limits、製品）が変わっていないときだけ。返事のあとに変えてよいのは、合意の依頼の材料に入らないチケットの記録（`ticket.md`・`checklist.md`）と、返事と合意を書く `requests.md`・`progress.md` だけ。Brief・`scope.md`・known-limits・製品のどれかが変わったら、これまでどおり人に聞き直す。完了承認の番と同じ4つのファイルを許すので、返事を反映する番の決まりは2つの番で1つになる。

この保証に入らないもの（直す前と同じ動きのまま）: `progress.md` は返事を記録する所なので許しており、返事のあとに `ac-check`・`ac-read` の行を書き換えても聞き直さない。追跡していない新しいファイルは数えない。ほかのチケットのファイルが変わると（返事のあとに別のバグを起票したときや、ほかの PM が main に commit したとき）聞き直す。

## 決めたことの出典

- 依頼者の言葉は、会話の Q373 だけ。
- GitHub issue 171 の本文は監督が起票したもので、依頼者の言葉ではない。

## 結果（完了承認の前に書いた）

- 直したこと: `scripts/pdh_status.py` の `settled` で、返事のあとに変わってよいファイルに、初回合意の番（`human-agreement`）でも完了承認の番と同じく、そのチケットの `checklist.md` と `ticket.md` を足した。返事を反映する番の決まりは2つの番で同じになった。`scripts/README.md` の `open` の段落を合わせ、`tests/gate/test_pdh_status.py` の RequestTest に AC ごとに1つ、計3つの試験を足した。
- 確かめたこと: AC1 の試験（start の前と start 済みのチケットで、返事のあと `ticket.md`・`checklist.md` を commit・作業ツリー・index に置く場面と、追跡していないファイルを置く場面）は、この版で通り、初回合意の版 96f6fe8 の scripts では6つの場面で `waiting=human` に戻って落ちる。AC2（Brief・known-limits・製品のファイル・`scope.md` が変わったら聞き直す）と AC3（`first-agreement` の行を書くと `next=./ticket.sh start <名前>`）の試験は、両方の版で通る。証拠は main（514bdfe）を merge した 034c0a9 で取り直した。全体試験は a53caff で通った。
- AC の再合意: 反例の読み手が、初回合意の番に人宛ての依頼を2つ開き、後の番号を先に閉じる場面を挙げた。直す前の版でも同じ動き（番号の最も大きい人宛ての依頼で番を決める）なので、コードは直さず、AC1・AC2 を「その依頼より後の番号の人宛ての依頼が無く」の場面に狭めた（会話の Q551=1、監督の Claude が依頼者に代わって選んだ）。この仕組みは GitHub issue 174 にコメントで足された。
- 直さずに起票したもの（監督が起票）: GitHub issue 176（返事のあと `first-agreement` の行の前に、ほかのチケットのファイルが変わると聞き直す）、GitHub issue 177（返事のあと、人に見せた `progress.md` の `ac-check`・`ac-read` の行を書き換えても聞き直さない）。
- 変えていないもの: 完了承認の番と `stuck` の番の判定、`github-bot/`。
