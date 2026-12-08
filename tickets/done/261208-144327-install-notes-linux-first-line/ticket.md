---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "導入・更新が、Linux では本体の前で止まる scripts/test-all.sh の1行目を note で知らせる（GitHub issue 168）"
created_at: "2026-12-08T14:43:27Z"
started_at: 2026-12-08T15:01:44Z # Do not modify manually
closed_at: 2026-12-08T17:11:51Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 導入・更新が、Linux では本体の前で止まる `scripts/test-all.sh` の1行目を知らせる

[完了条件](scope.md)

## 解決したいこと（GitHub #168）

製品の `scripts/test-all.sh` に実行権限があり、1行目の interpreter の後ろに語が2つ以上ある（例 `#!/bin/bash -e -u`、`#!/usr/bin/env bash -eu`）とき、macOS では本体まで進むが、Linux では本体の前で止まる。Linux（GitHub の coding-bot の runner を含む）で `pdh.py next` が PDH-check-readiness の全体試験を `./scripts/test-all.sh` として起こすと、本体が1行も回らずに 0 以外で終わる。導入・更新（`install.py`、pdh-update）はこの1行目について何も言わないので、PM が気づくのはチケットの終わりの全体試験の番になる。そこで1行目を直して commit すると、AC ごとの証拠と読み手の判定を取り直すことになる（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。

本来は、導入・更新の時点で、その1行目では Linux で本体が回らないことが分かるはず。

12/08 に依頼者が決めた: 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373 への答え）。「直す側の4件（#165〜#168）も並行して進める。#168 は、1行目まわりの約260行をまとめて減らせないかを、一緒に見る」（会話の Q466=1）。

## 今のコードで分かったこと（main 636f8a2）

- `install.py` の `build_plan`（600〜607 行）は、`scripts/test-all.sh` が無ければ1行目が `#!/usr/bin/env bash` の雛形を置き、あってヘルパーの1行が無ければ「結果を使い回すには shebang の次にこの1行を足す」の note を1つ出す。1行目は読まない。ヘルパーの1行があれば、`scripts/test-all.sh` については何も出さない。`main`（800〜810 行）は note を、変更を書く回にも `--check` の回にも、`PDH already up to date` の回にも出す。
- `pdh.py next` は、作業ツリーの `scripts/test-all.sh` に実行権限があり先頭が `#!` なら `./scripts/test-all.sh` として起こす（`scripts/pdh.py` の `suite_runs_itself` 688〜694 行、`scripts/pdh_worker.py` の `launch_suite` 506〜509 行）。それ以外は `bash <1行目のオプション> scripts/test-all.sh` で起こすので、OS は1行目を読まない。
- Linux の kernel は、1行目の interpreter より後ろを1つの語として interpreter に渡す。macOS は空白で分けて渡す。ubuntu:24.04 の container と macOS で、1行目ごとにパスで起こして本体まで進むかを見た（`progress.md` の `ac-check` の行）。
- 使い捨ての製品で再現した（main 636f8a2 の `install.py --check`、macOS と ubuntu:24.04）: 1行目が `#!/bin/bash -e -u`・`#!/usr/bin/env bash -eu`・`#!/bin/bash -o errexit` などでも、出る note はヘルパーの1行の1つだけで、ヘルパーの1行があれば何も出ない。

## 1行目まわりの処理を減らせるか（会話の Q466）

AC を作る前に調べて、`progress.md` の「Q466」の行に書いた。約束を保ったまま消せる行は見つからなかった。約束を落とせば減らせる案が3つあり、どれを採るかを依頼者に聞く（依頼 Q1、会話の Q520）。PM の推奨は減らさないこと。依頼者が減らす案を選んだら、AC を書き直して合意を聞き直す。

## 依頼者が決めたこと（このチケットで使うもの）

- 上の Q373・Q466。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力（性能）を落とさない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- #113 の本文の「しないこと」: 製品の既存の `scripts/test-all.sh` は書き換えない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、#168 の起きることを直すのに要るものだけを AC に入れる。それ以外は known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## 先に決めた、保証すること

導入・更新は、`next` が `./scripts/test-all.sh` として起こすファイル（実行権限があり先頭が `#!`）の1行目が、bash・sh・dash・zsh・env を指し、Linux でそれに複数の語を1つの語として渡す形（interpreter の後ろに語が2つ以上。`env -S` の形を除く）なら、いつも note でそのことと、どの OS でも使える直し方（interpreter の後ろを1語以下にし、ほかのオプションは本体の `set` で指定する）を示す。判定は1行目の文字だけで決め、何も起こさない。`scripts/test-all.sh` は書き換えない。

## AC のほかにすること

- `docs/known-limits.md` に、今の行と同じ形で1行足す（AGENTS.md の「新しく制約を受け入れたら、同じ形で1行足す」）。note は1行目の文字だけで決めるので、env の書き方によって外れる。`#!/usr/bin/env -S` で始まる形には note を出さないが、busybox の env（Alpine など）は `-S` を受け付けず、Linux でも本体の前で止まる。逆に、GNU の env が語を分ける `-S` 以外の書き方（`#!/usr/bin/env -vS …`、`#!/usr/bin/env --split-string=…`）には、Linux でも本体まで進むのに note が出る。見張りの試験を `tests/test_install_minimal.py` に置く。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/` が起こす。pdh の repo の `scripts/test-all.sh` は1行目が `#!/usr/bin/env bash` で、このチケットの変更は全体試験の起こし方を変えない。このチケットの版の `install.py` は、`tests/test_install_minimal.py` と同じく使い捨ての製品に入れて、macOS と ubuntu:24.04 の container で確かめる。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。

## このチケットで扱わないこと

- 製品の `scripts/test-all.sh` とヘルパーの1行（INSTALL.md の形）を書き換えること。
- `next` の全体試験の起こし方と、落ちたときの案内（GitHub #144・#162 で決めたもの）を変えること。
- `github-bot/` を変えること。
- push、PR、GitHub への書き込み。
