---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "worker の記録 workers.json に、起こした人のホームの絶対パスと engine の会話の id を書かない（GitHub #128）"
created_at: "2026-12-06T05:12:55Z"
started_at: 2026-12-06T07:34:56Z # Do not modify manually
closed_at: 2026-12-06T10:15:18Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# worker の記録 workers.json に、起こした人のホームの絶対パスと engine の会話の id を書かない

[完了条件](scope.md)

## 解決したいこと

`pdh.py` が worker を起こすと、チケットの `workers.json` に、読み手ごとの `watched`（起こした人のホームの下の設定ファイル `~/.claude/settings.json`・`~/.codex/config.toml` の絶対パスと、中身の SHA-256）と、worker ごとの `session`（engine の会話の id）を書く。`workers.json` はチケットのディレクトリにあり、ほかの記録と一緒に commit されるので、製品の repo を共有・公開すると、作業した人のホームの絶対パス（OS のユーザー名を含む）と会話の id も出ていく。PDH を入れた製品のすべてで起きる。（GitHub #128）

pdh の repo に pdh を入れて pdh で作り始めたので、pdh の repo の閉じたチケット2つ（`261205-140656-pdh-manifesto`・`261206-030741-release-skips-repo-product-files`）の `workers.json` にも入り、12/06 に公開の main（e888ca6）へ push された。

PM が repo の外に置いた依頼ファイルを渡したときは、`request` にもその絶対パスが入る。Claude Code が一時ファイルの置き場として示すディレクトリは、名前に製品のパスを含むので、ホームの下の製品ならユーザー名が入る。

## 依頼者が決めたこと

- 公開した履歴は書き換えない。閉じたチケット2つの記録が公開されることを受け入れて push した（12/06、会話の Q146=1）。
- #128 を、T2 の前に #127 より先に直す（12/06、会話の Q147=1）。
- #128 を pdh flow で始める。PM が起票して AC を作り、AC の合意を聞くところで止まる（12/06、会話の Q148 に「いいよ」）。
- #125・#126 で決めたことは変えない。

## このチケットの記録の書き方

このチケットの間は、この repo に入っている `pdh/`（直す前の版）が worker を起こすので、`workers.json` に `watched` と `session` が入る。PM は `pdh.py worker wait` で worker を受け取ったあと、commit の前に、その worker の項目から `watched` と `session` の2つの欄を消す（依頼者の決まり: repo のファイルとチケットの記録に、手元のパスや個人の情報を書かない）。

- 消すのは `wait` で受け取ったあとにする。`wait` は、読み手を起こしたときの `watched` と今の設定を比べて、書き換えを知らせる。
- 消しても、次の worker が前の会話を再開するときは、前の worker の出力のディレクトリ（チケットの `tmp/workers/<名前>/`）から会話の id を読む（`continuing` の `session_of`。チケットの `tmp/reproduce.sh` で確かめた）。
- 依頼ファイルはチケットの `tmp/` に置く（`request` が repo の中の相対パスになる）。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。入れ替えるまでは、この repo で pdh を使うチケットのたびに、直す前の `pdh/` が `workers.json` にパスと会話の id を書く。チケットの中で入れ替えない理由は #126 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が差分レビューから記録の取り直しを求める）。

## このチケットで扱わないこと

- すでに公開した閉じたチケット2つの `workers.json`。理由は `progress.md` に書いた。
- 手元の main の push。
- PDH を入れた製品の、閉じたチケットの記録の後始末。
- チケットの `tmp/` を Git が無視しない製品で、出力の場所（`dir`・`tree`）が絶対パスになる場合（起票の候補。`progress.md`）。
