## 利用場面の試験計画

- [x] AC2: 候補版のチケットの worktree で、`tickets/261207-055855-target-shape-table/tests/test_target_shape.py` を `pdh_coverage.py collect` から（同じ `tests/` の `junit.py` で JUnit にして）回す。`docs/target-shape.md` の「部品」の表を、その版の `skills/pdh/SKILL.md` の流れ図の `PDH-` の名前と `## ` の見出し、`scripts/pdh.py` の `RECORDS`（ast で読む）と `ready`・`ticket_validation` が直接呼ぶ検査の関数（ast で求める）、`checks/*.sh`、`scripts/README.md` の終了コード 10 の行の条件、`scripts/pdh_next.py` の `ROLE` のキーと `ONCE` から試験が求めた部品の一覧と照らす。一覧の部品が表に1行ずつ無いか、満たす AC か場所の欄が空の行があれば失敗。
  basis: 1709adb で pdh_coverage.py collect から回し、test_ac2_parts が通った（部品71行が集計元 53a13ca から求めた一覧と1対1、場所と P か なしがある）。R14 の行を消した写しでは落ちた。
- [x] AC1: 同じ試験で、「pdh の AC」の表を、その版の `product-brief.md` の3〜13行目と照らす。どの行にも P か取らない理由があり、どの P にも3〜13の行番号があり、P の文に `PDH-` の名前・`ROLE` のキー・「部品」の表の「どこにあるか」の欄にバッククォートで書いた名前が入っていないかを確かめる。1つでも欠けるか入っていれば失敗。
  basis: 同じ実行で test_ac1_brief_lines が通った（Brief の3〜13行目のうち空でない11行すべてに P か取らない理由、P の文に禁じた名前なし）。P5 の行番号を空にした写しでは落ちた。
- [x] AC3: 同じ試験で、案と満たす AC のつながりを照らす。案が「残す」「無くす」「まとめる」のどれか、「なし」の行が「無くす」か（AGENTS.md が残すと決めている行を除く）、「無くす」の行の P ごとに挙げた行が「残す」でその P を持つか、「まとめる」の行の先が「残す」の行か、「残す」の行が2つ以上ある P にまとめない理由があるか、P ごとの満たす部品の欄が部品の表と一致し、空なら表の外のものか「無い」が書いてあるか。1つでも外れれば失敗。
  basis: 同じ実行で test_ac3_proposals が通った（残す51・まとめる15・無くす5、無くすとまとめるの先は残すの行、P ごとの満たす部品は部品の表と一致）。無くすの残りで満たす行を空にした写しと、R53 だけから P3 を消した写しでは落ちた。
- [x] AC4: 同じ試験で、「コスト」の表の7つの数を数え直して照らす。今の形は、表に書いた commit（start したときの main の 53a13ca540ba832f9735e71fce57d522ebcd5eb8）で `git show` した SKILL.md と references を同じ規則（frontmatter とコードブロックを除いた「。」）で数え、部品の行を種類ごとに数える。目指す形は「無くす」と「まとめる」の行を除いて数え、SKILL.md の文は「無くす」の節の「。」だけを引き、references は今と同じ数。書いた commit が完全 SHA でないか、start したときの main と違うか、1つでも数がずれれば失敗。
  basis: 同じ実行で test_ac4_costs が通った（53a13ca540ba832f9735e71fce57d522ebcd5eb8 で数え直した7つが表と一致: 8→5、20→15、23→17、7→5、13→9、149→147、114→114）。記録の目指す形を16にした写しでは落ちた。
