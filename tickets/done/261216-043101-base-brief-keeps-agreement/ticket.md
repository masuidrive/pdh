---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意のあとにベースのブランチを取り込んで入った Brief の変更を、合意した版との違いに数えない（GitHub issue 186）"
created_at: "2026-12-16T04:31:01Z"
started_at: 2026-12-16T04:38:45Z # Do not modify manually
closed_at: 2026-12-16T05:35:05Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意のあとにベースのブランチから取り込んだ Brief の変更で、再合意を求めない

GitHub issue 186（本文は監督が書いたもので、依頼者の言葉ではない）: 初回合意を済ませたチケットの PM が、ベースのブランチとのぶつかりを直すためなどに main を取り込むと、そのあいだにほかのチケットが Brief を変えて main に入っていた場合、`pdh.py status`・`pdh.py next` は Brief が合意した版と違うとして再合意の番（`step=PDH-agree-scope`、`missing: 合意した版の Brief・scope・ac-check（…）`）を返す。依頼者がその Brief の変更をほかのチケットで選んで合意していても同じで、PM は同じ答えをもう一度求めることになる（Brief の費用の行「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」）。12/09 にチケット 261208-204204-unagreed-done-and-limit-links で1回起きた。

今の main（5b7f16c2）の scripts でも起きる。`scripts/pdh.py` の `check_tree` が HEAD の Brief を合意した版の Brief とそのまま比べるため。ベースから取り込んだ変更を差し引く仕組み（`BaseComparison`）は、証拠の照合と PDH が入れたパスの検査では既に使っている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

合意のあとにチケットの枝でベースのブランチを `git merge` で取り込んだとき、Brief を合意した版（再合意の版）の「比べる木」（合意した版と、HEAD とベースのブランチの merge-base を合わせた木。製品の差分・読み手・完了承認の `git diff` が使うもの）の Brief と比べるようにした。ほかのチケットがベースで入れた Brief の変更は、`status`・`next`・`ready` が再合意を求める理由にならない。チケットが合意で Brief を変えていてぶつからずに合わさる場合と、再合意のあとに取り込む場合も同じ。チケットの枝で合意のあとに Brief を書き換えたとき、ぶつかった Brief を手で直したとき、手元にベースのブランチか `.ticket-config.yaml` が無いときは、今と同じく再合意を求める。

- 製品の変更: `scripts/pdh.py`（`BaseComparison.brief` を足し、`check_tree` がそれと比べる。`status` は合成した木を `temporary_objects` に作り object を残さない）、`scripts/pdh_status.py`（呼び出し1行）、`scripts/README.md`（表の1行）、`docs/known-limits.md`（合意で受け入れた2行: ベースから入った Brief の変更は完了承認の差分にも出ないこと、手元のベースや設定が無いときなどは今と同じく再合意になること）、`tests/gate/test_pdh_status.py`（7つの試験）。
- 確かめたこと: gate の8つの試験が候補版で通った。チケットの試験は、この版で7件通り、直す前の版（544ac1ff。scripts は 5b7f16c2 と同じ）の scripts で13の場面が Brief の違いで落ちた。全体試験は suite-2（0272c8d0）で通過。差分の読み手は2回とも指摘なし。
- 途中で AC 1 を再合意した（Q3=1、会話の Q1061）: 反例の読み手が、coverage の検査がある製品では取り込む前の coverage の結果が古くなり、AC 1 の取り直す記録（証拠・counterexample・suite-pass）だけでは完了承認に進まない場面を挙げた。前からの振る舞いで、AC 1 の一覧から coverage の結果が抜けていたので、AC 1 に足し、その場面の試験を足した（コードは変えていない）。
- 扱わなかったこと: coverage の照合（`scripts/pdh_coverage.py` の `verify`）が比べる木を使わず、ベースを取り込むたびに coverage の結果を取り直すこと（監督が起票する）。完了承認の依頼にベースから入った Brief の変化を載せること（合意の Q2=1 で載せないと決めた）。
- 合意・再合意・完了承認の返事は、どれも監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。
