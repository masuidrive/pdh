---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "pdh の repo の commit から製品へ入れても、repo が製品として持つファイルを製品の pdh/ に置かない（GitHub #126）"
created_at: "2026-12-06T03:07:41Z"
started_at: 2026-12-06T03:41:31Z # Do not modify manually
closed_at: 2026-12-06T04:40:03Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# pdh の repo の commit から製品へ入れても、repo が製品として持つファイルを製品の pdh/ に置かない

[完了条件](scope.md)

## 解決したいこと

pdh を pdh で作るため、pdh の repo に pdh を入れて commit した（3aa5eae）。そのため repo は、配布するファイルのほかに、製品として持つファイル（入れた PDH の写し `pdh/`、チケットの記録 `tickets/`、`.pdh-install.lock` など）も追跡している。インストーラーは配布元の commit が追跡するファイルを全部製品の `pdh/` の下に置くので、この commit とそのあとの commit から製品へ入れると、製品に `pdh/pdh/` や `pdh/tickets/` ができる。手元の main を公開の main に push すると、main から PDH を入れたり入れ替えたりするすべての製品でこれが起きる。（GitHub #126）

pdh の repo 自身の `pdh/` を repo の commit から入れ直しても、同じ理由で `pdh/pdh/` ができる（入れ直すたびに1段ずつ深くなる）。#125 はこれを避けるため、repo が製品として持つファイルを外した配布元の写し（親の無い commit）から入れ直した。そのため、repo の `.pdh-install.lock` が記録する配布元の commit（27d3efc）は、どのブランチの履歴にも無い。

## 依頼者が決めたこと

- 自分で作ったバグは、そのチケットの中で直す。#125 の残る問題のうちこの件は、#125 ではなく pdh の repo に pdh を入れた準備の commit（3aa5eae）から起きているので、起票し、#125 のすぐあとにチケットにして直す（12/06、会話の問いに「1」）。
- この件を pdh flow で始める。T0（3aa5eae）と #125 を push できるのは、この件を直してから（12/06、会話の Q143=1）。push は依頼者が言ったときだけ。
- 製品の CLAUDE.md・AGENTS.md の扱いなど、#125 で決めたことは変えない。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。lock の `release` が main の履歴にある commit を指すようにするため。製品が新しいバージョンの PDH に入れ替えるのと同じ作業で、チケットの外で行う。

チケットの中では入れ替えない。`./ticket.sh close` は squash merge なので、チケットのブランチの commit は main の履歴に残らない（#125 のブランチの 3c92859・a1e2128・bc7b261 はどれも main の祖先ではない）。チケットの中で入れ替えると、lock はまた main の履歴に無い commit を指す。また、合意のあとに `pdh/` を入れ替えると、gate が差分レビューから記録の取り直しを求める（docs/known-limits.md）。

## このチケットで扱わないこと

- 手元の main の push。
- 配布元の `.gitignore` に T0 と #125 が足した行（`current-ticket` など）。製品の `pdh/.gitignore` に入っても、効くのは製品の `pdh/` の中だけで、製品の動きを変えない。
- `pdh/pdh/` のできた commit から PDH を入れてしまった製品の後始末。手元の main は公開していないので、そうした製品は無い。
- #125 の起票の候補のうち、手で書き足した AGENTS.md に出る note の件（別に起票する）。
