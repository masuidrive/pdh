## 利用場面の試験計画

- [x] AC 1: `tests/test_stop_hook.py` の `CheckoutScopeTest` で、製品の checkout から始めた会話（`./ticket.sh start <A>` を実行済み、候補 X・Y の `status` は 13）の記録に、Codex の `custom_tool_call` の `exec` で `text(await tools.apply_patch(<文字列>))` を足す。文字列は `"`・`'`・`` ` `` で囲み、`\n` の2文字で改行した patch で、本文に `+echo x && cd <製品の外か製品> && echo y` と相対パスの `*** Update File: tickets/X/progress.md` を持つ。`"` で囲みコメントの «user's» と本文の «it's» を持つ形も足す。照合する事実: 同じ patch を shell の道具に実際の改行で渡した `test_shell_apply_patch_ignores_cd_in_patch_text` の結果（X を調べて 1/3 で止める）。失敗の見え方: hook が何も出さずに通す。絶対パスの書き先は製品の外なら通し、製品の中なら X で止める
  basis: test_codex_exec_patch_ignores_cd_in_patch_text と test_codex_exec_patch_absolute_targets_use_the_target_location が通った（evidence.md の AC 1 の行）
- [x] AC 2: 同じ会話の記録に、本文の文が `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X`、`./ticket.sh start X`、`./ticket.sh close`、`git status; cd <X の worktree> && python3 pdh/scripts/pdh.py next` の patch を3つの囲み方で足す。照合する事実: 同じ patch を shell の道具に実際の改行で渡した記録で hook が返すもの（どれも X を調べずに通す）を同じ試験の中で並べて比べる。失敗の見え方: hook が X で止める。あわせて、同じ exec の入力に `tools.exec_command({cmd:"python3 pdh/scripts/pdh.py status --ticket-dir tickets/X"})` と patch がある記録では、今と同じく X を調べて止める
  basis: test_codex_exec_patch_pdh_text_matches_shell_patch と test_codex_exec_patch_keeps_commands_outside_patch_text が通った
- [x] AC 3: 足した試験を、初回合意の版の `scripts/pdh-stop-hook.py` と閉じる版の `scripts/pdh-stop-hook.py` で回すチケットの試験 `tests/test-ticket-local.sh` を置く（`git archive` の写しで hook だけを差し替え、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外す）。照合する事実: 合意の前に使い捨ての試験で見た、直す前の版で失敗する場面の一覧（`` ` `` の外への `cd`、引用符のずれ、AC 2 の4つの文。worktree の `cd` は `` ` `` だけ）。失敗の見え方: 直す前の版で失敗する場面が一覧と違う、または閉じる版で1つでも失敗する
  basis: tests/test-ticket-local.sh が終了値 0、直す前の hook で12場面だけ失敗
- [x] AC 4: 初回合意の版からの `git diff --stat` で、`tickets/` の外の変更が `scripts/pdh-stop-hook.py` と `tests/test_stop_hook.py` だけで、`pdh/` が無いことを見る
  basis: git diff --stat で2ファイルだけ
- [x] AC 5: `next` が起こす全体試験（`scripts/test-all.sh`）の `suite-pass` が閉じる版を指す
  basis: 8026b6b で test-all が終了値 0。閉じる版は next の suite-pass
- [x] 仮定: Codex の exec の道具の記録は `custom_tool_call` の `name` が `exec` で、JavaScript を `input` に持つ（合意の前に手元の本物の記録で確かめた形。既存の `codex-code` の試験と同じ）
  basis: 合意の前に手元の本物の記録で custom_tool_call の exec の input に JavaScript があることを見た
