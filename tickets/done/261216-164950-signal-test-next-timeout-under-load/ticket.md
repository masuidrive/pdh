---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "INT・QUIT を無視する親から全体試験の worker を起こす試験が、pdh.py next を 15 秒の時間切れで待つので、負荷が高く git の起動が遅いときに落ちる（GitHub issue 240）"
created_at: "2026-12-16T16:49:50Z"
started_at: 2026-12-16T17:04:29Z # Do not modify manually
closed_at: 2026-12-16T18:15:14Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 負荷が高いとき、INT・QUIT を無視する親から worker を起こす試験が 15 秒の時間切れで落ちる

GitHub issue 240（本文は監督が書いたもので、依頼者の言葉ではない）: 全体試験の shared gate で、`tests/gate/test_pdh_status.py` の `NextTest.test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them` が 15 秒の時間切れで1回落ちた（12/16、load average 約70〜80）。同じ版でこの試験だけを回すと3回とも通った。issue は、15 秒の内訳と、負荷で再現できるかを確かめていないと書いている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。

## 調べたこと（12/17、合意の前）

- 15 秒は、試験の `run_with_signal_dispositions`（signal の扱いを決めた親から子を起こす部品）の `subprocess.run(..., timeout=15)`。この試験は2回待つ。(1) 手で起こす `./scripts/test-all.sh`、(2) INT・QUIT を無視した（または既定の）親から起こす `pdh.py next`。同じ suite のほかの試験が `next` を呼ぶ所（`self.pdh`、`self.next`）には時間切れが無い。
- 内訳（main 913a1a43 の `tests/gate/` と `scripts/` を `tools/test-shared-gate.sh` と同じ並べ方で置いた写し）:
  - 負荷なし（load 11〜13）: `next` は 1.3〜1.5 秒。子プロセスを順に 62 個起こし（うち git が 57 個、1回約 0.02 秒）、その合計が 1.3 秒。Python 自身の処理は約 0.1 秒。手で起こす全体試験は 0.2〜0.4 秒。
  - いちばん重い負荷（shared gate 4本 + busy loop 32本 + ほかの PM の作業、load 54〜120）: `next` は平均 7.7 秒、最大 9.9 秒。最大の回は子 62 個で 8.9 秒（git 57 個で 7.7 秒）、Python 自身が約 0.8 秒。git 1回の中央値 0.094 秒、p90 0.161 秒。手で起こす全体試験は最大 0.54 秒。
  - 時間の大半は、`next` が順に起こす約 60 の子プロセス（ほとんど git）で、負荷で1回ずつの起動が遅くなった分が積み上がる。worker の起動や signal の設定には時間がかかっていない。
- **負荷だけでの再現はできていない。** 負荷をかけた回は計 274 回で、時間切れは 0 回だった。
  - busy loop 32本（load 30〜141）: 10 回、`next` の最大 2.7 秒
  - shared gate を3本並べる（load 102〜132）: 42 回、最大 3.4 秒
  - shared gate 4本 + busy loop 32本×70秒×3 + ほかの PM の作業（load 54〜120）: 30 回、最大 9.9 秒
  - その終わりがけ（load 85→14）: 192 回、最大 2.2 秒
  - これより重い負荷は、ほかの PM の全体試験を揺らす（shared gate を3本並べたときに別の試験が1件落ちた）ので試さない（監督の判断）。
- 仕組みの再現: PATH の先頭に「待ってから本物の git を exec する」git を置くと、1回 0.15 秒遅らせたときは `next` が 10.6 秒で通り、0.25 秒遅らせたときは 15.006 秒で `TimeoutExpired` になって試験が落ちた（issue と同じ所）。

監督の決定（12/17、監督の Claude が依頼者に代わって選んだ。依頼者の答えではない）: 測った内訳を前提に AC を作る。直すのは試験の側だけにし、この試験の `next` の待ちを、ほかの `next` の呼び出しと同じく時間切れなしにする。手で起こす全体試験の 15 秒は残す。

## 結果

- 合意（Q1=1、会話の Q1210=1。監督の Claude が依頼者に代わって選んだ）どおり、`tests/gate/test_pdh_status.py` の `run_with_signal_dispositions` に既定 15 秒の `timeout` の引数を足し、2つの試験が INT・QUIT を決めた親から `pdh.py next` を起こす呼び出しにだけ `timeout=None` を渡した。`tickets/` の外で変わったのはこの3行だけで、手で起こす全体試験の 15 秒、試験の assert、製品のコード、`pdh/` の写しは変えていない。
- git の起動を1回 0.4 秒遅らせると、直す前の試験（1f351b41）は2つの試験の各3回とも `next` を待つ所で 15 秒の `TimeoutExpired` になり、直したあとは6回とも通る（チケットの試験 `tests/test-ticket-local.sh`、macOS。main を取り込む前と後の2回とも同じ）。直したあとの `next` は約 27 秒かかって通る。
- 負荷だけでは、もとの落ち方を再現できていない（計 274 回で 0 回）。直したことで負荷の中で落ちなくなったかは、git を遅らせる仕掛けで代わりに確かめた。
- 全体試験は main を取り込んだ版（01a1976e）で通った（共有の gate 384 tests・0 skipped）。
- 範囲外として監督に報告したもの: 固定の時間切れで `pdh` を待つほかの試験（`test_next_waits_to_start_suite_with_or_without_readers` の 12 秒など。同じ遅らせ方で落ちる）。負荷で揺れる `test_failed_reader_commits_keep_the_pm_changes`。どちらも監督が別に起票する。

[完了条件](scope.md)
