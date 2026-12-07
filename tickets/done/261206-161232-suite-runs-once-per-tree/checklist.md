## 利用場面の試験計画

### 文書（AC1）

- [x] チケットの worktree の候補版で、`skills/pdh/SKILL.md`・`INSTALL.md`・`USAGE.md`・`scripts/README.md` を `git grep` し、`pdh.py test` と `--at` が出ず、全体試験のコマンドが `scripts/test-all.sh` の1つとして書かれていることを確かめる。`skills/pdh/SKILL.md` の文字数を python3 で数え、8,562 以下か見る。`AGENTS.md`・`.github/workflows/test-all.yml`・`tools/update-ticket-sh.sh` の出力・`integration/ticket.sh.upstream` の注記が `scripts/test-all.sh` を打ち、`docs/known-limits.md` に (a)〜(c) の3行が今の行の形（6つの欄）である。どれかに `tools/test-all.sh` か `pdh.py test` が残れば失敗。
  basis: 944a2b7 で git grep と文字数を確かめた（coverage の docs）。4つの文書に pdh.py test・--at・scripts/ の付かない test-all.sh は0件、SKILL.md は 8,556 文字。AGENTS.md の12・23行、test-all.yml の28行、update-ticket-sh.sh の5・31・39行、ticket.sh.upstream の2行は scripts/test-all.sh。known-limits の39〜41行が (a)(b)(c) で6つの欄

### 導入と更新（AC2・AC3）

- [x] 使い捨ての製品 repo（`tests/test_install_minimal.py` と同じ作り方、候補の配布元）の `AGENTS.md`・`CLAUDE.md`・`README.md`・`.github/workflows/ci.yml`・`.github/workflows/ci.yaml` に1つずつ `bash tools/test-all.sh` か `pdh/tools/test-all.sh` を書いて commit し、`install.py --check` と `install.py` を回す。0 以外で終わり、標準エラーにファイル名と行番号が出て、`git status --porcelain` が空のまま（lock も `pdh/` もできない）なら成功。`scripts/test-all.sh`・`./scripts/test-all.sh`・`e2e-test-all.sh` だけを書いたときは止まらない。止まらない、または何かが書き換わったら失敗。
  basis: test_rejects_other_suite_commands_without_writing_anything が 944a2b7 で通った。5つのファイルのどれでも --check と導入が「<ファイル>:2:」で exit 1、git status は空、pdh/ と lock は無い。scripts/test-all.sh・./scripts/test-all.sh・myscripts/test-all.sh・e2e-test-all.sh・tools/test-all.sh.bak では止まらず、文末の「.」の付いた tools/test-all.sh. では止まる（myscripts は implement-2、文末の「.」は implement-5 で直した）
- [x] pdh の repo の全体試験が同じ検査を pdh の repo に当てることを、検査を破って確かめる: チケットの worktree で `AGENTS.md` に `bash tools/test-all.sh` を一時的に足して全体試験のその段（検査の入口）を回し、AGENTS.md の行を示して落ちることを見て、戻して通ることを見る。破っても通れば失敗。
  basis: 944a2b7 で AGENTS.md に bash tools/test-all.sh を足して bash scripts/test-all.sh を打つと「AGENTS.md:25: 全体試験には scripts/test-all.sh を使う」で exit 1。git checkout で戻すと同じ段（install.check_suite_commands）が exit 0（coverage の repo-suite-check）
- [x] `scripts/test-all.sh` の無い使い捨ての製品に導入すると雛形ができ、2行目がヘルパーの呼び出しで、`bash scripts/test-all.sh` が全体試験を書く場所だと1行出して 0 以外で終わる。もう一度 `install.py --check` を回すと変更予定が空。雛形が 0 で終わる、2回目に変更予定が出る、のどれかなら失敗。
  basis: test_installs_a_nonpassing_suite_template_and_leaves_it_on_the_next_check が通った。2行目がヘルパーで、commit の前後とも案内の1行を標準エラーに出して exit 1、記録は無く、2回目の --check は「PDH already up to date」
