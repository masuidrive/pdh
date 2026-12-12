## 利用場面の試験計画

- [x] AC1: PM が初回合意を記録したあとに scope.md を変えて commit したチケット（`tests/gate/test_pdh_status.py` の `test_scope_changed_after_the_agreement`）と、product-brief.md を変えて commit したチケット（`test_brief_changed_after_the_agreement`）で、`status` と `next` を打つ。照合する事実: 1行目が `step=PDH-agree-scope` と `waiting=agent`、`missing:` が `合意した版の Brief・scope・ac-check（` で始まり、`needs:` に `python3 pdh/scripts/pdh.py request open --file <質問のファイル>`・`pdh.py request close`・`re-agreement`・`人の明示回答` を含む行がちょうど1行ある（`assert_reagreement_guidance` を広げる）。失敗: その行が無い、2行ある、どれかの文字列が欠ける
  basis: f305986c で test_scope_changed_after_the_agreement と test_brief_changed_after_the_agreement が PASS（collect）。status・next とも、行がちょうど1行で4つの文字列を含む。直す前の scripts（main の 9074343c。12/12 は fb0adc6c、12/13 の1回目は 2be78f7e）では行が0行で落ちた（observe の before-fix-missing）。
- [x] AC1（ほかの理由で返る番）: 再合意を記録したあとに scope.md をもう一度変えて commit したチケットで、`status` と `next` が同じ番を返し、同じ行を1行出す。失敗: 番が違う、行が無い
  basis: f305986c で test_scope_changed_after_the_agreement の後半（再合意を記録したあとに scope.md をもう一度変えて commit）が PASS。status・next とも同じ番と同じ行を返した。
- [x] AC2: 同じ再合意の番で `pdh.py request open --file` で人宛ての依頼を開いたあと、`status` と `next` を打つ。照合する事実: 1行目が `waiting=human`、AC1 の行が無い。失敗: `waiting=agent` か、AC1 の行が出る
  basis: f305986c で test_scope_changed_after_the_agreement の request=open の subTest が PASS。status・next とも終了コード 10、waiting=human、request open の行なし。直す前も同じ（今と同じ動き）。
- [x] 外した番: `など` で範囲が開いた AC を再合意した版で見つけた番（`test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked` の reagreed の場合）と、初回合意を聞く番（`test_no_recorded_agreement_waits_for_the_human`）で、AC1 の行が出ない。初回合意を聞く番の `request open` の行は今のまま1行。失敗: AC1 の行が出る、初回合意の行が2行になる
  basis: f305986c で NextTest::test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked と StatusTest::test_no_recorded_agreement_waits_for_the_human が PASS。など の番は request open の行なし、初回合意を聞く番は status・next とも request open の行が1行で re-agreement の案内なし。
- [x] 通常の試験: `bash scripts/test-all.sh` が通る（`pdh.py next` が最後の版で回す）
  basis: 既存の試験が通ることは、この版の全体試験の記録（suite-pass。ready が照らす）で確かめる。git diff be02476e..HEAD -- tests/ は tests/gate/test_pdh_status.py に照らす行を足したのと、test_scope_changed_after_the_agreement の scope.md を変える commit に ac-check の行を1つ足した（後半で再合意を記録して先へ進めるため。前半の missing と番は今と同じ）だけ。
