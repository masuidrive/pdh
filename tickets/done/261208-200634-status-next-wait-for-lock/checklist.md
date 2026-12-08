## 利用場面の試験計画

- [x] AC1 status: 完了承認の番まで記録を作った使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture の `build("approval")`。worktree の scripts を shared gate の配置に写して回す）で、別のプロセスがチケットのディレクトリに flock を持ち、3 秒後に離すあいだに `pdh.py status` を打つ。照合する事実: 1行目と終了コードが lock なしで打った `status` と同じ（`step=PDH-close-ticket waiting=human next=ask-human`、10）で、返るまでが 3 秒以上（待った）。失敗の印: `error=busy`、`PDH-check-readiness`、3 秒より早く返る。
  basis: b3109c5 で ValidationLockTest.test_status_next_and_ready_wait_for_the_lock が通った（lock なしと同じ1行目と終了コード 10、3秒以上）。cb6bafc の scripts では error=busy で落ちた。
- [x] AC1 next（完了承認の番）: 上と同じ製品と持たせ方で `pdh.py next` を打つ。照合する事実: lock なしで打った `next` と同じ1行目と終了コードで、返るまでが 3 秒以上。失敗の印: `error=busy`、`validation is already running`。
  basis: 同じ試験の next の subTest が b3109c5 で通り、cb6bafc では validation is already running の番で落ちた。
- [x] AC1 next（全体試験の番）: `build("suite", "approval")` の製品で lock を 3 秒持たせて `pdh.py next` を打つ。照合する事実: lock なしで打った別の同じ製品の `next` と同じ1行目（`did=started-worker waiting=worker`、`worker wait suite-1`）と終了コード 11、`.git/pdh-workers/workers.json` に suite-1 がある。失敗の印: `reason=test-failed`、`needs: …validation is already running`。
  basis: b3109c5 で NextTest.test_next_waits_to_start_suite_with_or_without_readers（readers=False）が通った（suite-1、終了コード 11）。cb6bafc では落ちた。
- [x] AC1 next（読み手と全体試験を同じ回に起こす番）: NextTest の読み手の stand-in を入れ、`build("review", "counterexample", "suite", "approval")` の製品で lock を 3 秒持たせて `pdh.py next` を打つ。照合する事実: lock なしと同じく review-1・review-2・suite-1 を起こし、`did:` が3行ある。失敗の印: suite-1 が無い、`needs: …validation is already running`。
  basis: 同じ試験の readers=True が b3109c5 で通った（review-1・review-2・suite-1、did: 3行）。cb6bafc では落ちた。
- [x] AC1 すき間: `status` が子の `ready` を起こす瞬間に、ほかのプロセスが lock を取りに行く場面を `subprocess.run` の差し替えで作る（ApprovalRequestTest の `child` の形）。照合する事実: 取りに行ったプロセスは lock を取れず、`status` は完了承認の番を返す。失敗の印: `PDH-check-readiness`（`validation is already running`）。
  basis: b3109c5 で ValidationLockTest.test_status_holds_the_lock_at_ready_launch が通った（contender blocked、完了承認の番）。cb6bafc では落ちた。
- [x] AC2: 完了承認の番の製品で、`status` と `next`、`status` 2つ、`next` 2つの組を、それぞれ同時に打つ（チケットの試験で組ごとに10回、通常の試験では数回）。`PDH_PHASE=ready` のときだけ落ちる check を足して `status` が `PDH-check-readiness`（`ready が通る記録（…check failed…）`）を返す番でも同じにする。照合する事実: どの回のどの出力も、1つずつ打ったときの1行目と終了コードと同じ。失敗の印: 1回でも `error=busy`、`validation is already running`、違う1行目。
  basis: b3109c5 で acceptance_170.ParallelTurns（組ごとに10回、2つの番）と ParallelValidationTest（組ごとに2回）が通り、どの出力も1つずつ打ったときと同じ。cb6bafc では12回すべてで落ちた。
- [x] AC3: lock を離さないまま、完了承認の番と全体試験の番で `status` と `next` を打つ。通常の試験は待つ上限を短くして回し、チケットの試験で実際の 60 秒を1回ずつ測る。照合する事実: 1行目の終わりが `error=busy`、終了コード 2、`detail:` に lock が 60 秒（短くした回はその秒数）以内に空かなかったこと、打ってから返るまでが上限以上で上限より数秒以内。失敗の印: 上限より早く返る、`reason=test-failed`、`PDH-check-readiness`。
  basis: b3109c5 で acceptance_170.Timeouts の status・next（2つの番）が 60.05 秒で error=busy、上限を短くした ValidationLockTest.test_approval_and_ready_lock_timeout と NextTest.test_suite_lock_timeout・test_suite_lock_uses_the_time_left_after_locating_the_ticket が通った。cb6bafc では上限より早く返って落ちた。
