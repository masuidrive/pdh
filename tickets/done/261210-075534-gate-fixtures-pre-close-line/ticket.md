---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の試験の雛形の .ticket-config.yaml に PDH の pre_close_command の行を足し、GitHub issue 194 と 195 を合わせた main で全体試験を通す"
created_at: "2026-12-10T07:55:34Z"
started_at: 2026-12-10T10:00:36Z # Do not modify manually
closed_at: 2026-12-10T11:24:45Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の試験の雛形に PDH の pre_close_command の行を足す

main に #194（GitHub issue 194、close の前の検査の設定）と #195（GitHub issue 195、チケットの枝で PDH が入れたファイルの変更）の squash が入ったあと、全体試験（`bash scripts/test-all.sh`）が 310 件中 45 件落ちる（GateTest 30、NextTest 10、StatusTest 4、CoverageTest 1）。

- #195 の試験の直しで、試験の中に作る製品に、`.ticket-config.yaml` を `default_branch: main` の1行だけで書く雛形が3か所入った（`tests/gate/test_pdh.py` の `GateTest.setUp`、`tests/gate/test_pdh_status.py` の `test_approval_reads_the_prompt_from_the_product_on_each_run` と `install_inventory`）。
- #194 の検査（`scripts/pdh.py` の `check_pre_close_command`）は、`.ticket-config.yaml` があって `pre_close_command` が PDH の1行でなければ ready を止める。そのため、この雛形を使う試験が #194 の文で止まる。
- #194 も #195 も単独では全体試験が通っていた。合わせた版は誰も試験していなかった（GitHub issue 199）。

依頼者は 12/10 に会話で Q740=1 と答えて、このチケットを始めると決めた。#195 の `pdh/` の入れ替えは、このチケットを閉じたあとに、このチケットの squash でやり直す。

[完了条件](scope.md)
