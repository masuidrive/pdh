- [x] AC 1: 候補版の `skills/pdh/SKILL.md` の「記録と文面の言葉」の呼び名の項を読み、製品の文書にある呼び名を使うこと、利用者に確かめるのは製品の文書に無く本人にしか決められない呼び名のときだけであること、残すとした4つの決まり（ふつうの呼び名・造語を新しく作らない（endpoint・version の例を含む）・外来語と識別子・見つけた造語を直す）があることを照合する。旧文「新しい呼び名が要るときは先に利用者に確かめ」が候補版の SKILL.md のどこにも無いことを `git grep` で別に確かめる。旧文が残る、例が消える、聞く場面が「文書に無い」だけの条件で広がっていれば失敗
  basis: 候補版 79ebad20 以降の木でチケットの試験 C1 ok、初回合意の版 b17ef01c と共通の祖先 6747ba4d の木では C1 NG（古い文が残る）。git grep で旧文は skills/ に無い（写しの pdh/ は AC 4 で変えない）。endpoint・version の例は残る
- [x] AC 2・5: 候補版で `tests/gate/test_pdh_status.py` の `test_skill_records_choices_when_the_rules_determine_the_answer` を、`tools/test-shared-gate.sh` と同じく一番上の `skills/` を写した使い捨ての repo で回す（repo のルートで直に回すと写しの `pdh/` を読むので使わない）。照合する別の事実として、項の文面を読み、書くのが AC の扱いが変わる選択と前の返事をもとにした選択だけであること、材料の並び・聞かずに選ぶ・聞く場面の文が main 206b6863 と同じであることを確かめる。初回合意の版の SKILL.md で回すと新しい文面の検査で落ちることも見る（試験が新しい文面を調べている証拠）。落ちない、または材料の並びが変わっていれば失敗
  basis: チケットの試験 C2 ok（skills を使い捨ての repo の pdh/ に写して test_skill_records_choices_when_the_rules_determine_the_answer が通る）、b17ef01c・6747ba4d の木では C2 NG。worker implement-1 と差分の読み手 review-2 が、変える前の SKILL.md で同じ試験が落ちることを見た
- [x] AC 3: `git diff main...HEAD -- skills/pdh/SKILL.md` の hunk が 148 行と 155 行の2つの項の中だけにあり、足した文に利用者に聞く場面（「確かめ」「聞く」）が増えていないことを照合する。issue 251 の変更を取り込んだあとの main と比べる。ほかの行に差分があれば失敗
  basis: チケットの試験 C3 ok: 共通の祖先 6747ba4d からの SKILL.md の変わった行は148行と155行の2行、足した行の「確かめ」1・「聞」3 は消した行と同じ
- [x] AC 4: `git diff --stat main...HEAD -- . ':!tickets'` が `skills/pdh/SKILL.md`・`tests/gate/test_pdh_status.py`・`docs/known-limits.md` だけで、known-limits の差分が PM が聞かずに選んだことの行の回避の欄の中だけであることを照合する。`scripts/`・`checks/`・`USAGE.md`・`pdh/` に差分があれば失敗
  basis: チケットの試験 C4 ok: tickets の外は SKILL.md・test_pdh_status.py・known-limits.md の3つ、known-limits は68行の回避の欄だけ
- [x] AC 5: 候補版の SKILL.md の文字数（Python の `len`）が `test_skill_describes_parallel_readers_and_suite` の上限以下で、その上限の数が main と同じであることを照合する。issue 251 の取り込みのあとも空きが足りなければ、実装を止めて監督に聞く
  basis: チケットの試験 C5 ok: SKILL.md は 8,624 文字、上限は候補版も main も 8642
- [x] AC 6: 閉じる版で `next` が起こす全体試験（`bash scripts/test-all.sh`）の終了値が0であることを `suite-pass` で確かめる
  basis: suite-1 が 195f5616 で終了値0（test-all: all checks passed）、suite-pass に記録
- [x] 仮定: issue 251 のチケットの squash が main に入り、SKILL.md の上限 8,642 は下がらず、2つの文の書き換えに足りる空きができる。実装の worker を起こす前に、取り込んだあとの SKILL.md の長さと上限を測る
  basis: issue 251 の squash 7fbac3a5 が main に入り、取り込んだ 08a792ca で SKILL.md 8,565 文字・上限 8,642 を測った（progress.md）