- [x] AC3 読み手と全体試験を同じ回に起こす番: 上の読み手の stand-in の製品で、lock を離さずに（上限を短くして）`next` を打つ。照合する事実: 1行目は読み手を起こした結果（`did=started-worker waiting=worker`）、`did:` は読み手の2行、`needs:` に全体試験を起こさなかったことと lock が空かなかったこと、suite-1 の記録が無い。失敗の印: `error=busy` で読み手の結果が出ない、suite-1 がある。
  basis: b3109c5 で NextTest.test_suite_lock_timeout_keeps_started_reader_results が通った。cb6bafc では落ちた。
- [x] AC4: 完了承認の記録まである製品で、lock を 3 秒持たせて `pdh.py ready <チケット> <合意の SHA>` を打つ。照合する事実: 終了コード 0、標準出力が lock なしのときと同じ、返るまでが 3 秒以上。lock を離さないとき（上限を短くして）は終了コード 1 で、標準エラーの最後の行に lock が空かなかったこと。チケットの試験で、lock を 3 秒持たせて `./ticket.sh close` を打つと close が通り、離さないと close が止まって pre_close の出力にその行が出ることも見る。失敗の印: `validation is already running` で止まる。
  basis: b3109c5 で ready の subTest（3秒）、上限を短くした時間切れ、acceptance_170.Timeouts.test_ready（60.05 秒）、CloseWithLock の2件（4.58 秒で通る、60.39 秒で止まり pre_close の出力に行が出る）が通った。cb6bafc では ready が validation is already running で落ちた。
- [x] 前の版で落ちること: 上の AC1〜AC4 の試験を、初回合意の版（cb6bafc。scripts は main 4b57ea1 と同じ）の scripts で回し、落ちることを見る（AC1・AC2・AC4 は `error=busy` か `validation is already running`、AC3 は上限より早く返る）。
  basis: GATE_SCRIPTS_REVISION=cb6bafc で通常の試験 25 件を回し、足した10件の試験（29 の失敗）が落ち、ApprovalRequestTest と test_cannot_run は通った（request open の動きは変わらない）。
- [x] 今の振る舞いを確かめていた既存の試験（StatusTest の `test_cannot_run` の `error=busy`、ApprovalRequestTest の lock の試験）を新しい動きに合わせて直し、`request open` の印が `#approval` のままであることを見る。
  basis: test_cannot_run から busy の部分を消し（新しい動きは ValidationLockTest が見る）、ApprovalRequestTest の child の形は「競合する検査が lock を取れない」を確かめる形に直した。b3109c5 で ApprovalRequestTest 14 件が通り、#approval のまま。
- [x] Stop hook: lock を離さないまま、完了承認の番の製品で Stop hook を走らせる（`Fixture.stop`）。照合する事実: hook は止まるのを許し（出力なし）、20 秒より数秒以内に終わる。失敗の印: block を返す、20 秒を大きく超える。
  basis: b3109c5 で ValidationLockTest.test_stop_hook_times_out_while_status_waits が通った（出力なし、20 秒以上 24 秒未満）。
- [-] 全体試験: `next` が起こす `scripts/test-all.sh` が候補版で通る。
  basis: この行では確かめない。全体試験は読み手のあとに pdh.py next が最後の版で起こし、その結果は suite-pass の記録として ready が別に照らす（checklist の判断を commit したあとに回る）。

## 実装が依存する未確認の仮定

- [x] 仮定: lock を持ったディレクトリの file descriptor を `pass_fds` で子の `pdh.py ready` に渡すと、子が同じ fd に `LOCK_EX|LOCK_NB` をかけ直しても止まらない（同じ open file description）。macOS では `request open`（97f038f）の試験で動いている。GitHub の bot が動く Linux でも同じかを、ubuntu の container で1回測る。
  basis: python:3.12-slim（Debian、Linux）の container と macOS で、ディレクトリの fd に LOCK_EX をかけたまま pass_fds で子に渡すと、子の同じ fd への LOCK_EX|LOCK_NB は通り（inherited relock ok）、fd を引き継がない別のプロセスの LOCK_EX|LOCK_NB は止まった（other blocked）。
- [x] 仮定: ディレクトリの lock を待つあいだ、待つ側は worker の記録の lock を持っていても、記録の lock を持つ側がディレクトリの lock を待つ所は無い（`status` と `ready` は記録の lock を取らない。`next` の全体試験を起こす前の検査と `request open` は、記録の lock、ディレクトリの lock の順に取る）。逆の順に取る所が無いことをコードで確かめる。あれば待つ上限まで止まる。
  basis: worktree の scripts で `Locked(` を取るのは pdh_next.py 259 行（全体試験の番。中でディレクトリの lock）、pdh_request.py 161 行（Serial。中で ready_for_open がディレクトリの lock）、pdh_worker.py 436・780・794 行（worker を起こす所と wait。ディレクトリの lock を取らない）だけ。ディレクトリの lock の中で回る pdh.py の ready・checks・pdh_coverage.py は記録を lock なしで読むだけで `Locked(` を取らない。逆の順は無い。2つの記録の lock（.git の pdh-workers.lock とチケットの tmp の pdh-workers.lock）は別のファイル。
