---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH の更新で配布物から消えたファイルを製品から消すとき、中が空になった pdh/ の下のディレクトリも消す（GitHub issue 219）"
created_at: "2026-12-16T03:11:25Z"
started_at: 2026-12-16T03:16:50Z # Do not modify manually
closed_at: 2026-12-16T04:37:02Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# PDH の更新で中が空になった pdh/ の下のディレクトリを消す

GitHub issue 219（本文とコメントは依頼者の側が書いたもの）: 製品の人が PDH を更新し、配布物からディレクトリごとファイルが消えると、消えたファイルが入っていたディレクトリが製品の `pdh/` の下にファイルの無いまま残る。12/15 に `github-bot/` が配布物から消えた版へ更新した製品で、`pdh/github-bot` とその下の5つのディレクトリが残った（コメントにもう1件、別の製品で同じ6つ）。git は空のディレクトリを追わないので、`git status` にも、更新後の `install.py --check` にも出ない。

今の main で再現した（progress.md の ac-check）。`install.py` の `Plan.apply` は消すファイルを退避の場所へ移すだけで、入っていたディレクトリを消さない。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足すコードは AC に要る最小にする。

[完了条件](scope.md)
