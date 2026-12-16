## 利用場面の試験計画
- [x] 2枚の並行（AC 1）: 使い捨ての製品（`install.py` で入れた `worktree_mode: true`、閉じる版の `scripts/` を入れる）で、A を start して close に要る記録をそろえ、B は start せずに main の作業ツリー（ベースのブランチ）で、すぐ終わる偽の `claude` を PATH に置いて `pdh.py next` で AC の読み手を起こす。`next` が戻った直後と `worker wait` が `DONE` を返した直後に main の `git status --porcelain` が空で、`git log` に B の `workers.json` だけを変える commit が2つ（件名は `[<B>] ` で始まり `ac-read-1` を含む）あり、A の worktree の `./ticket.sh close` が終了値0で終わることを照合する。`?? tickets/<B>/workers.json` が出る、または close が「Main repo has uncommitted changes」を出したら失敗。直す前の版（main b1ac9c86 の `scripts/`）で同じ手順を回すと close が止まることも確かめる（チケットの試験 `tests/`）
  basis: tests/test-ticket-local.sh を閉じる版と --baseline（b1ac9c86）で回した。閉じる版は next の直後と wait の DONE の直後に status が空、workers.json だけの commit が2つ（件名に [<B>] と ac-read-1）、A の close は終了値0。b1ac9c86 は ?? workers.json が残り close は Main repo has uncommitted changes で終了値1（evidence.md の AC 1 の行）
- [x] 終わった状態の種類（AC 1）: 偽の CLI を 0 以外で終わらせて `FAILED`、空の結果で `EMPTY`、見張りの止まりで `LOST` を `worker wait` に返させ、それぞれ戻ったあとに `git status --porcelain` が空で、終わりの記録の commit があることを照合する（通常スイートの試験に足す）
  basis: gate 試験 test_failed_reader_commits_keep_the_pm_changes（FAILED）と test_wait_commits_empty_killed_and_lost_records_on_the_base_branch（EMPTY・KILLED・LOST）が collect で PASS。どれも wait のあと status が空で、終わりの記録の commit がある
- [x] 他のファイルを残す（AC 2）: main で別のファイルを stage し、別の tracked ファイルを変更したまま `next` と `worker wait` を打ち、PDH の commit に入るのが `workers.json` だけで、stage（`git diff --cached --name-only`）と変更（`git diff --name-only`）がそのまま残ることを照合する
  basis: gate 試験 test_failed_reader_commits_keep_the_pm_changes が collect で PASS。stage した staged.txt と変更した app.txt が残り、PDH の commit は workers.json だけ
- [x] 断られたとき（AC 3）: `.git/index.lock` を置いた状態と、失敗する `pre-commit` hook を置いた状態で `next` と `worker wait` を打ち、1行目と終了値が直す前と同じで、標準出力に `note:` の行が1行あり `tickets/<B>/workers.json` を挙げ、ファイルが作業ツリーに残ることを照合する。標準エラーにしか出ない、または worker を起こさなかったら失敗
  basis: gate 試験 test_constraint_refused_worker_commit_leaves_record_for_the_pm が collect で PASS。index.lock で next、失敗する pre-commit hook で wait を試し、1行目と終了値は同じ、標準出力の note: が workers.json を挙げ、ファイルは残った
- [x] そのほかの場面（AC 4）: start のあとのチケットの worktree で `next` が読み手を起こしたとき、A の worktree で `next --ticket-dir tickets/<B>` を打ったとき、main の作業ツリーを detached にして `next` を打ったときに、HEAD が動かないことを照合する
  basis: gate 試験 test_next_from_the_original_checkout_runs_in_the_worktree（start のあとの worktree）、test_pre_start_record_is_not_committed_off_the_base_branch（A の worktree 相当の別ブランチと detached）、test_record_and_output_follow_the_active_ticket が collect で PASS。どれも HEAD が動かない
- [x] 文書（AC 5・6・7）: `scripts/README.md` の worker の記録の節と `docs/known-limits.md` の行を読み、`git diff main...HEAD --stat` で変わるファイルが AC 7 の一覧に収まることを照合する
  basis: scripts/README.md の worker の記録の節と docs/known-limits.md の行を読み、git diff main...HEAD --name-only の tickets/ の外が6つで AC 7 の一覧に収まるのを見た（観察 readme-section・known-limits-line・diff-stat）
- [x] 全体試験（AC 8）: 閉じる版で `bash scripts/test-all.sh`（PATH から `claude`・`codex` を外す）が終了値0で終わる
  basis: commit 49134ea8 で bash scripts/test-all.sh が終了値0（test-all: all checks passed）。閉じる版の全体試験は next が取り直す
- [x] 仮定: `tickets/` だけを変える commit がベースのブランチに入っても、A の `ready` と close はベースの前進で止まらない（`product_paths`・`check_merge` を読んだ推論）。1つ目の行の close が終了値0で終わることで確かめる
  basis: ticket test の close が終了値0で done に移った。B の workers.json の commit 2つでベースのブランチが進んだあとも、A の ready と close は止まらなかった
