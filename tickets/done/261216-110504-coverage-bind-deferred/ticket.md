---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "coverage の bind を、status の後回しの AC の扱いと合わせる（GitHub issue 228）"
created_at: "2026-12-16T11:05:04Z"
started_at: 2026-12-16T11:11:46Z # Do not modify manually
closed_at: 2026-12-16T12:49:25Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# coverage の bind を、status の後回しの AC の扱いと合わせる

GitHub issue 228（本文は監督が書いたもので、依頼者の言葉ではない）: 製品に `verify-coverage.sh` があり、全体試験で確かめる AC を `evidence.md` で後回し（`deferred:`）にしたとき、`pdh.py status` は全体試験より前の段階でその AC を後回しにしてよいとする。一方、`pdh_coverage.py bind` はすべての AC の対応と結果を求めて終了値 1 を返す。PM は全体試験のあとにその AC の対応の行を足し、取り込みなどで製品が変わるたびに行を外しては足し直す形で回避することになる。2026-12-16 に GitHub issue 224 のチケット（261216-061317-suite-probe-test-flaky-under-load）の PM が、AC 4（全体試験が終了値0）で報告した。そのチケットの枝では、対応の行を外す commit が3回、足す commit が2回ある。

監督は担当を issue 227 から替えるときに、「bind が後回しの AC を載せないと exit 1（missing scenarios）を返しながら結果は書き、status は通す」振る舞いを、PM に誤った案内をして回避を強いるものとして issue 228 の範囲に入れた。issue 227 は監督が not planned で閉じた（取り込みのあとの取り直しは 12/08 に合意した仕様どおり）。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。足す仕組みとコードは AC に要る最小にする。

[完了条件](scope.md)

## 結果

coverage の検査を置いた製品で、`evidence.md` で後回し（`deferred:`）にした AC について、`pdh_coverage.py bind` と `pdh.py status`・`next` の扱いをそろえた。
- `bind` は、後回しの AC だけに当たる不足（対応の行が無い、または後回しの AC だけに対応させた試験の結果を結び付けられない）では失敗しない。結び付けられる結果は書き、結び付けられない結果は除いて、終了値 0 で終わる。後回しの AC ごとに、PDH-check-readiness で確かめてから bind し直す案内を標準出力に出す。後回しの AC の対応の行は、全体試験の前から書いておける。
- `status`・`next` は後回しの AC だけを後回しとして扱う。後回しでない AC の対応か結果が足りなければ、今までと違い、読み手と全体試験の前に PDH-verify-behavior で止まる（合意の Q1=1）。
- 後回しが無いときと `ready` は変わらない。

- 製品の変更: `scripts/pdh_coverage.py`（後回しの AC の読み取り、bind と verify の後回しの扱い、bind の source の照合）、`scripts/pdh.py`（`evidence_entries` を `pdh_status.py` から移し、`read_ordered_scope`・`check_ac_observation` を足した）、`scripts/pdh_status.py`（verify に後回しの AC を渡す）、`USAGE.md`（後回しの説明）、`tests/gate/test_pdh_status.py`（足した試験4つと、書き換えた既存の試験3つ。書き換えと理由は evidence.md の AC 6 の行）。
- 確かめたこと: gate の22の試験を候補版の系統で collect して通過。チケットの試験は、この版で8件が通り、直す前の版（13844d79）の scripts で15の判定が期待どおり落ちた。全体試験 suite-1（cbcd6045）は通過。反例の読み手が見つけた場面（チケットの外の source が変わった後回しだけの試験）は implement-3 で直した。差分の読み手は2回とも製品のコードの指摘なし。
- 扱わなかったこと: 後回しでない試験で、bind は source の変化を見ないのに verify は見る食い違い（直す前の版からある。監督に報告する）。この repo の `pdh/` の写しは直す前の版なので、このチケット自身では AC 8 の対応の行を全体試験のあとに足した。
- 合意の返事は監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。
