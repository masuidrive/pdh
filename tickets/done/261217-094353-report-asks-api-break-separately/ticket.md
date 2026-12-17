---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "外部に公開している API の互換の無い変更を、DB の変更と同じく、完了の承認とは別の質問番号で聞く（GitHub issue 253）"
created_at: "2026-12-17T09:43:53Z"
started_at: 2026-12-17T16:11:47Z # Do not modify manually
closed_at: 2026-12-17T23:33:50Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 今の作り（12/17 に main で確かめた）

- 完了の承認の依頼の既定の文は `scripts/report-prompt.txt` の6行。`PDH-close-ticket` で `pdh.py status`・`next` が `needs:` の行として出す（`scripts/pdh_status.py` 647 行。製品の `.pdh-config.json` の `prompts.report` があればその配列を代わりに出す）。12/17 の GitHub issue 235 のチケットの `next` の出力でも、6行が `needs:` に出た。
- 4行目が DB の変更の決まり（d882fd1e、#90）: DB のスキーマか既存のデータを変えたなら「DB の変更」の欄を必ず設け、中身を挙げ、閉じてよいかとは別の質問番号で聞き、返答も `progress.md` に記録する。PDH のコードはこの欄や返答の有無を数えていない（文の決まり）。
- `INSTALL.md` の「完了承認の報告を設定する」の節に6行の写しがあり、`tests/test_report_prompt.py` が写しと配布物を照合する。作業中の GitHub issue 251 のチケット（261217-072923-tidy-stale-duplicate-docs）の候補 7 は、写しをリンクにして照合の試験を消す。
- `tests/gate/test_pdh_status.py` の `PDH-close-ticket` の subTest が、`needs:` に「「DB の変更」の欄」「別の質問番号」が出ることを照合している。
- `skills/pdh/SKILL.md` には DB の変更の決まりは書いていない（8642 文字）。
