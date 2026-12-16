---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験のあいだに PDH が tickets/ を書き換えるので、作業ツリー全体を比べる製品の全体試験は通っても失敗する（GitHub issue 226）"
created_at: "2026-12-16T05:46:20Z"
started_at: 2026-12-16T06:11:28Z # Do not modify manually
closed_at: 2026-12-16T06:42:13Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 製品の全体試験が tickets/ を比べると、全体試験の最中の PDH の記録で失敗する

GitHub issue 226（本文は監督が書いたもので、依頼者の言葉ではない）: PDH を入れた製品で、製品の `scripts/test-all.sh` が試験の前後で作業ツリー全体（`tickets/` を含む）を比べていると、全体試験の最中に PM が `worker wait` で別の worker を待つとチケットの `workers.json` が書き換わり、`request close` で返事を記録すると `requests.md` などがチケットに commit されるので、試験がすべて通っても全体試験が「作業ツリーが変わった」で失敗する。PDH 自身の比較（`scripts/pdh.py` の `suite_entry`）は `tickets/` を比べないので起きない。`INSTALL.md` には、製品の検査で `tickets/` を比べないように、という説明が無い。12/16 に別の製品から1回報告があった。1回の損失は全体試験1回分（その製品では 25〜50 分）と調べる手間。

今の main（be2a1be1）でも起きる。使い捨ての repo に `install.py` で入れ、試験の前後で `git status` と HEAD を比べる `scripts/test-all.sh` を置いたチケットの worktree で、本体の途中に `request close` を打つと `progress.md`・`requests.md` の commit で、`worker wait` を打つと `workers.json` の変更で失敗した。比べる範囲から `tickets/` を除いた `scripts/test-all.sh` は、同じ場面で通った。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。issue が報告している製品の repo は読まず触らず、再現は使い捨ての repo で行う（監督の指示）。issue の直し方の候補2つ（`workers.json` を作業ツリーの外に置く／`INSTALL.md` に書く）はどちらにするか決まっていない。

## 結果

- 依頼者は候補 A（`INSTALL.md` に書く）を選んだ（Q1=1、依頼者の答え）。`workers.json` を作業ツリーの外へ移す候補 B は、`request close` と PM の記録の commit で落ちる場面が残り、commit される記録を外へ出すことになるので採らなかった。
- `INSTALL.md` の全体試験の段落の後に、全体試験のあいだも PDH が `tickets/<名前>/` を書き換えることと、製品が自分で前後を比べるときは作業ツリーの変更と試験中の commit の両方で `tickets/` を除くことを書いた。例は `git status --porcelain --untracked-files=all -- ':/' ':(top,exclude)tickets'` と `git diff --no-relative --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'`。
- 反例の読み手が、`diff.relative=true` の repo でサブディレクトリから流すと `git diff` の例が `tickets/` の外の commit を見落とす場面を見つけた。再合意（Q2=1、監督の Claude が依頼者に代わって選んだ）で例に `--no-relative` を足した。
- `docs/known-limits.md` に、全体試験のあいだの `tickets/` の書き換えの制約を1行足した。PDH のコード（`scripts/`・`install.py`）は変えていない。
- チケットの試験（`tests/test-ticket-local.sh`）は、使い捨ての製品で本体の途中に `request close` と `worker wait` を打ち、`tickets/` を含めて比べる台本が落ち、例のとおり除く台本が通ることを確かめる。

[完了条件](scope.md)
