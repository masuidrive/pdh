## 利用場面の試験計画

- [x] AC1: PM がチケットの worktree で証拠・反例・差分レビュー・`suite-pass`・`approval` の行をそろえ、`pdh.py status` が `step=PDH-close-ticket waiting=agent` を返す状態（`tests/gate/test_pdh_status.py` の `build()` と同じ使い捨ての repo）から、`ticket.md` の本文に結果のまとめを足して commit し、`status` と `next` を打つ。照合する事実: 書き換える前の同じ repo の出力（同じ step と waiting）と、直す前の pdh（初回合意の版 d8fa8ba の scripts）で同じ操作をすると `step=PDH-verify-behavior` に戻ること。失敗: step が戻る、`missing:` に `ticket.md` の名前が出る
  basis: 観察: evidence.md の AC1 の行。3つの段階と、approval の行と同じ commit・承認のあとの追記で、status と next が同じ step と waiting を返し、直す前の pdh では PDH-verify-behavior に戻った
- [x] AC1: 同じ状態の手前の段階（証拠・反例・差分レビューまでで `suite-pass` が無い、`suite-pass` まであって `approval` が無い）でも `ticket.md` だけを書き換えて commit し、`status` が書き換える前と同じ step と waiting を返すことを見る。`approval` の行と `ticket.md` のまとめを同じ commit で書いた場合も `PDH-close-ticket waiting=agent` になること。失敗: どれか1つでも step が戻る
  basis: 観察: test_committed_ticket_summary_keeps_the_recorded_step の3つの subTest と test_next_keeps_the_approval_after_a_ticket_summary の2つの subTest が通った（evidence.md の AC1 の行）
- [x] AC2: 実際の `./ticket.sh close`（`integration/ticket.sh` の写しを入れた使い捨ての repo、feature ブランチの worktree、`pre_close_command` が `pdh-ticket-ready.sh` → `pdh.py ready` を呼ぶ）で、記録をそろえたあとに `ticket.md` の本文を書き換えて commit してから close し、close が通ってチケットが `tickets/done/` へ移ることを見る。照合する事実: 直す前の pdh では同じ操作で `pre_close_command` が `validated files differ since …: '…/ticket.md'` で止まること。失敗: close が止まる
  basis: 観察: test_ticket_worktree_restore_and_normal_close が本物の ./ticket.sh close で通り、直す前の pdh では pre_close_command が ticket.md を挙げて止まった（evidence.md の AC2 の行）
- [x] AC3: 記録をそろえたあとに `ticket.md` と製品のファイル（`app.txt`）を一緒に書き換えて commit し、`status` と `pdh.py ready` を打つ。照合する事実: 直す前の pdh の同じ操作の出力（`step=PDH-verify-behavior`、`ready` が止まる）と同じ step で止まり、理由に `app.txt` の名前が出ること。失敗: 取り直しを求めずに進む、`app.txt` の名前が出ない
  basis: 観察: test_ticket_summary_with_a_product_change_still_requires_new_records が直す前とこの版の両方で通り、app.txt を理由に挙げた（evidence.md の AC3 の行）
- [x] 仮定: PDH のチケットの `ticket.md` は ticket.sh が作る通常のファイルで、シンボリックリンクではない（記録のファイルを通常のファイルか調べる所に `ticket.md` が入っても、今あるチケットが止まらない）。実装の前に `tickets/` と `tickets/done/` の `ticket.md` を `find -type l` で数えて確かめる
  basis: 観察: 実装の前に find で数え、tickets/ と tickets/done/ の ticket.md は通常のファイル 31 件、シンボリックリンク 0 件だった
- [-] 通常の試験: worktree で `bash scripts/test-all.sh` が通る（全体試験は `pdh.py next` が起こす）
  basis: このステップの行では確かめない。全体試験は PDH-check-readiness で next が起こし、通った版を suite-pass が記録する
