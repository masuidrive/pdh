## 利用場面の試験計画

- [x] PM がチケットの worktree で全体試験を起こし、待つあいだに人宛ての依頼を `request open` で開いてから、落ちた全体試験を `worker wait` で受け取り `next` を呼ぶ（gate の `NextTest` と同じ使い捨ての repo、`PDH-check-readiness` の番）。1行目が `did=ran-test waiting=human reason=open-request next=write-record`・終了コード 10 で、`did:` に「全体試験が exit 1 で止まった」、`needs:` に「出力を確認し、python3 pdh/scripts/pdh.py next をもう一度実行する」と「返事を待つあいだに進められる作業（reason=test-failed）: 上の needs: のとおり」が出ることを照合する。1行目に `test-failed` が出れば失敗
  basis: gate の `test_open_request_after_failed_suite_at_readiness` が通った（1行目 `did=ran-test waiting=human reason=open-request next=write-record`・10、did と needs の3行を照合）。直す前の scripts では落ちた。
- [x] 同じことを issue の場面で行う: `PDH-review-counterexample` の番で反例の読み手（偽の claude）と全体試験を起こし、読み手を受け取ってから依頼を開き、落ちた全体試験を受け取る `next`。読み手をもう起こさない回で1行目が `step=PDH-review-counterexample did=ran-test waiting=human reason=open-request`・終了コード 10、`needs:` に `（reason=test-failed）` が出る。1行目に `reason=test-failed` が出れば失敗
  basis: gate の `test_open_request_after_failed_suite_at_counterexample` とチケットの試験が通った（読み手は review-1・review-2 のまま増えない）。直す前の scripts ではどちらも `reason=test-failed` で落ちた。
- [x] 人宛ての依頼が開いているときに理由の無い agent の結果（通った全体試験を受け取り `suite-pass` を書く回）で、1行目が `waiting=human reason=open-request next=git add …`・終了コード 10 で、開いている依頼の行に `（reason=` が付かないことを照合する。理由の無い行に `（reason=None）` などが出れば失敗
  basis: gate の `test_open_request_after_passing_suite_has_no_agent_reason` が通った（`next=git add …`、括弧なしの行）。
- [x] 既存の試験 `test_open_request_to_the_human_is_the_humans_turn_until_it_is_closed` の期待を `waiting=human reason=open-request next=python3 pdh/scripts/pdh.py next --request <依頼ファイル>` と `（reason=needs-request）` に替えて通し、依頼を閉じたあとの `status` が今と同じ agent の番に戻ることも同じ試験で照合する
  basis: 書き換えた `test_open_request_to_the_human_is_the_humans_turn_until_it_is_closed` が通った。閉じたあとの status は agent の番、next は `waiting=agent reason=needs-request`。
- [x] 変わらない回を照合する: `--to browser-agent` の依頼だけを開いて落ちた全体試験を受け取る `next` は `waiting=agent reason=test-failed`・終了コード 0。人宛ての依頼が開いていて受け取っていない読み手の結果がある回は `waiting=agent reason=result-unreceived`・終了コード 0。既存の `needs-human`・`reread-limit`・`waiting=worker`・開いた AC（`needs-pm`）の試験が今の期待のまま通る。どれかの1行目が変われば失敗
  basis: gate の `test_suite_runs_and_then_the_approval_is_the_humans`（browser-agent の依頼を足した）、`test_open_request_leaves_an_unreceived_reader_as_the_agents_turn`、`test_failed_suite_receipt_keeps_its_reason_when_readers_start`、`test_open_ac_range_takes_priority_over_an_open_human_request`、`test_stale_approval_request_leaves_the_current_turn_and_requires_a_new_approval` が通った。needs-human・reread-limit の試験は変えていない（全体試験で照合する）。
- [x] 直す前の版（初回合意の版 5d6e8c03 の scripts）で、上の新しい試験と ticket test が落ち、直した版で通ることを確かめる
  basis: 5d6e8c03 の scripts で gate の9つのうち4つが落ち（新しい3つと書き換えた1つ）、チケットの試験は終了値1。この版では全部通った。
- [x] `scripts/README.md` の160行の段落に、人宛ての依頼が開いている回の `next` の1行目が `reason=open-request` になり、その回は以前の `reason=`（`test-failed` など）の値が変わること、agent の理由は「返事を待つあいだに進められる作業（reason=<理由>）」に出ることが書いてあるのを読んで照合する（監督の指示: その回の値が変わることを書く）
  basis: README 160 行に `reason=open-request`、値が `test-failed` や `needs-request` などから変わること、`（reason=<理由>）` の行が書いてある。
- [x] `git diff main...HEAD --stat` で `tickets/` の外の変更が `scripts/pdh_next.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` だけであることを確かめる
  basis: `git diff --name-only main...HEAD` で tickets/ の外はこの3つだけ。
- [x] 閉じる版で `bash scripts/test-all.sh` が終了値0で終わることを確かめる（next が全体試験を回す。claude・codex を PATH から外す試験は suite が自分で行う）
  basis: suite-5（8526f36e、4回目の main の取り込みのあと）が終了値0、test-all: all checks passed。