- [x] AC5: 同じ試験で、「issue」の表を、表を作るときに `gh issue list --state open --limit 100 --json number,title` で取って `tests/open-issues.json` に保存した一覧（取った日時つき）と照らす。一覧の issue が1行ずつあり、当たる行が P の ID か部品の行の ID か「閉じる候補」で、#120・#129・#113・#109・#115・#123・#122 のうち一覧にあるものに「手元の main で済み、push と issue を閉じるのを待つ」があるか。欠けや余り、表に無い ID への参照、保存した一覧と表の取った日時の食い違いがあれば失敗。
  basis: 同じ実行で test_ac5_issues が通った（tests/open-issues.json の25件、2026-12-07T06:18:08Z と表が一致、7つの issue に決まった文言）。#99 の行を消した写しでは落ちた。
- [x] AC6: 同じ試験で、AGENTS.md が残すと決めている部品の行（最初の `## ` より前の節、`ac-check` の行、`check_ac_confirmations`、`ac-read` の行と読み手、`diff-full`、`## diff-review`、`check_evidence`、`unread_product`）の案が「残す」で、「AGENTS.md が残すと決めている」と満たす AC が書かれているか、`## PDH-` の節の案が同じ名前のステップの行の案と同じかを照らす。外れれば失敗。
  basis: 同じ実行で test_ac6_agents_md が通った（AGENTS.md が残すと決めた9行が残すで印と P があり、ステップと ## PDH- の節の案が名前ごとに同じ）。diff-full を無くすにした写しでは落ちた。
- [x] 試験が何かを確かめていることを、`docs/target-shape.md` をわざと壊した写し（部品の行を1つ消す、P の行番号を消す、数を1つ変える、issue の行を1つ消す、AGENTS.md の行を「無くす」にする）を環境変数で試験に渡し、どれでも試験が落ちることで確かめる。壊した写しで通るものがあれば、その照らし方は何も確かめていないので失敗。
  basis: 壊した写し7つ（依頼の5つに、P の当て方の食い違いと、無くすの行の残りで満たす行を空にする2つを足した）を TARGET_SHAPE で渡し、7つとも落ちた。直した文書では6つとも通った（coverage-results.json の mutation-check）。
- [x] AC1〜AC3 の P の当て方: PM が表を読み、「どこにあるか」の行や関数を実物で開いて、満たす AC に挙げた P の文と食い違う行（その部品がしていないことのための P が当ててある、など）が無いかを確かめ、manual の行に書く。食い違う行があれば、直すまで失敗。
  basis: P の表33行と部品の表71行を読み、疑わしい行は集計元 53a13ca の実物を開いて照らした。食い違いは1件（alternatives の読み手 R53 が既存データの移行と外部 API・CLI の契約の戻しにくさを返させるのに P3・P4 が無い）で、implement-3（e5cb05a）で直した。直したあとに食い違う行は見つからなかった（coverage-results.json の pm-p-mapping-review）。
- [x] 通常の試験（リンク）: `tools/check-links.py` が `docs/target-shape.md` のリンクを通す。リンク切れがあれば失敗。
  basis: 1651768 で `python3 tools/check-links.py` を回し、「111 files, all intra-repo links resolve」で 0 で終わった。
- [x] 通常の試験（全体試験）: `scripts/test-all.sh` が通る（全体試験は `pdh.py next` が起こす）。失敗すれば失敗。
  basis: `pdh.py next` が起こした suite-1 で、28be718 の `scripts/test-all.sh` が exit 0（最後の行「test-all: all checks passed」）。AC5 の旧版比較16件は、この環境の ps が -o sid= を受け付けないため SKIP と出た。suite-pass に 28be718 を記録した。
- [x] 仮定: start したときの main（53a13ca）の `tickets/` の外は 5619f58 と同じで、AC を確かめたときの数（SKILL.md の文149、references の文114）がそのまま使える。
  basis: `git diff 5619f58 53a13ca -- . ':(exclude)tickets'` の差分は0行（12/07 start の直後に確かめた）。
- [x] 仮定: `gh issue list --state open --limit 100 --json number,title` が、番号と題の JSON を返し、開いている issue が100件より少ない。
  basis: 12/07 start の直後に実行し、25件、キーは number と title だった（読むだけ。GitHub には書いていない）。
