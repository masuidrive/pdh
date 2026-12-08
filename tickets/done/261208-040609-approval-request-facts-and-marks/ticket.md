---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了承認の依頼に、合意のあとに足した known-limits の行と機械で確かめたことの節を足し、合意の依頼で依頼者の言葉と PM の解釈を分け、依頼の印を確かに付ける（GitHub issue 159・156・150）"
created_at: "2026-12-08T04:06:09Z"
started_at: 2026-12-08T04:19:15Z # Do not modify manually
closed_at: 2026-12-08T08:42:12Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了承認の依頼に、合意のあとに足した known-limits の行と機械で確かめたことの節を足し、合意の依頼で依頼者の言葉と PM の解釈を分け、依頼の印を確かに付ける

[完了条件](scope.md)

## 解決したいこと（GitHub #159・#156・#150）

3つとも、人（依頼者）に聞く依頼の文と、依頼の印の話。依頼者は 12/08 に、この3つを1つのまとまりとして始めると決めた（会話の Q372=1）。

- GitHub #159: 初回合意のあと、差分の読み手の番や反例の読み手の番で、PM が製品の known-limits に行を足すことがある。完了承認を聞く番の `pdh.py status` と `pdh.py next` の案内には、合意のあとに足した known-limits の行を完了承認の依頼に並べる文が無い。依頼者が見ないまま、その制約を含む版で閉じられることがある（Brief の許せる失敗は「頼んだ人が受け入れて known-limits に書いた制約」）。
- GitHub #156: AC の合意と完了の承認の依頼の文が、依頼者が見るべき部分と見なくてよい部分を分けていない。合意の依頼では、依頼者がすでに言葉で決めた向き（issue の本文に書いた直し方、前の問いの答え）と、PM が解釈して足した部分が分けて示されない。完了承認の依頼では、機械で分かること（ベースのブランチとぶつかるか、全体試験を通した版と候補版の製品が同じか、チケットの試験が初回合意の版で落ちるか）の結果が、決まった場所にまとまっていない。
- GitHub #150: 完了承認の番に `pdh.py request open --to human` で開いた依頼の `requests.md` の印が、`#approval` ではなく `#question` になることがある。印が `#question` のままだと、依頼者が返事をしても、`status` はその返事を完了承認の返事として扱わない。`request open` は、印を決めるための番の判定に失敗しても、知らせを出さずに `#question` を付ける。

## 依頼者が決めた直す形

- #156（12/08、会話の Q370=1）: 「人が答える形は変えない。そのうえで答えやすくする。合意の依頼では、依頼者がすでに言葉で決めた向き（issue の本文に書いた直し方、前の問いの答え）と、PM が解釈して足した部分を分けて示す。完了承認の依頼では、機械で分かる確かめの結果を決まった場所にまとめる」。決まりで決まる問いを agent に任せる設定や、承認を照らす読み手は足さない（Q370 の 2 は選ばれなかった）。
- #159・#150 の直し方は、依頼者は決めていない。このチケットの AC が直し方の案で、合意で決める。

## 今のコードで分かったこと（main a853417 の scripts。45a1bd5 から scripts・skills・checks は変わっていない）

- #150 の起き方を1つ再現した。完了承認の番の `request open` は、`scripts/pdh_request.py` の 181〜187 行で `pdh_status.judge` を呼んで印を決める。完了承認の番まで進むと、`judge` は `scripts/pdh_status.py` の 1104 行で `run_ready` を呼ぶ。`run_ready`（739〜755 行）は、チケットのディレクトリの lock を `LOCK_NB` で取れないと `Failed("busy")` を投げ、子の `pdh.py ready` も、lock を取れないと `validation is already running` で止まる（`scripts/pdh.py` の 820〜838 行）。前者は `request open` の 185 行の `except Exception` が飲み、後者は `judge` が `PDH-check-readiness` の agent の番を返す。どちらでも印は `question` になり、出力には何も出ない。
  - 使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture で完了承認の番まで記録を作ったもの）で、チケットのディレクトリの lock をほかのプロセスが持つあいだに `request open` を打つと、印は `#question` になり、出力はふだんと同じだった。直前と直後の `status` は、どちらも `step=PDH-close-ticket waiting=human` を返した（issue の本文の 12/08 の様子と同じ）。
  - `status` を2つ並行して回し続けながら `request open` を12回打つと、7回が `#question` になった。
  - 12/08 の1回が同じ起き方だったかは分からない（記録が無い）。同じ worktree で PM か hook か監督が `status` を並行して打つと起きる。
