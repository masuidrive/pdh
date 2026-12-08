---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "証拠を取ったあとに ticket.md へ結果をまとめても、証拠・全体試験・完了承認の取り直しを求めない（GitHub issue 149）"
created_at: "2026-12-08T06:55:47Z"
started_at: 2026-12-08T07:06:24Z # Do not modify manually
closed_at: 2026-12-08T09:06:04Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# ticket.md へ結果をまとめると証拠の取り直しを求められる

[完了条件](scope.md)

## 解決したいこと（GitHub issue 149）

PDH のチケットで、AC ごとの証拠を取ったあとに `ticket.md` へ結果のまとめを書いて commit すると、`pdh.py status` と `next` が `PDH-verify-behavior` に戻り、AC ごとの証拠と全体試験の取り直しを求める。close の前の `pdh.py ready` も止まる。`ticket.md` は製品ではなくチケットの記録なので、`progress.md` と同じく、書き換えても取り直しにならないのが本来の動き。

`ticket.sh` が出す AI 向けの手引き（`./ticket.sh prompt` の「Closing Tickets」の「Before closing」）は、閉じる前にチケットの内容と作業の結果をまとめるよう求めている。手引きどおりに進めた PM がこの場面に当たる。2026-12-08、GitHub issue 141 のチケットで起きた（PM は `ticket.md` を元に戻し、結果を `progress.md` と完了承認の依頼に書いた）。

## 今のコードで分かったこと（main 699bb77）

- 証拠・反例・差分レビューの行、`suite-pass`、`approval` の行は、どれも `scripts/pdh.py` の `check_revision` で「記録が指す版から HEAD までに変わったファイルが、許したものだけか」を調べる。許すものは `exclusions()`（288〜301 行）が作る、チケットの `RECORDS`（56〜57 行: `scope.md`・`evidence.md`・`checklist.md`・`suite-pass`・`progress.md`・`decision.json`・`coverage-results.json`・`workers.json`・`requests.md`）と、`pdh-prose.txt` に載る説明の文書。`ticket.md` は入っていない。
- `scripts/pdh_status.py` は 986 行で同じ `exclusions()` を使い、1004 行の `observed` で証拠（1068 行）・反例と差分レビュー（1028 行）・`suite-pass`（1103 行）・`approval`（1130 行）を調べる。`ready`（`scripts/pdh.py` 979〜994 行）も同じ。
- ステップの判定に使う製品の差分（`product_paths`、278〜284 行）は `tickets/` の下をすべて除くので、`ticket.md` を変えても「実装」のステップには戻らない。戻るのは上の照合のため。
- 使い捨ての repo で、証拠・反例・差分レビュー・`suite-pass`・`approval` をそろえ、`status` が `PDH-close-ticket waiting=agent` を返す状態を作って確かめた。`progress.md` に結果のまとめを足して commit しても同じ。`ticket.md` の本文に足して commit すると、`status` と `next` は `step=PDH-verify-behavior`（`validated files differ since <証拠の版>: 'tickets/<名前>/ticket.md'`）、`ready` は `validated files differ since <suite-pass の版>: 'tickets/<名前>/ticket.md'` で止まる。`ticket.md` と製品のファイル（`app.txt`）を一緒に変えると、どちらも両方のファイルを挙げて止まる。
- `./ticket.sh close` は、作業ツリーがきれいかを確かめたあとで `pre_close_command`（`pdh-ticket-ready.sh` → `pdh.py ready`）を呼ぶ。
- `ticket.md` の frontmatter の `base_branch` は close 先を決める（`close_base_branch`、170〜184 行）。close 先とのぶつかりは `ready` が close のときの作業ツリーの `ticket.md` で調べる。完了承認の依頼は close 先を示していない。

## この issue の範囲（監督から受けたもの）

- 直すのは issue の「起きること」だけ。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- `ticket.sh` は上流のものを改変しない（`AGENTS.md`）。手引きの文は変えない。
- 並行している GitHub issue 159・156・150、157、158・160、161、162 のチケットも `scripts/pdh_status.py`・`pdh_next.py`・`pdh.py`・`skills/pdh/SKILL.md` を変えうる。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
