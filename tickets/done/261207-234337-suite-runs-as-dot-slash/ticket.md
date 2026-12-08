---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験の結果と通った記録を、製品の人が打つ ./scripts/test-all.sh と同じ起こし方の回に合わせる（GitHub issue 144）"
created_at: "2026-12-07T23:43:37Z"
started_at: 2026-12-08T00:02:42Z # Do not modify manually
closed_at: 2026-12-08T03:26:47Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験の結果と通った記録を、製品の人が打つ `./scripts/test-all.sh` と同じ起こし方の回に合わせる

[完了条件](scope.md)

## 解決したいこと（GitHub #144）

`scripts/test-all.sh` の先頭の行（`#!`）がめずらしい形の製品では、`pdh.py next` が起こした全体試験の結果や、ヘルパーの1行が残す通った記録が、製品の人が `./scripts/test-all.sh` と打ったときの結果と違う。多くは `./` では落ちるのに PDH は通ったと記録する向きで、その版で完了の承認を求められる（Brief の許せない失敗「満たしていない AC があるのに完了と言われる」）。逆向き（`./` では通るのに `next` で落ち、チケットが閉じられない）もある。issue は、`next` の全体試験の場面を5つ（1〜5）、ヘルパーの記録の場面を3つ（6〜8）挙げている。

12/08 に依頼者が、known-limits に置かずに直すと決めた（会話の Q301=2）。

## 先に決めた、保証すること

実行権限があり1行目が `#!` で始まる `scripts/test-all.sh` では、PDH が通ったとする（`suite-pass` を書く、`.git/pdh-suite/` に通った記録を残す）のは、`./scripts/test-all.sh` と同じく OS にそのファイルを起こさせた回か、本体をその回と同じ shell とオプションで回した回が、通ったときだけ。

これを、先頭の行の形を数え上げずに、次の2つの仕組みで成り立たせる。

- `next` は、全体試験を `./scripts/test-all.sh` として起こし、1行目の読み方を OS に任せる（1つ目の AC）。語を分けるか（Linux は分けない、macOS は分ける）、env の `-S`、どの bash か、sh が dash か、zsh か、は OS と1行目のプログラムが、製品の人の `./` と同じに決める。
- ヘルパーの1行は本体を、受け取った3つの値（`${BASH:-}`、`$-`、`set +o`・`shopt -p` の出力）から決めた shell とオプションで回している（`scripts/pdh.py` の `suite_entry` の 617〜650 行）。そこでヘルパーは、記録を決める前にそのファイルをもう1度 OS に起こさせ、ヘルパーの1行まで進んだ所で3つの値を受け取って止める（本体は回さない）。今の回の3つの値がそれと同じときだけ記録する（2つ目の AC）。同じなら、本体は `./` の回と同じ shell とオプションで回っている。bash が渡されても `$-` にも `set +o` にも出さないオプション（端末の無い所の `-m` など）は、ヘルパーがどの起こし方でも本体に渡さないので、それだけが違っても本体の回り方は変わらない。

## 今のコードで分かったこと（ff357ec の scripts）

- `scripts/pdh_worker.py` の `launch_suite`（492〜510 行）は、`bash <語> scripts/test-all.sh` を起こす（501〜502 行）。`bash <ファイル>` で起こすので、OS は1行目を読まない。PATH の先頭の bash で回り、語は `scripts/pdh.py` の `suite_shebang_options`（498〜521 行）が1行目を空白で分けたもの（1行目が bash か sh を指さなければ `-e` だけ）。
- `scripts/pdh.py` の `suite_entry`（609〜675 行）は、`suite_shebang_options_are_active`（529〜546 行）で、issue 138・139 の5つ（`e`・`u`・`-o errexit`・`-o nounset`・`-o pipefail`）が効いているかだけを見て記録を決める（667〜668 行）。
- 使い捨ての製品（ff357ec の scripts を `pdh/scripts` に置き、INSTALL.md のヘルパーの1行を2行目に置いた git repo）で、`next` の worker と同じコマンドを `spawn-worker.sh` で起こして `./scripts/test-all.sh` と比べ、手で打つ起こし方ごとに記録が残るかを見た（macOS の bash 3.2、ubuntu:24.04 の bash 5.2・dash・zsh）。issue の 1〜8 がどれも再現した（`progress.md` の `ac-check` の行）。
- 2つの仕組みを足した試作（scratchpad。commit していない）では、実行権限のある 22 の先頭の行で、worker の終了コードが `./` と同じになり、記録は3つの値が `./` と同じ回だけに残った（両 OS）。ヘルパーがもう1度起こす分の時間は、中身の無い全体試験で約 0.05 秒だった。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/08: #144 を直す（会話の Q301=2）。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- #113 の本文の「しないこと」: 製品の既存の `scripts/test-all.sh` は書き換えない。全体試験を起動し直さない。鍵に shell や shell のオプションを入れない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、#144 の起きることを直すのに要るものだけを AC に入れる。それ以外は known-limits に書くか、起票の候補にする（依頼者には聞かない）。

## AC のほかにすること

- `docs/known-limits.md` を、AGENTS.md の「制約を直したら該当する行を消す。新しく制約を受け入れたら、同じ形で1行足す」に沿って直す。
  - 全体試験の2行（先頭の行が指す bash と PATH の bash の版が違う行、ヘルパーが調べるのは5つだけの行）を、実行権限が無いか1行目が `#!` で始まらない `scripts/test-all.sh` に限った行に書き直す（そのファイルでは前の版のまま）。
  - ヘルパーが比べるのは3つの値だけで、ほかのもの（環境変数を含む）だけが違う回は記録が残る行を足す（合意の問いで依頼者が選んだ形で書く）。
  - ヘルパーが記録を決める前にファイルをもう1度起こすので、`-l` の login の profile と `BASH_ENV` がもう1回読まれ、1回あたり少し長くなる行を足す。
  - `next` の全体試験は stdin を `/dev/null` にし端末を持たずに回すので、stdin や端末を見る試験は、端末で打った回と結果が変わりうる行を足す（前の版と同じ動きで、今は行が無い）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/`（ff357ec の `pdh/`）が起こす。pdh の repo の `scripts/test-all.sh` は、先頭の行が `#!/usr/bin/env bash` で実行権限があるので、直す前の `next` の `bash scripts/test-all.sh` も、直したあとの `./scripts/test-all.sh` も、同じ PATH の bash でオプションなしに回る。このチケットの版の worker とヘルパーの動きは、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。PM は、読み手の指摘を直しに回す前に、1件ずつ上のコードレビューの定義と PDH 原則の4に照らす。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は #113・#134・#138 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- 製品の既存の `scripts/test-all.sh` とヘルパーの1行（INSTALL.md の形）を書き換えること。
- 鍵に shell や shell のオプションを入れること。
- `github-bot/` を変えること。
- push、PR、GitHub への書き込み。
