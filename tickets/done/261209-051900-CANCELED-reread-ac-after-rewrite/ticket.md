---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: [CANCELED] 合意の前に AC を書き直したら、next が AC の読み手をそのチケットに起こし直す（GitHub issue 184）
created_at: "2026-12-09T05:19:00Z"
started_at: 2026-12-09T07:02:09Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: 2026-12-09T07:02:27Z # Do not modify manually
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

## 結果（製品を変えずに取り消す）

### 決定

- 依頼者は合意の問い（会話の Q660、チケットの Q1）に答えず、代わりの問い Q661 に 1 と答えた（原文: 661=1）。直さない。known-limits に1行書いて GitHub issue 184 を閉じる（行は main の dab434e）。
- 理由: 書き直すたびに読み手を足す直しは、途中の段階に重ねて読む工程を足す形で、書き直した AC の誤りを読み手なら拾えた例も無い。
- `scope.md` の AC は合意していない下書きで、実装していない。

### 調べて分かったこと

- 合意の前に AC を書き直しても読み手を起こし直さない原因は2つ。`scripts/pdh_next.py` の 471〜489 行目（`ONCE` と `used`）は、合意の前の AC の読み手を1チケットに1回だけ起こし、DONE の `ac-read` の読み手が記録にあれば `reason=read-used` を返す。`scripts/pdh.py` の `missing_ac_records` は、合意の版の `progress.md` に `ac-read` の行が1行あるかだけを見て、AC の書き直しとの前後を見ない。
- 12/09 に、今の main（2f0f71b）の scripts を gate の試験と同じ配置の使い捨ての repo で動かして再現した。`ac-read` の行を書いたあとに AC を書き直して commit すると、`next` は `waiting=human reason=needs-human` を返した。古い `ac-read` の行を消すと `reason=read-used` を返し、読み手は1人のままだった。
- 手で起こした読み手がほかのチケットの `status` に出るのは、`pdh.py worker start` にチケットを渡す引数が無く、worker が checkout の共有の記録（`.git/pdh-workers/workers.json`）に入るため。`next` が起こす読み手は `./ticket.sh start` の前でもチケットの `workers.json` に入り、ほかのチケットの `status` には出ない（`scripts/pdh_worker.py` の `places` と `records`）。
