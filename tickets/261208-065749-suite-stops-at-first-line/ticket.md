---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "next の全体試験が scripts/test-all.sh の1行目で本体の前に止まったとき、案内でそれと1行目を直せば回ることを示す（GitHub issue 162）"
created_at: "2026-12-08T06:57:49Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# next の全体試験が `scripts/test-all.sh` の1行目で本体の前に止まったとき、案内でそれと1行目を直せば回ることを示す

[完了条件](scope.md)

## 解決したいこと（GitHub #162）

`pdh.py next` の全体試験（PDH-check-readiness）は、実行権限があり1行目が `#!` で始まる `scripts/test-all.sh` を `./scripts/test-all.sh` として起こす（GitHub #144 の直し、b53de3b から）。1行目を OS や1行目のプログラムが受け付けない形（例 Linux の `#!/bin/bash -e -u`）では、本体が1行も回らずに 0 以外で終わる。そのときの `next` の案内は、本体の試験が落ちたときと同じ「commit … の全体試験が exit N で止まった。出力は …」「出力を確認し、… next をもう一度実行する」で、本体の前の1行目で止まったことを示さない。PM が、本体の試験が落ちたと読んで、落ちていない試験やコードを探す（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。

12/08 に依頼者が、「ある条件のときだけ起きるもの」を直すと決めた（会話の Q373 への答え。監督の説明ページで #162 はその分類に入っていた）。

## 先に決めた、保証すること

全体試験を `./scripts/test-all.sh` として起こして 0 以外で終わったとき、`next` が「1行目で止まり、本体は回っていない」と案内するのは、その1行目だけを書いたファイルを同じ起こし方で起こしても 0 以外で終わったときだけ。

これを、1行目の形を数え上げずに、次の仕組みで成り立たせる。

- 1行目をどう読むか（語を分けるか、env の `-S`、どの shell か）は、OS と1行目のプログラムが決める。`next` は、1行目だけを書いた（本体の行が無い）ファイルを作り、全体試験と同じく OS にパスで起こさせる。OS が1行目のプログラムを起こせないときと、shell（sh・bash・dash・zsh）が受け取ったオプションを受け付けないときは、本体を読む前に止まるので、本体が無くても同じく止まる。本体が無いファイルは、本体の試験を回さない。本体が空のプログラムを誤りにする1行目のプログラム（例 `#!/usr/bin/make -f`）では、本体まで進んでいても1行目だけのファイルが止まる。
- 1行目だけのファイルを起こすのは、全体試験が 0 以外で終わったときだけ。通った回の時間と動きは変わらない。

## 今のコードで分かったこと（bf5bb4c の scripts。699bb77 から変わっていない）

- `scripts/pdh_worker.py` の `launch_suite`（492〜512 行）は、`pdh.suite_runs_itself`（`scripts/pdh.py` 684〜690 行。先頭2バイトが `#!` で実行権限がある）なら `./scripts/test-all.sh` を、そうでなければ `bash <1行目の語> scripts/test-all.sh` を、`scripts/spawn-worker.sh` で切り離して起こす。spawn-worker は bash の subshell で `exec` し、stdin は `/dev/null`、stdout・stderr はファイル。起こし方は worker の記録に残さない。
- `scripts/pdh_next.py` の `suite_turn`（243〜302 行）は、終わった全体試験の終了コードが 0 以外なら、どの起こし方でも同じ案内を返す（277〜281 行。`reason=test-failed`、`did: commit … の全体試験が exit N で止まった。出力は …`、`needs: 出力を確認し、… next をもう一度実行する`）。
- 再現（ubuntu:24.04 の container、bash 5.2。tests/gate の試験の部品で `next` を回した）: `#!/bin/bash -e -u` は exit 1（stderr `/bin/bash: - : invalid option`）、`#!/usr/bin/env bash -eu` は exit 127（`/usr/bin/env: 'bash -eu': No such file or directory`）、本体が `exit 2` の `#!/bin/bash` は exit 2。3つとも `next` の `did:` と `needs:` は、終了コードのほかは同じ文だった。
- 試作（scratchpad。commit していない）: 1行目だけを書いたファイルを、spawn-worker と同じく bash の `exec` でパスから起こした。ubuntu:24.04 では、`#!/bin/bash -e -u`・`#!/usr/bin/env bash -eu`・`#!/bin/sh -e -u`・`#!/bin/bash -o errexit`・`#!/bin/bassh`・CRLF の `#!/bin/bash` で、全体試験と同じ終了コードで止まった。macOS では、`#!/bin/bassh` と CRLF の `#!/bin/bash` だけが止まった。本体まで進む1行目（`#!/bin/bash`、`#!/usr/bin/env -S bash -eu`、`#!/usr/bin/env -S -i bash -eu`、`#!/bin/bash -l`、`#!/bin/zsh`、`#!/usr/bin/env python3`、macOS の `#!/bin/bash -e -u`）は、両 OS で 0 で終わった。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/08: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373 への答え）。
- 全体試験を起こす形（`./scripts/test-all.sh`）は GitHub #144 で決めたもの。このチケットでは変えない。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、#162 の起きることを直すのに要るものだけを AC に入れる。それ以外は known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## AC のほかにすること

- `docs/known-limits.md` に、AGENTS.md の「新しく制約を受け入れたら、同じ形で1行足す」に沿って2行足す。
  - 本体まで進んで落ちたのに、`next` が「1行目で止まり本体は回っていない」と案内する場面が2つある。(a) 本体が空のプログラムを誤りにする1行目のプログラム（例 `#!/usr/bin/make -f`。macOS で、1行目だけのファイルも本体まで進んだファイルも exit 2 で終わることを確かめた）。ヘルパーの1行は sh の構文なので、ヘルパーのある製品の1行目は sh の仲間を指し、(a) は起きない。(b) 結果を受け取る `next` の環境変数が、全体試験を起こした `next` と違い、1行目のプログラムが見つからなくなるとき（例 `#!/usr/bin/env` のあとの名前が、受け取る側の PATH に無い）。
  - 全体試験が 0 以外で終わったときに1行目だけのファイルを起こすので、1行目が読ませる起動ファイル（`BASH_ENV` が指すファイル、`-l` の login の profile）がもう1回読まれる（known-limits の「ヘルパーが記録可否を調べるため同じファイルをもう一度起こす」行と同じ種類）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/` が起こす。pdh の repo の `scripts/test-all.sh` は1行目が `#!/usr/bin/env bash` で実行権限があり、本体まで進む。このチケットの版の `next` の動きは、`tools/test-shared-gate.sh` と同じく候補の `scripts/` を使い捨ての製品の `pdh/` に入れて、macOS と ubuntu:24.04 の container で確かめる。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は GitHub #144 のチケットと同じ。

## このチケットで扱わないこと

- 全体試験を起こす形（`./scripts/test-all.sh`、実行権限が無いときの `bash` の形）を変えること。
- 製品の `scripts/test-all.sh` とヘルパーの1行（INSTALL.md の形）を書き換えること。
- `github-bot/` を変えること。
- push、PR、GitHub への書き込み。
