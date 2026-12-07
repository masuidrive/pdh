---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Brief の書き方の決まりの2文を、pdh 自身の Brief の許せる失敗と費用の形に合わせる（GitHub #136）"
created_at: "2026-12-07T14:53:57Z"
started_at: 2026-12-07T15:01:21Z # Do not modify manually
closed_at: 2026-12-07T15:37:26Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# Brief の書き方の決まりを、pdh 自身の Brief の許せる失敗と費用の形に合わせる

[完了条件](scope.md)

## 解決したいこと（GitHub #136）

PDH が示す Brief の書き方（`skills/pdh/references/brief.md`）は「許せる失敗は、起きてよい頻度と1回の損失を数字で書く」と言い、項目の名前を「許せる費用」と書く。一方、pdh 自身の `product-brief.md`（依頼者が 12/05 に書き直した）の許せる失敗は「頼んだ人が受け入れて known-limits に書いた制約の範囲で、思いどおりに動かない場面がある」で数字が無く、項目の名前は「費用」。どちらに合わせるかが文書から決まらない。pdh 自身の Brief を変えるとき、例として読むとき、端の場面を AC に入れるかを決めるときに迷う。

## 今の文書で分かったこと（main 660cf4c）

- `skills/pdh/references/brief.md` の9行「Brief を作るときは許せない失敗・許せる費用・外部制約と、製品の判断が変わる具体例も書く。」、10行「許せる失敗は、起きてよい頻度と1回の損失を数字で書く。」。この2文は、#123（55cdf91）で SKILL.md から意味を変えずに移したもの。SKILL.md に入ったのは 11/30 の a087298 で、commit の本文では「記録は弱いか件数なし」の区分にあり、効果は測っていない。
- `tests/gate/test_pdh_status.py` の `test_skill_points_to_brief_rules_and_the_reagreement_instructions`（56・57行）が、この2文が brief.md にあり SKILL.md の PDH-agree-scope に無いことを、文のまま確かめている。この試験は `tools/test-shared-gate.sh` が候補の `skills/` を使い捨ての製品の `pdh/` に写して回す。
- `install.py` は、配布元で追跡しているファイルのうち製品側のもの以外を製品の `pdh/` に置き（`release_files`）、`.claude/skills/pdh` と `.agents/skills/pdh` を `../../pdh/skills/pdh` へのリンクにする（`SKILL_ALIASES`）。入れ替えも同じ関数を通る。
- 12/05 の pdh 自身の Brief の書き直し（ead5688）の commit の本文: 「バグは許せる失敗に置かない。見つかったバグは起票し、直す順番は起きる頻度と1回の損失から頼んだ人が決める」。

## 依頼者が決めたこと（このチケットで使うもの）

- 会話の Q260=1（2026-12-07。依頼者の言葉「260=1」）: 決まりを pdh 自身の Brief に合わせる。brief.md の2文を「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。」と「許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く。」に変え、その文を確かめている試験も直す。pdh 自身の `product-brief.md` と SKILL.md は変えない。監督は会話に出すときに選択肢の順を入れ替えたので、会話の 1 は PM の下書き（`tmp/Q260.md`）の 2 にあたる。記録の番号は requests.md の Q1。
- 会話に出した 1 の文（監督が書いたもの）: 「決まりを pdh 自身の Brief に合わせる。書き方の決まりの文を『許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く』に変えます。得るもの: すべての製品の PM が、あなたが 12/05 に決めた考え方（許せる失敗はバグの割合ではなく、受け入れた制約）で Brief を作ります。製品の持ち主に数字を聞かずに済みます。失うもの: PM が端の場面を AC から外すときの物差しが、known-limits に書いた制約だけになります。この変更は、PDH を入れたすべての製品に届きます。」
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。コードレビューの定義は GitHub #113 の2つ目のコメント。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- AC の読み手が挙げた「AC が扱っていない場面」は、#136 の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
- 読み手の指摘は、直しに回す前に、(1) 直す前の版でも同じ動きなら直さずに受け入れて起票の候補にする（Q139=1「示せない指摘と、前の版でも動かなかったものは起票する」）、(2) AC の文に照らして満たしていないと言えないなら直さない、(3) 直すのは AC を満たしていないものと、このチケットの変更で壊したものだけ、の順で照らす。

## しないこと

- pdh 自身の `product-brief.md` と `skills/pdh/SKILL.md` は変えない（Q260=1）。
- brief.md の9行の「製品の判断が変わる具体例も書く」と、pdh 自身の Brief に具体例にあたる文が無いことの食い違いは扱わない。#136 の起きることに入らないので、起票の候補にする。

## 閉じたあとにすること

- この repo の `pdh/`（導入済みの写し）を、閉じた版に入れ替える。
