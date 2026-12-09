---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意の前に AC を書き直したら、next が AC の読み手をそのチケットに起こし直す（GitHub issue 184）"
created_at: "2026-12-09T05:19:00Z"
started_at: 2026-12-09T07:02:09Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意の前に AC を書き直したら、next が AC の読み手を起こし直す

[完了条件](scope.md)

## 解決したいこと

### GitHub issue 184（監督か PM が書いた issue の本文の要約。依頼者の言葉ではない）

- 初回合意の前に AC を大きく書き直しても、`pdh.py next` は AC の読み手（`ac-read`）を起こし直さない。記録に `ac-read-1` があると「もう一度は起こさない」と案内し、前の読み手の結果で `ac-read` の行を書くよう求める。
- 手で起こす `pdh.py worker start` にはチケットを指定する引数が無い。`./ticket.sh start` の前のチケットで手で起こすと、その worker は checkout の共有の記録に入り、同じ checkout のほかのチケットの `status` に `waiting=worker` として出る。
- そのため、書き直した AC を会話を引き継がない読み手が読まないまま、合意の依頼に出る。12/09 に2回（GitHub issue 180 のチケット、GitHub issue 174・176 のチケット）。どちらも依頼者の答えで AC を書き直したときに起きた。

### 依頼者が決めた向き

- 直し方の指定は無い。
- 依頼者の決まり: 「レビューは製品の範囲を広げない」「coding botは触らなくていい」。ステップや読み手や検査を減らさない。`github-bot/` は変えない。
- AGENTS.md: 合意の前に AC を読む読み手（`progress.md` の `ac-read` の行）と、その記録と検査を消さない。読み直しの輪には `scripts/` が数える回数の上限と出口を置く。

### PM が解釈して足したこと

- 「読んだ AC」を、最も新しい `ac-read` の行を足した commit の AC の行で判断する。記録（git の履歴）だけで決まるので、worker の記録を残さない読み手（GitHub の bot の subagent）でも同じに判断できる。`ac-read` の行と同じ commit の AC の変更は、その読み手の答えへの処置として扱う。
- 読み直しの上限は、差分の読み手と同じ形（自動で読み手を起こすのは合わせて3人まで、4人目は人の返事のあと）にする。
- 初回合意のあとの再合意で読み手を起こさない今の決まりは変えない。

## 今回やらないこと

- 初回合意のあとの再合意で AC の読み手を起こし直すこと。
- `pdh.py worker start` にチケットを指定する引数を足すこと（`next` が読み手を起こし直せば、この場面で手で起こす必要がなくなる）。
- `github-bot/` の変更。
