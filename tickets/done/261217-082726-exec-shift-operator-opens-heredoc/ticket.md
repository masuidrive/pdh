---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Codex の exec の入力で、JavaScript の x<<name の直後に改行があると、Stop hook が here-document の開きと読み、後ろの文を数えない（GitHub issue 232）"
created_at: "2026-12-17T08:27:26Z"
started_at: 2026-12-17T08:32:02Z # Do not modify manually
closed_at: 2026-12-17T09:34:51Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（12/17 に main 36deb897 で確かめた）

- `tests/test_stop_hook.py` の `CheckoutScopeTest` の写しに使い捨ての試験を足し、本物の hook（`scripts/pdh-stop-hook.py`）に会話の記録を当てた。`./ticket.sh start <A>` のあと、Codex の exec の入力 `const y = x<<shift` + 改行 + `const c = "python3 pdh/scripts/pdh.py status --ticket-dir tickets/<X>"; text(await tools.exec_command({cmd: c}))` を記録すると、hook は X を調べずに止まるのを通した（判定 None）。`<<shift` を消した入力と `x<<2`（名前でなく数）では X を調べて止めた。
- `x << shift`（空白あり）、`x<<shift;`、コメントの `// see a<<shift` でも同じく後ろの文を伏せた。`tools.exec_command` を含まない exec の入力（`tools.other({cmd: c})`）でも、shift の行があると後ろの文字列の `status --ticket-dir` を数えず、shift が無ければ数えた。
- shift の行のあとに文字列リテラルで `tools.exec_command` に渡した `status --ticket-dir` は、issue 218 の直しで分けて読むので X を調べた。
- 原因: `exec_commands` が `tools.exec_command` の文字列リテラルの呼び出しを取り出した残りの入力（と、`tools.exec_command` を含まない入力の全体）は、shell の文として `shell_text` に渡り、`HEREDOC` の正規表現が JavaScript のコードの `<<name` + 改行を here-document の開きと読んで、終わりの行が無いので入力の終わりまでを本文として伏せる。

## docs/known-limits.md の issue 218・229 の行との関係

- その行は、変数や式で `tools.exec_command` に渡す `cmd` と、渡さない文字列を exec の入力のまま（shell の文として）読むことを受け入れている。文字列に書いた here-document の本文や `cd` を shell の道具と同じには読めない、という制約で、見張りの試験は `test_constraint_codex_exec_command_variable_keeps_heredoc_text`。
- この件は文字列ではなく JavaScript のコード（演算子とコメント）を here-document の開きと読む誤りで、その行は書いていない。直す案ではその行は変えず、受け入れる案ではその行に足す。
