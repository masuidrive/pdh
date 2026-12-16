---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "完了の承認のあとにベースを取り込んでも、このチケットの変更が承認した版と同じで、取り込んだ版で記録がそろえば、承認を引き継いで人に頼み直させない（GitHub issue 237）"
created_at: "2026-12-16T13:52:07Z"
started_at: 2026-12-16T14:07:35Z # Do not modify manually
closed_at: 2026-12-16T14:51:52Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 完了の承認のあとにベースを取り込んでも、このチケットの変更が同じなら承認を引き継ぐ

GitHub issue 237（本文は監督が書いたもので、依頼者の言葉ではない）: 完了の承認を待つあいだにほかのチケットが閉じてベースのブランチが進むと、PM は close の前にベースを取り込む。取り込むと候補版の SHA が変わるので、PDH は `approval` の行を「別の版への承認」として古いものと扱い、人に完了の承認を頼み直させる。このチケット自身の変更が承認した版と同じで、取り込んだ版で AC の試験と全体試験が通っていても同じ。12/16 に PDH 配布元で7件以上がこの頼み直しをした。

監督によると、これはバグではなく、依頼者が 12/16 に自分で選んだ変更（「5C」: 試験は取り込んだ版で回し直すが、このチケット自身の変更が承認した版と同じなら承認を引き継ぐ）。取り込みのあとに AC ごとの証拠・counterexample・coverage・全体試験を取り直す今の決まり（scripts/README.md の取り込みの節、12/08 の合意）は変えない。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

完了の承認を `approval` の行に記録したあとに main が進み、チケットの枝で `git merge main` して記録を取り直した場合に、このチケットの変更が承認した版と同じなら、`status`・`next` は承認を引き継いで `./ticket.sh close` の番を返すようにした。人に承認を頼み直させない。
- 「同じ」の判定は、承認した版と「今の版と手元のベースのブランチの merge-base」を `git merge-tree` で合わせた木（差分の読み手と `diff-review` が使っている比べる木）から今の版までに、承認の判定で数えるファイル（ぶつかったパスを含む）の差が無く、`product-brief.md` の中身が承認した版と同じこと。
- 引き継ぐときは、AC ごとの証拠・counterexample・coverage の結果・suite-pass を取り込んだベースを含む版で取ったことも求める。足りなければ、取り直す記録のステップを返す（12/08 の取り直しの決まりは変えない）。
- 引き継がずに人の番に戻るのは、ぶつかりを直した場合、merge commit やそのあとで製品を変えた場合、ベースから Brief が変わった場合、rebase した場合、手元のベースが無いか古い場合、Git 2.38 未満の場合。最後の3つは `docs/known-limits.md` に1行書いた。
- Brief の許せない失敗の1文を「承認していない変更を含む版で閉じられる（ベースのブランチから取り込んだ変更は数えない）。」に直した（Q1180=1、依頼者の答え。初回合意の版 e5e23d03 で main に入れた）。ベースから Brief が変わったら引き継がないことも依頼者の答え。

- 製品の変更: `scripts/pdh_status.py`（承認の判定、引き継ぐときの記録の版の確かめ）、`scripts/pdh.py`（`BaseComparison.changed` にぶつかったパスを数える指定、`check_counterexample` が版を返す）、`scripts/README.md`（表の approval の行と取り込みの段落）、`docs/known-limits.md`（1行）。試験は `tests/gate/test_pdh_status.py` に `RecordedApprovalBaseMergeTest`（8つ）を足し、`tests/gate/test_pdh_ticket.py` の取り込みと close の試験の期待を新しい動きに合わせた。
- 確かめたこと: 今の main（31bc23c2）で issue の場面を再現した。gate の22の試験が候補版で通った。ticket test は候補版で8件通り、31bc23c2 の scripts では取り込み2回とも人の番で落ちた。反例の読み手は、ベースで `tickets/` の下だけが変わった取り込みで証拠を取り直さずに close の番になる場面を挙げ、直した（needs-fix のあと ok）。差分の読み手は ok（小さな指摘2つを直した）、修正の差分の読み手も ok。全体試験は suite-2（8281a6d1）で通過した（suite-1 は既存の試験の古い期待で落ちた）。
- 扱わなかったこと: 完了承認の依頼を開いているあいだや、閉じて `approval` を書く前に取り込んだ場合（GitHub issue 204・231 の判定のまま）。初回合意の依頼の扱い（GitHub issue 222）。
