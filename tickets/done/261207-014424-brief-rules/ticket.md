---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Brief を作るときと変えるときの決まりを、PM が読む文書に置き、合意を聞く番で Brief の差分を status と next が出す（GitHub #123）"
created_at: "2026-12-07T01:44:24Z"
started_at: 2026-12-07T03:24:36Z # Do not modify manually
closed_at: 2026-12-07T04:31:35Z # Do not modify manually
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

どれも監督の Claude が選んだ。依頼者が自分で答えたのではない。依頼者はあとで確かめ、必要なら戻す（記録は `requests.md` の Q5〜Q7 と Q9 の返事）。

- Q5（会話の Q171）=2（PM の推奨は 1）: 決まりは新しい `skills/pdh/references/brief.md` に置き、合意を聞く番で Brief が変わっていれば `status` と `next` が差分を出す。加えて、`pdh.py request open` が、その番の依頼に差分の `+` と `-` の行が全部入っていなければ、番号を取らずに断る。
- Q6（会話の Q172）=1: SKILL.md の Brief の書き方の3文は、意味を変えずに brief.md へ移す。「数字で書く」と pdh 自身の Brief の食い違いは前からあるので、このチケットでは直さず、起票の候補にする。
- Q7（会話の Q173）=1: 入れ替えた製品と Codex のリンクから brief.md を読めることは AC に入れる。bot の合意のコメントと、理由を commit message に残すかは、AC にも known-limits にも書かない。
- Q9（会話の Q175）=2: 5つ目の AC を直す。`request open` は、開こうとする依頼の本文か、`requests.md` にすでにある人間宛ての依頼の本文のどれか1つに、差分の行が全部入っていれば開く（合意を聞く番の依頼のどれにも差分を入れる必要は無い）。
