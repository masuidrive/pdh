---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "読み手の checkout に、資料から外したチケットの記録を置かない（GitHub issue 135）"
created_at: "2026-12-07T12:43:51Z"
started_at: 2026-12-07T13:12:39Z # Do not modify manually
closed_at: 2026-12-07T14:21:24Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手の checkout に、資料から外したチケットの記録を置かない

[完了条件](scope.md)

## 解決したいこと（GitHub #135）

pdh が、会話を引き継がない読み手（合意の前に AC を読む読み手、差分を読む読み手など）のために作る checkout に、チケットの記録（`progress.md`、`evidence.md`、`checklist.md` など）が入っている。そのため、読み手に渡す資料から外した記録（AC の前提を確かめた `ac-check` の行、実装者の説明、試験の結果）を、読み手が checkout の中を探して読める。`scripts/README.md` は、差分の読み手に「実装者の説明と試験の結果は渡りません」と書いている。

2026-12-07、合意の前の AC の読み手 `ac-read-1`（claude、目指す形の表のチケット）が、結果に「資料には ac-check を入れていないとあるが、repo の progress.md を読んだ」と書いた。読み手が PM や実装者の見立てに引っぱられると、読み手を独立させた意味が薄れ、AC の漏れや差分の問題を見逃すことがある。

## 今のコードで分かったこと（main dd29014）

- 読み手（`implement` 以外の役割）の checkout は `scripts/pdh_worker.py` の `reader_tree` が `git worktree add --detach` で対象の commit から作る。`launch` が読み手の役割ならこれを呼び、CLI をその checkout で起こす。Claude と Codex で同じで、前の会話を続ける修正の差分の読み手も同じ関数で作り直す。checkout は対象の commit をそのまま写すので、作業中のチケットの記録のファイルも入る。
- 読み手に渡す資料は `scripts/pdh_next.py` の `material` が記録と差分から作り、checkout は読まない。差分は `diff_section` がチケットの記録のファイル（`scripts/pdh.py` の `RECORDS`）を除いて作る。`scope.md` は AC として資料に入り、反例の資料は `tickets/<名前>/tests/` を名指す。
- 終わった読み手の checkout は `retire_tree` が `git status --porcelain` で「読み手が変えた」を調べてから消す。checkout から記録のファイルをただ消すと、ここが誤って知らせる。
- `ticket.md` は `RECORDS` に無く、差分の資料からも除いていない。ただし PDH のチケットの `ticket.md` には、PM が確かめたこと（「今のコードで分かったこと」）や作り方の案がよく入る。`skills/pdh/SKILL.md` は AC の読み手に「Brief と AC の全文だけを読ませる」と書き、別の進め方の読み手への依頼は「依頼の原文、Product Brief、今回の完了条件（AC）だけを読み」と書く。そのため、読み手の checkout では、作業中のチケットのディレクトリに資料が名指す `scope.md` と `tests/` だけを残す（PM の判断。ac-read-1 の R1）。AC が今のチケットの `ticket.md` の中身を前提にした例（`tickets/done/261205-140656-pdh-manifesto` の AC は「合意した commit の ticket.md」）は、`git show <commit>:<path>` で確かめられる。

## 使い捨ての製品で再現したこと

- PDH を入れた空の repo でチケットを起票し、印を入れた `ac-check` の行と `checklist.md` を commit して、偽の読み手（checkout の中を調べて書き出すだけの `claude`）を `pdh.py next` で起こした。checkout に `progress.md`・`checklist.md` があり、`grep -r` で印が出た。差分の読み手（`review`）でも `evidence.md`・`progress.md`・`checklist.md`・`workers.json` があった。
- 同じ checkout で、`git show HEAD:tickets/<名前>/progress.md` でも読めた。checkout は PM の作業ツリーの `tickets/<名前>/tmp/workers/<worker の名前>/tree` にあり、`../../../../progress.md` で PM の作業ツリーの記録を、`../../<ほかの worker>/result.md` でほかの worker の結果を開けた。`git worktree list` で PM の作業ツリーの場所が分かる。
- checkout の index で記録のファイルに `git update-index --skip-worktree` を付けてファイルを消すと、`find`・`grep -r`・`git grep` に出ず、checkout の `git status --porcelain` は空のままで、PM の作業ツリーの index と共有の Git の設定は変わらなかった（git 2.50.1）。`git show HEAD:<path>` と `git ls-files` には残る。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- 読み手は、今まで渡していた資料（Brief、AC、差分など）を今までどおり読める。読み手が仕事をするのに要るものを減らさない。
