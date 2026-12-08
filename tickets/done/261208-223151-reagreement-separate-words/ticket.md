---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "再合意を求める番の status と next も、依頼者がすでに決めた向きと PM の解釈を見出しで分け、依頼者の言葉に出典を添えるよう案内する（GitHub issue 169）"
created_at: "2026-12-08T22:31:51Z"
started_at: 2026-12-08T22:39:03Z # Do not modify manually
closed_at: 2026-12-08T23:53:14Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 再合意の依頼では、依頼者がすでに決めた向きと PM の解釈を分けるよう案内しない

[完了条件](scope.md)

## 解決したいこと（GitHub issue 169）

PDH を入れた製品で、合意のあとに AC を変えるとき、PM は依頼者に再合意を求める。初回合意を聞く番では、97f038f（GitHub issue 156 の直し）から、`pdh.py status` と `pdh.py next` が `needs:` の行で「依頼者がすでに言葉で決めた向き（依頼の原文、issue の本文に書いた直し方、前の問いの答え）を写した部分と、PM が解釈して足した部分を見出しを分けて示す。依頼者の言葉には出典を添える」と案内する。再合意を求める番では、`re-agreement` の行の形を示すだけで、この案内が出ない。依頼者は、再合意の依頼のどこが自分の決めたことの写しで、どこが PM の解釈なのかを自分で見分けて読むことになり、見分けられないまま答えると、決めていない範囲の変更を受け入れることがある（Brief の許せない失敗「合意のあとで、頼んだ人が選んでいないのに範囲を変えられる」に近い）。

issue の本文（監督か PM が書いたもの。依頼者の言葉ではない）は、「再合意でも、どこが依頼者の決めたことで、どこが PM の解釈なのかが分かるよう、同じ案内が出るはず」と書いている。

## 今のコードで分かったこと（main a002de1。scripts と USAGE.md は 88b00e4 と同じ）

- 再合意を求める番は、`scripts/pdh_status.py` の `inspect` の 1038〜1044 行だけが返す。初回合意の記録があり、合意した版の Brief・scope・`ac-check` の検査が通らないとき（合意した版から Brief か `scope.md` が変わり再合意の記録が無い、変えた AC の `ac-check` の行が無い、再合意した AC に `など` で開いた範囲がある）に、`step=PDH-agree-scope waiting=agent`、`missing: 合意した版の Brief・scope・ac-check（…）`、`next:`（`next` では `needs:`）に `- re-agreement | …` の行の形を返す。key は `ac-records` か `open-ac-range`。
- `needs:` の行は `forms`（364〜452 行）が key ごとに返す。`ac-records` は合意の前（`not agreed`）だけ行を返し（371 行）、`open-ac-range` の分岐は無い。そのため再合意を求める番の `needs:` は、`status` では0行、`next` では `next:` と同じ文の1行（`scripts/pdh_next.py` の 565〜566 行）だけになる。初回合意を聞く番（key `human-agreement`）は 385〜393 行で、依頼者の言葉と PM の解釈を分ける行を返す。
- 使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture）で、合意のあとに `scope.md` を変えた番、Brief を変えた番、`など` を含む AC で再合意を記録した番の3つで `status` と `next` を打つと、どれも依頼者の言葉と PM の解釈を分ける案内は出なかった（初回合意を聞く番では出た）。
- `USAGE.md` の「実装中にACを見直すとき」（45〜59 行）は、再合意を聞く問いの書き方（手順2: 維持と変更の結果を並べる）を書くが、依頼者の言葉と PM の解釈を分ける文は無い。`skills/pdh/SKILL.md` の PDH-agree-scope の「次へ」と `skills/pdh/references/brief.md` の 22 行がこの節を指す。
- `USAGE.md` の手順と SKILL.md の「次へ」は、依頼者が変更を選んでから `scope.md` を改訂する順を書いている。この順では、再合意を聞く時点で `scope.md` はまだ変わっておらず、`status` と `next` は再合意を求める番を返さない（実装やレビューの番のまま）。`status` の再合意を求める番の文は、逆に `scope.md` を先に変えてから聞く順を書いている。どちらの順でも PM に案内が届くよう、`status`・`next` と `USAGE.md` の両方に案内を置く案にした（AC1・AC2）。

