---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AC か合意の行がある done のチケットを base で close --no-merge しても、後のチケットの全体試験と close を、直せない案内で止めない（GitHub issue 188）"
created_at: "2026-12-16T00:07:44Z"
started_at: 2026-12-16T00:57:28Z # Do not modify manually
closed_at: 2026-12-16T03:09:03Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# base で閉じた、AC か合意の行がある done のチケットで、後のチケットが止まること（GitHub issue 188）

依頼者の言葉は「バグチケは全部進めて」。監督がこの issue をこのチケットに割り当てた。

## issue に書かれていること（監督が起票したもの）

- 起きること: AC の行（`scope.md` の `- ` で始まる行）か `first-agreement` の行があるチケットを、base branch の上で `./ticket.sh close --no-merge <名前>` で `tickets/done/` に入れると、そのあと start したすべてのチケットで、`pdh.py next` は全体試験を起こさず `needs:` に `tickets/done/<名前>: suite-pass がありません。./ticket.sh reopen <名前> で戻し、…` を出す。`./ticket.sh close` の `ready` も同じ理由で止まる。案内の `./ticket.sh reopen` は、base branch の上でも、ほかのチケットの worktree でも断られる。
- 本来は: 案内どおりに打てば直せるか、後のチケットが止まらないはず（GitHub issue 178 と同じ起点）。
- 頻度: 手順に無い操作（start せずに、または `ready` を通さずに、base で `close --no-merge`）をしたときだけ。AC か合意の行があるチケットでは未観察。似た発生は 12/09 の1回（GitHub issue 178。AC も合意の行も無いチケット）。
- 1回の損失: 後のすべてのチケットが、記録が直るまで全体試験と close に進めない。作業中のチケットの PM はほかのチケットの記録を直す立場になく、直し方は案内に無い。
- コメント（12/10）: `suite-pass` の無い閉じたチケットに `reopen` を案内するが、ticket.sh の reopen はベースのブランチの上では断るので、案内どおりには直せない。

## 今の main で確かめたこと（main 0bf201be の gate の試験と同じ配置の使い捨ての repo）

- AC の行だけがあるチケットと、合意の行だけがあるチケットを、start せずに base で `./ticket.sh close --no-merge` で閉じると、`pdh/checks/closed-with-acceptance.sh` は2件とも `suite-pass がありません。./ticket.sh reopen <名前> で戻し、…` を出して exit 1 で終わる。そのあと start したチケットの worktree でも同じ。
- `./ticket.sh reopen --dry-run <名前>` は、base の上では「Refusing to reopen on the base branch」（base に届いたチケットは戻さず、続きは新しいチケットにする）、後のチケットの worktree では「Not on the ticket's branch」で断る。後者が案内する `git checkout features/<名前>` の枝は、start していないので無い。
- 上流の ticket.sh の help: base の上の `close --no-merge` は gate を回さない（merge が済んだあとなので、止めても誰にも打てる手が無い）。reopen はチケットの枝の上だけで動き、base の上では断る。
- この検査は、`pdh.py next` が全体試験を起こす前の検査（`scripts/pdh_next.py` の `ticket_validation("test")` → `scripts/pdh.py` の `run_ticket_checks`）と、`ready` で回る。`status` の `ready` だけはこの検査を外す（`PRODUCT_WIDE`）。
- feature の枝の上の close は必ず `pre_close_command`（`ready`）を回し、`ready` は自分のチケットの `suite-pass` を求める。このため `suite-pass` の無い done のチケットができるのは、base の上の close だけ。

## この issue の範囲（監督から受けたもの）

- 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず、報告に書く。
- ticket.sh 自体（`integration/ticket.sh`）の動きは変えない（AGENTS.md）。
- `pdh/`（この repo に入れた写し）はこのチケットで直さない。

## 決めたこと

- 直し方の向き（記録の Q1、会話の Q1010）: 依頼者本人が 1 を選んだ。後のチケットを止めず、`next` と close の出力で知らせ続け、reopen は案内しない。閉じたチケットの記録は直さずに残り、知らせは PM あての出力で依頼者に直接は出ない（選択肢 1 の失うものとして示した）。
- AC への初回合意（記録の Q2、会話の Q1011）: 監督の Claude が依頼者に代わって 1 を選んだ（依頼者の答えではない）。直接実行したときの終了値が 1 から変わる点は、PDH の中の呼び出し元を全部合わせて直すよう監督が指示した。

## 結果

- `checks/closed-with-acceptance.sh`: 挙げる範囲（`uses_gate`・`-CANCELED-`・`suite-pass`）は変えず、文を「全体試験の記録（suite-pass）なしで閉じられました。今のチケットでは直さず、別のチケットを起票してください。」にして reopen の案内を消した。知らせのときの終了値を 42（`CLOSED_TICKET_NOTICE`）にし、検査そのものの失敗（`pdh.py agreement` の例外の 1、`git` の 128 など）と分けた。
- `scripts/pdh.py` の `run_ticket_checks`: この検査が 42 で終わったときだけ止めずに知らせを集め、`ticket_validation` の6つ目の値で返す。ほかの検査の 0 以外と、この検査の 42 以外の 0 以外は今までどおり `GateError` で止める。`ready`（close）では検査の標準エラーをそのまま出すので、close の出力に知らせが出る。`status` の静かな `ready` がこの検査を外す扱いは変えていない。
- `scripts/pdh_next.py` の `suite_turn`: 全体試験の worker を起こす番と、同じ版の全体試験の記録を使う番の両方で、知らせを `needs:` の行に出す。
- 呼び出し元: 終了値で振る舞いを決めるのは `run_ticket_checks` だけ。`ticket_validation` の値を受けるのは `ready` と `suite_turn` で、両方合わせた。試験の直接実行の期待を 42 にし、`INSTALL.md` の1文を知らせる形に直した。`tools/` と `install.py` に呼び出しは無い。
- `docs/known-limits.md`: 全体試験なしで閉じたチケットの記録は直さずに残り、知らせは後のチケットごとに出ることを「受け入れた制約」に1行足した。
- 試験: `tests/gate/test_pdh_ticket.py` の後のチケットを close まで進める場面に、AC の行だけ・合意の行だけのチケットを base で閉じる場面を足し、`next`（worker を起こす番と記録を使う番）と close の知らせ・`reopen` が無いこと・close が終わることを確かめる。`tests/gate/test_pdh.py` に、この検査が 1 で終わると止まる試験を足した。チケットの試験（`tests/test-ticket-local.sh`）は、`BEFORE=1` で初回合意の版の `scripts/` と `checks/` に対して回せ、そのとき AC1〜3 の2件が落ちる。
- レビュー: 反例の読み手は、worker の結果を受け取って `suite-pass` を書く番に知らせが出ないことを挙げた。AC1 はその番を含まない（全体試験の前の検査を回す番だけ）と読んで ok にした。差分の読み手は指摘なし。
- 経緯: approval の前に main（f322fd19、`skills/pdh/references/implementation.md` のリンク1行）を取り込み、証拠と全体試験を取り直した。

[完了条件](scope.md)
