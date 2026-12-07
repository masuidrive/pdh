---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "check-links.py を index に載せる前に消した .md で落とさず、verify-checklist.sh を引数なしで打つと使い方を出す（GitHub issue 141）"
created_at: "2026-12-07T23:06:03Z"
started_at: 2026-12-07T23:12:11Z # Do not modify manually
closed_at: 2026-12-07T23:52:47Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# check-links.py を index に載せる前に消した .md で落とさず、verify-checklist.sh を引数なしで打つと使い方を出す

[完了条件](scope.md)

## 解決したいこと（GitHub #141）

12/07〜12/08 のチケットで見つけた AC の外の問題のうち、依頼者が進めると決めたもの。

- `tools/check-links.py`（`bash scripts/test-all.sh` の中で repo の中のリンクを調べる道具）は、追跡している .md ファイルを消して、消したことを index に載せる前に回すと、FileNotFoundError の traceback で落ちる。全体試験が落ち、traceback から原因（消したファイルを index に載せていない）を読み取るまで迷う。2026-12-07、#134 の PM が見た。
- `checks/verify-checklist.sh`（導入すると `pdh/checks/verify-checklist.sh`）を引数なしで打つと、使い方を出さずに `$1: unbound variable` で終わる。使い方を知るのにスクリプトを読む。2026-12-07、#134 の PM と #135 の PM が、それぞれ見た。

## 今のコードで分かったこと（main 6375771。起票したときの main dcf6276 も、変わったのは docs/known-limits.md だけ）

- `tools/check-links.py` の `main()` は、`git ls-files --cached --others --exclude-standard '*.md'`（91 行）で調べるファイルを決め、105〜107 行で1つずつ `links(path)` に渡して `read_text` で読む（79 行）。index に載っていて作業ツリーに無いファイルも `--cached` で一覧に入るので、読むところで FileNotFoundError になる。`--others` で追跡していない .md も調べるので、この道具は作業ツリーの中身を調べている。
- リンク先が無いときは、すでに `link target does not exist: <リンク先>` の1行を出して終了コード 1 にする（121 行）。
- 使い捨ての clone（main 6375771）で、`USAGE.md` を作業ツリーの外へ `mv` して `python3 tools/check-links.py` を打つと、traceback（`FileNotFoundError: ... USAGE.md`）で終了コード 1。同じ状態で `git add -- USAGE.md` で消したことを index に載せてから打つと、`AGENTS.md:9: link target does not exist: USAGE.md` など USAGE.md を指すリンクの行を出して終了コード 1。
- `checks/verify-checklist.sh` は 4 行で `set -euo pipefail`、5 行で `PDH_PHASE` が `test` なら終了コード 0、6 行で `$1` を読む。引数なしだと 6 行で `$1: unbound variable`、終了コード 1。`PDH_PHASE=test` なら引数なしでも終了コード 0。
- 同じ checks/ の `ticket-name.sh` は、引数の数が違うと `Usage: bash pdh/checks/ticket-name.sh TICKET [AGREED]` を標準エラーに出して終了コード 2 で終わる（16〜19 行）。
- pdh が checks/ のスクリプトを呼ぶときは、いつもチケットのパスと合意の SHA の2つを渡す（`scripts/pdh.py` 332 行の `run_ticket_checks`、`scripts/pdh_status.py` 706 行の `run_check`）。

## この issue の範囲（監督から受けたもの）

- 直すのは上の2つの起きることだけ。ほかの checks/ のスクリプトの同じ型（引数なしで `$1: unbound variable`）は AC に入れず、起票の候補にする。
- 並行している GitHub #142・#143 は `scripts/pdh.py`・`scripts/pdh_status.py`・`skills/pdh/` の辺りを変える。このチケットは `tools/check-links.py`・`checks/verify-checklist.sh` とその試験を変えるので、重ならない見込み。close の前に監督がぶつかりを確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
