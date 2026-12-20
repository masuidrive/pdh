## 利用場面の試験計画

- [x] AC 1: 手元の macOS で、配布元の候補版の `install.py` を新しい空の git repo（`tmp/` の下に作る使い捨ての製品。commit 1つ）に当て、`git add -A` で commit したあと `git check-ignore --no-index` を `tickets/x/tmp/f` と `tickets/done/x/tmp/f` に打つ。両方が無視される（終了値 0）なら成功。同じ手順を main c01eb7e75568e41ea50c168018b35de02a8304c6 の木（`git worktree add` か `git archive` で写す）の `install.py` で行い、後者が無視されない（終了値 1）ことを並べて照合する。候補版で後者が 1 なら失敗
  basis: ticket test を候補 6f90512f で回し、候補 [0, 0]、直す前 [0, 1]（evidence.md の AC 1）
- [x] AC 2: AC 1 と同じく入れた使い捨ての製品で、`.ticket-config.yaml` の `pre_close_command` を `true` にして commit し、`./ticket.sh new` で起票してそのディレクトリだけを commit し、start の前に元の checkout の `tickets/<名前>/tmp/workers/ac-read-1/output.txt` を置いてから start、worktree で1ファイルを commit して `./ticket.sh close` する。元の checkout の `git status --porcelain` が空で、`git ls-files` に tmp の下が無ければ成功。続けて2枚目を起票し、そのディレクトリだけを名前を挙げて commit、同じく close して終了値 0 と「Ticket completed」を照合する。`worktree_mode: false` の製品でも1枚目の close のあとの status を見る。直す前の版では1枚目のあとに `?? tickets/done/<名前>/tmp/` が出て2枚目が「Main repo has uncommitted changes」で止まることを同じスクリプトで並べる。途中で `Main repo has uncommitted changes` が候補版で出たら失敗
  basis: ticket test で、候補は2枚とも Ticket completed・status 空（worktree_mode: false も空）、直す前は ?? tmp が残り2枚目が止まった（evidence.md の AC 2）
- [x] AC 3: AC 2 と同じ準備の製品で、元の checkout の `tickets/<名前>/tmp/workers/` にファイルを置いて start し、worktree から `./ticket.sh cancel` する。cancel の commit（`git show --name-only HEAD`）に `tmp/` の下のパスが無く、`git status --porcelain` が空なら成功。`worktree_mode: false` の製品ではチケットのブランチで cancel して同じく照合する。直す前の版では commit に `tmp/workers/ac-read-1/output.txt` が入ることを並べる
  basis: ticket test で、候補は worktree・ブランチとも cancel の commit に tmp が無く status 空、直す前は output.txt が commit に入った（evidence.md の AC 3）
- [x] AC 4: 直す前の版の `install.py` で入れて commit した製品で、`pre_close_command` を `true` にして1枚目を AC 2 の形で閉じ、`?? tickets/done/<名前>/tmp/` が残るのを見てから `pre_close_command` を元の行に戻して commit する。候補版の `install.py` を当て、`.gitignore` の差分が足す行だけ（もとの行が残る）で、`git add -A` で commit したあと `git status --porcelain` が空、`tickets/done/<名前>/tmp/` のファイルが残っていて、`install.py --check` が `PDH already up to date` だけを返すなら成功。そのあと `pre_close_command` を `true` にして2枚目を AC 2 の形で閉じ、止まらないことを照合する
  basis: ticket test で、1行だけ足されもとの行が残り、status 空、出力ファイル残存、--check は up to date、2枚目も閉じた（evidence.md の AC 4）
- [x] AC 1・4 の通常の試験: `tests/test_install_minimal.py` に、新しく入れた製品の `.gitignore` が `tickets/done/<名前>/tmp/` を無視することと、前の版の `/tickets/*/tmp/` だけを持つ `.gitignore` に更新が1行だけ足し2回目の `--check` が up to date になることを足す。直す前の `install.py` でその試験が落ちることを確かめる
  basis: test_fresh_install_ignores_finished_ticket_tmp と test_update_adds_only_the_finished_ticket_tmp_rule を足した。候補で OK、install.py を c01eb7e7 に戻した木で ERROR と FAIL
- [x] AC 5: `git diff main...HEAD --stat` で `tickets/` の外の変わるファイルが `install.py` と `tests/` の下（と、受け入れる制約があるときの `docs/known-limits.md`）だけなら成功
  basis: git diff main...HEAD --name-only の tickets/ の外は install.py と tests/test_install_minimal.py だけ
- [x] AC 6: 閉じる版で `next` が起こす `bash scripts/test-all.sh` の終了値が 0（`suite-pass` の版と HEAD を照合する）
  basis: main c2990d9d を取り込んだあと、next が起こした suite-2 が 6006256f で終了値 0（shared gate 411 件、test-all: all checks passed）。suite-pass に 6006256f
