## 利用場面の試験計画

- [x] AC1（導入）: ticket の `tmp/` に作る使い捨ての製品（`git init` し、`product-brief.md` と、ヘルパーの1行が無い実行権限つきの `scripts/test-all.sh` を commit した状態）から始め、候補版を clone した配布元の `install.py` を、codex を PATH から外し `env -u OPENAI_API_KEY` で回して導入する。照合する事実: その出力に `note` とタブで始まる行があり、製品の `.claude/skills/pdh-update/SKILL.md` と `.agents/skills/pdh-update/SKILL.md` が開けて、候補版の `skills/pdh-update/SKILL.md` と同じバイト列で、その報告の文が、配布元の版・変わった入口・未確認の利用場面に加えて、どの回の実行が出した `note` で始まる行も、行の全体を言い換えずに、同じ行は1回ずつ記すよう求めている。失敗と見るもの: リンクが開けない、報告の文にその求めが無い、本文のほかの文が branch を切った main（f21c3cb）の版から変わっている
  basis: 5ef786c の `test_fresh_install_ships_the_skill_that_asks_for_note_lines` が PASS（evidence.md の C1）
- [x] AC1（更新）: 同じ形の別の使い捨ての製品に、branch を切った main（f21c3cb）の `install.py` で導入して commit したあと、候補版の `install.py` で `--check`、適用、`--check` の順に回す。照合する事実: 1回目の `--check` に `update` とタブと `pdh/skills/pdh-update/SKILL.md` の行が出て、適用後の製品の `SKILL.md` が候補版と同じバイト列になり、commit 後の再検査は `PDH already up to date` で、3回とも `note` の行が出る。失敗と見るもの: `SKILL.md` が更新されない、再検査に変更予定が残る
  basis: 5ef786c の `test_update_from_the_previous_version_replaces_the_skill` が PASS
- [x] AC2: 候補版の `INSTALL.md` の、冒頭の導入・更新のコマンドの code block の閉じのすぐ後の段落を読む。照合する事実: その段落に、`install.py` が出す `note` で始まる行は製品の人への案内であることと、agent が更新したときは、どの回の実行で出た行も、行の全体を言い換えずに報告に写すことが書かれていて、main（f21c3cb）との差分が `INSTALL.md` ではこの段落だけ。既存の `tests/test_report_prompt.py`、`tests/test_install_minimal.py` の `SUITE_HEADER` の照合、`tools/check-links.py` が通る。失敗と見るもの: 文が別の段落にある、ほかの段落が変わる
  basis: 5ef786c の `test_install_md_paragraph_right_after_the_commands`、`test_link_checker_passes`、`tests.test_report_prompt` が PASS（evidence.md の C2）。`SUITE_HEADER` の照合は全体試験で確かめる
- [-] 通常の試験: `next` が起こす `scripts/test-all.sh` が候補版で通る
  basis: この checklist では確かめない。全体試験は `next` が候補版で起こし、通った版を `suite-pass` に記録する（PDH-check-readiness）
- [x] 未確認の仮定: agent が新しい文に従って `note` の行を報告に写すかは確かめない。AC は agent に渡す文までで、合意の依頼 Q1（会話の Q530）に保証しないと書いた。実際の agent に更新させる試しはしない
  basis: 確かめないことを evidence.md と完了承認の依頼に書く
