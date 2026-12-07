## 利用場面の試験計画

- [x] 決まりの文（AC1）。PM が Brief を作るときに読む配布元の `skills/pdh/references/brief.md` を、候補の commit で開き、9行が「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。」、10行が「許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く。」と1字ずつ一致し、「許せる費用」「数字で書く」がファイルに無いことを確かめる。照合する別の事実は、初回合意（3018a16）から候補までの `git diff --stat` で、チケットの記録の外で変わったファイルが `skills/pdh/references/brief.md` と `tests/gate/test_pdh_status.py` の2つだけで、brief.md の差分が9・10行の `-` 2行と `+` 2行だけであること。ルートの `product-brief.md`・`skills/pdh/SKILL.md`・写しの `pdh/` が差分に出る、brief.md のほかの行が変わる、古い文が残る、のどれかなら失敗
  basis: 18d9522（製品は 28ce417 と同じ）でチケット試験 `test_ac1_rules_have_the_chosen_sentences_and_nothing_else_changes` が collect で PASS。9・10行が選んだ2文と一致、古い語は無く、ほかの行は初回合意と同じ、差分は brief.md と試験の2ファイルで、brief.md は4行（-2、+2）だけ
- [x] 決まりの文を見張る試験（AC1 と通常の試験）。`tools/test-shared-gate.sh` が回す `tests/gate/test_pdh_status.py` の `test_skill_points_to_brief_rules_and_the_reagreement_instructions` が、候補では通り、候補の試験のまま brief.md の2文だけを古い文に戻した使い捨ての写しでは落ちることを確かめる。古い文に戻しても通る（試験が新しい文を見ていない）、または候補で落ちれば失敗
  basis: チケット試験 `test_skill_test_passes_on_the_candidate_and_fails_with_the_old_sentences` が collect で PASS。候補の写しで SkillTest の1件が通り、brief.md の2文だけ古い文に戻した写しでは落ちた
- [x] 新しく PDH を入れる製品（AC2）。利用者は、自分の製品の repo の既定のブランチで `product-brief.md` だけを commit した、PDH の入っていない状態から始め、候補の commit の配布元の clone で `python3 <配布元>/install.py --target <製品>` を実行する（チケットの `tmp/` の下の使い捨ての場所。codex を PATH から外し、OPENAI_API_KEY を外す）。`pdh/skills/pdh/references/brief.md`、`.claude/skills/pdh/references/brief.md`、`.agents/skills/pdh/references/brief.md` の9・10行が新しい2文で、「許せる費用」「数字で書く」が無く、3つが配布元の brief.md と同じバイト列であることを確かめ、commit したあとの `--check` が「PDH already up to date」だけを返すことを確かめる。古い文が1つでも残る、リンクから読めない、`--check` が変更の予定を出す、のどれかなら失敗
  basis: チケット試験 `test_ac2_fresh_install_reads_only_the_new_sentences` が collect で PASS（codex を PATH から外し OPENAI_API_KEY を外した。config.toml は変わらず）。3か所とも9・10行が新しい2文で配布元と同じバイト列、古い語は無く、commit 後の --check は最新だけ
- [x] 前の版から入れ替える製品（AC2）。上と同じ始め方の製品に、main 660cf4c の配布元の clone で PDH を入れて commit し（このとき brief.md は古い2文を持つことを確かめる）、候補の commit の配布元の clone で `install.py --target <製品> --check` を実行して `update	pdh/skills/pdh/references/brief.md` が出ることを見てから、`install.py --target <製品>` で入れ替える。入れ替えのあと、上の行と同じ3つの場所が新しい2文だけを持ち、commit したあとの `--check` が「PDH already up to date」だけを返すことを確かめる。入れ替えの予定に brief.md が出ない、入れ替えたあとも古い文が残る、2回目の `--check` が変更の予定を出す、のどれかなら失敗
  basis: チケット試験 `test_ac2_update_from_the_agreed_main_reads_only_the_new_sentences` が collect で PASS。660cf4c を入れた製品は3か所とも古い2文、候補の --check に brief.md の update が出て、入れ替えのあとは新しい2文だけ、commit 後の --check は最新だけ
- [x] 導入の既存試験。`tests/test_install_minimal.py` の `test_fresh_install_ships_the_brief_guide`・`test_update_adds_the_brief_guide_once` が、試験を変えずに候補で通ることを確かめる（導入した brief.md を配布元の brief.md と同じバイト列かで比べるので、文を変えても通るはず）。落ちれば失敗。全体試験（`bash scripts/test-all.sh`）は、PDH-check-readiness で `pdh.py next` が候補の版で回し、`suite-pass` に残す
  basis: 18d9522 で2つの試験を collect で回し、どちらも PASS（試験のファイルは初回合意から変えていない）

## 実装が依存する仮定

- [x] `tools/test-shared-gate.sh` は候補の `skills/` を使い捨ての製品の `pdh/` に写し、`tests/gate/test_pdh_status.py` はその `pdh/skills/pdh/references/brief.md` を読む（この repo の写しの `pdh/` は読まない）。`ac-check` でスクリプトを読んで確かめた。上の2行目の、古い文に戻した写しで試験が落ちることで、実際に候補の brief.md を読んでいることを確かめる
  basis: 候補で回した SkillTest は、候補の写しの `pdh/skills/pdh/references/brief.md`（新しい2文）で通り、その写しの brief.md だけを古い文に戻すと落ちた（2行目の basis）。試験は写しの brief.md を読み、この repo の `pdh/` は読んでいない
