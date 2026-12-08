---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "導入で Codex の信頼を書くのをやめ、PM の Codex は利用者が /hooks で信頼する（GitHub issue 114）"
created_at: "2026-12-08T14:38:05Z"
started_at: 2026-12-08T14:50:09Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 導入で Codex の信頼を書くのをやめ、PM の Codex は利用者が `/hooks` で信頼する

[完了条件](scope.md)

## 解決したいこと（GitHub issue 114）

今の `install.py` は、`codex` が PATH にあると、導入と更新のたびに `codex app-server` に問い合わせ（`hooks/list`・`config/read`・`config/batchWrite`）、利用者の Codex の設定（`$CODEX_HOME/config.toml`、既定は `~/.codex/config.toml`）に、この project の信頼と PDH の Stop hook の信頼（`hooks.state` の `trusted_hash`）を Codex 自身に書かせている（`install.py` の `trust_codex_stop_hook`）。

- Codex の文書（hooks）では、人が `/hooks` で確かめずに hook を動かせるのは、managed hook（`requirements.toml` などの管理者向けの設定）と、起動ごとの `--dangerously-bypass-hook-trust` だけ。`app-server` に `/hooks` と同じ記録を書かせる使い方は文書に無く、Codex の更新で動かなくなるおそれがある。
- 試しに作った製品の信頼の記録が、利用者の設定にたまっていく。
- worker は Stop hook を使わない（`PDH_WORKER` を見て hook は止めずに通す）ので、worker のために信頼を書く必要は無い。

## 依頼者が決めたこと

- 前の会話の Q76=1 と Q78=1 で、導入は Codex の信頼を書かず、PM の Codex は利用者が `/hooks` で信頼する形に進めると決めた。
- 12/08 の Q466=1 で、simple の作業（GitHub issue 101 → 102、issue 114）から始め、直す側も並行して進めると決めた。issue の「順番」にある issue 113 は閉じている。

## 先に決めた、保証すること

- `install.py` は Codex を起こさず、利用者の Codex の設定に書かない。これは `install.py` のコードに `codex` を起こす所が無いことで成り立ち、PATH に `codex` の代わりを置いた試験で確かめる。
- `.codex/hooks.json` の PDH の項目を足したか変えた実行では、導入の出力に `/hooks` で信頼することを言う1行がいつも出る。`.codex/hooks.json` を書く所は `migration.py` の Stop hook の登録と、stage 版の SessionStart の補助の書き換えだけで、どちらも PDH の項目なので、`.codex/hooks.json` が導入の予定の変更に入ったかで決める。
- Codex を PM にする利用者が `/hooks` で信頼しなければ、Codex は PDH の Stop hook を何も表示せずに飛ばす。これは Codex の決まりで、`docs/known-limits.md` に書く。
