## 利用場面の試験計画

- [x] チケットの worktree（features/261210-080631-gate-keeps-representatives、main の雛形の直しを取り込んだ版）で、`gate-times.tsv` の `target` が `yes` の 63 件を1件ずつ読み、扱い（残す・一部を残す・移す・軽い試験に置き換える）を `gate-moves.tsv` に1件1行で書く。照合する事実は `gate-times.tsv` の 63 件の名前で、`gate-moves.tsv` の試験名の集合と過不足なく一致すること。1件でも欠けるか、63 件の外の名前があれば失敗
  basis: 7b323a08（main 02f9eab と反例の直しを含む版）の gate-moves.tsv の test の行 63 件の試験名の集合は gate-times.tsv の yes と一致した（evidence.md の1行目、coverage の gate-moves-ast）
- [x] 外す場面ごとに、候補版の scripts の写し（`tests/gate-junit.sh` と同じ配置で作る使い捨ての root）に誤りを1つ入れ、外した場面（チケットの `tests/` に移した試験）と、`tests/gate` に残る試験のうち見当を付けたものを回す。照合する事実は、誤りを入れる前の同じ写しで両方が通ること（ここで落ちたら中止する）と、誤りを入れたあとに外した場面が落ちること。外した場面が落ちない誤りは、その場面を確かめる誤りとして数えない。残る試験が1件も落ちなければ、その場面は外さず「残す理由」に回す
  basis: 97 場面の行はどれも誤りの前が passed で、誤りで外した場面と残る試験の両方が落ちた記録がある。PM が 7b323a08 の写しで4組（反例の誤りを含む）を取り直して同じ結果を見た（evidence.md の2行目、coverage の gate-moves-mutations）。反例の読み手が示した、前の場面の状態から続く場面の落としは implement-2 で戻した
- [x] 「制約: 」の試験（名前が `test_constraint` で始まるか説明が「制約: 」で始まる）と `docs/known-limits.md` が名前で指す試験の7件が、候補版の `tests/gate` に同じ名前で残ることを、ast で関数名を数えて確かめる。1件でも消えていれば失敗
  basis: ast で数えて 7 件とも 7b323a08 の tests/gate に同じ名前で残っていた（coverage の gate-moves-ast）
- [x] `target` が `no` の 247 件の関数の本体が、分かれ目の版と候補版で同じことを、ast で関数ごとに本体を取り出して比べて確かめる。違いがあってよいのは、6 つ目の AC で変える文を照合する文字列だけ
  basis: 分かれ目の版 02f9eab と 7b323a08 で 247 件の関数の ast は全部同じだった（main が足した 14 件も同じ）。照合する文字列を変えた試験は yes の1件だけ（coverage の gate-moves-ast）
- [x] 候補版で `./pdh/scripts/test-ticket-local.sh` を打ち、チケットの `tests/` の試験（外した場面）が全部通ることを確かめる。照合する事実は、JUnit の件数が `gate-moves.tsv` に書いた外した場面の数以上であること。`bash scripts/test-all.sh` の出力（unittest の discover の対象）にチケットの試験の名前が出ないこと
  basis: 7b323a08 で tests/test-ticket-local.sh を pdh_coverage collect で回し、97 件が通った（外した場面は 97）。tools/test-all.sh の discover は -s tests だけで tickets/ を読まない（coverage の suite-skips-ticket-tests）
- [x] 候補版と `git merge-base` の版で `bash tools/test-shared-gate.sh` を同じ機械で同時に起こし、それぞれの経過時間と `Ran N tests` の件数を evidence に書く。分かれ目の版は 310 件（雛形の直しの版で全部通る）であること。候補版の時間が分かれ目の版の 70% を超えたら、実装を止めて依頼者に戻す
  basis: 分かれ目の版 e162a04 は 310 件 2,052 秒 OK、候補版 59a3485 は 307 件 1,666 秒 OK で 81.2%。70% を超えたので止めて Q4 で依頼者に戻し、Q4=1（会話の Q763=1）でこのまま進めることになった。main を取り込んだ最後の版でも測り直し、分かれ目の版 02f9eab は 324 件 1,162 秒 OK、7b323a08 は 321 件 934 秒 OK で 80.4%
- [x] 証拠の番の `pdh.py next` の出力（Fixture で証拠の番に着いたチケット）に、SKILL.md 93〜94 行の2つの文と、ticket test を置く所が出て、「close 後も守る振る舞いは製品の通常スイートに置く」が出ないことを確かめる。差分の読み手の指摘を直す番の `needs:` に、今の「直す前の版で落ちて直したあとの版で通る試験を足す」のあとに同じ文が出ること。実装の worker を新しく起こしたときの `prompt.md` の先頭に同じ文が出ること（Fixture か使い捨ての repo で起こし、prompt.md を読む）
  basis: 7b323a08 で test_pdh_status.NextTest.test_next_and_new_implementer_give_the_test_placement_guidance が通った（3か所を subTest で照合する。worker の結果では、変える前の文に戻した写しで落ちた）
- [x] 仮定: 63 件の試験の場面は、tests/gate の Fixture を import するチケットの試験に移しても、同じ結果で回る（前のチケット 261207-120844 の test_needs_before_reader.py で動いた形）。最初に移す1件で、移す前と同じ誤りで落ちることを確かめてから、残りを移す
  basis: 移した 97 件は誤りの前に通り、誤りで落ちた（gate-moves.tsv）。PM が取り直した2行でも、移した試験は tests/gate の元の試験と同じ誤りで落ちた
- [x] 仮定: 全体試験（`bash scripts/test-all.sh`）は、雛形の直し（チケット 261210-075534-gate-fixtures-pre-close-line）が main に入り、それを取り込むまで落ちる。全体試験と時間の比較は取り込んだあとに回す
  basis: main e162a04（雛形の直しの入れ替え）を 59a3485 で取り込んでから、時間の比較と証拠を取った。分かれ目の版 e162a04 の tests/gate は 310 件全部通った。全体試験は next が回す
