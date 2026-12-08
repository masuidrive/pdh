---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AC の範囲を「など」で開いたまま合意を聞かず、Brief の書き方の決まりから具体例を外して pdh 自身の Brief に合わせる（GitHub issue 143）"
created_at: "2026-12-07T23:10:30Z"
started_at: 2026-12-07T23:18:04Z # Do not modify manually
closed_at: 2026-12-08T00:26:48Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# AC の範囲を「など」で開いたまま合意を聞かず、Brief の書き方の決まりを pdh 自身の Brief に合わせる

[完了条件](scope.md)

## 解決したいこと（GitHub issue 143）

1. AC の文が、`など` で終わる例や、コードが見分けない形まで含む一覧で範囲を開いたまま、合意を通る。実装のあとで反例の読み手や差分の読み手がその範囲に入る形を挙げると、PM は直すか known-limits で打ち消すかになり、完了の承認の前に直しと再合意が続く。12/07〜12/08、GitHub issue 138・139 のチケット（261207-133617-suite-keeps-shebang-options）で、監督が完了の承認を2回差し戻した（1回目は AC の「bash か sh を指す（… `など`）」に反例の読み手の `env -S LC_ALL=C bash -eu` が入ると読めたため、2回目は AC のオプションの一覧にコードが調べない `H`・`m`、`+` で始まる語が入っていたため）。完了の承認の依頼から閉じるまで約1時間15分（12/08 00:15〜01:30）かかった。
2. Brief の書き方の決まり（`skills/pdh/references/brief.md` の9行）は「製品の判断が変わる具体例も書く」と言うが、pdh 自身の Brief（`product-brief.md`）には具体例にあたる文が無い（12/05 の ead5688 より前の Brief には「たとえば端末で開いたままの作業をスマートフォンから続ける製品なら…」があった）。GitHub issue 136 で決まりの2文を pdh 自身の Brief に合わせたとき、この1か所は起きることに入っていなかったので残った。

## 今のコードと記録で分かったこと（main 6375771）

- 合意の前の検査は `scripts/pdh.py` の `check_ac_confirmations` が持ち、`scripts/pdh_status.py` の `inspect`（913行）と `ready`（`ticket_validation`、701行）の両方が呼ぶ。AC の行（`scope.md` の `- ` で始まる行）ごとの `ac-check` と、`ac-read` の行があるかだけを見る。AC の文の中身は見ない。
- 新しい決まりは `agreed_with(agreed, 印)` で、初回合意の commit の gate がその印を持つときだけ当てる（前の版で合意したチケットは変わらない）。
- 使い捨ての製品で、main 6375771 の scripts に、GitHub issue 138・139 の合意した AC の `など` を含む1行と、`ac-check`・`ac-read` の行を置くと、`status` と `next` は `waiting=human`（合意を聞く番）を返した（`tests/repro-open-ac.sh`）。
- GitHub issue 138・139 の AC の読み手 ac-read-1 は 710553b の scope を読んだ。その AC には「（`#!/bin/bash`、`#!/bin/sh`、`#!/usr/bin/env -S bash` `など`）」があったが、読み手の指摘に入らなかった。PM が読み手のあとに書き直した文には、もう1つ `など`（「`-O 名前` や `-l` だけを渡すもの `など`」）が入り、それはどの読み手も読んでいない。AC の読み手は合意の前に1回（`scripts/pdh_next.py` の `ONCE`）。
- 2回目の差し戻しの一覧（`set` が受け付ける1文字 `abefhkmnptuvxBCEHPT` と `-o 名前`）は、読み手の指摘 (2-5)（「`-` に続く1文字」は `-l`・`-i` も入ると読める）を受けて PM が書き直したもの。issue が挙げていたのは5つ（`e`・`u`・`-o errexit`・`-o nounset`・`-o pipefail`）で、2回目の再合意でこの5つに狭めた。読み手は依頼の原文を資料に持たない（`goal_sections` は Brief と AC だけ）。
- 読み手の結果を受け取った `next`（`read-used`）は、`ac-read` の行の形と扱いの `needs:`（`pdh_status.forms` の `ac-records`）を出す。PM が読み手の指摘で AC を書き直すのはこの番。
- `skills/pdh/SKILL.md` は 8,492 文字で、試験の上限（8,556 文字）まで 64 文字しかない。
- `tests/gate/test_pdh_status.py` の56行が、brief.md の9行の文をそのまま確かめている。

## 依頼者が決めたこと（このチケットで使うもの）

- 会話の Q260=1（2026-12-07、GitHub issue 136）: Brief の書き方の決まりを pdh 自身の Brief に合わせる。pdh 自身の `product-brief.md` は変えない。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。コードレビューの定義は GitHub issue 113 の2つ目のコメント。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。coding bot（`github-bot/`）は触らない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、仕組みで成り立つかを考えて決め、試験で確かめる。LLM が動く所（PM、worker、読み手）は、ゴールと要る資料を必ず渡す、頼む文を少なくする、ステップと戻り道を少なくする、の3つで決める。ベンチの1回の結果は、起きうる失敗の例として使う。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか起票の候補にする（依頼者には聞かない）。
- 読み手の指摘は、(1) 直す前の版でも同じ動きなら直さずに起票の候補か known-limits にする、(2) AC の文に照らして満たしていないと言えなければ直さない、(3) 直すのは満たしていない AC と、このチケットの変更で壊したものだけ、の順で照らす。

## しないこと

- ステップと読み手を足さない。AC の読み手に頼む文（`scripts/pdh_next.py` の `ASKS`）は変えない。
- 数えるのは AC の行の `など` だけ。ほかの言い方で範囲を開いた AC と、依頼に要る以上のものを挙げた一覧は数えない。
- pdh 自身の `product-brief.md` と `skills/pdh/SKILL.md` は変えない。`github-bot/` は変えない。

## 閉じたあとにすること

- この repo の `pdh/`（導入済みの写し）を、閉じた版に入れ替える。
