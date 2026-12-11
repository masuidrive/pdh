---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "tests/gate に積んだ AC の再現と形の総当たりを、時間のかかる上位から代表だけ残してチケットの tests/ に移し、試験を足すよう言う PDH の文を SKILL.md の分け方にそろえる（GitHub issue 200）"
created_at: "2026-12-10T08:06:31Z"
started_at: 2026-12-10T10:00:43Z # Do not modify manually
closed_at: 2026-12-11T00:19:30Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# tests/gate の試験を代表だけにし、新しいチケットが同じ置き方で積まないようにする（GitHub issue 200）

[完了条件](scope.md)

## 解決したいこと

PM と実装の worker が、AC を確かめる試験を、全体試験に入る `tests/gate` に足し続けている。形の総当たり（同じ振る舞いを subTest で何通りも作り直す試験）や issue の場面の再現もそこに入る。そのため全体試験の件数と時間が、チケットを閉じるたびに増える。全体試験はどのチケットも close の前に回すので、1回が長くなるほどすべてのチケットの完了が遅れる（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。

- `tests/gate` の試験の数: 12/02 に 60 件、12/07 に約 178 件、12/10 に 310 件（main の各 commit で `def test_` を数えた）。
- 全体試験の時間: 12/07 に約 12 分、12/09 に約 27 分（1本だけで回したとき）。4本を並行して回すと 47〜55 分かかった回がある（issue の本文）。
- 決まりは2つに分けている。`skills/pdh/SKILL.md` 93〜94 行: application test は「既存試験で拾える違反なら追加0件」「代表例を一つ足す」「遅い試験の常設前に時間を測り、軽い試験で拾えない失敗を示す」。ticket test は「今回の AC や反例の実機操作・計測・故障再現」に使い、チケットの `tests/` に置く。USAGE.md 124・132 行も同じ。

## 今のコードと記録で分かったこと（main e3eee12）

- `tests/gate` の 310 件を1件ずつ測った表を `gate-times.tsv` に置いた。測り方は2通りで、`measured` の欄に書いた。
  - `a`: main 27225a5 の写しで `tests/gate` の全件を1本の unittest で回し、1件ずつの経過時間を取った。別の全体試験と同時に走っていたので、絶対の時間は長めに出ている。この版では 45 件（試験の関数で 26 件）が雛形の設定の誤り（GitHub issue 194 と 195 を合わせた版。別のチケット 261210-075534-gate-fixtures-pre-close-line で直す）で落ちていて、その 26 件の時間は正しくない。
  - `b`: 落ちていた 26 件だけ、別のチケットの AC2 と同じ3か所の雛形に `pre_close_command` の行を足した写しで、1件ずつ別の process で回して測った（機械の load average は 9〜12）。26 件とも通った。
  - 合計約 2,502 秒。10 秒以上が 63 件で 1,635 秒（65%）、20 秒以上が 29 件で 1,164 秒（47%）。`test_pdh_status.py` の試験が大半を占める。
- 上位は、全体試験の worker を実際に走らせる試験（`test_suite_worker_matches_direct_launch_*` など、95〜125 秒）と、依頼と返事の場面を subTest で何通りも作り直す試験（`RequestTest`、40〜116 秒）。たとえば `test_approval_answer_returns_to_the_human_after_other_edits` は 8 通りの場面ごとに `setUp` からチケットを作り直す。
- 試験を足すように言う PDH の文は3か所ある。`scripts/pdh_status.py` の `coverage_forms`（証拠の番と確認の番の `needs:`）は「close 後も守る振る舞いは製品の通常スイートに置く」とだけ言い、SKILL.md の「代表例を一つ」「既存試験で拾えるなら0件」「遅い試験は測る」を言わない。PDH の AC はどれも close 後も PDH が守る振る舞いなので、この文だけを読むと AC の試験はすべて通常の試験に入る。差分の読み手の指摘を直す番の `needs:` は「直す前の版で落ちて直したあとの版で通る試験を足す」と言い、置き場所を言わない。実装の worker の指示（`scripts/pdh_worker.py` の `INSTRUCTIONS["implement"]`）は implementation.md に従えと言うだけで、implementation.md は置き場所を SKILL.md の「試す」に任せている。
- 閉じたチケットの記録でも、AC と反例の再現を `tests/gate` に置いている。GitHub issue 194 のチケット（tickets/done/261209-150417-close-command-not-pdh）は、AC の再現（設定の3通り×status と next）と、反例の読み手の指摘の再現（後回しの証拠×3通り）を `tests/gate/test_pdh_status.py` に足した。閉じた 57 件のチケットの `coverage.tsv` の auto の行が指す試験は、大半が `tests/gate` のもの（NextTest 177 行、StatusTest 74 行、GateTest 56 行）。
- 全体試験の時間は、同時に走る試験の数で揺れる。12/10 に、`tests/gate` の4件を1本だけで回したときと、4本同時に回したときを比べた。4本同時のとき、経過時間は 1.2〜1.5 倍、子 process の CPU 時間も 1.4〜1.6 倍になった（このチケットの progress.md の ac-check）。時間の数字で、試験が増えたかを毎回同じに見分けることはできない。

## 範囲

- 依頼者が 12/10 に Q741=1 で起票を決め、続けて「着手して」と言った。直す向きは issue の「直す方向」（監督が依頼者の決めた向きとして渡したもの）: `tests/gate` は close したあとも守る約束ごとに代表の試験だけを残し、形の総当たりや issue の再現はチケットの `tests/` に移す。消す試験が守っていた振る舞いを1件ずつ確かめ、対応表を evidence に残す。新しいチケットが同じ置き方で積まないよう、守らせ方を AC で決める。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- `skills/pdh/SKILL.md`・`USAGE.md`・`skills/pdh/references/implementation.md` の決まり、Brief、PRINCIPLES.md、AGENTS.md は変えない。「制約: 」の試験を通常の試験に置く決まり（implementation.md）も変えない。

## 結果

- tests/gate の 10 秒以上の試験 63 件を、残す 36・一部を残す 20・移す 6・軽い試験に置き換える 1 にした（`gate-moves.tsv`）。外した 97 場面はこのチケットの `tests/moved_test_pdh_status.py` に移した。どの場面も、誤りを入れると外した場面と tests/gate に残る試験の両方が落ちることを確かめてから外した。残りの 247 件の中身と見張り 7 件は変えていない。
- tests/gate の時間は分かれ目の版の約 80%（最後の版 7b323a08 と main 02f9eab を同時に回して 934 秒と 1,162 秒）。目安の 70% には届かず、依頼者が Q4 でこのまま進めると決めた。残した試験を速くすることは別の issue（監督が起票）。
- PDH が試験を足すように言う3か所（証拠の番の next、差分の読み手の指摘を直す番、新しい実装の worker の prompt.md）に、SKILL.md 93〜94 行の2文と ticket test の置き場所が出るようにした（`scripts/pdh_worker.py` の `TEST_GUIDANCE`）。
- 反例の読み手が、場面を分けたときに消えた「前の状態を引き継ぐ場面」を見つけ、tests/gate とチケットの tests/ に戻した。
- 完了の承認: Q6=1（会話の Q765=1）、候補版 0224aeeb。
