---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "端末で全体試験を起こす試験の部品が、擬似端末の出力処理で改行の前に CR が2つ入る出力を読み、負荷が高いときに test_suite_probe_discards_terminal_output が1回だけ落ちる（GitHub issue 224）"
created_at: "2026-12-16T06:13:17Z"
started_at: 2026-12-16T06:27:01Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 負荷が高いとき test_suite_probe_discards_terminal_output が1回だけ落ちる

GitHub issue 224（本文は監督が書いたもので、依頼者の言葉ではない）: `tests/gate/test_pdh.py` の `GateTest.test_suite_probe_discards_terminal_output` が、マシンの負荷が高いときに1回だけ落ち、回し直すと通る。12/16 に3回観察し、issue の見直しの条件（3回目）に当たった。issue は原因を確かめておらず、比べるための起動の時間切れ（`scripts/pdh.py` の `SUITE_PROBE_TIMEOUT = 10`）という見込みを測っていないと書いている。

原因（このチケットで確かめた）: 時間切れではない。落ちた3回の記録はどれも、端末で起こした2回の全体試験の stderr を比べる所（645 行）で、片方だけ `shopt -u histappend` の後に空行が1つ多い。試験が端末として使う擬似端末は出力の改行を `\r\n` に変える（ONLCR）。macOS の擬似端末は、読み手が遅れて出力の待ち行列（1024 バイト）が埋まり、その境目に改行が当たると、その改行を `\r\r\n` にする。試験はこれを `\n\n` と読む。負荷が高いと試験の読み手（`RUN_ON_SUITE_TTY`）が遅れるので起きる。製品の比べるための起動（`run_suite_probe`）は擬似端末の出力を読んで捨てるだけなので、この形の影響を受けない。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。

[完了条件](scope.md)
