---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、Codex の exec の道具に JavaScript の文字列で渡した apply_patch の本文を、ほかの形の apply_patch と同じく伏せて読む（GitHub issue 189）"
created_at: "2026-12-16T00:05:41Z"
started_at: 2026-12-16T00:51:38Z # Do not modify manually
closed_at: 2026-12-16T03:30:05Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# Stop hook は、JavaScript の文字列で渡した apply_patch の本文を伏せて読む

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 189（依頼者が起票した issue の本文の要約）

- PDH を入れた製品で Codex CLI に会話で作業させ、Codex の exec の道具に JavaScript の文字列で apply_patch を渡すと（patch の改行が `\n` の2文字のまま記録に残る形）、Stop hook は patch の本文を伏せずにコマンドとして読む。本文に `cd <絶対パス>` の文があると、そのあとの書き込みの場所をその `cd` で決めることがある。製品の外の書き込みを中と数えるか、その逆になる。
- 本来は、ほかの形の apply_patch と同じく、patch の本文はコマンドとして読まず、書き先のパスで製品の中か外かを決める（ed4a3ed、GitHub issue 183 の直しの規則）。
- 1回の損失（見込み）: 製品の外の書き込みを中と数えると、関係の無い終了を最大3回まで止める。中の書き込みを外と数えると、止めるべき終了を通す。頻度の見込みは、まれ。

### 依頼

- 依頼者の言葉:「バグチケは全部進めて」（監督から受け取った）。issue に書かれたバグを直す。
- 依頼に付いた決まり（監督から受け取った）: 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。

## 今の main で確かめたこと

- 今の main（1c5fd495）の `scripts/pdh-stop-hook.py` は、本文を伏せる対象（`SHELL_DOCUMENT`）を、実際の改行で書いた here-document と patch に限る。JavaScript の文字列の patch は伏せず、その文字列をコマンドの文として読む。
- `cd` の取り違え: 本文の `cd` が引用符の中にあるときは、`cd` を探す正規表現が引用符の中を飛ばすので起きない。テンプレート文字列（`` ` ``）で囲んだとき、または JavaScript の中のほかの `'`（コメントや本文の中の «it's» など）で引用符の対応がずれたときに起きる。どちらも、本文が相対パスで書いた製品のチケットのファイルを、製品の外の書き込みと数えた（Stop hook はそのチケットを調べずに通した）。
- 本文をコマンドとして読む: 本文に `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` の文があると、`"`・`'`・`` ` `` のどれで囲んでも、そのチケットを会話が指定したチケットに数え、関係の無い終了を止めた。本文の `./ticket.sh start <名前>` も同じく指定したことになり、`./ticket.sh close` は会話がチケットを閉じたことになる。同じ patch を Codex の shell の道具に実際の改行で渡すと、指定したことにならない。
- 利用者の手元の本物の Codex CLI の記録（12/14 まで）には、exec の道具で JavaScript の文字列に入れた patch が 3,803 件あり、改行を `\n` の2文字で書いた形が 3,304 件（`"` で囲んだもの 3,296 件、`` ` `` で囲んだもの 8 件）。本文に `cd <絶対パス>` の文があるものは 0 件、`pdh.py` か `ticket.sh` の文があるものは 14 件で、そのうちチケットを名指すもの（`--ticket-dir`、`ticket.sh start <名前>`）と `ticket.sh close` は 0 件。