## 保証したいこと

再合意を求める番（`missing:` が `合意した版の Brief・scope・ac-check（` で始まる番）の `status` と `next` は、初回合意を聞く番と同じ案内（依頼者の言葉の写しと PM の解釈を見出しで分け、出典を添える）を `needs:` の行で出す。`forms` が返す行なので、`status` と `next` は同じ行を出す。

この保証に入らないもの: PM が実際に依頼の本文を分けて書くかどうか（LLM が書く所で、保証できない）。依頼の本文を `request open` が機械で分けること（どこが依頼者の言葉かは PM しか決められない。97f038f のチケットでも扱わなかった）。

## 依頼者が決めたこと（このチケットで使うもの）

- 「GitHub issue 169 は GitHub issue 170 が閉じたあと直す」（12/09、会話の Q469=1）。GitHub issue 170 は 88b00e4 で閉じた。直し方は決めていない。このチケットの AC が直し方の案で、合意で決める。
- GitHub issue 156 の直し方（12/08、会話の Q370=1）: 「人が答える形は変えない。そのうえで答えやすくする。合意の依頼では、依頼者がすでに言葉で決めた向き（issue の本文に書いた直し方、前の問いの答え）と、PM が解釈して足した部分を分けて示す」。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。LLM が動く所（PM）は保証できないので、要る資料を渡し、頼む文を少なくする。

## 決めたことの出典

- 依頼者の言葉は、会話の Q469 と Q370 だけ。
- GitHub issue 169 の本文は監督か PM が書いたもので、依頼者の言葉ではない。AC1 はその「同じ案内が出るはず」を起点にした。
- AC2（`USAGE.md`）は issue の本文に無い。PM が、`USAGE.md` の順では再合意を聞く時点で `status` が再合意の番を返さないことを調べて足した。

## AC のほかにすること

- 無し。

## このチケットで扱わないこと

- 人が答える形と、再合意の記録の行（`re-agreement` の欄）を変えること。ステップ、記録の行の種類、読み手を足すこと。
- 依頼の本文を `request open` が機械で分けること。
- 再合意を聞く依頼の `request open` の印や、Brief の差分の行を求める検査（初回合意の依頼だけにある）を再合意に広げること。
- `skills/pdh/SKILL.md`、`scripts/report-prompt.txt`、`github-bot/` を変えること。
- push、PR、GitHub への書き込み。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。入れ替えは監督が渡す close の番の手順に従う。

## 結果

- AC1: `scripts/pdh_status.py` の `forms` が、初回合意のあとに再合意を求める番（key `ac-records` か `open-ac-range` で、初回合意の記録があるとき）に、初回合意の番の案内の `合意の依頼では、` を `再合意の依頼では、` に替えた1行を返すようにした。2つの文は同じ変数から作る。`status` と `next` の両方の `needs:` に出る（実装 4b79cce）。
- AC2: 配布元の `USAGE.md` の「実装中にACを見直すとき」の手順2に、再合意の問いで依頼者の言葉と PM の解釈を見出しで分け、出典を添える文を足した（4b79cce）。
- 試験: `tests/gate/test_pdh_status.py` に、合意のあとに Brief を変えた番の試験を足し、scope を変えた番と `など` を含む AC で再合意を記録した番の試験で、AC1 の行を一字も違わずに照らすようにした。初回合意の番と合意の前の番には再合意の行が出ないことも照らす。初回合意の版の scripts ではこの4件が落ちる。AC2 はチケットの試験 `tests/usage_169.py` で照らした。
- 読み手: AC の読み手の指摘で AC1 を文字列で決まる形にし、AC2 の `USAGE.md` を配布元のものと明記した。反例の読み手と差分の読み手は、どちらも AC を満たさない所なし（ok）。
- 全体試験: 43d2317 で exit 0（suite-pass）。
- 起票の候補（監督が閉じるときに行き先を決める）: 再合意の番には、依頼を `pdh.py request open` で開く `needs:` の行が無い（初回合意の番にはある）。直す前の版から同じ。
