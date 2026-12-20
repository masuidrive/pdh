# 完了条件

- 同じ clone の2枚以上のチケット（同じ作業ツリーのチケットでも、別の worktree のチケットでも）で `pdh.py request open` を打つと、取る番号（1行目の `id=Q<n>` と `<request id="Q<n>">`）は、そのときその clone のどの作業ツリー（main の作業ツリーと、`git worktree list` に出るすべての worktree）の、どのチケット（`tickets/` と `tickets/done/` の下）の `requests.md` にある番号よりも大きい。そのチケットの番号の次から振り直さない
- 2つの worktree の別々のチケットで `request open` を同時に打っても、同じ番号を取らない。番号を取る順を守る lock のファイルを作れないか開けないとき（sandbox が書き込みを止めたときを含む）も依頼は記録し、同時に打つと番号が重なりうることを `note:` で知らせる
- `pdh.py request open --id Q<n>` は、n が1つ目の AC の番号の最大より大きければ、その番号で依頼を開く（会話の側で振った番号を、記録の番号にそのまま使える）。そのあとの `--id` なしの `request open` は、n より大きい番号を取る。n がその最大以下か、`Q` に続く1以上の整数でなければ、`error=` の1行と終了値 2 で断り、`requests.md` と `progress.md` に何も書かず commit もしない
- あるチケットで取った番号を、別のチケットの `request close`・`update`・`cancel` に渡すと、`error=no-request` と終了値 2 で断り、記録を書かない（番号が clone の中で重ならないので、別のチケットの問いへの返事として記録しない）
- 変える前に書いた記録は、変えたあとも同じに読める。この repo の `tickets/done/` のすべてのチケットで、`pdh.py request show` と `request show <番号>` の出力が、変える前の `pdh.py`（main の 26234411）と同じになる。`pdh.py relabel --check` と `checks/closed-with-acceptance.sh` も、変える前と同じ終了値と出力で終わる。変える前に Q1・Q2 を開いた作業中のチケットで次に開く依頼は、1つ目の AC の番号の最大より大きい番号を取る
- `scripts/README.md` の `request` の説明（「そのチケットで最後に発行した番号の次」）、`USAGE.md`、`skills/pdh/SKILL.md` の「質問と引き継ぎ」が、上の振る舞いと食い違わない。`docs/known-limits.md` に、番号が重ならないのは同じ clone の作業ツリーにある記録の中だけであること（別の clone、消した worktree、取り込んでいないブランチの記録、PDH の外で振った番号とは重なりうる。会話の側で番号を振るなら `--id` で渡す）を、見直す条件を付けて1行足す
- 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
