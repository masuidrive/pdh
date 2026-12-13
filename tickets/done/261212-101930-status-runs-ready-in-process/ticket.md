---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh.py status・next・request open は ready の検査を子の process で起こさず、自分の process の中で行う（GitHub issue 203）"
created_at: "2026-12-12T10:19:30Z"
started_at: 2026-12-12T10:44:24Z # Do not modify manually
closed_at: 2026-12-13T02:58:06Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh.py status・next・request open は ready の検査を子の process で起こさず、自分の process の中で行う

[完了条件](scope.md)

## 背景

GitHub issue 203。`pdh.py status`・`next`・`request open` は、完了の承認の番の前に `ready` の検査をするとき、`scripts/pdh_status.py` の `run_ready` で `pdh.py ready` を子の process として起こしている。子に lock を渡すために環境変数（`_PDH_READY_LOCK_FD`）と `pass_fds` を使い、閉じたほかのチケットの検査を飛ばすことも環境変数（`PDH_STATUS_READY`）で伝え、止まった理由は子の標準エラーの最後の行から読む。

issue の本文は、12/10 に `status` の1回 1.23 秒のうち 0.76 秒（約6割）が子の `ready` だったと書き、同じ process の中で呼べば `status` の時間の約 25% が減る見込みとしていた。12/12 に今の main（0ec09752）で測り直した結果は `progress.md` にある。

## 依頼者が決めたこと

- 12/12 の Q800=1: GitHub issue 199・203・185・187 を並行して進める（199 を最初に閉じる）。
- 依頼者の大きな目標（そのまま）:「pdhをsimpleにすることです。性能をおとさずに。」

## 結果

- `scripts/pdh_status.py` の `run_ready` は、lock を持ったまま同じ process の中で `pdh.ready` を呼ぶ。子に lock を渡す環境変数2つ（`PDH_STATUS_READY`・`_PDH_READY_LOCK_FD`）、`pass_fds`、`pdh.py ready` の中で lock を受け取る処理を消した。閉じたほかのチケットの検査を飛ばす印と、検査のスクリプトの出力を捨てることは、`pdh.ready` の引数（`quiet`）で渡す。止まった理由は、変える前と同じく最後の行を取る。
- gate の fixture で `status` 1回は 2.006 秒から 1.711 秒、git の process は 181 から 155（12/12、load の高いとき）。12/12 に測り直すと、issue の本文の見込み（約 25% 減）より小さかった。`ready` の時間のほとんどは、`ready` が起こす検査のスクリプトだったため。
- 3つ目の AC は、反例の読み手の指摘で 12/12 の Q821=1 で改訂した。捕まえない例外の理由は、色の制御文字を含まない最後の行にする。
- 差分レビューの指摘1件（起きない例外の分岐の2行）は、依頼者のコードレビューの定義の「5 は消す」に従って消した。
- 起票の候補（監督が依頼者に聞く）: `status` と `ready` が同じ検査のスクリプトを2回起こす（約 0.3 秒 / status 1回）。
