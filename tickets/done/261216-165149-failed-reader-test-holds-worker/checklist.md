- [x] AC1: チケットの worktree で、チケットの試験（`tests/test-ticket-local.sh`）が `tools/test-shared-gate.sh` と同じ並べ方の写しを作り、mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡す仕掛けで `NextTest.test_failed_reader_commits_keep_the_pm_changes` を、直す前（1f351b41 の `tests/gate/test_pdh_status.py`）と候補版でそれぞれ3回回す。照合する事実: 直す前は3回とも失敗の出力に `waiting=agent reason=worker-failed` があり、候補版は3回とも ok で、mode=fail の `next` の所要が 10 秒以上（仕掛けの中で測って記録する）。直す前で通る回か、候補版で `next` が 10 秒未満の回が見えたら失敗
  basis: 直す前は3回とも worker-failed で失敗、この版は3回とも pass で next 11.6〜11.7 秒（evidence.md の AC1 の行、coverage の early-end-trick）
- [x] AC1: 仕掛けなし（suite と同じ `PDH_NEXT_EARLY_SECONDS=0`）でも候補版のこの試験が通り、確かめる中身（RUNNING と FAILED の commit、PM の staged と unstaged の変更）が直す前と同じ assert のまま残る。照合する事実: `git diff` でこの試験の assert の行が消えていない。assert が減っていたら失敗
  basis: 仕掛けなしで pass（3.6 秒）、差分は追加4行で消えた行0（coverage の plain-run）
- [x] AC2: 候補版で `git diff main...HEAD --stat` を見て、`tickets/` の外は `tests/gate/test_pdh_status.py` だけ、hunk はこの試験の関数の中だけ。照合する事実: hunk の行番号がこの関数の範囲に入る。ほかのファイルや関数の外の行が見えたら失敗
  basis: tickets/ の外は test_pdh_status.py の追加4行、hunk は 4734〜4736・4742 行で関数（4722〜4750 行）の中（coverage の diff-files）
- [x] AC3: 候補版で claude と codex を PATH から外して `bash scripts/test-all.sh` を回し、終了値0と `test-all: all checks passed` を見る。0 以外なら失敗
  basis: pdh.py next が起こした全体試験 suite-3 が main を取り込んだ版 bde342fc で exit 0 で終わり、出力の最後は test-all: all checks passed。suite-pass に bde342fc を記録した
