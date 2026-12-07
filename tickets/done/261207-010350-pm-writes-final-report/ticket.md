---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "<report> を会話に出させるのをやめ、報告は PM が最後の説明と選択（完了承認の依頼）で書く。書き方のプロンプトは .pdh-config.json の prompts.report で置き換えられる（GitHub #115）"
created_at: "2026-12-07T01:03:50Z"
started_at: 2026-12-07T01:48:53Z # Do not modify manually
closed_at: 2026-12-07T03:10:19Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 報告は PM が最後の説明と選択で書く

[完了条件](scope.md)

## 解決したいこと

依頼者が完了を決めるときに読むのは、最後の説明と選択（完了承認の依頼）。そこに、達成したこと、確かめ方、知っておいてほしいことが入っていればよい。今は、`pdh.py next` がステップの変わり目ごとに `<report>` の本文を作り、PM がそれをタグごと会話に出すまで Stop hook が止める。

GitHub #115 の本文に書かれた、起きたこと（ベンチ5本と、pdh 自身を製品にした実走1本の記録）:

- 6本で PM を止めた13回のうち8回が `<report>` の判定で、そのうち6回は最後の完了承認を求める所だった。
- 止められる直前に、PM は自分の言葉で経過を伝えていた。hook はタグと `n=` の付いた本文だけを数えるので、それでも止めた。止められたあと、PM はたまった報告を1番から並べ直した。
- `next` が作る報告の本文は「どの commit で何を実行し、どの記録があるか」で、PM がしたことと結果（見つかった誤りの中身など）は入っていない。最後の説明に要る中身は、commit された記録（scope.md、progress.md、evidence.md、requests.md）にある。

## 依頼者が決めたこと（#115 の本文とコメント）

- 報告は最後に PM が書く。書く場所は最後の説明と選択（完了承認の依頼）。人はチャットでそれを見る。issue の bot は、それを issue に返信する。
- 途中経過は、`<report>` などのタグで囲わずに、PM がふつうに話す。
- `pdh.py next` は報告の本文（どの記録に何があるか）を作らない。close のステップでは、報告の書き方のプロンプトと、読む記録のファイル名を出し、PM が記録を調べて書く。
- 報告の書き方のプロンプトは `.pdh-config.json` の `prompts.report` に書く。デフォルトのプロンプトは pdh の側に持ち（今 `scripts/pdh_status.py` の承認の項目にある中身）、INSTALL.md にも載せる。製品が `prompts.report` を書けば、デフォルトをそれで置き換える。pdh を更新すると、置き換えていない製品には新しいデフォルトが届く。
- 会話全体の口調と言語は製品の AGENTS.md と CLAUDE.md に書く（pdh はここに何も足さない）。
- 確かめ方のうちベンチは走らせない（依頼者の決め方: ベンチの1回の結果は、決める理由にも先送りの理由にもしない）。確かめるのは試験と全体試験。
