---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "決まりの監査で決められなかった候補 11〜17 を調べて決める（GitHub issue 254）"
created_at: "2026-12-17T10:29:15Z"
started_at: 2026-12-17T16:11:57Z # Do not modify manually
closed_at: 2026-12-17T23:44:16Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 解決したいこと

決まりの監査（`tickets/done/261216-160931-rule-reason-audit/`、版 e0b90573）で「決められない」とした 7 件（候補 11〜17）を、このチケットで調べて決める（GitHub issue 254）。

## きっかけ

12/17、依頼者が監査の候補 11〜17 をまとめて 1 件で起票するよう求めた。各候補の扱いは、このチケットの AC の合意で依頼者に聞く。

## 結果

- 依頼者の答え Q1410=1・Q1411=1（12/18、監督が中継）で、候補 11〜16 を推奨どおりにし、候補 17 の judge の 3 行を消した。
- 候補 11・13/14・15・16 は変えない。理由は `progress.md` の `choice` の行にある。13・14 は一時的な環境（HOME を tmp に替えた）で、インストーラー・全体試験・2 つの CLI の起動が利用者の設定を書かないことを確かめたが、読み手は sandbox の外で動き `~/.claude`・`~/.codex` へ直接書くことは止めていないので、見張りを残した。
- 候補 12: `skills/pdh/references/implementation.md` の制約の試験の段落を、チケットで受け入れた制約（AC で合意した制約と、反例のステップで書いて完了の承認で受け入れる制約）に当たる形にし、起票の代わりに書いた行には試験を足さないことを pdh-file-issue へのリンクとともに書いた。`skills/pdh-file-issue/SKILL.md` の「見張りのために試験は足さない」に理由を添えた。
- 候補 17: `checks/closed-with-acceptance.sh` の `has_gate` を、検査のファイルの有無だけで見分ける形にした。この repo の閉じたチケット 115 件に対する結果は変わらない。
- 反例の読み手が、implementation.md の段落の1文目が節の試験全体の対象を言う文として読めることを挙げ、1文目を直した。
