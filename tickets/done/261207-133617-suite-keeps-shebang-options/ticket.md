---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "先頭の行のオプション（-o errexit、-u など）に頼る製品の全体試験を、途中で失敗しても通ったと記録しない（GitHub issue 138、139）"
created_at: "2026-12-07T13:36:17Z"
started_at: 2026-12-07T14:05:00Z # Do not modify manually
closed_at: 2026-12-07T16:10:14Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 先頭の行のオプション（`-o errexit`、`-u` など）に頼る全体試験を、途中で失敗しても通ったと記録しない

[完了条件](scope.md)

## 解決したいこと（GitHub #138、#139）

pdh を入れた製品で、`scripts/test-all.sh` の先頭の行が `-e` 以外の書き方やオプションで「途中で失敗したら止まる」「値の無い変数を読んだら止まる」などを決めているとき、pdh が回す全体試験ではそのオプションが効かない。製品の人が自分の端末で `./scripts/test-all.sh` と打つと失敗する版に、`suite-pass` が付く。

- #138: 先頭の行が `#!/bin/bash -o errexit` のとき。#134 の直しは、先頭の行の `-` 1つで始まる語に `e` があるかで見分けるので、`-o errexit` を見分けない。`next` の全体試験は `bash scripts/test-all.sh` で起こされ、PM や bot が手で打つ `bash scripts/test-all.sh` の回も、ヘルパーの1行があれば通った記録になる。
- #139: 先頭の行が `-e` 以外のオプション（`#!/bin/bash -eu` の `-u`、`-o pipefail` など）を渡しているとき。`next` の全体試験は `bash -e scripts/test-all.sh` で起こされ、`-u` などは効かない。その回は、ヘルパーの1行があれば通った記録にもなる。

失敗した試験があるのに完了の承認を求められる。Brief の許せない失敗（確かめていない AC や、満たしていない AC があるのに完了と言われる）に当たる。

## 1つのチケットにした理由

2つの issue は同じ3か所を直す。先頭の行を読む `scripts/pdh.py` の `suite_shebang_errexit`、全体試験を起こす `scripts/pdh_worker.py` の `launch_suite`（486 行）、ヘルパーの1行が記録するかを決める `scripts/pdh.py` の `suite_entry`（622 行）。#138 の直し（`-o errexit` を errexit と見分ける）は、#139 の直し（先頭の行のオプションをすべて効かせ、すべて効いた回だけを記録する）の1つの場合になる。分けると、先に閉じたチケットで書いた見分け方と試験を、次のチケットで書き直すことになり、読み手と全体試験と main の番を2回ずつ使う（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。AC の行ごとに、どの issue の場面かを書くので、証拠は issue ごとに分かれる。

## 今のコードで分かったこと（aa84cd1 の scripts。起票したときの main ecd3ab6 も scripts は同じ）

- `scripts/pdh_worker.py` の `launch_suite`（477〜495 行）は、`suite_shebang_errexit` が真なら `bash -e scripts/test-all.sh`、偽なら `bash scripts/test-all.sh` を起こす。`bash <ファイル>` で起こすので、先頭の行のほかのオプションは読み飛ばされる。worker が終了コード 0 で終わると、`scripts/pdh_next.py` の `suite_turn`（270〜275 行）が `suite-pass` を書く。
- `scripts/pdh.py` の `suite_shebang_errexit`（496〜505 行）は、先頭の行の `-` 1つで始まる語に `e` があるかだけを見る。`-o errexit` は偽になる。
- ヘルパーの1行は `$-`（flags）と、bash のときは `set +o; shopt -p` の出力（settings）を `suite_entry` に渡す。`suite_entry`（568〜629 行）は settings から本体を回すオプションを決め（errexit だけは、bash がコマンド置換で外すので flags の `e` から決める。581〜582 行）、622 行で「flags に `e` があるか、先頭の行が `-e` を渡していないか」のときだけ記録する。
- 使い捨ての製品で再現した（main 6183c95 の scripts。aa84cd1 と同じ）: 先頭の行が `#!/bin/bash -o errexit`・`#!/bin/bash -eu`・`#!/bin/bash -e -o pipefail` の3つとも、`./scripts/test-all.sh` は終了コード 1、`next` の worker は終了コード 0 で、`next` が `suite-pass` を書いた。ヘルパーの1行があるものは `.git/pdh-suite/` に通った記録も残った。手で打った `bash scripts/test-all.sh`（`-o errexit`、`-u`）と `bash -e scripts/test-all.sh`（`-eu`、`-e -o pipefail`）も記録を残し、そのあとの `./scripts/test-all.sh` は「Suite passed at …」で終了コード 0 になった。
- macOS は先頭の行の語を空白で分けて interpreter に渡すので、`-o errexit`・`-e -u`・`-e -o pipefail` が動く。Linux は1つにまとめて渡すので、これらは `./` で回らない（終了コード 1〜2）。`-eu` と `#!/usr/bin/env -S bash -o errexit` は両方で動く。
- `#!/bin/zsh -f` の `-f` は zsh では「rc ファイルを読まない」、bash では「グロブを展開しない」で意味が違う。bash と sh 以外を指す先頭の行のオプションを bash に渡すと、前の版で通っていた全体試験の結果が変わりうる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- #113 の本文の「しないこと」: 製品の既存の `scripts/test-all.sh` は書き換えない。全体試験を起動し直さない。鍵に shell や shell のオプションを入れない。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、#138・#139 の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/`（aa84cd1 の `pdh/`）が起こす。pdh の repo の `scripts/test-all.sh` の先頭の行は `#!/usr/bin/env bash` でオプションを渡さないので、このチケットの全体試験の起こし方は変わらない。このチケットの版の worker とヘルパーの動きは、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。PM は、読み手の指摘を直しに回す前に、1件ずつ上のコードレビューの定義と PDH 原則の4に照らす。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は #113・#134 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- 製品の既存の `scripts/test-all.sh` とヘルパーの1行（INSTALL.md の形）を書き換えること。
- 鍵に shell や shell のオプションを入れること。
- push、PR、GitHub への書き込み。
