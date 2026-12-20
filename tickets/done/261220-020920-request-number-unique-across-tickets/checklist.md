## 利用場面の試験計画

- [x] AC1: 変えた版を写した使い捨ての clone の main の作業ツリーで、2枚のチケットを起票して commit し、`./ticket.sh start` でそれぞれを別の worktree に作る。片方の worktree で `request open`、もう片方の worktree で `request open` を打つ。照合: 2つ目の `id=` が1つ目より大きく、両方の worktree の `requests.md` の見出しの番号が違う。失敗: 2つ目も同じ番号か、そのチケットの Q1 を取る
  basis: ticket-worktrees（2bff89a6 の前の 7f959e37 で通過）と、AC が同じ場面の RequestTest.test_request_numbers_include_linked_worktrees。evidence.md の AC1 の行
- [x] AC1: 同じ clone の main の作業ツリーで、start していない2枚のチケットに `--ticket-dir` で続けて `request open` を打つ。照合: 2つ目が1つ目より大きい。失敗: 2つ目が Q1
  basis: RequestTest.test_request_numbers_include_current_done_and_other_active_tickets（同じ作業ツリーの2枚で Q13・Q14）
- [x] AC1: `tickets/done/` に Q12 までの記録がある clone（この repo の写し）で、新しいチケットに初めて `request open` を打つ。照合: 取る番号が Q13 以上で、done のどの見出しの番号より大きい。失敗: Q1 を取る
  basis: RequestTest.test_request_numbers_include_current_done_and_other_active_tickets（done の Q12 の次が Q13）と ticket-worktrees（この repo の写しで Q13）
- [x] AC1: ほかの worktree の `requests.md` を読めなくしたとき（権限を外す）と、`git worktree list` に出る worktree のディレクトリが無いとき（別の名前に移す）に `request open` を打つ。照合: 断らずに開き、読めた記録の最大より大きい番号を取る。打った作業ツリーのチケットの `requests.md` を読めないときは今と同じ振る舞いになる（変える前の版と出力を比べる）。失敗: 例外で止まる、またはほかの記録の番号を取る
  basis: ticket-worktrees（ほかの worktree の記録を読めなくしても進み、打ったチケットの記録を読めないときは 26234411 と出力・終了値が同じ）と RequestTest.test_constraint_request_numbers_can_be_reused_outside_visible_records（prunable の worktree を数えない）
- [x] AC2: この repo を写した clone に worktree を 117 個作り（それぞれが `tickets/done/` の 123 枚を持つ）、変える前の版（26234411 の `pdh/` 一式）と変えた版で、同じチケットへの `request open` の経過時間を5回ずつ測る。照合: 中央値の差を `evidence.md` に残す。失敗: 差が2秒を超える（止めて人に戻す）
  basis: ticket-benchmark（2bff89a6。中央値の差 +0.078 秒）。evidence.md の AC2 の行
- [x] AC3: 2つの worktree の別々のチケットに `request open` を同時に打つ（合図で同時に始める）組を 20 回繰り返す。照合: どの組でも2つの番号が違い、全体でも重複が無い。失敗: 1組でも同じ番号
  basis: ticket-worktrees（20組 40 件すべて違う番号）
- [x] AC3: clone で共有する lock の置き場所を書けなくして（権限を外す）`request open` を打つ。照合: 依頼を記録して commit し、同時に打つと番号が重なりうる旨の `note:` を出す。チケットの `tmp/` の lock を作れないときは、変える前と同じ `error=internal` と終了値 2。失敗: 依頼を記録しない、または note が出ない
  basis: RequestTest.test_request_is_saved_when_the_clone_lock_cannot_open（共有の lock の場所をディレクトリにして開けなくした）。チケットの lock は ticket-worktrees で 26234411 と同じ error=internal。実際の Codex の sandbox では試していない
