## 利用場面の試験計画

- [x] AC 1・2: `tests/test_stop_hook.py` の `CheckoutScopeTest` で、製品の checkout から始めた会話の記録に、Codex の `custom_tool_call` の `exec` で `text(await tools.exec_command({max_output_tokens: 4000, cmd: "…", yield_time_ms: 1000}))` を足す。`cmd` は `cat >> notes.md <<'EOF'\n<文>\nEOF`（改行は `\n` の2文字）で、本文の文は `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X`、`echo \"x\" >> tickets/X/progress.md`（別のチケット A を start 済み、候補 X・Y）と、`./ticket.sh close`（start の無い会話）。照合する事実: 同じ `cmd` を function_call の `exec_command` に渡した記録で hook が返すもの（close は「決められません」で止め、ほかは通す）を同じ試験の中で並べて比べる。失敗の見え方: exec の形だけ X で止める、または close で通す
  basis: test_codex_exec_command_heredoc_matches_shell が通った（evidence.md の AC 2 の行）
- [x] AC 1・3: 同じ形の呼び出しで、`"`・`'`・`` ` `` のそれぞれに `cd <製品の外> && status --ticket-dir tickets/X` と `cd <製品の外> && echo x >> tickets/X/progress.md`、`"` で `git status\ncd <製品の外> && echo x >> tickets/X/progress.md`（A を start 済み）、`cd <X の worktree> && status` と `git status; cd <X の worktree> && status`（start なし）を渡す。前の呼び出しのテンプレート文字列に実際の改行で `echo a⏎cd <製品の外>⏎ls`、後ろの呼び出しに `echo x >> tickets/X/progress.md` を置く記録（A を start 済み）も足す。照合する事実: function_call の `exec_command` に同じ `cmd` を渡した記録（最後の場面は2回に分けて渡した記録）の結果。失敗の見え方: 外の `cd` の場面で X で止める、worktree の場面で「決められません」、最後の場面で通す
  basis: test_codex_exec_command_cd_matches_shell が通った（evidence.md の AC 3 の行）
- [x] AC 1・4: 同じ形の呼び出しで、`workdir` を製品の外にして `status --ticket-dir tickets/X` と `echo x >> tickets/X/progress.md`（A を start 済み）、キーを `"cmd"`・`"workdir"` と書いた形でも同じ。`workdir` を X の worktree にして `status`（start なし）。照合する事実: function_call の `exec_command` に同じ `cmd`・`workdir` を渡した記録の結果。失敗の見え方: 製品の外で X で止める、worktree で「決められません」
  basis: test_codex_exec_command_workdir_matches_shell が通った（evidence.md の AC 1・4 の行）
- [x] AC 5: 1つの exec の入力に、前の呼び出し `cmd: "cat <<'EOF' > <製品の外>/msg.txt\nhi\nEOF"`、間に `` text(`a⏎b`) ``、後ろの呼び出し `cmd: "python3 pdh/scripts/pdh.py status --ticket-dir tickets/X"` を置いた記録（A を start 済み）。照合する事実: 同じ2つの `cmd` を function_call の `exec_command` に渡した記録の結果（X で止める）。失敗の見え方: 通す
  basis: test_codex_exec_command_after_heredoc_matches_shell が通った（evidence.md の AC 5 の行）
- [x] AC 6: `docs/known-limits.md` に足した1行を読み、6つの欄（制約 / 起きること / 回避 / 見直す条件 / 場所 / 見張り）と AC の文が合うかを見る。見張りの `test_constraint_` の試験が、`const c = "cat >> notes.md <<'EOF'\n<status --ticket-dir tickets/X>\nEOF"` を `tools.exec_command({cmd: c})` に渡した記録で X で止めることを、閉じる版で確かめる。失敗の見え方: 欄が足りない、試験が通らない
  basis: known-limits の1行を読み6つの欄を確かめ、見張りの試験が通った（evidence.md の AC 6 の行）
- [x] AC 7: AC 2〜5 の試験を、直す前の版（main の 36fcac03 の `scripts/pdh-stop-hook.py`）と閉じる版で回すチケットの試験 `tests/test-ticket-local.sh` を置く（issue 217 のチケットの試験と同じ形。`git archive` の写しで hook だけを差し替え、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外す）。照合する事実: 合意の前に使い捨ての試験で見た、直す前の版で誤る場面の一覧（AC 2〜5 のすべての場面）。失敗の見え方: 直す前の版で通る場面がある、または閉じる版で1つでも失敗する
  basis: tests/test-ticket-local.sh が終了値 0、直す前の hook で AC 2〜5 の19場面と反例の3場面だけ失敗
- [x] AC 8: `git diff --stat main...HEAD -- . ':!tickets'` で、変わるファイルが `scripts/pdh-stop-hook.py`・`tests/test_stop_hook.py`・`docs/known-limits.md` だけで、`pdh/` が無いことを見る
  basis: git diff --stat main...HEAD で3ファイルだけ
- [x] AC 9: `next` が起こす全体試験（`scripts/test-all.sh`）の `suite-pass` が閉じる版を指す
  basis: 7f43e9e9 で test-all が終了値 0。閉じる版は next の suite-pass
- [x] 回帰: issue 189・217 の `test_codex_exec_*` の試験（`tools.apply_patch` の本文を伏せる）と、既存の `CheckoutScopeTest`・`StopHookTest` がすべて通る。照合する事実: 直す前の版で通っていた試験の一覧。失敗の見え方: 1つでも落ちる
  basis: tests.test_stop_hook の全59件が 7f43e9e9 で通った（issue 189・217 の試験を含む）
- [x] 仮定: Codex の exec の道具の記録で、`tools.exec_command` の呼び出しは `custom_tool_call` の `exec` の `input` に JavaScript のソースのまま入り、`cmd` の文字列リテラルの改行は `\n` の2文字で残る（合意の前に手元の本物の記録で見た形。AC の読み手も同じ形を見た）
  basis: 合意の前に手元の本物の記録で custom_tool_call の exec の input にこの形があることを見た（AC の読み手も同じ）
