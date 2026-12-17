---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "auto の試験のファイルの実行権限だけを変えても、coverage の bind・status・ready が古い結果で通る（GitHub issue 250）"
created_at: "2026-12-17T07:20:33Z"
started_at: 2026-12-17T07:28:31Z # Do not modify manually
closed_at: 2026-12-17T08:15:53Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（12/17 に main 4dce0c63 で確かめた）

- 使い捨ての repo（`tests/gate` の試験の Fixture。`StatusTest` の `build("suite", "approval")`）で、C1 を auto の試験 `list` に結び付け、`--source` に渡したファイルを別のチケットのディレクトリ（`tickets/261201-000001-other/tests/check.sh`）に置いて `collect`・`bind`・commit したあと、そのファイルの実行権限だけを外して（100755 → 100644、中身は同じ）commit した。runner がそのファイルを直接起こす場合、試験はもう起こせない。それでも `pdh_coverage.py bind` は終了値0、`verify-coverage.sh` も終了値0で、`status` は coverage で止まらず `PDH-check-readiness` へ進んだ（`ready` は証拠と `suite-pass` が無いことで止まり、coverage は理由にならない）。
- 置き場所を自分のチケットのディレクトリの `tests/` の外（`demo/check.sh`）、`pdh-prose.txt` に載る文書（`docs/known-limits.md`）に変えても同じだった。runner が `sh` でファイルを起こす場合（実行権限の有無で試験の結果が変わらない場合）と、逆に実行権限を足した場合（100644 → 100755）も同じく通った。
- 製品のパス（`tools/check.sh`）に置いた場合は、`bind` も `verify` も `validated files differ since …` で終了値1になり、`status` は `PDH-verify-behavior` を返した。
- git が通常のファイルに付ける mode は 100644 と 100755 の2つだけ。symlink（120000）への置き換えや削除は、今も `bind` と `verify` が `expected a committed regular file at …` で止まる。

## 決めること

- 比べる範囲: どの `--source` の mode を比べるか（すべてか、runner が直接起こすファイルだけか）。
- 今ある記録: `coverage-results.json` の形は変えない。結果の版のあとに mode が変わった試験だけが、取り直すまで止まる。閉じたチケット（`tickets/done/`）の記録は読み直さない。
