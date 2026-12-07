---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "先頭の行の -e に頼る製品の全体試験を、途中で失敗しても通ったと記録しない（GitHub issue 134）"
created_at: "2026-12-07T10:02:54Z"
started_at: 2026-12-07T10:31:33Z # Do not modify manually
closed_at: 2026-12-07T11:40:59Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 先頭の行の `-e` に頼る全体試験を、途中で失敗しても通ったと記録しない

[完了条件](scope.md)

## 解決したいこと（GitHub #134）

pdh を入れた製品で、`scripts/test-all.sh` が先頭の行（`#!/bin/bash -e`）だけで「途中の試験が失敗したら止まる」ようにしていて、本文に `set -e` を書いていないとき、pdh が全体試験を回すと、途中の試験が失敗しても止まらずに進む。最後のコマンドが成功すると、全体試験は通ったと記録される（`suite-pass`）。製品の人が自分の端末で `./scripts/test-all.sh` と打つと途中で止まって失敗になるので、pdh の記録だけが食い違う。

失敗した試験があるのに完了の承認を求められる。Brief の許せない失敗（確かめていない AC や、満たしていない AC があるのに完了と言われる）に当たる。

## 今のコードで分かったこと（a901fa0）

- 全体試験の worker は `scripts/pdh_worker.py` の `launch_suite`（484 行）で `bash scripts/test-all.sh` を起こす。`bash <ファイル>` で起こすと、先頭の行は注記として読み飛ばされ、`-e` は効かない。worker が終了コード 0 で終わると、`scripts/pdh_next.py` の `suite_turn`（270〜275 行）が `suite-pass` を書く。ヘルパーの1行が無い製品でも起きる。
- ヘルパーの1行（`scripts/pdh.py` の `suite_entry`、556〜616 行）は、起こした shell の `$-` に `e` があるときだけ本体を `-o errexit` で回す（569〜570 行）。`bash scripts/test-all.sh` では `$-` に `e` が無いので、本体は失敗のあとも進み、最後が成功すると `.git/pdh-suite/` に通った記録を書く（611〜612 行）。
- その記録は、あとで打つ `./scripts/test-all.sh`（「Suite passed at …」を出して終了コード 0）と、`next`（`pdh_next.py` の 292〜296 行。記録を使って `suite-pass` を書く）が使い回す。PM や bot が手で `bash scripts/test-all.sh` を打った回も同じ。
- 前のチケット（#113、`tickets/done/261206-161232-suite-runs-once-per-tree/`）は、反例の読み手の指摘で `./scripts/test-all.sh` の起こし方の `-e` を保つように直したが、`bash scripts/test-all.sh` は「足す前と同じ終了コード 0」のままにした。pdh 自身の worker がその起こし方で回すことは扱っていない。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- #113 の本文の「しないこと」: 製品の既存の `scripts/test-all.sh` は書き換えない。全体試験を起動し直さない。鍵に shell や shell のオプションを入れない。
- simple とは、Brief を達成するための AC を、最小のコストで実現すること（12/05）。
- AC の読み手が挙げた「AC が扱っていない場面」は、#134 の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/`（a901fa0 の `pdh/`）が起こす。このチケットの版の worker とヘルパーの動きは、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。PM は、読み手の指摘を直しに回す前に、1件ずつ上のコードレビューの定義と PDH 原則の4に照らす。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は #113 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- 製品の既存の `scripts/test-all.sh` を書き換えること。
- 鍵に shell や shell のオプションを入れること。
- push、PR、GitHub への書き込み。
