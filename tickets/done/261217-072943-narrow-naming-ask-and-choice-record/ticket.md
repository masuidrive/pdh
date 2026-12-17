---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞る（決まりの監査の候補 8・9、GitHub issue 252）"
created_at: "2026-12-17T07:29:43Z"
started_at: 2026-12-17T07:37:49Z # Do not modify manually
closed_at: 2026-12-17T10:48:36Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 変えること（GitHub issue 252）

決まりの監査（`tickets/done/261216-160931-rule-reason-audit/` の `report.md` 38〜39 行、`audit.tsv` 57・61 行）で「手間を減らせそう」（cheaper-candidate）とした 2 件の、PM が従う `skills/pdh/SKILL.md` の文を直す。12/17、依頼者が 2 件とも直すと決めた（依頼者の答え「go: 1〜9」）。この決定が依頼。

1. 「記録と文面の言葉」の「新しい呼び名が要るときは先に利用者に確かめ」（`3657215f` で入った）。新しい呼び名が要るたびに人に 1 回聞くことになる。Brief の費用の行は、人が答える問いを「AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」としている。製品の文書にすでに呼び名があれば PM はそれを使い、人に聞くのは製品の文書に無く本人にしか決められない呼び名のときだけにする。
2. 「質問と引き継ぎ」の「選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書く。」（`7c83a2ee`、GitHub issue 137 で入った）。答えが 1 つに決まる選択でも毎回 1 行書くことになり、試験をどのコマンドで始めるかのような選択まで記録が増える。書くのを、AC の扱いが変わる選択と、前の返事をもとにした選択だけにする。決まりで答えが決まる問いを PM が聞かずに選ぶ向き（`7c83a2ee` で依頼者が決めた）は変えない。

## 確かめ方

LLM（PM）が従う文の変更なので、PM を走らせた 1 回の結果では決めない（`AGENTS.md` 19 行）。規則を弱める変更で、足す・強める変更ではない（`AGENTS.md` 17 行の再現は要らない）。文の中身（何を聞く・何を書くか）と、既存の記録や検査（`pdh.py` が数える `progress.md` の行など）が変わらないことで確かめる。

## 今の main で分かったこと（12/17、main 206b6863）

- `skills/pdh/SKILL.md` は 8,642 文字で、`tests/gate/test_pdh_status.py` の `test_skill_describes_parallel_readers_and_suite` の上限 8,642 と同じ。2 つの文を書き換えると増える。
- 155 行の文は `tests/gate/test_pdh_status.py` の `test_skill_records_choices_when_the_rules_determine_the_answer` が文面で調べている。
- `pdh.py` は、PM が決まりで選んだことを書いた `progress.md` の行を数えない（ラベルが無い。`docs/known-limits.md` 68 行）。合意の人の番の案内（`scripts/pdh_status.py` 1204 行）は、合意の依頼に「選んだことを書いた行にあるもの」を見せるよう PM に言う。
- `ac-read` の行の処置の欄に「どれにしたかと決めた決まり」を書く決まり（`scripts/pdh_status.py` 470 行、`scripts/README.md` 95 行）は別の決まりで、今回は変えない。
