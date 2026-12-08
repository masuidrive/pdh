---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh-file-issue の起票の本文に、いつ見直すかを書かせ、同じバグに発生を足すときに見直す時期が来たかが分かるようにする（GitHub issue 180）"
created_at: "2026-12-08T20:21:52Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh-file-issue: 起票の本文に、いつ見直すかを書かせる

[完了条件](scope.md)

## 解決したいこと（GitHub issue 180）

PDH を入れた製品で、agent が今のチケットで直さないバグを `pdh-file-issue` に従って起票すると、本文は「起きること」「頻度」「1回の損失」の3つの見出しで書かれる。直す順番は、この頻度と1回の損失から依頼者が決める（`product-brief.md` の費用の行）。けれども本文には、依頼者がいつその起票をもう一度見ればよいかが無いので、起票したあと、いつ直すかを決めないまま開いて残る。同じバグにもう1回の発生を足すときも、見直す時期が来たかは分からない。

## 依頼者が決めたこと（このチケットで使うもの）

- 2026-12-09、会話の Q471=3（依頼者の原文は「471=3」）。選んだ選択肢の文は「PDH の `pdh-file-issue` も変え、起票の本文に『いつ見直すか』を必ず書かせる」。
- 依頼者の決まり: 「レビューは製品の範囲を広げない」「レビューはあくまでコードレビュー」「simpleにするのは行数とかの話じゃないよ」「coding botは触らなくていい」。
- LLM が動く所（PM、worker、読み手）は保証できない。ゴール（Brief と AC）と要る資料を必ず渡す、頼む文を少なくする、ステップと戻り道を少なくする、の3つで決める。
- コードレビューの定義は GitHub issue 113 の2つ目のコメント。

## issue の本文（監督が書いたもの。依頼者の言葉ではない）

- 今の形: `skills/pdh-file-issue/SKILL.md` は本文に「起きること」「頻度」「1回の損失」の3つを書かせ、いつ見直すかは書かせていない。12/09 に開いている issue を仕分けたとき、16件のうち13件は、行き先も時期も決まっていなかった。
- 望む形: 起票の本文に、いつ見直すかを書く（たとえば「すぐ」「#N が閉じたら」「同じことがもう一度起きたら」「この入口を変えるときに」）。同じバグにもう1回の発生を足すときも、見直す時期が来たかが分かる。直す順番を、頻度と1回の損失から依頼者が決めることは変えない。
- 範囲の外: `github-bot/` は変えない。起票するかしないかの決まり（Brief の「見つかったバグは放っておかずに起票する」）は変えない。

## 今のコードで分かったこと（main c24f026）

- `skills/pdh-file-issue/SKILL.md`（32行）。8行目が「直す順番は、起きる頻度と1回の損失から依頼者が決める。どの起票も、この2つで比べられるように書く。」。16〜20行目が同じバグの探し方と、見つけたときに今回の発生を1行足す所（GitHub issue はコメント、チケットは `ticket.md` の「頻度」の節）。22〜26行目が本文の3つの見出し。いつ見直すかを書かせる文は無い。
- このスキルを指す所（`scripts/pdh_status.py` の 377・414・433・449 行、`scripts/README.md` の95行）は、どれも「このスキルに従って起票する」とパスを渡すだけで、見出しの数や名前を書いていない。本文の見出しを読むコードや試験は無い（`git grep` で「起きること」「3つの見出し」を探した）。
- `install.py` は配布元の `skills/` を製品の `pdh/skills/` に写す。`tests/test_install_minimal.py` の `test_update_adds_the_file_issue_skill_once` は、入れ替えたあとの製品の `pdh/skills/pdh-file-issue/SKILL.md` が配布元のものとバイトで同じかを見るので、SKILL.md を変えてもそのまま通る形。
- `github-bot/` は起票の本文の形を持たない（`git grep` で「起票」「file-issue」「頻度」を探した。`github-bot/INSTALL.md` の212行は bot に作業させる 🤖 の issue の書き方）。`tools/check-github-bot.sh` が見るのは配るスキルの名前（48行）で、本文は見ない。
- 今開いている GitHub の issue は16件。そのうち12件（GitHub issue 151・154・155・169・170・172・174〜179）が3つの見出しで書かれ、12件とも、いつ見直すかを書いていない。GitHub issue 132（作業の順番）は、このうち10件を「まれな場面でだけ起きるので置くもの」に、1件を「bot なので保留」に、1件を「依頼者が決めるもの」に分け、いつもう一度見るかは書いていない。

## 範囲の外

- `github-bot/` と `product-brief.md` は変えない。
- 起票するかしないかの決まりと、直す順番を頻度と1回の損失から依頼者が決めることは変えない。
