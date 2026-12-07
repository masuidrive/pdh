---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "GitHub の bot が出す警告と push を断る文に first-agreement の語を残し、command not found を出さない（GitHub issue 133）"
created_at: "2026-12-07T11:30:11Z"
started_at: 2026-12-07T11:40:03Z # Do not modify manually
closed_at: 2026-12-07T12:30:00Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# GitHub の bot の警告と push を断る文から `first-agreement` の語が抜け、`command not found` が出る

[完了条件](scope.md)

## 解決したいこと（GitHub #133）

GitHub の bot（`github-bot/`）の試験を回すと、試験は通るのに出力に `first-agreement: command not found` の行が2回出る。bot が「完了条件（`scope.md`）をこの run より前に push しないまま `first-agreement` を記録したチケット」を見つけて出す警告の文からも、`first-agreement` の語が抜ける。

- 全体試験の出力を読む人が、通っているのにエラーの行を見て原因を探す。
- 警告を読む人（Issue の最終レポート）と、push を断られた agent が、何を記録したのか、どの行を消せばよいかを文から読めない。

## 今のコードで分かったこと（main 4c6eb24）

どちらも、`first-agreement` を囲んだバッククォートが二重引用符の中か引用符なしの heredoc の中にあり、bash が `first-agreement` をコマンドとして実行している。入ったのは d353fff（#107、2026-12-04、記録の印を ASCII にした変更）。

1. `github-bot/.github/coding-bot/run-action.sh` の `install_pdh_pre_push_hook`（59〜70 行）。引用符なしの heredoc（`<<PDH_PRE_PUSH`）の 66 行に `` `first-agreement` `` がある。hook を置くときに展開され、stderr に `first-agreement: command not found` が出て、置いた hook の取り消し方の文が「新しい commit で取り消してから（ の行を消す、…」になる。bot は PDH の repo の run ごとに（PR_INSTRUCTION のときを除き、1006〜1013 行）この hook を置くので、Actions の log には警告の場面に限らず毎回出ると見込む（Actions は動かしていない）。全体試験に出る2行はどちらもこれ（`tests/scripts/coding_bot_branch_worktree_test.sh` と `tests/scripts/pdh_hooks_gate_test.sh` が関数を抜き出して置く）。
2. `github-bot/pdh-hooks.sh` の `gate_check`（145 行）。二重引用符の中にあり、違反の文が「完了条件の合意: <名前> に  を記録していますが、…」になり、stderr に `line 145: first-agreement: command not found` が出る。この文は、push を断ったときに agent が読む出力と、Issue の最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節に出る。試験は gate の stderr を捨て、文の先頭だけを見ているので、語が抜けても通る。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
