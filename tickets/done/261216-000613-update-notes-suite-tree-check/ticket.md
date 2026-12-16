---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験の後に作業ツリーを比べない版の PDH から更新するとき、導入・更新の出力の note で、全体試験が失敗で終わるようになることと、試験が作るファイルを .gitignore に入れることを知らせる（GitHub issue 197）"
created_at: "2026-12-16T00:06:13Z"
started_at: 2026-12-16T00:51:33Z # Do not modify manually
closed_at: 2026-12-16T01:28:45Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験の後の作業ツリーの比較が入る更新を、導入・更新の note で知らせる（GitHub issue 197）

依頼者の依頼は「バグチケは全部進めて」（監督から受け取った）。このチケットは GitHub issue 197 のバグを直す。

## 起きること

GitHub issue 193 の直し（5d09514）から、`scripts/test-all.sh` に PDH の1行（`pdh.suite_entry(` を呼ぶ行）がある製品の全体試験は、本体が終わったときに `tickets/` の外が変わっていると、変わったパスを表示し、成功を記録せずに失敗で終わる。試験の中で gitignore されていないファイルを作る製品は、5d09514 より前の版から PDH を更新すると、更新のあとの最初の全体試験が、試験は通っても失敗で終わる。導入・更新（`install.py`、`pdh-update`）の出力は、この動きの変化も、試験が作るファイルを `.gitignore` に入れることも知らせない。

12/16 に、5d09514 の親の版を入れた使い捨ての製品（試験が gitignore していない `generated.txt` を作る）で再現した。今の版の `install.py --check` と適用の出力には、`.codex/hooks.json` の note のほかに note が出ない。更新の前の全体試験は終了コード 0、更新のあとは `suite-tree-changed: 試験のあいだに tickets/ の外が変わった（'generated.txt'）` を出して終了コード 1 だった。

## 直し方

更新の前に入れてある PDH が全体試験の後に作業ツリーを比べない版で、製品の `scripts/test-all.sh` に PDH の1行があるとき、`install.py` が `note` の1行で知らせる。入れてある版が比べるかは、製品に入れてある `pdh/scripts/pdh.py` の中身で見分ける（`.pdh-install.lock` の `release` を配布元の履歴と比べる形は、lock の commit が配布元の clone に無い製品と、履歴を持たない試験の配布元で使えないため採らない）。`pdh-update` は `note` の行をそのまま報告に写すので、`pdh-update` の手順は変えない。

依頼に付いた決まり（監督から受け取った）: 製品の範囲を広げない。ついでの直しを入れない。見つけたほかのバグはこのチケットで直さず報告に書く。`pdh/`（この repo に入れた写し）はこのチケットで直さない。

## 結果

- `install.py` の `build_plan` は、製品の `scripts/test-all.sh` に PDH の1行があり、製品に入れてある `pdh/scripts/pdh.py` に全体試験の後の比較の印（`suite-tree-changed:`）が無いとき、`note<TAB>scripts/test-all.sh: この版から、…` の1行を出す（`--check` と適用の両方）。適用して commit したあとは出ない。比べる版を入れた製品、初めて入れる製品、PDH の1行が無い製品では出ず、`note` の行は直す前の版と同じ。
- 試験: `tests/test_install_minimal.py` の `test_update_from_before_suite_tree_check_warns_once`・`test_update_from_before_suite_tree_check_without_suite_helper`。ENTRY_RELEASE からの更新の試験の期待値に、この note を足した。チケットの試験 `tests/verify-update.py` は、直す前の版 c347d311 との `note` の行の比較と、更新後に全体試験が実際に失敗で終わることを確かめる。
- 反例の読み手が見つけた制約（行の途中に `pdh.suite_entry(` の文字がある製品も PDH の1行があると見なす。見分け方は直す前の版と同じ）は直さず、`docs/known-limits.md` に1行と見張りの試験 `test_constraint_suite_entry_text_mid_line_counts_as_the_helper_line` を足した。受け入れは完了の承認で依頼者に聞く。

[完了条件](scope.md)
