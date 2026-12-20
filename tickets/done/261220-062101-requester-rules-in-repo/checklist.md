- [x] AC 1: チケットの worktree の候補版で `git diff <分かれ目> HEAD -- PRINCIPLES.md` を見る。変わる行が1（5行目）と9（13行目）の2行だけで、1に `tickets/product-rules.md` を Brief の次に読むこと、9に日付と出典を添えてベースのブランチの `tickets/product-rules.md` に残すことが入っていれば正しい。ほかの行の差分か、どちらかの文が欠けていれば失敗
  basis: PRINCIPLES.md の差分は5行目と13行目の2つだけで、AC の2文が入っている（evidence の AC 1）
- [x] AC 2: チケットの試験 `tests/test-ticket-local.sh` が、分かれ目の版と候補版をそれぞれ使い捨ての clone に取り出し、使い捨ての製品の repo（bare の origin に push 済みの main）に分かれ目の版の PDH を `install.py` で入れて commit する。そのあと `tickets/product-rules.md` だけを足して commit（未 push）し、作業ツリーにも同じファイルの変更を残した状態で、本物の `pdh/scripts/pdh-stop-hook.py` に Stop の入力を渡す。返事に「ベースのブランチに変更があります」が無ければ正しい。同じ状態に git が無視しない `other.txt` を足すと同じ文が出ることを照合の事実にする（出なければ見る仕組みが動いていないので失敗）。同じ repo で `./ticket.sh list` の出力に `product-rules` が無く、`pdh.py status` の1行目が `pdh-status: ticket=none` で終了値が status の決まった区分であること。候補版の PDH を入れ直したあと、`tickets/product-rules.md` の sha256 が入れ直す前と同じで、`pdh/product-rules.md` と `pdh/tickets/` が無いこと。claude と codex を PATH から外し、`env -u OPENAI_API_KEY` で回す
  basis: tests/test-ticket-local.sh が終了値0。1行目が # のファイルで Stop hook は止めず、対照の other.txt では止める。list に出ず、status は ticket=none、入れ直しで sha256 が同じで pdh/ に入らない（evidence の AC 2）
- [x] AC 3: 候補版の `INSTALL.md` の「導入後の配置」の表で、`product-brief.md`、`tickets/`、`scripts/test-all.sh` の行に `tickets/product-rules.md` が書いてあること。表のほかの行が変わっていないことを `git diff` で照合する
  basis: INSTALL.md の表の tickets/ の行に tickets/product-rules.md が入り、ほかの行は差分なし（evidence の AC 3）
- [x] AC 4: 候補版の `tickets/product-rules.md` を読み、8つの本文がそれぞれ AC 4 の文のとおりにあり、各項目に日付と出典（無いものは「元の問いの番号は残っていない」）があることを確かめる。チケットの試験で `/Users/`、`/private/`、`/home/`、利用者の実名・メールアドレス・GitHub のアカウント名、PDH を使うほかの製品の名前を探し、0件であること（検索の文字列は試験のファイルに書かず、環境変数で渡す）。1件でもあれば失敗
  basis: 下書きと cmp で一致、8節に日付と出典、手元の絶対パスと渡した個人の情報の文字列が0件（evidence の AC 4）
- [x] AC 5: 完了の承認の依頼（`requests.md` の承認の依頼の本文）に、`tickets/product-rules.md` の全文と、8つの取り込んだ元が載っていること
  basis: 承認の依頼の本文（tmp/q1545.md）にファイルの62行と取り込んだ元の8行がある。開いたあと requests.md でも確かめる（evidence の AC 5）
- [x] AC 6: 候補版の `docs/known-limits.md` の「受け入れた制約」に3行があり、行の形（`何が起きるか / 影響 / 回避 / 再判断条件 / 対象 / 見張り`）であること。`tools/check-links.py` が通ること
  basis: known-limits に GitHub issue 266 の4行が6つの欄の形であり、4行目の見張りの試験が OK、check-links が通る（evidence の AC 6）
- [x] AC 7: `git diff --name-only main...HEAD` で `tickets/` の外が `PRINCIPLES.md`・`INSTALL.md`・`docs/known-limits.md` だけであること。`pdh/` の下や `scripts/` が出たら失敗
  basis: tickets/ の外は INSTALL.md・PRINCIPLES.md・docs/known-limits.md・tests/gate/test_pdh_ticket.py の4つ（evidence の AC 7）
- [x] AC 8: 候補版で `bash scripts/test-all.sh`（next が起こす全体試験）が終了値0であること
  basis: suite-1 が 41f06e8a で終了値0（evidence の AC 8）
- [x] 仮定: Stop hook はベースのブランチの未 push の commit を upstream と比べて数える。upstream の無い main では未 push の commit を数えないかもしれないので、試験では bare の origin を作って追跡させる。コードを読み、試験で upstream ありの形を使う
  basis: tests/test-ticket-local.sh は bare の origin に push して追跡させた形で、未 push の commit と作業ツリーの両方を Stop hook が見ることを確かめた（対照の製品で止まる）