- #159: 同じ Fixture で、初回合意のあとに `docs/known-limits.md`（Fixture の `pdh/scripts/pdh-prose.txt` に載っている）に行を足して完了承認の番まで進めると、`status` と `next` の出力のどこにも、その行も known-limits の語も出なかった。完了承認の番の `needs:` は、`scripts/pdh_status.py` の `approval_needs`（418〜430 行）が返す「報告を書く前に読む記録」の1行と、報告のプロンプト（`scripts/report-prompt.txt`。`.pdh-config.json` の `prompts.report` があればそれで置き換える）の各行だけ。
- #156（完了承認）: 同じ出力に、機械で確かめたことをまとめる場所の案内は無い。完了承認の番は、`run_ready`（`pdh.py ready` の検査。閉じたほかのチケットの検査を除く）が通ったときにだけ返る。`ready` は、全体試験を通した版（`suite-pass`）と AC ごとの証拠の版が候補版の製品を覆うことを照らす。チケットの試験が初回合意の版で落ちるかは、どの記録にも無く、PM が自分で回して本文に書いている（GitHub issue 145 のチケットの完了承認の依頼）。
- #156（合意）: 初回合意を聞く番の `next:`（`scripts/pdh_status.py` の 966〜973 行）と `needs:`（`forms` の 352〜358 行）は、見せるもの（誰が何をできるようになるか・AC の全文・今回やらないこと・確かめられなかった前提・PM が決まりで選んだこと）を挙げるが、依頼者の言葉の写しと PM の解釈を分ける文は無い。
- 合意の依頼には、Brief の差分の行が無いと `request open` が止める仕組みがある（`scripts/pdh_request.py` の 188〜194 行）。依頼の本文の `{Q}` は `request open` が番号に置き換える。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/08: #159・#156・#150 を1つのまとまりとして始める（会話の Q372=1）。#156 は上の形（会話の Q370=1）。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める。LLM が動く所（PM、worker、読み手）は保証できない。ゴールと要る資料を必ず渡す、頼む文を少なくする、ステップと戻り道を少なくする、の3つで決める。
- この repo（pdh の配布元）で PM が動くときは、PM は GitHub に書き込まない。読み手が挙げたバグも、PM は起票せずに報告に並べ、監督が起票する。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/` が起こす。このチケットの版の `status`・`next`・`request` は、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。

## AC のほかにすること

- `scripts/README.md` の `request open` の説明（1行目の形）を、新しい1行目と、完了承認の依頼に足す2つの節に合わせて書き直す。
- ベースのブランチとぶつかるかは、並行している GitHub issue 152 のチケットが `ready` に入れる。このチケットの `## 機械で確かめたこと` の節に、その結果の行を足せる形にしておく（行を作る関数を1つにする）。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は、これまでのチケットと同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- 人が答える形（選択式の `Qn=1` など）を変えること。決まりで決まる問いを agent に任せる設定、承認を照らす読み手、ステップ、記録の行の種類を足すこと。
- ベースのブランチとぶつかるかを調べる仕組み（GitHub issue 152 のチケットが作る）。
- チケットの試験を初回合意の版で回す仕組み（今はどの記録にも無い。作るなら別のチケット）。
- 合意の依頼を `request open` が機械で分けること（どこが依頼者の言葉かは PM しか決められない）。
- 完了承認の番に開いた別の問い（報告のプロンプトが別の番号で聞かせる DB の変更の問い）が印 `#approval` になること（直す前の版から同じ）。その問いにも2つの節が付く（`request open` は問いの種類を見分けない）。
- 再合意の依頼で、依頼者の言葉と PM の解釈を分ける案内（再合意の記録の欄で PM の案はすでに分かれている。起票の候補）。
- 並行して打った `status` と `next` が `error=busy` か、`ready` の lock の失敗を理由に `PDH-check-readiness` を返すこと（直す前の版から同じ。止まった理由は出力に出る）。
- `skills/pdh/SKILL.md`、`scripts/report-prompt.txt`、`github-bot/` を変えること。
- push、PR、GitHub への書き込み。