- [x] ヘルパーを呼ばない `scripts/test-all.sh` を持つ使い捨ての製品に導入と更新をすると、`scripts/test-all.sh` は1バイトも変わらず、`note` の行に先頭に足す1行が出る。その1行と、雛形の2行目と、`INSTALL.md` に書いた1行は同じ文字列。ヘルパーを呼ぶ `scripts/test-all.sh` のときは、その note が出ない。書き換わる、行が食い違う、のどれかなら失敗。
  basis: test_preserves_an_existing_suite_and_shows_the_same_helper_line_on_update が通った。導入と更新（--check も）で scripts/test-all.sh は1バイトも変わらず、note の行が雛形の2行目と同じ1行で終わる。INSTALL.md の行も同じ（前の試験が照合）。ヘルパーを足すと --check は空

### 記録と使い回し（AC4・AC5・AC6）

- [x] 使い捨ての製品（`tests/gate` の Fixture と同じ、候補の `pdh/` を入れたもの）で、先頭でヘルパーを呼び、呼ばれるたびに数えるファイルに1行足す `scripts/test-all.sh` を commit して2回回す。1回目は全体試験の出力と終了コード 0、2回目は全体試験を回さず（数えるファイルは1行のまま）、通った commit と記録の場所の1行だけを出して終了コード 0。`PDH_SUITE_RERUN=1` を付けると回る。`scripts/test-env.sh` の出す値を変えると回る。`tickets/` の中（チケットの `tests/` を含む）だけを変えた commit では回らず、`tickets/` の外を変えた commit では回る。数えるファイルの行数で判定し、どれかが食い違えば失敗。
  basis: test_suite_is_not_run_again_for_the_same_tree_and_environment が通った。数えるファイルで、2回目は回らず1行、PDH_SUITE_RERUN=1・tickets/ の外の commit・test-env.sh の値とファイルの中身の違いで回り、チケットの tests/ だけの commit では回らない
- [x] 同じ製品で、`set -e` のあとの `false` で止まる全体試験と、失敗を数えて最後に `exit 3` で終わる全体試験を、それぞれ2回回す。終了コードは 1 と 3 のまま、2回とも全体試験が回り、記録が残らない。0 以外なのに使い回す、終了コードが変わる、のどれかなら失敗。
  basis: test_failed_suite_keeps_its_status_and_leaves_no_record が通った。終了コードは 1 と 3 のまま、2回とも回り、.git/pdh-suite に記録は無い
- [x] 同じ製品で、`tickets/` の外の追跡中のファイルを書き換えた状態と、未追跡のファイルを置いた状態で回すと、記録があっても回り、そのあと元に戻して回しても回る（汚れた状態の回を記録していない）。`tickets/` の中だけを書き換えた状態では使い回す。食い違えば失敗。
  basis: test_dirty_product_neither_uses_nor_writes_a_record が通った。追跡中のファイルの変更と未追跡のファイルで回り、戻したあとも回り（汚れた回は記録しない）、tickets/ の中だけの未追跡のファイルでは使い回す。あわせて、shebang の -e を保つこと（test_suite_preserves_shebang_options_only_when_the_shebang_is_used）、bash 以外では sh と POSIX のオプションで回すこと（dash の試験2件、coverage の shell-options）、回しているあいだに tickets/ の中だけを commit した回が記録されることを test_suite_records_a_pass_when_only_ticket_files_are_committed_during_the_run と手の再現（coverage の ticket-commit-during-suite）で確かめた
- [x] 同じ製品で `git worktree add` した checkout で回した記録を元の checkout で使い回し、逆も同じになる（数えるファイルは checkout ごとなので、記録の場所が `git rev-parse --git-common-dir` の下にあることと、2つ目の checkout で回らないことで判定）。`scripts/test-env.sh` が checkout のパスを出すときは使い回さない。
  basis: test_worktrees_share_passes_unless_their_environment_differs が通った。worktree で回した記録を元の checkout が使い回し（元の checkout の数えるファイルは0）、逆も同じ。記録は .git/pdh-suite にある。test-env.sh が checkout のパスを出すと両方で回る
