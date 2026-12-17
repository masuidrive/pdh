## 利用場面の試験計画

- [x] チケットの worktree で、候補版を対象に、チケットの試験 `tests/test-ticket-local.sh`（AC ごとに、変える文・変えない文・リンク・`progress.md` の `choice` の行・`has_gate` の行を grep と Python で照合し、AC の番号ごとに ok/NG を1行出す）を回す。同じ試験を初回合意の版 37d2099b の木にも当てる。照合: 候補版では C1〜C8 が全部 ok。初回合意の版では、変える AC（C2・C3・C7）と `choice` の行を求める AC（C1・C4・C5・C6）が NG。失敗の兆し: 候補版で NG の行がある、または初回合意の版でも変える AC が ok になる（照合が何も見ていない）
  basis: 候補版で test-ticket-local.sh が C1〜C8 ok・終了値0、初回合意の版 37d2099b の木で C1〜C7 NG（C8 は版によらず ok）・終了値1（coverage の ticket-test）
- [x] C1・C4・C5・C6 の変えないファイルと文を、main との分かれ目（`git merge-base main HEAD`）と候補版で比べる（`skills/pdh-file-issue/SKILL.md` 28 行の文、`scripts/pdh_worker.py`、`scripts/README.md` の3つの文と 297 行の文、`checks/check-headers.sh`）。照合: `git diff <分かれ目>...HEAD` に `scripts/pdh_worker.py`・`checks/check-headers.sh` が無く、挙げた文が候補版にそのまま残る。失敗の兆し: どれかが変わっている
  basis: git diff 3ac91b1d...HEAD に scripts/pdh_worker.py・scripts/README.md・checks/check-headers.sh が無く、挙げた文が候補版に残る（coverage の unchanged-files、試験の C1・C4・C5・C6）
- [x] C8: 分かれ目と候補版の `checks/closed-with-acceptance.sh` に、`uses_gate` を通ったチケットと通らなかったチケットの名前を出す行を足した写しを作り、repo の root から見て `pdh/checks/` の位置に置いて（チケットの `tmp/` の下の clone で）、チケットの枝の HEAD の閉じたチケットすべてに回す。照合: 2つの写しの終了コードと、通ったチケットの一覧が同じで、一覧が空でない。失敗の兆し: 一覧が違う、空、または写しが何も調べずに終わる（root の `checks/` のまま回すと起きる）
  basis: 2つの写しがどちらも終了値0、閉じたチケット 116 件（取り消しを除く）の一覧が同じで空でない（coverage の gate-compare、試験の C8）
- [x] C2: `tools/check-links.py` を候補版で回し、`implementation.md` から `pdh-file-issue/SKILL.md` へのリンクが届くことを確かめる。照合: 終了値 0。失敗の兆し: そのリンクが届かないと出る
  basis: tools/check-links.py が終了値0（coverage の check-links）
- [x] 閉じた検査を確かめる既存の試験（`tests/gate/test_pdh_ticket.py` の `closed-with-acceptance.sh` を回す試験と、`test_ticket_stopped_before_the_removed_acceptance_closes_after_the_update`）が候補版で通る。照合: 全体試験の中で通る。失敗の兆し: judge のファイルの有無に頼っていた試験が落ちる
  basis: 全体試験の中で通ることを next が回す全体試験で確かめる。worker は test_pdh_ticket の該当の2件を一時ディレクトリで回して通した