- [x] AC4: `request open --id Q<n>` を、n が最大より大きい値・最大と同じ値・最大より小さい値・`Q007`・`Q0`・`20`・`Qx` で打つ。照合: 大きい値だけその番号で開き、続く `--id` なしの open が n+1 以上を取る。ほかは `error=bad-id` と `detail:` の2行、終了値 2 で、`requests.md` と `progress.md` に差分が無く、HEAD が動かない。失敗: 書く、commit する、別の語で断る
  basis: RequestTest.test_request_explicit_number_must_be_above_the_recorded_maximum（Q12・Q11・Q007・Q0・20・Qx・改行入りで bad-id、記録・HEAD 不変、Q13 の次は Q14）
- [x] AC5: 変えた版で2枚のチケットに続けて `request open` を打ち、片方の番号を、もう片方の `request close`・`update`・`cancel` に渡す。照合: 3つとも `error=no-request`、終了値 2 で、記録の差分も HEAD の移動も無い。変える前の版の同じ手順では、close が別のチケットの Q1 を閉じる（今の版との差を残す）。失敗: どれかが記録する
  basis: RequestTest.test_request_numbers_include_current_done_and_other_active_tickets（close・update・cancel が no-request、記録不変）。変える前の版は ticket-worktrees の前半と合意前の使い捨ての clone で別のチケットの Q1 を閉じた
- [x] AC6: この repo の `tickets/done/` の全チケットで、`request show` と、記録にある番号ごとの `request show <番号>` を、変える前の版（26234411）と変えた版で打ち、出力と終了値を比べる。`pdh.py relabel --check` と `checks/closed-with-acceptance.sh` も両方の版で比べる。照合: すべて同じ。失敗: 1つでも違う
  basis: ticket-compatibility（123 枚、request show 計 478 回、relabel、closed-with-acceptance がすべて同じ）
- [x] AC6: 変える前の版で Q1・Q2 を開いたチケットがある clone で、変えた版に入れ替えて同じチケットに `request open` を打つ。照合: 取る番号が、clone の記録の最大より大きい。失敗: Q3 を取る（ほかのチケットに Q3 以上があるとき）
  basis: ticket-worktrees（変える前の版で Q1・Q2 を開いたチケットの次が Q13）
- [x] AC7: `scripts/README.md` の `request` の説明に、番号の取り方、`--id` の使い方と断る条件（小さい順に開く。大きすぎる番号は戻せない）、`error=bad-id`、共有の置き場所に書けないときの `note:` があり、「そのチケットで最後に発行した番号の次」と、重複をチケットの lock で防ぐ文が残っていないことを読む。`skills/pdh/SKILL.md` の「質問と引き継ぎ」と食い違わず、字数の試験（`test_skill_describes_parallel_readers_and_suite`）が通る。`docs/known-limits.md` に AC の除外を並べた行と見直す条件と見張りの試験の名前がある。失敗: 1つでも欠ける
  basis: docs-read と、全体試験の中の SKILL.md の字数の試験。evidence.md の AC7 の行
- [x] AC8: 閉じる版で `next` が起こす全体試験（`bash scripts/test-all.sh`）が終了値0で終わる
  basis: suite-run（87972020 で手元の macOS の test-all が終了値0）。閉じる版では next が起こす全体試験の suite-pass で確かめ直す
- [x] 仮定: clone で共有する置き場所（`git rev-parse --git-common-dir` の下）に、linked worktree から打った `request open` が書ける。実装の前に、この worktree から書けるかを測る。Codex の sandbox の中では書けないことがある（`pdh_worker.Locked` の docstring）ので、書けないときの振る舞いは AC3 の2行目で試す
  basis: progress.md の「実装の前に仮定を2つ確かめた」の (1)。sandbox の中で書けないときの振る舞いは AC3 の2行目の試験で確かめた
- [x] 仮定: `git worktree list --porcelain` は、ディレクトリの無い worktree も `worktree <path>` の行で出す（`prunable` が付く）。実装の前に、使い捨ての clone で worktree のディレクトリを移して確かめる
  basis: progress.md の「実装の前に仮定を2つ確かめた」の (2)。RequestTest.test_constraint_request_numbers_can_be_reused_outside_visible_records も prunable を見る
