## 利用場面の試験計画

- [x] AC 1: `tests/test_stop_hook.py` の `CheckoutScopeTest` で、製品の checkout から始めた会話（別のチケット A を `./ticket.sh start` 済み、候補 X・Y の `status` は 13）の記録に、Codex の `custom_tool_call` の `exec` で `` text(await tools.apply_patch(`…`)) `` を足す。テンプレート文字列は実際の改行で書き、`*** End Patch` の直後に閉じの `` ` `` が来る。本文の文は `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X`、`./ticket.sh start X`、`git status; cd <X の worktree> && python3 pdh/scripts/pdh.py next`、`echo x >> tickets/X/progress.md`、`echo x|tee -a tickets/X/progress.md`。`./ticket.sh close` は start の無い会話で試す。照合する事実: 同じ patch を `codex_shell_patch`（shell の道具、実際の改行）で渡した記録で hook が返すもの（close は「決められません」で止め、ほかは通す）を同じ試験の中で並べて比べる。失敗の見え方: exec の形だけ X で止める、または close で通す。あわせて、同じ exec の入力でテンプレート文字列の外に `tools.exec_command({cmd:"python3 pdh/scripts/pdh.py status --ticket-dir tickets/X"})` がある記録は、今と同じく X で止める
  basis: test_codex_exec_template_patch_pdh_text_matches_shell_patch が通った（evidence.md の AC 1 の行）
- [x] AC 2: 同じ会話の記録に、本文に `+echo x && cd <製品の外> && echo y` と相対パスの `*** Update File: tickets/X/progress.md` を持つ同じ形の patch を足す。照合する事実: 同じ patch を shell の道具で渡した記録の結果（X を調べて 1/3 で止める。`test_shell_apply_patch_ignores_cd_in_patch_text` と同じ）。失敗の見え方: hook が何も出さずに通す
  basis: test_codex_exec_template_patch_ignores_cd_in_patch_text が通った（evidence.md の AC 2 の行）
- [x] AC 3: 足した試験を、初回合意の版の `scripts/pdh-stop-hook.py` と閉じる版の `scripts/pdh-stop-hook.py` で回すチケットの試験 `tests/test-ticket-local.sh` を置く（`git archive` の写しで hook だけを差し替え、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外す。issue 189 のチケットの試験と同じ形）。照合する事実: 合意の前に使い捨ての試験で見た、直す前の版で誤る場面の一覧（AC 1 の6つの文と AC 2 の `cd`）。失敗の見え方: 直す前の版で失敗する場面が一覧と違う、または閉じる版で1つでも失敗する
  basis: tests/test-ticket-local.sh が終了値 0、直す前の hook で7場面だけ失敗
- [x] AC 4: `git diff --stat main...HEAD -- . ':!tickets'` で、変わるファイルが `scripts/pdh-stop-hook.py` と `tests/test_stop_hook.py` だけで、`pdh/` が無いことを見る
  basis: git diff --stat main...HEAD で2ファイルだけ
- [x] AC 5: `next` が起こす全体試験（`scripts/test-all.sh`）の `suite-pass` が閉じる版を指す
  basis: deb8a321 で test-all が終了値 0。閉じる版は next の suite-pass
- [x] 仮定: Codex の exec の道具の記録で、テンプレート文字列の patch は `custom_tool_call` の `exec` の `input` に実際の改行のまま入り、`*** End Patch` の直後に `` ` `` が来る（合意の前に手元の本物の記録 343 件で見た形）
  basis: 合意の前に手元の本物の記録 343 件で、custom_tool_call の exec の input にこの形があることを見た
