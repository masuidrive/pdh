---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "チケットの外に置いた auto の試験のファイルが変わると、coverage bind は通るのに status と ready は止まる（GitHub issue 235）"
created_at: "2026-12-17T06:47:11Z"
started_at: 2026-12-17T06:54:55Z # Do not modify manually
closed_at: 2026-12-17T07:13:20Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（12/17 に確かめた）

- 使い捨ての repo（`tests/gate` の試験の Fixture。`StatusTest` の `build("approval")`）で、C1 を auto の試験 `list` に結び付け、試験のファイル（`--source`）を別のチケットのディレクトリ（`tickets/261201-000001-other/tests/helper.py`）に置いて `collect`・`bind`・commit したあと、そのファイルだけを変えて commit した。`pdh_coverage.py bind` は終了値0で通り、ほかの記録（証拠・`suite-pass`・承認）を取り直しても、`status` は `PDH-verify-behavior`「verify-coverage.sh が通る記録（coverage: list: tickets/261201-000001-other/tests/helper.py differs from the observed revision）」で止まり、`pdh.py ready` も同じ理由で終了値1だった。
- 試験のファイルを自分のチケットのディレクトリの `tests/` の外（`tickets/<名前>/demo/helper.py`）に置いた場合も同じく、`bind` は通り、`status` と `ready` は止まった。
- 試験のファイルを自分のチケットの `tests/` の下か、製品のパス（`tests/helper.py`）に置いた場合は、`bind` も「validated files differ since …」で終了値1になり、食い違いは無い。
- 原因: `scripts/pdh_coverage.py` の `capture`（`bind`）は、後回しでない AC の auto の試験について、結果の版から今の版までの差分を `check_revision`（`evidence_work` を渡すので、`tickets/` の下は自分の `scope.md` と `tests/` のほかを照合から外す）でしか見ない。`verify`（`verify-coverage.sh`。`status` の PDH-verify-behavior と `ready` が呼ぶ）は、それに加えて `check_source_revisions` で試験のファイルの中身を結果の版と今の版で比べる。GitHub issue 228 の直しで、後回しの AC だけに結び付けた試験には `bind` でも `check_source_revisions` を使うようになったが、後回しでない AC の試験には使っていない。

## どちらの判定に合わせるか（Brief で確かめた）

- Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」と、完成時の操作と結果「AC ごとに何を確かめたかと、どの版かがそろっていて」から、AC を確かめた試験のファイルが今の版と違うなら、その結果は今の版で確かめたことにならない。`status`・`ready` の判定（中身を比べて止まる）が Brief に合う。
- `bind` を `status`・`ready` に合わせれば、`status` と `ready` の結果は変わらず、`bind` が先に同じ理由で止まるだけになる。