- [x] pdh の repo の `scripts/test-all.sh`（最後が exec の形を直したもの）を、`tools/test-all.sh` を数えるだけの代わりに替えた使い捨ての写しで2回回し、2回目は回らず1行で終わる。exec で trap が動かず記録されなければ失敗。
  basis: test_release_suite_entry_records_the_result_of_the_body が通った。pdh の repo の scripts/test-all.sh（exec をやめ、ヘルパーが本体を子のプロセスとして回す形）と scripts/pdh.py を写し、tools/test-all.sh を数えるだけにした repo で、2回目は回らず1行で終わる

### next と全体試験の worker（AC6・AC7・AC8）

- [x] 使い捨ての製品で、合意・start・試験の計画・実装・証拠・反例・差分レビューの記録をそろえて `suite-pass` を書く番にし、前の検査が落ちる3つの状態（`scope.md` を合意から変えて commit、`tickets/` の外に commit していない変更、`pdh/checks/` に `PDH_PHASE` が `test` でなければ落ちる検査と、どの値でも落ちる検査）で `pdh.py next` を回す。全体試験は起きず（数えるファイルが増えない、worker の記録が無い）、理由が出る。全体試験が起きたら失敗。
  basis: test_suite_prechecks_reject_invalid_scope_dirty_product_and_failing_checks が通った。3つの状態で next は理由を返し、数えるファイルも workers.json もできない。検査は PDH_PHASE=test でないと exit 6 する形で、直したあと suite-1 が起きたので PDH_PHASE=test で呼ばれている
- [x] 同じ番で、記録の無いときに `pdh.py next` を回すと、すぐ（全体試験の終わりを待たずに）`waiting=worker`・終了コード 11・`next=python3 pdh/scripts/pdh.py worker wait <名前>` が返る。全体試験が終わる前（全体試験は印のファイルができるまで待つ形にする）に `worker wait <名前> --seconds 1` が `RUNNING`（75）を返し、`status` と `next` が `waiting=worker` を返し、数えるファイルは1行のまま。`next` を起こしたシェルの process group を SIGKILL しても、印のファイルを置くと全体試験は最後まで走り、`rc.txt` が残る。
  basis: test_suite_worker_keeps_running_after_the_callers_group_is_killed が通った。next は exit 11 と worker wait suite-1 を待たずに返し、worker wait --seconds 1 は RUNNING（75）、status と next は waiting=worker、数えるファイルは1行。process group を SIGKILL したあとも印で最後まで走り rc.txt は 0
- [x] worker が 0 で終わったあとの `next` は `suite-pass` に HEAD を書き、commit するコマンドを返す。worker が 0 以外で終わったときは `suite-pass` が無く、終了コードと出力の場所が出る。worker が走っているあいだに `tickets/` の外を変えて commit したときは `suite-pass` が無く、HEAD が変わったことが出て、次の `next` が新しい HEAD で全体試験の worker を起こす。ヘルパーを呼ばない `scripts/test-all.sh` の製品でも、worker の終了コード 0 で `suite-pass` が書かれる（同じ worker を起こし続けない）。
  basis: test_suite_worker_keeps_running_after_the_callers_group_is_killed、test_finished_suite_does_not_cover_a_different_head、test_suite_runs_and_then_the_approval_is_the_humans が通った。0 で suite-pass に HEAD、exit 3 で suite-pass 無しと終了コードと pdh-workers/suite-1、HEAD が変わると head-changed で suite-pass 無し、次の next が suite-2 を起こす。ヘルパーの無い fixture の本体でも exit 0 で suite-pass が書かれる
- [x] 記録が今の HEAD と同じ鍵であるとき（先に PM が `scripts/test-all.sh` を回した、チケットの記録だけを変えた commit）、`next` は全体試験を起こさずに `suite-pass` に今の HEAD を書く。全体試験が起きたら失敗。
  basis: test_suite_reuses_a_manual_success_and_writes_the_current_head が通った。PM が回したあとチケットの記録だけを commit した HEAD で、next は記録を使って suite-pass に今の HEAD を書き、workers.json は無く、数えるファイルは1行
