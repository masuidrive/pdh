## 利用場面の試験計画
- [x] 完了承認の番まで記録したチケット（gate の `Fixture.build("approval")` と同じ状態、PM がチケットの worktree で作業を引き継いだ所）で、`request open` で承認の依頼 Q1 を開き、製品のファイルを変えて commit し、証拠と suite-pass を新しい版で取り直してから、Q1 を `request close Q1 "取り下げ。承認ではない"` で閉じる。`status` が `step=PDH-close-ticket waiting=human`・`asked: none`・`needs:` に `request open` を返し、`next` の1行目が `waiting=human` で `reason=answered` を含まないことを照合する。`人の返事（Q1` や `approval` の行を書けという案内が出れば失敗
  basis: ticket test が候補版で通り、直す前の scripts では `reason=answered` で落ちた。gate の `test_stale_approval_request_leaves_the_current_turn_and_requires_a_new_approval` も同じ場面を status と next で照合して通った。
- [x] 同じ流れで、Q1 を依頼者の本当の返事 `Q1=1 閉じてよい` で閉じた場合も、上と同じ人の番になる。続けて新しい依頼 Q2 を開いて `Q2=1` で閉じると、今度は返事を反映する agent の番（`next` の `reason=answered`）になることを照合する。Q2 でも人の番のままなら失敗（聞き直しが進まない）
  basis: `test_stale_approval_request_leaves_the_current_turn_and_requires_a_new_approval` が Q1 の本当の返事で人の番、Q2 の返事で `reason=answered` を照合して通った。
- [x] Q1 を開いたあと、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` だけを変えて閉じた場合は、今と同じく返事を反映する agent の番になる（既存の `test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` の Q3 も通る）。人の番になれば失敗（聞かなくてよいことを聞く）
  basis: `test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` が4つの記録を変えたあと next を挟み、Q3 の返事を反映することを照合して通った。
- [x] Q1 を開いたあとに、ほかのチケットのファイルだけを変えて commit した場合と、製品のファイルを commit せずに作業ツリーで変えた場合も、閉じた Q1 は人の番、開いた Q1 は cancel の案内になることを照合する
  basis: `test_approval_request_counts_other_tickets_and_worktree_changes` の3つの subTest が通った。
- [x] Q1 を開いたまま製品を変えて取り直し、完了承認の番に戻った所で `status`・`next` を出す。`waiting=human`・`asked: none`（status）、`needs:` に `request cancel Q1` と `request open` があり、`返事を待つ` と `request close Q1` が出ないことを照合する。そのあと `request cancel Q1` で取り下げると、取り下げのときの人の番（needs に `request open`）になる
  basis: `test_stale_approval_request_leaves_the_current_turn_and_requires_a_new_approval` の PDH-close-ticket の subTest が通った。cancel 後の人の番は `test_approval_request_counts_other_tickets_and_worktree_changes` の untracked の場面で照合した。
- [x] Q1 を開いたまま製品を変え、証拠を取り直す前（`step=PDH-verify-behavior` などの agent の番）で `status`・`next` を出す。1行目が `waiting=agent` のまま、`needs:` に `request cancel Q1` があり、`返事を待つ` と `request close Q1` が出ないことを照合する。`waiting=human` か「返事を待つ」が出れば失敗
  basis: 同じ試験の PDH-check-readiness と PDH-verify-behavior の subTest が `waiting=agent` と `request cancel Q1` を照合して通った。
- [x] `request open` の commit が断られた場合（開いた commit が無い）に、閉じた commit からの変更で決める今の振る舞いのままであることを照合する
  basis: `test_approval_request_falls_back_to_close_when_open_commit_was_refused` が通った。
- [x] 仮定: `request open` は開くたびに見出し `## Qn open | …` を足した commit を作り、その commit は `git log` で見出しの行から1つに決まる（同じ番号の open の見出しは1つだけ）。頼るコードを書く前に、`pdh_request.py` の `store`・`committed` と既存のチケットの `requests.md` の履歴で確かめる
  basis: `pdh_request.py` の `committed` は `[<チケット名>] 依頼 Qn を開く: …` の題で requests.md と progress.md だけを commit する。実装はこの題を含む件名と見出しの行で開いた commit を探し（件名の先頭に文字を足す hook でも見つかることを `test_stale_approval_request_with_a_commit_subject_prefix` で確かめた）、見つからなければ従来の判定に戻る（open の commit が断られた試験で確かめた）。
- [x] 承認の番で、`request open` のあと `status`・`next` 自身がこのチケットの4つ以外のファイルを書き換えないことを、上の「4つだけ変えて閉じた」場面で `next` を挟んでも agent の番になることで照合する
  basis: Q3 の場面で next を挟んでも返事を反映した。
- [x] ticket test（`current-ticket/tests/`）で、issue の場面（開く→製品を変えて取り直す→close で取り下げ→next）を候補版で通し、直す前の版の scripts では `reason=answered` が出て落ちることを確かめる
  basis: 候補版で rc=0、直す前の scripts（e841ee42）で rc=1（`reason=answered`）。
