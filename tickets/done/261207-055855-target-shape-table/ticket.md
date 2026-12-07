---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh の部品ごとに満たす AC を書き、無くす部品とまとめる部品の候補を表にする（目指す形の表。GitHub #131）"
created_at: "2026-12-07T05:58:55Z"
started_at: 2026-12-07T06:14:32Z # Do not modify manually
closed_at: 2026-12-07T08:05:59Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 目指す形の表を作る

[完了条件](scope.md)

## 解決したいこと（GitHub #131 の本文）

simple は「Brief を達成するための AC を、最小のコストで実現すること」と決めた（12/05 の依頼者の定義）。しかし、この定義で pdh のどの部品を残し、どれを無くすかを決めた表が無い。表が無いので、issue を1つずつ直しても、目指す形に近づいているかを数えられない。

このチケットでは、目指す pdh の形を表にする。文書だけを作り、コードは変えない。

## 作るもの（#131 の本文）

- pdh の AC の一覧。Brief を達成するために pdh が満たすことを、Brief の行ごとに書く。
- 部品ごとの表。ステップ、記録、検査、読み手、SKILL.md の節ごとに、どの AC を満たすかを書く。どの AC にも当たらない部品は無くす候補にし、同じ AC を満たす部品が2つ以上あればまとめる候補にする。無くす部品とまとめる部品には、その AC を残りのどの部品が満たすかを書く（性能を落とさないため）。
- コストの数。走らせずにコードと文書で数えられるもの（ステップ、記録、検査、読み手の種類、SKILL.md の文など）を、今の形と目指す形で並べる。今の数は、このチケットを始めたときの main で数える。
- 表と issue の対応。開いている issue を、表のどの行に当たるかで並べ直す。どの行にも当たらない issue は閉じる候補にする。

## しないこと（#131 の本文）

- 部品を実際に消したり、まとめたりすること（表をもとに、別のチケットでする）。
- Brief を変えること（変える必要が出たら、依頼者に聞く）。
- ベンチを走らせて数を測ること。

## 合意のときに決めること（#131 の本文）

- 文書だけのチケットの AC を、PDH-verify-behavior でどう確かめるか。

## 依頼者の決め方（このチケットで使うもの）

- simple とは、Brief を達成するための AC を、最小のコストで実現すること（12/05）。コストが減ったかは、走らせずにコードと文書で数える（ステップ、記録、検査、読み手の種類、SKILL.md の文）。
- `AGENTS.md` が `skills/pdh/SKILL.md` から消さないと決めている3つ（流れ図と各ステップの名前・目的・成果物・次へ進む条件、`ac-check` の工程と検査、会話を引き継がない読み手2か所）は、表で無くす候補にしない。表に載せ、満たす AC と「AGENTS.md が残すと決めている」ことを書く。
- 12/07 の時点で、#120・#129（261206-134200-check-against-ac-after-agreement）、#113・#109（261206-161232-suite-runs-once-per-tree）、#115（261207-010350-pm-writes-final-report）、#123（261207-014424-brief-rules）、#122（261207-021659-file-issue-skill）は手元の main に入っているが、push しておらず、GitHub の issue は開いたまま。表と issue の対応では「手元の main で済み、push と issue を閉じるのを待つ」として扱う。

## 今の PDH で確かめたこと（main 5619f58）

- 表を `tickets/` の下に置くと、PDH の流れが PDH-implement-change から進まない。`pdh.py status` は、初回合意からの差分のうち `tickets/` の下と PDH が導入したもの（`pdh/` など）と `pdh/scripts/pdh-prose.txt` に載った文書（今は `docs/known-limits.md` だけ）を除いたものを製品の差分と数え（`scripts/pdh.py` の `product_paths` と `exclusions`、`scripts/pdh_status.py` の PDH-implement-change の判定）、無ければ PDH-implement-change で止まる。
- `tickets/` の外に置いた文書は、導入と PDH の入れ替えで製品の `pdh/` の下に配られる。`install.py` が配らないのは `PRODUCT_ONLY_DIRS`（`pdh/`、`tickets/`、`.claude/`、`.agents/`、`.codex/`）と `PRODUCT_ONLY_FILES` だけ。今の `docs/` には `known-limits.md` だけがあり、製品に `pdh/docs/known-limits.md` として配られている。
- そのため表は `docs/target-shape.md` に置く（scope.md の AC）。`tools/check-links.py` がこの文書のリンクも確かめる。
