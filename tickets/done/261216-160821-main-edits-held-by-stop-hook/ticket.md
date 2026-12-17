---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "製品の main の作業ツリーに、許したもの以外の変更（追跡しているファイルの変更と、git が無視しない新しいファイル）があれば、PDH のコマンドを打っていない会話でも Stop hook が終了を止め、文の決まりで製品のファイルは ./ticket.sh start で作ったブランチでだけ変えると伝える（GitHub issue 239）"
created_at: "2026-12-16T16:08:21Z"
started_at: 2026-12-17T01:56:17Z # Do not modify manually
closed_at: 2026-12-17T03:26:25Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 製品のファイルを main で書き換えた会話を Stop hook が止める

[完了条件](scope.md)

GitHub issue 239。直す形は依頼者が 12/16 に決めた（文の決まりと Stop hook）。
