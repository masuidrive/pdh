## 利用場面の試験計画

- [x] AC1: PM がチケットの worktree で証拠・反例・差分レビュー・`suite-pass` をそろえ、`approval` の行だけが無い状態（`tests/gate/test_pdh_status.py` の `build("approval")` と同じ使い捨ての repo）から、`pdh.py request open` で完了承認を聞き、`pdh.py request close Q1` で返事を記録し、`checklist.md` に1行（`[x]` と basis）足して commit してから `status` と `next` を打つ。`ticket.md` に1行足して commit した場合も同じに打つ。照合する事実: close の直後の同じ repo の出力（1行目に `step=PDH-close-ticket` と `waiting=agent`、`missing:` に「人の返事（Q1: …）を記録に反映していない」）と、直す前の版（初回合意の版 8cdfaf7 の scripts）で同じ操作をすると `waiting=human` に戻ること。失敗: `waiting=human`、`next=ask-human`、`needs:` に `request open` の案内が出る
  basis: 観察: evidence.md の AC1 の行。test_approval_answer_stays_the_agents_turn_after_checklist_or_ticket_edit の3つの subTest で status と next が waiting=agent を返し、直す前の scripts では waiting=human に戻って落ちた（before-fix-reask）
- [x] AC1: 返事のあとに `checklist.md` と `ticket.md` を同じ commit で変えたときと、`requests.md`・`progress.md` だけが変わったとき（今までの場面）も、`status` と `next` が `waiting=agent` を返す。失敗: どれか1つでも `waiting=human`
  basis: 観察: 両方を同じ commit で変えた subTest が通り、requests.md・progress.md だけの場面は test_answer_that_leaves_the_agent_something_to_record_is_the_agents_turn が初回合意と完了承認の両方で通った
- [x] AC2: AC1 と同じ状態（返事を記録したあと）から、`evidence.md` の観察の文、`suite-pass`（今の HEAD に書き換え）、`docs/known-limits.md`（1行足す）、4つのほかのチケットの記録（`workers.json`）をそれぞれ変えて commit し、`status` と `next` を打つ。`checklist.md` と `evidence.md` を同じ commit で変えた場合も打つ。照合する事実: 直す前の版で同じ操作をした出力（1行目に `step=PDH-close-ticket` と `waiting=human`、`needs:` に `pdh.py request open` で番号を取る案内）と同じになること。失敗: どれかで `waiting=agent` が返る
  basis: 観察: evidence.md の AC2 の行。test_approval_answer_returns_to_the_human_after_other_edits の5つの commit の場面で status と next が waiting=human と request open の案内を返し、直す前の scripts でも同じ結果だった（before-fix-same）
- [x] AC2: 返事のあとに `evidence.md` を作業ツリーで書き換えただけで commit しないときも、`status` と `next` が `step=PDH-close-ticket` なら `waiting=human` を返す（commit していない変更を含む）。失敗: `waiting=agent`
  basis: 観察: 同じ試験の unstaged と staged の subTest で、evidence.md を commit せずに置いたときも status と next が step=PDH-close-ticket と waiting=human を返した
- [x] AC3: AC1 の場面（返事のあとに `checklist.md` を commit した状態）から、`pdh.py request open` が返した本文の「候補版」の SHA で `progress.md` に `approval` の行を書いて commit し、`status` と `next` を打つ。照合する事実: 1行目に `step=PDH-close-ticket`・`waiting=agent`・`next=./ticket.sh close` が出ること。失敗: `waiting=human` か、`next=./ticket.sh close` 以外
  basis: 観察: evidence.md の AC3 の行。test_approval_can_record_the_original_candidate_after_checklist_edit で status と next が next=./ticket.sh close を返し、直す前の scripts でも同じだった
- [x] 初回合意の返事のあとの判定（`human-agreement`）は変えない。既存の試験 `test_answer_that_leaves_the_agent_something_to_record_is_the_agents_turn`・`test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible`・`test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` が初回合意と完了承認の両方で通る。失敗: どれかが落ちる
  basis: 観察: 差分は settled の許すファイルを key == "approval" のときだけ広げる（scripts/pdh_status.py）。3つの既存試験と test_open_human_request_keeps_the_agents_missing_records_and_needs_visible がこの版で通った（coverage の collect）
- [x] 説明: 返事を反映する番の決め方を書いた `scripts/README.md` の `open` の段落が、完了承認の番では `checklist.md`・`ticket.md` の変更も許すことを書いている。失敗: 「`requests.md` と `progress.md` のほかに何も変わっていないとき」だけのまま
  basis: 観察: scripts/README.md の open の段落が「完了承認の番では checklist.md と ticket.md の変更も許す。commit していない変更も含めて比べる」と書くように直った（commit 56dd19c の差分を読んだ）
- [-] 通常の試験: worktree で `bash scripts/test-all.sh` が通る（全体試験は `pdh.py next` が起こす）
  basis: このステップの行では確かめない。全体試験は PDH-check-readiness で next が起こし、通った版を suite-pass が記録する
