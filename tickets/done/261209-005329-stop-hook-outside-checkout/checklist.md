## 利用場面の試験計画

- [x] 利用者は製品の main の checkout で会話を続け、別の場所に製品を clone して試したあとに返答を終える。git の repo の使い捨ての製品（`./ticket.sh start` で worktree を作ったチケットが2件以上あり、その1件が X）に、issue 183 の «再現» の2通りの記録（`cd <外> && pdh.py status --ticket-dir tickets/X`、`cd <外> && echo x >> tickets/X/progress.md && ./ticket.sh start X`）と、Codex の `workdir` に外を渡した記録を、本物の `pdh.py status` で hook に渡す。照合する事実: 直す前の版の hook は同じ入力で block と ticket=X を返す（ac-check で観察済み）。直したあとに何か出力すれば失敗。「決められません」を返しても失敗
  basis: evidence.md の2つ目の AC の行。チケット試験 test_real_product の test_issue_reproduction_is_not_held で、本物の status（終了コード 13）の製品に3通りを渡し、直す前の hook は block と ticket=X、直したあとの hook は何も出力しなかった。「決められません」も出なかった
- [x] 同じ製品で、«何が起きたか» の形（製品の checkout で A を start と `--ticket-dir` で指し、A の worktree へ `cd` して `./ticket.sh close`、X は外へ `cd` したコマンドでだけ触る。A は候補に無い）を渡す。照合する事実: 直す前の版は block と ticket=X。何か出力すれば失敗
  basis: evidence.md の3つ目の AC の行。test_closing_another_ticket_after_touching_x_outside_is_not_held で、直す前は block と ticket=X、直したあとは何も出力しなかった
- [x] 同じ製品で、製品の中で X を触った記録（X の worktree の絶対パスへ `cd` して status、`cd` なしの `--ticket-dir tickets/X`、製品の `tickets/X/` への Write、外でも中でも触った記録）を渡す。照合する事実: 直す前の版と同じく block で ticket=X と「1/3 回目」。何も出力しないか、ほかのチケットを調べれば失敗
  basis: evidence.md の4つ目の AC の行。4通りとも直す前と直したあとの両方が ticket=X と『1/3 回目』を返した。cwd を /var の側で渡しても同じ
- [x] 1つ目の AC の形を1つずつ、外と中の対で渡す: 外の絶対パスへの MultiEdit・NotebookEdit・Codex の apply_patch・`tee -a`・リダイレクト、外へ `cd` したあと同じコマンドで中の絶対パスへ `cd` してから `--ticket-dir tickets/X`、外へ `cd` して `./ticket.sh close`（close は数える）。照合する事実: AC1 の (1)(2) の文。外の形で X を調べるか、中の形で X を調べなければ失敗
  basis: evidence.md の1つ目の AC の行。CheckoutScopeTest の3つの試験で、外の形は X を数えず、中の形は X を調べて止めた。外で打った close は数えた
- [x] GitHub issue 112 の直しを保つ: `tests/test_stop_hook.py` の既存の試験（`test_ticket_found_without_the_link_is_held_for_only_when_the_session_touched_it`、`test_several_tickets_without_one_named_are_asked_about_once_in_a_session` ほか全部）を、期待を変えずに通す。git の repo の製品でも、触ったチケットが無く製品の中で status を実行した会話に「決められません」で1回だけ止めることを確かめる。既存の試験の期待を書き換える必要が出たら失敗として扱い、理由を progress.md に書く
  basis: 既存の29件が期待を変えずに通った（実装の worker の commit 608e230 は StopHookTest の期待を変えていない。git diff で確かめた）。git の repo の製品で test_inside_status_with_no_ticket_is_held_once が『決められません』を1回だけ返した
- [x] `git worktree list` が失敗する製品（git の repo でない、今の試験の製品）と、5 秒より遅い git（PATH に置いた遅い git の代わり）で、«再現» の記録を渡す。照合する事実: 直す前の版と同じく block と ticket=X。何も出力しなければ失敗。5 秒の打ち切りで hook 全体が status の 20 秒の打ち切りを超えないことも時間を測って見る
  basis: evidence.md の6つ目の AC の行。25 秒 sleep する git で X を調べて止め、時間は 5 秒以上 20 秒未満（試験の assert）。git の repo でない製品の既存の試験は、外の workdir と外の worktree= への cd を直す前と同じに数えた
- [x] 仮定: `git worktree list --porcelain` は、製品の checkout と worktree の realpath を `worktree <パス>` の行で返し、worker の `.tree` の detached な worktree もそこに入る（ac-check で main と使い捨ての製品で観察した。実装の前に、hook を動かす cwd が worktree のときも同じかを測る）
  basis: pm-183 の scratchpad の使い捨ての製品で、製品の checkout からも worktree（261201-090000-other-work）からも `git -C <そこ> worktree list --porcelain` が checkout と2つの worktree を /private/tmp の realpath で返した。main の checkout では worker の review-1・review-2 の `.tree`（detached HEAD）も挙がった。git の repo でない所では終了コード 128
- [x] 仮定: Claude Code の Write・Edit・MultiEdit・NotebookEdit の `file_path`・`notebook_path` は絶対パス（Claude Code の道具の定義。相対パスが来たら、場所の分からない書き込みとして中と数える）
  basis: written_tickets は絶対パスでない書き先を、その場所の分からない書き込みとして local（cd が無ければ中）で数える。製品の tickets/X/ への絶対パスの Write は中として X を調べた（test_tickets_touched_inside_the_checkout_or_worktree_are_examined の write）
- [x] known-limits に足す行（案の2つ目の場面）の見張り: 製品の中で X を触り、そのあと別のチケット A を閉じた記録で、X が候補なら hook は X を調べて止める。直したあとも同じ動きであることを試験で固定する。止めなければ（行が要らなくなったら）行と試験を一緒に直す
  basis: test_constraint_a_close_keeps_a_ticket_touched_earlier_inside が、中で X を指したあと A を閉じた記録で X を調べて『1/3 回目』で止めることを確かめ、known-limits の行の見張りの欄にこの名前がある
- [x] `INSTALL.md` の «Stop hook» の節と `docs/known-limits.md` の行を読み、AC1 の決め方・数えない部分・known-limits の6つの形が、実装のコードと同じ言い方で書かれていることを確かめる。コードが見分けない形を文書が書いていれば失敗
  basis: observe の docs-read。決め方・close・git の失敗と 5 秒・MultiEdit と NotebookEdit・6つの形が、コードの動きと同じだった
- [-] 全体試験 `bash tools/test-all.sh`（`next` が起こす）が通る
  basis: 全体試験は pdh.py next が起こして suite-pass に記録し、ready が照合する。checklist の行では数えない
