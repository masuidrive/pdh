## 利用場面の試験計画
- [x] AC 1: 手元の macOS のチケットの worktree で、閉じる版の commit から `./current_ticket/tests/` のチケットの試験を起こし、改行が 1024 バイト目に当たる 2400 バイト（40 バイトの行を 60 行）を1回の write で書くコマンドを、c81307fb の `tests/gate/test_pdh.py` の `RUN_ON_SUITE_TTY` と閉じる版の `RUN_ON_SUITE_TTY` にそれぞれ 10 回通す。照合する事実は部品が読んだ生のバイトで、直す前は 10 回とも `\r\r\n` が入り、直したあとは 10 回とも書いたバイトと同じ。直す前で `\r\r\n` が入らない回があれば、試験の場が境目を作れていないので失敗とする
  basis: dea9476e の部品で `./pdh/scripts/test-ticket-local.sh` が終了値0。c81307fb は 10/10 回 CR CR LF、この版は 10/10 回 2400 バイトが一致（evidence.md の AC 1 の行）
- [x] AC 2: 手元の macOS で、チケットの tmp/ に `tools/test-shared-gate.sh` と同じ並べ方で c81307fb と閉じる版の `tests/gate/`・`scripts/` を置き、コア数の2倍の busy loop（`alarm` で 75 秒以内に自分で終わる）の中で `GateTest.test_suite_probe_discards_terminal_output` を各 60 回（区切って）回す。照合する事実は試験の結果と、部品が読んだ生のバイト（`run_suite_on_terminal` を写しの中で差し替えて保存）。直したあとで1回でも落ちる・skip になる・`\r` が入る回があれば失敗で、止めて人に戻す
  basis: 20 回ずつ3回、load 78〜172。この版 60/60 通過・skip 0・CR 0、c81307fb 9/60 落ち・CR CR LF 13 回（evidence.md の AC 2 の行、progress.md）
- [x] AC 3: 閉じる版で `git diff --stat main...HEAD -- . ':!tickets'` を読み、`tests/gate/test_pdh.py` だけが並ぶことを確かめる。`scripts/`・`checks/`・`pdh/` が並べば失敗
  basis: `git diff --stat main...HEAD -- . ':!tickets'` は `tests/gate/test_pdh.py | 5 +++++` だけ
- [x] AC 4: 閉じる版で `next` が起こす全体試験（`bash scripts/test-all.sh`、`claude`・`codex` を PATH から外す）が終了値0で終わる。同じ部品を使うほかの端末の試験（`test_suite_records_and_reuses_direct_passes_on_a_terminal` など）が落ちれば失敗
  basis: suite-1（121091e1）と main を取り込んだ版の suite-2（d91ab6c2）の `bash scripts/test-all.sh` が終了値0、`test-all: all checks passed`。部品を使う端末の試験も通った
- [x] 仮定: 子で OPOST を切っても、bash が stderr を端末と見ること（`[ -t 2 ]`）と job control（`-m`、`-i`）は変わらない。既存の端末の試験（`test_suite_records_a_manual_terminal_pass_only_if_settings_match`、`test_constraint_suite_probe_timeout_leaves_no_record` の端末の回）が直したあとも通ることで測る
  basis: OPOST を切った部品で、端末の試験（`test_suite_records_a_manual_terminal_pass_only_if_settings_match`、`test_constraint_suite_probe_timeout_leaves_no_record` の端末の回ほか）が suite-1・suite-2 で通った。review-1 は `bash -i`・`-m` を通しても読んだ stderr に `\r` が無いことを見た
