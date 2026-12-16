---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "coverage の bind を、status の後回しの AC の扱いと合わせる（GitHub issue 228）"
created_at: "2026-12-16T11:05:04Z"
started_at: 2026-12-16T11:11:46Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# coverage の bind を、status の後回しの AC の扱いと合わせる

GitHub issue 228（本文は監督が書いたもので、依頼者の言葉ではない）: 製品に `verify-coverage.sh` があり、全体試験で確かめる AC を `evidence.md` で後回し（`deferred:`）にしたとき、`pdh.py status` は全体試験より前の段階でその AC を後回しにしてよいとする。一方、`pdh_coverage.py bind` はすべての AC の対応と結果を求めて終了値 1 を返す。PM は全体試験のあとにその AC の対応の行を足し、取り込みなどで製品が変わるたびに行を外しては足し直す形で回避することになる。2026-12-16 に GitHub issue 224 のチケット（261216-061317-suite-probe-test-flaky-under-load）の PM が、AC 4（全体試験が終了値0）で報告した。そのチケットの枝では、対応の行を外す commit が3回、足す commit が2回ある。

監督は担当を issue 227 から替えるときに、「bind が後回しの AC を載せないと exit 1（missing scenarios）を返しながら結果は書き、status は通す」振る舞いを、PM に誤った案内をして回避を強いるものとして issue 228 の範囲に入れた。issue 227 は監督が not planned で閉じた（取り込みのあとの取り直しは 12/08 に合意した仕様どおり）。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。足す仕組みとコードは AC に要る最小にする。

[完了条件](scope.md)
