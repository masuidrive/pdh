## 利用場面の試験計画

- [x] AC1（判定の行を書いたあとの番）: PM が反例の読み手の判定 `rescope` の行を evidence.md の `## counterexample` に commit したチケットと、差分の読み手の判定 `rescope` の行を `## diff-review` に commit したチケット（`tests/gate/test_pdh_status.py` の `Fixture.build` の雛形）で、`status` を打つ。照合する事実: 1行目が今と同じ `step=PDH-review-counterexample`（差分は `step=PDH-review-change`）と `waiting=agent`、`next:` の行が `python3 pdh/scripts/pdh.py request open --file <質問のファイル>`・「元の AC を保つ案と変える案」・`<request>` を会話に出す・「すでに開いたか」・`pdh.py request close` で残してあるなら開かない・「変更を選ぶ返事なら PDH-agree-scope に戻る」を含む。失敗: どれかが欠ける、step か waiting が変わる
  basis: 197396d1 で StatusTest::test_rescope_guidance_before_and_during_an_open_request が PASS（collect、dc93e10f）。diff-review と counterexample の2つの subTest で、step と waiting は今と同じで、next: に新しい文がある。直す前の scripts（caa7116b）では2つとも落ちた（observe の before-fix-missing）。
- [x] AC1（読み手の結果を受け取った番）: `next` が反例の読み手の結果を受け取って `reason=read-used` を返す番（`test_counterexample_is_looked_for_once`）と、差分全体の読み手の結果を受け取って `reason=read-used` を返す番（今 3858 行で照らしている試験）で、`needs:` に上と同じ文がある。失敗: 文が無いか、古い「`rescope` は PDH-agree-scope に戻る」「`rescope` は PDH-agree-scope、」が残る
  basis: 197396d1 で NextTest::test_counterexample_is_looked_for_once と NextTest::test_reader_that_failed_or_returned_nothing_is_not_counted が PASS（collect）。どちらも read-used の番の needs: に新しい文がある。直す前の scripts では2つとも落ちた。
- [x] AC1（依頼を開いているあいだ）: 1行目の反例のチケットで `pdh.py request open --file` で人宛ての依頼を開いてから `status` を打つ。照合する事実: 今と同じく `waiting=human` と `asked: open Q1`、「返事を待つあいだに進められる作業」の `needs:` に同じ文（「すでに開いたか…開かない」を含む）がある。失敗: `waiting=agent` になる、文が無い
  basis: 197396d1 で StatusTest::test_rescope_guidance_before_and_during_an_open_request の後半が PASS。waiting=human、asked: open Q1、返事を待つあいだに進められる作業の needs: に新しい文がある。直す前の scripts では落ちた。
- [x] AC1（文が4か所すべて）: 直したあとの `scripts/` に、古い文「`rescope` は PDH-agree-scope に戻る」「`rescope` は PDH-agree-scope、」が残っていない（`grep`）。失敗: 1か所でも残る
  basis: 197396d1 で grep -rn で scripts と checks を探し、古い文は0件（observe の no-old-sentence）。4か所は pdh_status.py の DIFF_REVIEW_GUIDANCE と COUNTEREXAMPLE_GUIDANCE を使う。
- [x] 通常の試験: `bash scripts/test-all.sh` が通る（`pdh.py next` が最後の版で回す）
  basis: 既存の試験が通ることは、この版の全体試験の記録（suite-pass。ready が照らす）で確かめる。tests/ の変更は tests/gate/test_pdh_status.py に試験を1つ足したのと、古い文を照らしていた2つの assert を新しい文に合わせただけ。
