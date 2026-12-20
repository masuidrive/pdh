---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH を入れた製品でチケットを閉じると、ベースのブランチに git が追っていない tickets/done/<チケット>/tmp/ が残り、次の close が止まる（GitHub issue 263）"
created_at: "2026-12-20T02:17:38Z"
started_at: 2026-12-20T02:26:44Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（GitHub issue 263）

PDH を `install.py` で入れた製品で、チケットを `./ticket.sh close` で閉じると、ベースのブランチの作業ツリー（元の checkout）に、git が追っていない `tickets/done/<チケット>/tmp/` が残る。次のチケットの close は「Main repo has uncommitted changes」で止まる。依頼は依頼者の「バグチケは全部進めて」。12/20 に GitHub issue 103 の Linux の run で見つけた。

## 根本の原因

- `install.py` の `avoid_generated_files` が製品の `.gitignore` に足すチケットの tmp の行は `/tickets/*/tmp/` だけで、`tickets/done/<名前>/tmp/` に当たらない（`*` は `/` をまたがない）。`ticket.sh init` が作る `tickets/.gitignore` は `*/tmp/` と `done/*/tmp/` の2行を持つが、PDH の導入は `init` を呼ばない。
- PDH は合意の前（`./ticket.sh start` の前）に読み手を元の checkout で起こし、その出力を `tickets/<名前>/tmp/workers/` に置く（`scripts/pdh_worker.py` の `places`）。close も cancel も、元の checkout で `git mv tickets/<名前> tickets/done/<名前>` とディレクトリごと動かすので、git が追わない `tmp/` も一緒に `done/` へ移り、そこでは無視されない。
- `integration/ticket.sh` は worktree からの close で元の checkout の `git status --porcelain` が空でなければ止まる。

12/20、手元の macOS の使い捨ての製品（main の `install.py`、最後の変更は 0270ff2a）で、close（worktree の既定と `worktree_mode: false` の両方）のあとに `?? tickets/done/<名前>/tmp/` が残り、2枚目の close が止まることを再現した。同じ原因で、cancel は `git add tickets/done/` で読み手の出力を cancel の commit に入れてしまう（手順と結果は `progress.md` の `ac-check` の行）。

## 範囲の外

- `ticket.sh`（上流の写し）は変えない（AGENTS.md）。cancel が `tickets/done/` の下の無視されないファイルをまとめて commit する上流の振る舞いは、このチケットでは直さない。
- PDH の配布元自身（`tickets/.gitignore` に `done/*/tmp/` がある）。
