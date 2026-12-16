---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "start の前のチケットで読み手が走っているうちに ./ticket.sh start しても、start のあと PDH が読み手の出力を読み、終わりを受け取れるようにする（GitHub issue 241）"
created_at: "2026-12-16T16:11:26Z"
started_at: 2026-12-16T16:19:42Z # Do not modify manually
closed_at: 2026-12-16T17:14:22Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手が走っているうちに start しても、PDH が worker の出力を読める

GitHub issue 241（本文は監督が書いたもので、依頼者の言葉ではない）: start の前のチケットで `pdh.py next` が起こした AC の読み手（`ac-read`）が走っているうちに `./ticket.sh start` を打つと、PDH が start のあとに読み手の出力を見つけられなくなる見込み、と書かれていた。issue は試していない見込みだった。

12/16 に使い捨ての製品の repo と偽の claude で再現した（`progress.md`）。読み手の出力は元の checkout（ベースのブランチ）の `tickets/<名前>/tmp/workers/<読み手>/` に書かれ、Git が無視するので worktree には無い。`workers.json` はその場所を checkout からの相対パスで持ち、start のあとの PDH は worktree の中だけを探す。そのため `worker wait` は「出力ディレクトリが無い」で止まり、`status` は状態を確かめられないと言い、`next` は同じ仕事の読み手（`ac-read-2`）を起こし直す。読み手の checkout（`.tree`）も `git worktree list` に残る。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。

[完了条件](scope.md)

## 結果

start の前のチケットで AC の読み手が走っているうちに `./ticket.sh start` しても、start のあとの `status`・`next`・`worker wait` が元の checkout に残った読み手の出力を読むようにした。読み手の終わりを受け取り、`result.md` を worktree から開けるパスで示し、読み手を起こし直さない。

- 直し: `scripts/pdh_worker.py` の `absolute` が、今の checkout に無い相対パスを、`git worktree list` のほかの checkout の同じパスから探す（どこにも無ければ今までどおり）。`workers.json` の `dir`・`tree` は相対パスのまま。start を止める形は取らなかった（上流の ticket.sh に start の前に呼ぶ設定が無く、`post_start_command` は start を止めない）。
- 製品の変更: `scripts/pdh_worker.py`（`absolute`）、`scripts/README.md`（1文）、`docs/known-limits.md`（worktree の外へ書けない sandbox の中では start のあとに受け取れない、の1行）。試験は `tests/gate/test_pdh_ticket.py` に `test_ac_reader_output_survives_ticket_start`（worktree で先に受け取る・元の checkout で先に受け取る・start の前に受け取る、の3場面）を足した。
- 確かめたこと: 今の main（a59fc6b2）で issue の場面を再現した（読み手の起こし直しまで）。足した試験と ticket test が候補版で通り、a59fc6b2 の scripts では3場面とも落ちた。反例の読み手は ok（codex の読み手の写しでも同じ）。差分の読み手は needs-fix（`reader_checkout` は AC に要らない）で、implement-2 で消して、修正の差分の読み手は ok。全体試験は suite-1・suite-2・suite-3（3f121bab）で通過。main を2回取り込み、そのつど証拠を取り直した。
