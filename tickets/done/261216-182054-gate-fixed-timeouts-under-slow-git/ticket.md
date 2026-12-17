---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate の試験のいくつかが、pdh を固定の短い時間切れで待つか、所要に固定の上限を置くので、git の起動が遅いと PDH の変更が無くても落ちる（GitHub issue 244）"
created_at: "2026-12-16T18:20:54Z"
started_at: 2026-12-16T21:24:57Z # Do not modify manually
closed_at: 2026-12-17T03:10:33Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# git の起動が遅いと、固定の時間切れで pdh を待つ shared gate の試験が落ちる

GitHub issue 244（本文は監督が書いたもので、依頼者の言葉ではない）: shared gate の試験のいくつかは `pdh.py next` などを固定の時間切れ（12 秒、30 秒など）で待つ。`next` は git などの子プロセスを約 60 個順に起こすので、負荷で git の起動が遅くなると時間切れになり、PDH の変更が無くても落ちる見込み。issue 240 のチケットの読み手が見つけた。issue は、該当する試験の一覧と、それぞれが遅い git で落ちるか、issue 240 と同じ直し方で足りるかを確かめていないと書いている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。

## 調べたこと（12/17、合意の前）

- 遅い git の作り方: PATH の先頭に「待ってから本物の git を exec する」`#!/bin/sh` の git を置き、`tools/test-shared-gate.sh` と同じ並べ方の写し（main 7570966e。tickets/ の外は f0f08ec9 と同じ）で shared gate 全体を回した。最初は `#!/bin/bash` の git で回したが、bash は `BASH_ENV` を読むので、`BASH_ENV` を使う試験（`test_suite_probe_discards_terminal_output` など）が仕掛けのせいで落ちた。sh の git に替えると、その3つは 0.25 秒遅らせても通った。写しの作り方を誤った回（`.ticket-config.yaml` が無い）も数えない。
- どの遅さで測るか: issue 240 で測った重い負荷（load 54〜120）の git 1回は中央値 0.094 秒、p90 0.161 秒（負荷なしは約 0.02 秒）。issue 240 の試験は、1回 0.25 秒遅らせると落ちた。そこで 0.1 秒と 0.25 秒を足して測った。
- 0.1 秒（全体 1485 秒、384 件）で落ちたのは3つ。
  - `test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close`: `pdh.py next` を 10 秒で待ち `TimeoutExpired`
  - `test_pdh_status.NextTest.test_suite_lock_timeout`、`test_pdh_status.ValidationLockTest.test_approval_and_ready_lock_timeout`: lock の待ち（1.5 秒）で busy を返すまでの所要が、上限の「待ち + 4 秒」（5.5 秒）を超えた（5.7〜6.2 秒）
- 0.25 秒（全体 3327 秒）で落ちたのは 10。上の3つと、次の7つ。
  - 試験が pdh を固定の時間切れで待ち `TimeoutExpired` になったもの（5つ）: `NextTest.test_next_waits_to_start_suite_with_or_without_readers`（`next` を 12 秒）、`NextTest.test_suite_lock_timeout_keeps_started_reader_results`（`pdh_with_short_lock_wait` の「待ち + 15 秒」）、`NextTest.test_suite_lock_uses_the_time_left_after_locating_the_ticket`（8 秒）、`ValidationLockTest.test_status_holds_the_lock_at_ready_launch`（12 秒）、`ValidationLockTest.test_status_next_and_ready_wait_for_the_lock`（`check_validation_lock_wait` の 12 秒）。lock の2つの試験の所要は 13.4〜13.7 秒で、上限 5.5 秒を大きく超えた。
  - 試験の時間切れではないもの（2つ）: `RequestTest.test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`（製品の Stop hook が `pdh.py status` を待つ 20 秒（`pdh-stop-hook.py` の `STATUS_TIMEOUT`）を超え、hook が止めずに通した）。`NextTest.test_readers_and_suite_start_together_and_block_all_new_work`（読み手が起きた順が review-2 と review-1 で入れ替わった）。
- 固定の時間切れがあっても、0.25 秒で落ちなかった所（`tests/gate/test_pdh.py` の全体試験を 10 秒・20 秒で待つ所など）もある。
- 直し方の試し（合意の前、写しの中）: 上の8つの所を、(a) pdh を待つだけの時間切れは外す（issue 240 と同じく `self.pdh` の既定の時間切れなし）、(b) 所要の上限は、製品の lock の既定の待ち（`VALIDATION_LOCK_WAIT = 60` 秒）と区別できる 30 秒に置く（「待ち + 4」を「待ち + 30」に、8 秒の時間切れを「所要が 30 秒未満」の assert に）。こうすると、8つは 0.25 秒遅らせても全部通り（612 秒）、遅らせない条件でも通った（49 秒）。

[完了条件](scope.md)
