---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Stop hook は、Codex の exec の中の tools.exec_command に文字列で渡したコマンドを、shell の道具に渡したコマンドと同じく here-document・cd・workdir を読んで判断する（GitHub issue 218）"
created_at: "2026-12-16T08:53:59Z"
started_at: 2026-12-16T09:07:21Z # Do not modify manually
closed_at: 2026-12-16T10:34:00Z # Do not modify manually
canceled_at: null # Do not modify manually
---


# Stop hook は、Codex の exec の中の `tools.exec_command` のコマンドを shell の道具と同じに読む

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 218（依頼者が起票した issue の本文の要約）

- Codex の1つの exec の中で `tools.exec_command({cmd:"…"})` に渡したコマンドは、記録の上で改行が `\n` の2文字になる。そのため `scripts/pdh-stop-hook.py` は、その中の here-document の本文を伏せず、行頭の `cd` も `cd` と認識しない。`tools.exec_command` の `workdir` も読まない。書き込みの場所の判断と、PDH のコマンドを実行したかの判断を誤ることがある。本来は、shell の道具に直接渡したコマンドと同じに読む。
- GitHub issue 189 のチケットで見つけた。
- 1回の損失: Stop hook が関係の無い終了を1回止めるか、製品のチケットへの書き込みを見落として止めるべき終了を通す。

### 関係する issue 229（合意の依頼で、一緒に直すかを聞く）

- 同じ exec の入力で、前の `tools.exec_command` に `\n` の2文字で書いた here-document があり、そのあとに実際の改行を含むテンプレート文字列があると、`HEREDOC` は入力の終わりまでを here-document の本文として伏せ、後ろの `tools.exec_command` の `pdh.py status --ticket-dir X` などを数えない。

### 依頼

- 依頼者の言葉:「バグチケは全部進めて」（監督から受け取った）。issue に書かれたバグを直す。
- 依頼に付いた決まり（監督から受け取った）: 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。issue 229 は、issue 218 の直し方で一緒に直るか、分けるかを合意の依頼で案として出す。

## 今の main で確かめたこと

- 今の main（36fcac03。`scripts/pdh-stop-hook.py` は ebb05310 から変わっていない）で、issue の書いた再現が起きる。`CheckoutScopeTest` を継いだ使い捨ての試験で、本物の hook を記録に当てた（`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外した）。同じ `cmd`・`workdir` を Codex の shell の道具（function_call の `exec_command`）に渡した記録と、exec の入力の `text(await tools.exec_command({cmd: …}))` に渡した記録で、判断を比べた。
  - here-document: `cat >> notes.md <<'EOF'\n<文>\nEOF` の本文の `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` と `echo x >> tickets/X/progress.md` で、exec の形だけ X で止めた（shell の道具は通した）。本文の `./ticket.sh close` は、exec の形だけ「閉じた」と数えて通した（shell の道具は「決められません」で止めた）。
  - `cd`: `cd <製品の外> && python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` と `cd <製品の外> && echo x >> tickets/X/progress.md` で、exec の形だけ X で止めた（`"`・`'`・`` ` `` のどれで囲んでも）。`cd <X の worktree> && python3 pdh/scripts/pdh.py status` は、shell の道具が X で止め、exec の形は「決められません」で止めた。前の呼び出しのテンプレート文字列に実際の改行で書いた `cd <製品の外>` の行は、同じ exec の後ろの呼び出しの `echo x >> tickets/X/progress.md` の場所を製品の外にし、exec の形は通した（shell の道具に2回に分けて渡すと X で止めた）。
  - `workdir`: `workdir` が製品の外のとき、`python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` と `echo x >> tickets/X/progress.md` で exec の形だけ X で止めた。`workdir` が X の worktree のとき、`python3 pdh/scripts/pdh.py status` で shell の道具は X で止め、exec の形は「決められません」で止めた。
  - issue 229: 前の呼び出しに `cat <<'EOF' > <製品の外>/msg.txt\nhi\nEOF`、間に `` text(`a⏎b`) ``（⏎は実際の改行）、後ろの呼び出しに `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` を置くと、exec の形は X を数えずに通した（shell の道具は X で止めた）。間のテンプレート文字列を除くと X で止めた。patch の無いテンプレート文字列の改行1つで起きる。
- 利用者の手元の本物の Codex CLI の記録（12/16 まで）で、exec の道具の入力にある `tools.exec_command(` の呼び出し 36,203 件のうち、`cmd` を文字列リテラルで渡したものが 35,373 件（そのうちテンプレート文字列 4,809 件、`${…}` を含むもの 514 件）。残りは変数や式で渡したもの。`pdh.py`・`ticket.sh`・`tickets/` を含む exec の入力 2,961 件のうち、`workdir` を含むものが 1,937 件、`\n` の2文字の here-document を含むものが 175 件。issue 229 の形（`\n` の2文字の here-document のあとに実際の改行のテンプレート文字列）は 10 件で、そのうち `pdh.py`・`ticket.sh`・`tickets/` を含むものが 6 件。誤判定になったかは数えていない。
