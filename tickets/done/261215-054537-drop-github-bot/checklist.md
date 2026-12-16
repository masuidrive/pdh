## 利用場面の試験計画

- [x] チケットの試験 `tests/test-ticket-local.sh`（使い捨ての製品。main 66c5d88e の PDH を `install.py` で入れて commit した状態を引き継ぐ）: 製品のファイルとして `.github/coding-bot/run-action.sh` と `.github/workflows/coding-bot.yml` を置いて commit し、試験する版の `install.py` で更新する。`codex` を PATH から外し `OPENAI_API_KEY` を外して回す（PATH に codex があれば始めずに止まる）。照合する事実は、`find pdh/github-bot pdh/tools pdh/tests/scripts -type f` に bot のファイルが0件、`.github/` の2つの sha256 が更新の前と同じ、commit 後の `install.py --check` が `PDH already up to date` を出すこと。bot のファイルが1つでも残るか、`.github/` が変わるか、2回目に差分が出れば失敗
  basis: チケットの試験が ceabc22c で `ok: 54 files removed, product .github preserved, PDH already up to date`、終了値0（evidence.md の使い捨ての製品の行、coverage の ticket-test-update）
- [x] 承認の `pr-merge`: `tests/gate/test_pdh_status.py` の `test_approval_line_without_a_revision_does_not_lead_to_close` を、`approval` の行が `pr-merge` のとき `missing:` に «完全な commit SHA であること（今の値: pr-merge）» が出て、`next: ./ticket.sh close` と «完了承認は `pr-merge` と記録されている» の `note:` が出ない形に書き換え、`bash tools/test-shared-gate.sh` で通す。照合する事実は、`scripts/pdh_status.py` だけを main 66c5d88e に戻した写しで同じ試験が落ちること。書き換えた試験が直す前の版でも通れば失敗
  basis: 書き換えた試験がこの版で OK、`scripts/pdh_status.py` だけを 66c5d88e に戻した写しで FAIL（evidence.md の2行目、coverage の approval-pr-merge）
- [x] relabel: `tests/test_relabel.py` で `- 完了承認` の行の2つ目の欄 `PR の Merge で受ける` が `approval` の行でそのまま残ることを確かめ、`scripts/pdh_relabel.py` を main 66c5d88e に戻すと落ちることを見る。ほかの印の書き換えの期待が1つでも変われば失敗
  basis: この版で OK、`scripts/pdh_relabel.py` だけ戻した写しで FAIL。ほかの印の期待は変わっていない（evidence.md の3行目、coverage の relabel-keeps-field）
- [x] Stop hook: `tests/test_stop_hook.py` の `PDH_STOP_HOOK` の場面を置き換え、`PDH_STOP_HOOK=off` を渡しても人の番（`asked` なし）で «人に聞くことを» を含む文、agent の番で `PDH-implement` を含む文、worker 待ちで `waiting=worker` を含む文で止めることを確かめる。照合する事実は、`scripts/pdh-stop-hook.py` だけを main 66c5d88e に戻した写しで、その場面が落ちること。`tests/test_entry_migration.py` の要約のあとの hook の場面は、`PDH_STOP_HOOK` を渡さない形で今の期待のまま通ること
  basis: 新しい場面がこの版で OK、`scripts/pdh-stop-hook.py` だけ戻した写しで3つの subTest が FAIL。要約のあとの hook の試験は期待が同じで通る（evidence.md の4行目、coverage の stop-hook-ignores-switch）
- [x] 全体試験の本体 `bash tools/test-all.sh` の出力に `spawn_worker_wait_test.sh` の `ok:` の行が6つ出ること、その試験の `check` を1つわざと落とした写しで `tools/test-all.sh` が0以外で終わること。`test-all: all checks passed` が出ても `ok:` が6つ無ければ失敗
  basis: `tools/test-all.sh` の出力に `ok:` が6行。check を1つ変えた写しで `tools/test-distributed-scripts.sh` が終了値1、`tools/test-all.sh` は `set -e` で止まる（evidence.md の spawn_worker_wait の行、coverage の wait-test-runs）
- [x] `tests/gate/test_pdh_ticket.py` の別の枝の worktree の場面が、`approval` の行に完全な commit SHA を書いて `close --no-merge` まで通り、`tickets/done/<名前>/suite-pass` があり、ベースの HEAD が変わらないこと（`bash tools/test-shared-gate.sh`）
  basis: gate の配置でこの版で OK（evidence.md の別の枝の worktree の行、coverage の branch-worktree-close）
- [x] 文書と参照: 閉じる版で scope の2つの `git grep`（パターンと `-w bot`）と `git grep -n PDH_STOP_HOOK` を回し、出る行が scope の許す行だけであることを1行ずつ見る。`git ls-files` の AC の pathspec が何も出さないこと。`INSTALL.md` の新しい節を開き、scope の (1)〜(4) と、(2)(3) が main 66c5d88e の `github-bot/.github/` の下の35件をすべて覆うことを照らす。`skills/pdh-update/SKILL.md`・`skills/pdh/SKILL.md`・`scripts/README.md` の «人の番»・known-limits の新しい行を開いて、scope の文と照らす。許していない行が1つでも出るか、書くべき文が無ければ失敗
  basis: 3つの grep の出る行が scope の許す行だけ。`git ls-files` の pathspec は0行。INSTALL.md の節の (1)〜(4) と、(2)(3) が37件をすべて覆うこと、pdh-update・SKILL.md・«人の番»・known-limits の文を読んで照らした（evidence.md の1・5〜11行目）
- [x] 変えないもの: `git diff <初回合意の SHA>..HEAD --stat -- .ticket-config.yaml ticket.sh integration pdh product-brief.md PRINCIPLES.md` が空であること
  basis: `git diff --stat d369a897..HEAD` の対象6つが空（evidence.md の変えないものの行）
- [x] 全体: `bash scripts/test-all.sh`、`python3 tools/check-links.py`、`bash pdh/checks/closed-with-acceptance.sh`（repo のルート）がどれも終了値0
  basis: `tools/test-all.sh` が all checks passed で0、`check-links.py` と `pdh/checks/closed-with-acceptance.sh` が0。`scripts/test-all.sh` は `next` の全体試験で記録する（evidence.md の最後の行）
- [x] 仮定: 製品の `pdh/` の下の古いファイルは、配布物から消えると `install.py` が消す（`install.py` の 489行。合意の前の ac-check の下見で、54件が消え、空のディレクトリだけが残った）。実装の版で同じ結果になることを、最初のチケットの試験で確かめる
  basis: 実装の版でもチケットの試験で54件が消えた（1つ目の項目と同じ試験）
