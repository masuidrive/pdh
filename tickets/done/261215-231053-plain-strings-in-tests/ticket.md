---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "試験の2か所でわざと分けて書いた文字列（PDH_STOP_HOOK、pr-merge）を、ふつうの文字列リテラルに戻す"
created_at: "2026-12-15T23:10:53Z"
started_at: 2026-12-15T23:18:49Z # Do not modify manually
closed_at: 2026-12-16T08:16:50Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 試験の2か所の文字列をふつうのリテラルに戻す

依頼者の依頼は「小さなチケットやって」。中身は、監督が依頼者に提案し、依頼者が了承したもの（監督から受け取った）。

前のチケット 261215-054537-drop-github-bot（GitHub issue 216）は、AC 6・7 の `git grep`（`tickets` と `pdh` だけを除き、`tests` を除いていなかった）を満たすため、試験の2か所で文字列をわざと分けて書いた。

- `tests/test_stop_hook.py` 181行: `retired_setting = {"PDH_STOP_" + "HOOK": "off"}`
- `tests/gate/test_pdh_status.py` 1441行: `obsolete_value = "-".join(("pr", "merge"))`

この2か所を、ふつうの文字列リテラル（`"PDH_STOP_HOOK"`、`"pr-merge"`）で書く。試験の振る舞いは変えない。

依頼に付いた決まり（監督から受け取った）:

- その AC は閉じたチケットのもの。今の repo の検査（`checks/`、`tools/checks/`、全体試験）がこの2語を `tests` で禁じていないことを確かめてから進める。禁じている検査があれば止めて監督に報告する。
- 製品の範囲を広げない。ほかの改善も、ついでの直しも入れない。見つけたバグはこのチケットで直さず、報告に書く。
- `pdh/`（この repo に入れた写し）はこのチケットで直さない。写しの入れ替えは別の commit で行う（前のチケットと同じ）。

[完了条件](scope.md)
