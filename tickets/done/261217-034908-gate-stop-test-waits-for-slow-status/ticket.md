---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate で Stop hook が止めることを確かめる試験が、git の起動が遅いと、hook が pdh.py status を 20 秒で打ち切って止めずに通すので落ちる（GitHub issue 245）"
created_at: "2026-12-17T03:49:08Z"
started_at: 2026-12-17T04:05:35Z # Do not modify manually
closed_at: 2026-12-17T06:10:17Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# git の起動が遅いと、Stop hook が止めることを確かめる shared gate の試験が落ちる

GitHub issue 245（本文は監督が書いたもので、依頼者の言葉ではない）: shared gate の `test_pdh_status.RequestTest.test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` は、Stop hook が止めることを確かめる。hook は `pdh.py status` を 20 秒（`scripts/pdh-stop-hook.py` の `STATUS_TIMEOUT`）で打ち切り、打ち切ったときは何も出さずに通す（docs/known-limits.md に書いてある動き）。git の起動が遅いと `status` が 20 秒を超え、試験が落ちる。issue 244 のチケットで shared gate 全体を git の起動を1回 0.25 秒遅らせて回したときに落ちた。issue は、そのとき `status` に何秒かかったかと、直すのが試験の側か製品の側か（known-limits の見直しの条件「打ち切ったことを見える形で残す」）を確かめていないと書いている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。

## 調べたこと（12/17、合意の前）

- 遅い git の作り方は issue 244 と同じ。PATH の先頭に「待ってから本物の git を exec する」`#!/bin/sh` の git を置き、`tools/test-shared-gate.sh` と同じ並べ方の写し（main 595277d5）で、この試験1つを `python3 -m unittest` で回した。
- 直す前: 遅らせないと通る（13 秒）。1回 0.25 秒遅らせると、issue と同じ「止まる前に、人に聞くことを書いてください」が見つからない assert で落ちる（142 秒）。0.5 秒でも同じ assert で落ちる（242 秒）。
- hook の中の `status` の所要: 写しの hook の打ち切りを 600 秒にして測った。この試験で hook が `status` を打つのは1回（`PDH-close-ticket` の人の番）。所要は、遅らせないと 1.2 秒、0.1 秒で 9.8 秒、0.25 秒で 20.1 秒。この `status` は git を 72 回起こす（`show` 17、`-C <一時の checkout>` 12、`ls-tree` 10、`diff` 9 ほか）。0.25 秒 × 72 回で約 18 秒が足され、20 秒を超える。打ち切りを外した写しでは、0.25 秒でもこの試験は通った（208 秒）。
- known-limits の見直しの条件: Stop hook の 20 秒の行の条件は「終盤で hook が止めなかった報告が出たら、打ち切ったことを見える形で残す」。今回は、試験が git をわざと遅らせて起きた失敗で、実際の会話で hook が止めなかった報告ではない。条件に当たらないので、製品（hook の打ち切りと、打ち切ったときに通す動き）は変えず、known-limits の行も変えない。
- 直し方の試し（合意の前、写しの中）: 試験が hook を動かす部品 `Fixture.stop`（`tests/gate/test_pdh_status.py`）を、issue 244 で lock の待ちを変えた形（`python3 -c` で製品のモジュールを読み、定数を変えて `main()` を呼ぶ）にならい、hook のモジュールを読んで `STATUS_TIMEOUT = None`（打ち切りなし）にしてから `main()` を呼ぶ形にした。hook は `pdh_branch` を import するので、`pdh/scripts` を `sys.path` の先頭に足す。こうすると、この試験は遅らせない条件（13 秒）でも 0.25 秒（213 秒）でも通った。直した写しで shared gate 全体を遅らせずに回すと、384 件が通った（skip 0、471 秒）。`Fixture.stop` を呼ぶ所は 32 か所ある。
- 打ち切りの動きそのものは、`tests/test_stop_hook.py` の `test_slow_status_lets_the_agent_stop`（known-limits の行の見張り）と `tests/gate/test_pdh_status.py` の `StatusTimeoutTest` が確かめていて、この直しでは変わらない。
- AC を読んだ読み手（ac-read-1）の指摘を受けて確かめたこと: 0.25 秒では hook の中の `status`（20.1 秒）が打ち切りを 0.1 秒しか超えないので、直す前を落ちると確かめるのは 0.5 秒にした。ベースのブランチの検査の 5 秒の締め切りに関わる `tests/test_stop_hook.py` の `BaseBranchTest` は、0.25 秒遅らせても通った（4 件、19 秒）。shared gate で `Fixture.stop` を使う試験は、ベースのブランチの指摘を確かめていない。

## 結果（12/17）

- 合意（Q1280=1、監督の Claude が依頼者に代わって選んだ）: 案 1。試験の側だけを直し、製品の Stop hook と known-limits の行は変えない。
- 直したのは `tests/gate/test_pdh_status.py` の `Fixture.stop` だけ。hook を `python3 -c` の小さなスクリプトから `runpy.run_path(<hook>, run_name="__main__")` で動かし（`sys.argv[0]`・`sys.path[0]` はスクリプトで起こしたときに合わせる）、hook が `pdh.py status` を起こした子プロセス（hook の隣の `pdh.py` か、worktree の `pdh.py`）の `communicate` だけ打ち切りを外す。ベースのブランチの検査の git の 5 秒の締め切りは残る。
- 合意の前に試した形（hook を `importlib` でモジュールとして読み、`STATUS_TIMEOUT = None` にする）は、反例の読み手が、hook が `__main__` でなくなるので hook の出す DeprecationWarning を標準エラーの assert が見落とすことを示した（needs-fix）。`__main__` として動かす形に替え、worktree の `pdh.py status` の打ち切りも外した。同じ場面で、直した版も標準エラーの assert で落ちる。
- チケットの試験（`tests/test-ticket-local.sh`）: 直す前（main と分かれた所）を git 1回 0.5 秒遅らせると Stop hook の文の assert で落ち、閉じる版は 0.25 秒遅らせて通る。
- main（issue 247 などを閉じた版）を取り込み、証拠・反例の場面・全体試験を取り直した。全体試験は 388 件が通った。

[完了条件](scope.md)
