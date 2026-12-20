---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH を入れた製品でチケットを閉じると、ベースのブランチに git が追っていない tickets/done/<チケット>/tmp/ が残り、次の close が止まる（GitHub issue 263）"
created_at: "2026-12-20T02:17:38Z"
started_at: 2026-12-20T02:26:44Z # Do not modify manually
closed_at: 2026-12-20T03:59:41Z # Do not modify manually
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

## 結果

- 合意は Q1510=1（依頼者の答え）。`install.py` が製品の `.gitignore` に `/tickets/done/*/tmp/` も足す（まだ無視されていないときだけ）。すでに入れた製品は pdh-update で1行が足され、残っていた `tmp/` は消さずに無視される。
- 反例の読み手の指摘で、tmp の2行を足すかの探りを、拡張子の無い名前と `.md` の名前の2つにした（拡張子の無いファイルを無視する製品で、`/tickets/*/tmp/` も足されなかったため）。差分の読み手の指摘で、既存の見出しの下に続けて書く分岐を外した。
- チケットの試験（`tests/test-ticket-local.sh`）が、直す前（c01eb7e7）と候補を並べて、close・cancel・更新を worktree の有無の両方で比べる。通常の試験は `tests/test_install_minimal.py` の3件。
- 承認は Q1511=1（依頼者の答え）、候補版 c00b567e。main c2990d9d を取り込んだあと、証拠と全体試験を取り直した（6006256f）。
- 範囲の外: 過去の cancel で commit された `tmp/` は追跡されたまま残る。ticket.sh の cancel が `tickets/done/` の下の無視されないファイルをまとめて commit する件は、上流に起票する（監督）。
