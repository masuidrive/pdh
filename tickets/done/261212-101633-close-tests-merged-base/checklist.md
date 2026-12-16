## 利用場面の試験計画

- [x] AC1（止まる）: `tests/gate/test_pdh_ticket.py` の使い捨ての repo（`make_base`）で、チケットを起票・合意して `./ticket.sh start` し、worktree で製品のファイルを変え、証拠・反例・diff-review・coverage・`suite-pass` を commit した状態を引き継ぐ。そのあと main に、ぶつからない別の製品のファイル（`other.txt`）を足す commit を置き、worktree で `pdh.py ready` を実行する。照合する事実: 終了コード 1、標準エラーの最後の行が `pdh: ` で始まり `other.txt`・`git merge main`・`worktree`・`commit`・`pdh.py status`・`証拠と全体試験` を含む。`status` と `next` の1行目が `step=PDH-check-readiness` と `waiting=agent`、`missing:` の行に同じ理由。`status` のあと main の `.git/objects` のファイルと `git count-objects -v` が変わらない（今の試験 `test_conflicting_base_blocks_readiness_and_close_without_writing_objects_from_status` の性質を保つ）。`./ticket.sh close` は `pre_close_command failed` で止まり、main の HEAD と `git status --porcelain` が close の前と同じ。失敗の印: `ready` が 0 で終わる、close が squash する、`status` が object を残す
  basis: evidence.md の1行目（coverage の auto 行 C1）
- [x] AC1（`request open`）: 上と同じ状態（完了の承認の記録の前）で完了の承認の依頼を `pdh.py request open --file` に渡す。`request open` は `ready` を呼んで番を決め、`ready` が止まると完了の承認の番と数えない（ぶつかりのときと同じ。依頼は一般の問いとして記録する）。照合する事実: 1行目が `for=approval` ではなく、完了の承認の節が本文に足されない。比べる処理を外した版では同じ操作で `for=approval` になる。失敗の印: `for=approval` で開かれる
  basis: evidence.md の1行目。直す前の scripts では for=approval で落ちた（implement-2 も比べる処理を外して確かめた）
- [x] AC1（ぶつかりとの関係）: 今ある `test_conflicting_base_blocks_readiness_and_close_without_writing_objects_from_status` の 189〜191 行（ぶつからない別のファイルで main が進んでも `ready` が通る）は、AC1 で逆になる。この行を AC1 の期待に直し、ぶつかるときの理由（ぶつかるファイルの名前）は今のまま出ることを同じ試験の残りで確かめる
  basis: 同じ試験の 189〜191 行の期待を直し、ぶつかるときの理由が先に出ることを同じ試験で確かめた（progress.md の実装試験の行）
- [x] AC2（止まらない）: 同じ repo で、main の進みが (1) ほかのチケットの `tickets/<名前>/` の下のファイルだけ、(2) `pdh/scripts/pdh-prose.txt` に挙げたファイルだけ、のそれぞれのとき、worktree で `pdh.py ready` を実行する。照合する事実: 終了コード 0 で `Evidence and full suite recorded` の行が出る。境界の反対側として、(2) と同じ commit に prose に挙げていない製品のファイルを1つ足すと止まることも見る。失敗の印: どちらかで止まる、反対側で止まらない
  basis: evidence.md の2行目
- [x] AC3（取り直して閉じる）: AC1 で止まった worktree で `git merge --no-edit main` を commit し、`pdh.py status` の `missing:` に従って証拠・反例・coverage・`suite-pass`・完了の承認を取り直してから `./ticket.sh close` を実行する。照合する事実: `ready` が 0 で終わり、close が成功し、main の squash の commit と `suite-pass` に書いた commit の `git diff --name-only` が `tickets/` の下と prose に挙げたファイルのほかに何も出さない。merge の直後の `status` が承認より前のステップで記録の取り直しを求める（取り直しを飛ばして close できない）。失敗の印: close が止まる、diff に製品のファイルが出る
  basis: evidence.md の3行目
- [x] 古い Git と手元にベースが無いとき: 今ある `test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready` が直したあとも通る（AC1 の前提の外では今までどおり止まらない）
  basis: test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready が通った（coverage の C1 の2行目）
- [x] 検査を足した確かめ: 直したあとの版で、AC1 の試験から新しい比べる処理を一時的に外すと AC1 の試験が `ready` の終了コードで落ちることを見て、戻して通ることを確かめ、`progress.md` に1行残す
  basis: implement-1・implement-2 が比べる処理を外して試験が落ち、戻して通ることを確かめた（progress.md の検査の確かめの行）。PM も直す前の scripts で AC1 と AC3 の試験が落ちることを見た
- [x] 既存の試験の扱い: main を進めたあと `ready` が通ることを期待していた既存の試験を `bash scripts/test-all.sh` で洗い出し、AC1 の範囲に入って期待が変わるものだけを直す。どの試験をなぜ直したかを `progress.md` に書く。全体試験が通る
  basis: 期待を直した既存の試験は1件（progress.md の実装試験の行）。全体試験は next が回す
- [x] 仮定: ぶつからないとき、`git merge-tree --write-tree <ベースの先端> HEAD` の木は、`./ticket.sh close` の `git merge --squash` が作る木と同じ（rename と merge driver の場合は `docs/known-limits.md` の 87 行で確かめていないと受け入れ済み）。AC3 の試験の squash の木で確かめる
  basis: evidence.md の3行目（squash の木と suite-pass の版の diff が空）。Brief を変えた取り込みも同じ（tests/test_brief_from_base.py）
