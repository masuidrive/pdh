---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Brief を作るときと変えるときの決まりを、PM が読む文書に置き、合意を聞く番で Brief の差分を status と next が出す（GitHub #123）"
created_at: "2026-12-07T01:44:24Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# Brief を作るときと変えるときの決まりを作る

[完了条件](scope.md)

## 解決したいこと（GitHub #123 の本文）

Brief を作るときと変えるときの決まりが無いので、次のことが起きる。

- Brief を作るとき、agent が製品を使う人の目で書かず、製品の中の仕組みや実装の手順を書く。
- Brief を誰がいつ変えてよいか、変えた理由をどこに残すかが決まっていない。agent が頼んだ人の知らないうちに Brief を変えても、止める決まりが無い。

## 起きたこと（#123 の本文。見た版は main 19cce4c）

- pdh 自身の `product-brief.md` は、「別の読み手が、利用者が困る操作とその確認方法を検討できる」のように、pdh の中の仕組みを書いている。
- 2026-12-05 に pdh の Brief を書き直したとき、agent は次の文案を出し、作者に直された。
  - 困り事を、1つの会話で見えた症状だけから取った。
  - pdh の中の仕組み（読み手、記録、読み直しの上限）を書いた。
  - バグ（AC の中の誤り）を許せる失敗に置いた。
  - 「見つかったら頻度に関係なく直す」と書いた。これでは見つかるたびに直しが増え、終わらない。
- Brief の書き方の注記（Who の「どんな状態の人が、どんな場面で使うか」など）は、11/26 の cc95056 で Brief の雛形と一緒に消えた。今あるのは `skills/pdh/SKILL.md` の1文だけ。

## 今の PDH で確かめたこと（main 9b6a2c7）

- 初回合意のあとに Brief を変えると、`status`（毎回）と close の gate（`ready`）が、依頼者の返事つきの `re-agreement` の行を求めて止まる（`scripts/pdh.py` の `check_tree`、試験 `tests/gate/test_pdh.py` の `test_changed_brief_requires_committed_current_reagreement`）。
- 初回合意の前に変えた Brief は、そのまま合意の commit に入る。合意を聞く番の `status` と `next` は「誰が何をできるようになるか・AC の全文・今回やらないこと・確かめられなかった前提」を見せるよう言うが、Brief が変わったかは言わない。
- #123 が挙げた pdh 自身の Brief（19cce4c）は、ead5688（12/05）と 1b37156（12/06）で書き直してあり、今の Brief には「別の読み手」などの仕組みの行は無い。

## 依頼者が決めたこと

（合意を聞くときに、ここへ写す）