- [x] 使い捨ての製品（`tests/gate/test_pdh_ticket.py` と同じく同梱の ticket.sh を使う）で、チケットの worktree の `next` が回した全体試験の記録を残したまま `approval` を書き、`./ticket.sh close` し、base branch の checkout で `scripts/test-all.sh` を回す。全体試験は回らず、出力の最後の行に、チケットの worktree で通った commit と記録の場所が出る。回ったら失敗。
  basis: test_ticket_worktree_restore_and_normal_close が通った。close のあと base の git status は空、bash scripts/test-all.sh の出力は1行で、チケットの worktree で通った commit と .git/pdh-suite/ が出て、数えるファイルは1行のまま
- [x] `pdh.py ready` と `./ticket.sh close` の今の試験（`test_no_suite_pass` など、commit された `suite-pass` を数えるもの）が候補版で通る。
  basis: test_no_suite_pass、test_ticket_tests_retain_suite_pass_but_require_fresh_evidence、test_ready_checks_each_qualitative_decision_without_repeating_the_suite、test_ticket_worktree_restore_and_normal_close が通った

### pdh.py test を消す（AC9）

- [x] 候補版で `python3 pdh/scripts/pdh.py test <チケット> <SHA>` と `python3 pdh/scripts/pdh.py test --at HEAD <チケット>` が使い方の誤り（argparse の終了コード 2）で終わる。`git grep "pdh.py test"` が `scripts/`・`skills/`・文書・`github-bot/` で0件。上の next の試験で集めた `status`・`next` の出力と、worker の `prompt.md`（実装・読み手）に `pdh.py test` が出ず、実装の worker の依頼の頭に、全体試験を自分で回さず変更に関わる試験に絞ることと、全体試験は `pdh.py next` が回すことが書いてある。
  basis: 944a2b7 の scripts/pdh.py で2つとも invalid choice の exit 2。git grep で pdh.py test は known-limits の (c) だけ。test_implementation_is_the_workers_and_the_request_items_are_returned と test_suite_that_fails_at_the_end_goes_back_to_the_implementer_and_on_to_the_readers で、needs: と実装・差分の読み手の prompt.md が「全体試験は最後の版で pdh.py next が回すので、自分では回さず」と頼み、全体試験の番の next の出力に pdh.py test が無い（start_suite が照合）

### 通常の試験と、実装が頼る未確認の仮定

- [-] 候補版の pdh の repo で `bash scripts/test-all.sh`（中で `tools/test-all.sh`）が通る。
  basis: このステップでは回さない。全体試験は PDH-check-readiness で pdh.py next が回し、通った版を suite-pass に記録する（このチケットの next は、閉じたあとに入れ替えるまで直す前の pdh/ のもの）
- [x] 仮定: `bash` の EXIT の trap は、`set -e` で止まる全体試験と `exit 3` で終わる全体試験の終了コードを見られて変えず、exec のあとでは動かない。ヘルパーの形を決める前に確かめる（合意の前に scratchpad で試した結果がある）。
  basis: 合意の前に scratchpad で確かめた（progress.md の ac-check）。実装はこの仮定に頼らず、ヘルパーが本体を子のプロセスとして回して終了コードをそのまま返す形にした。test_failed_suite_keeps_its_status_and_leaves_no_record で 1 と 3 のままを確かめた
- [x] 仮定: worktree の形の `./ticket.sh close`（squash merge）のあと、base branch の checkout の HEAD と作業ツリーがその squash commit になり、`tickets/` を除いた tree がチケットの HEAD と同じになる。close のあとの試験を書く前に、同梱の ticket.sh の使い捨ての製品で測る。
  basis: implement-1 が同梱の ticket.sh の使い捨ての製品で測り、close のあと base の checkout は clean で、tickets/ の外の tree がチケットの HEAD と同じだった。test_ticket_worktree_restore_and_normal_close が base の git status が空で、同じ鍵の記録を base で使い回すことを確かめている
- [x] 仮定: `spawn-worker.sh` に CLI の代わりに `bash scripts/test-all.sh` を渡しても、起こした側の process group を SIGKILL したあと全体試験が走り続け、`rc.txt` に終了コードが残る。全体試験の worker を作る前に測る。
  basis: test_suite_worker_keeps_running_after_the_callers_group_is_killed で、spawn-worker.sh に bash scripts/test-all.sh を渡した worker が、起こした側の process group を SIGKILL したあとも走り、rc.txt に 0 が残った
