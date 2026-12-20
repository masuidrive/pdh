## 利用場面の試験計画

- [x] AC1: 使い捨ての製品の repo（試験が作る一時の git repo に PDH を入れたもの）で、AC と AC ごとの ac-check の行を commit した合意の前のチケットに `pdh.py next`（引数なし）を打つ。読み手が起きず（workers.json に ac-read が無い）、1行目が人の合意の番でなく、`needs:` に `--alternatives` のコマンドと `alternatives` の行の形が出ることを照らす。DB や外部の契約に触れない AC でも同じ。`alternatives` の行を足して commit すると、次の `next` が ac-read の読み手を起こす。ac-read が起きたら失敗
  basis: test_agreement_gets_one_reader_and_then_waits_for_the_human が 4e1c0a7a で通った（collect）。直す前の 26234411 では落ちた（test-ticket-local.sh）
- [x] AC2: 同じ repo で `pdh.py next --alternatives <依頼のファイル>` を偽の読み手（試験の偽の codex か claude）で起こし、出力のディレクトリの `prompt.md` に依頼の原文、Brief、AC、`pdh-prose.txt` が挙げる known-limits のファイルの名前、4つの問い（根本の原因、同じ原因の issue と known-limits の行・gh で読んでよい・読めなければ読めなかったと書く、広さの違う案、効き目と変更コスト）があることを照らす。known-limits の全文が入っていたら失敗
  basis: 同じ試験で prompt.md の中身を照らし通った。Brief が無いときは test_next_points_to_brief_rules_without_starting_the_reader で読み手を起こさないことを確かめた（反例 review-1）
- [x] AC3: 偽の alternatives の読み手が2回続けて 0 以外で終わったあとの `pdh.py status` の1行目が waiting=human で、missing に alternatives の worker が出ることを照らす。PM と別の engine の CLI が無い PATH で `next --alternatives` を打つと、出力に `.pdh-config.json` で alternatives を PM の engine にする設定が出ることを照らす
  basis: test_alternatives_failure_points_to_the_pm_engine_then_asks_for_a_working_environment が通った。行を書いたあとは agent の番に戻ることも同じ試験で確かめた（review-2 の指摘2）
- [x] AC4: 変更のあとの pdh.py で合意し、合意の版に alternatives の行が無いチケットで、全体試験の前の検査（`next`）と `ready` が止まり「後から足すには再合意が要る」を返すことを照らす。ba4ef14e の pdh.py で合意したチケット（印の定数が無い版）は、同じ記録で止まらないことを照らす
  basis: test_alternatives_record_is_required_in_the_agreement_that_had_the_rule が印のある版と無い版の両方で通った
- [x] AC5: 合意の番の `pdh.py status` と `next` の `needs:` と人の番の文に、案を1つの問いに並べること（1番は書いた AC）、違う広さなら書き直して新しい問い、作らないなら `./ticket.sh cancel`、issue の直し方を出典つきの案の1つとして示すこと、前の問いの答えは決まった向き、が出ることを照らす。再合意の案内も同じ扱いになることを照らす
  basis: test_agreement_gets_one_reader_and_then_waits_for_the_human が next の needs: と status の next: の両方で案の並べ方の文を照らし通った。再合意の案内は既存の REAGREEMENT_GUIDANCE の試験が通った
- [x] AC6: ac-read の行を書く番の `needs:` に、同じ原因の場面を広い案に入れることと、同じ原因でない場面は今までどおり依頼者に聞かないことが出ることを照らす
  basis: 同じ試験の assert_ac_read_needs で ac-read の番の needs: を照らし通った
- [x] AC7: SKILL.md の PDH-agree-scope、scripts/README.md、USAGE.md を読み、上の振る舞いと食い違う文が無いこと、AGENTS.md と SKILL.md の消さない3つ（流れ図と各ステップの4項目、ac-check の工程、ac-read と diff-review の2か所）が main ba4ef14e から変わっていないことを `git diff` で照らす
  basis: observe docs-review（4e1c0a7a）。AGENTS.md の差分なし、SKILL.md の差分は PDH-agree-scope の追記と成果物の名前だけ
- [x] AC8: 閉じる版で `bash scripts/test-all.sh` を手元の macOS で回し、終了値0を見る（next が起こす全体試験）
  basis: next が起こした suite-2（73d7bfb6）が終了値0、test-all: all checks passed
- [x] 仮定: 試験の偽の CLI（tests/gate の fake の claude・codex）で alternatives の読み手を起こし、`prompt.md` を読める。実装の前に既存の試験で alternatives を起こすものを探して確かめる
  basis: tests/gate の偽の codex で alternatives-1 を起こし prompt.md を読めた（test_agreement_gets_one_reader_and_then_waits_for_the_human）
