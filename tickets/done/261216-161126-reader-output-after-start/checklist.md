## 利用場面の試験計画

- [x] 使い捨ての製品の repo（`install.py` で候補版の PDH を入れ、偽の claude で読み手を止めておく）で、start の前のチケットに AC と `ac-check` を commit して `next --ticket-dir` で ac-read-1 を起こし、走っているうちに元の checkout で `./ticket.sh start` する。start の出力の `status` が `waiting=worker` と `worker wait ac-read-1` を返し、出力のディレクトリが無いの note が無いことを照合する（AC 1）。`waiting=agent` か note が見えれば失敗
  basis: gate の test_ac_reader_output_survives_ticket_start（collect で PASS）と ticket test（終了値0）。evidence.md の1つ目
- [x] 上に続けて読み手を終わらせ、worktree で `worker wait ac-read-1` を打つ形と、元の checkout で `worker wait ac-read-1 --ticket-dir` を打つ形を、それぞれ最初に打つ repo で回し、もう一方もあとで打つ。両方 `DONE name=ac-read-1`、worktree の `workers.json` に `exit_code`・`ended_at`・DONE、`next` が `next=write-record` で `did=started-worker` が無いこと、`git worktree list` に `ac-read-1/.tree` が無いことを照合する（AC 2）。`出力ディレクトリが無い` か ac-read-2 が見えれば失敗
  basis: 同じ試験の worktree 先・元の checkout 先の2つの subTest と ticket test。evidence.md の2つ目
- [x] 上の場合と、start の前に `worker wait --ticket-dir` で DONE を受け取ってから start した場合の両方で、worktree の `status`・`next`・`worker wait` が示す `result.md` のパスを worktree で開く（AC 3）。開けなければ失敗
  basis: 同じ試験の3つの subTest と ticket test。evidence.md の3つ目
- [x] 上の worktree の `workers.json` の `dir`・`tree` が `tickets/<名前>/tmp/workers/ac-read-1` から始まる相対パスのままであることを照合する（AC 4）。`/` で始まれば失敗
  basis: ticket test の workers.json の dir・tree は相対パス。evidence.md の4つ目
- [x] 既存の試験 `tests/gate/test_pdh_status.py` の `test_missing_worker_output_starts_new_conversations` を変えずに回す（AC 5）。落ちれば失敗
  basis: test_pdh_status.NextTest.test_missing_worker_output_starts_new_conversations を変えずに PASS（collect）
- [x] AC 1〜3 の場面の gate の試験を足し、候補版の `scripts/` と直す前の版（main の a59fc6b2）の `scripts/` で回す（AC 6）。候補版で通り a59fc6b2 で落ちなければ失敗
  basis: この版で PASS、GATE_SCRIPTS_REVISION=a59fc6b2 で3つの subTest が FAIL（coverage の before-fix-fails）
- [x] `docs/known-limits.md` に合意の依頼に載せた sandbox の行があり、`scripts/README.md` の「記録と出力の場所」の節に start のあとの出力の場所の文があることを読む（AC 7・8）。無ければ失敗
  basis: docs/known-limits.md と scripts/README.md を読んだ（coverage の docs-lines）
- [x] `git diff main...HEAD --stat` で、`tickets/` の外の変更が AC 9 の6つに収まることを照合する（AC 9）。ほかのファイルが見えれば失敗
  basis: git diff --name-only main...HEAD は5つで AC 9 の中（coverage の diff-files）
- [x] 閉じる版で `bash scripts/test-all.sh` を回す（AC 10）。終了値が0でなければ失敗
  basis: 全体試験 suite-2 が main を取り込んだ版 20426c4b で終了値0（test-all: all checks passed）。suite-pass に記録
- [x] 仮定: 読み手を走らせたまま `./ticket.sh start` しても、元の checkout の `tmp/workers/<読み手>/` と読み手の checkout（`.tree`）は消えずに残る（再現で `rc.txt`・`stdout.txt` ができたのを見た。実装の前に gate の試験の中でも見る）
  basis: 再現と gate の試験の中で、start のあとも元の checkout の tmp/workers/ac-read-1/ に rc.txt と result.md ができ、読み手の checkout も wait まで残った
