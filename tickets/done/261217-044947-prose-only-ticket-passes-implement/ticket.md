---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "説明の文書（pdh-prose.txt に載るファイル）だけを変えたチケットは、実装のあと PDH-implement-change から先へ進めない（GitHub issue 248）"
created_at: "2026-12-17T04:49:47Z"
started_at: 2026-12-17T04:57:20Z # Do not modify manually
closed_at: 2026-12-17T06:33:15Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 起きていること（12/17 に確かめた）

- 使い捨ての repo（`tests/gate` の試験の Fixture。`build("product")` で製品を変えずに初回合意まで記録したチケット）で、`docs/known-limits.md` に1行足して commit すると、`pdh.py status` と `next` は `step=PDH-implement-change` と「初回合意 <SHA> からの製品の差分」を返し続けた。足す前と同じ出力だった。issue の見込みどおり止まる。
- 判定は `scripts/pdh_status.py` の PDH-implement-change で、`pdh.implementation_changes`（`scripts/pdh.py`）が `exclusions` の結果（チケットの記録と、`pdh-prose.txt` に載る説明の文書）を製品の差分から除き、それが空でチケットの成果物の差分も無いと止める。GitHub issue 247 の直しは、説明の文書も含めて製品の差分が無いチケットだけを成果物だけのチケットとして扱った。
- main の squash の commit のうち、`tickets/` の外を変えた 130 件に、説明の文書（と写しの `pdh/`）だけを変えたものは無い。実際に止まったチケットの記録は無い。

## 説明の文書を実装の判定から除いている理由（12/17 に確かめた）

- `pdh-prose.txt` と `exclusions` は、配布を始めた commit（dafe7f26、11/26）からある。そのときの手順の文は「独立した説明の修正は scripts/pdh-prose.txt に列挙されたファイルだけが対象で、同じ製品の結果を使える」で、目的は、説明の文書だけを直したときに、同じ製品の版で取った証拠・全体試験の結果を使い続けること（`check_revision` の照合から外すこと）だった。`scripts/README.md` の pdh-prose.txt の行も「ここに載っている文書だけを変更した場合は、同じ製品版のテスト結果を使えます」と書く。
- 実装の判定がこの除外を使うようになったのは、状態の判定をスクリプトに移した commit（3b99fdd3、12/02、#98）で、照合と同じ `allowed` をそのまま使った。commit message・README・SKILL に、実装の判定で説明の文書を除く理由は書かれていない。README は、インストーラーが置くものを数えない理由として「合意のあとに pdh を更新しても、実装を飛ばさない」と書くが、説明の文書には触れていない。
- 除外で守られていることは1つある。製品のコードを変えるはずのチケットで、実装の前に説明の文書だけを commit しても、PDH-implement-change を通らない。説明の文書を数えると、この場合も PDH-verify-behavior へ進む（issue 247 の直しのあと、チケットの成果物のファイルだけを commit した場合も同じく進む）。ただし AC ごとの証拠、反例の読み手、差分全体の読み手（差分と AC を照らす）は残る。
- 一方、証拠・反例・coverage の照合から説明の文書を外す振る舞いは、製品を変えるチケットで known-limits の行を足すたびに取り直さないために要る（`test_evidence_still_depends_on_existing_ticket_tests_and_product` が見張る）。このチケットでは、こちらは変えない。
