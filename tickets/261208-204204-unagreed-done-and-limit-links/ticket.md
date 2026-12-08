---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "合意していない done のチケットで、後のチケットの全体試験と close を止めない。完了承認の依頼に写す known-limits の行の相対リンクで、check-links を落とさない（GitHub issue 178・179）"
created_at: "2026-12-08T20:42:04Z"
started_at: 2026-12-08T20:56:45Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# 合意していない done のチケットで後のチケットが止まること（GitHub #178）と、承認の依頼に写す known-limits の行のリンク（GitHub #179）

[完了条件](scope.md)

## 解決したいこと（GitHub #178・#179）

どちらも 2026-12-09 に起きたものを、監督が起票した。依頼者は 12/09 に会話の Q469=1 で、#178・#179 を「1つのチケットにして、#170 と並行してすぐ直す」と決めた（原文: 「469=1」）。直し方は依頼者は決めていない。

- GitHub #178 の本文（監督が書いたもの）の起きること: 製品を変えずに終えたチケット（調べた結果だけを残すもの）を、`./ticket.sh start` をしないまま、main の上で `./ticket.sh close --no-merge <名前>` で `tickets/done/` に入れると、それより後に start したすべてのチケットで、`pdh.py next` が全体試験を起こさず、`needs:` に `pdh/checks/closed-with-acceptance.sh: check failed (exit 1): tickets/done/<名前>: suite-pass がありません。./ticket.sh reopen <名前> で戻し、…` を出す。同じ検査を通る `ready` も落ちるので close もできない。案内の `./ticket.sh reopen <名前>` は main の上では断られる。12/09 に GitHub #101 のチケットで1回起きた（7420faa。そのあと start した GitHub #171・#114 のチケットが止まった。514bdfe で cancel と同じ形に直した）。
- GitHub #178 のコメント（監督が書いたもの）: 直すときは、案内の `reopen` が使えない場合の直し方とあわせて、どこでこの検査を回すかも見直す必要がある。
- 監督が渡した #178 の起点: 案内どおりに打てば直せること、または、そもそも後のチケットが止まらないこと。
- GitHub #179 の本文（監督が書いたもの）の起きること: 完了承認の依頼を `pdh.py request open` で開くと、本文の最後の「合意のあとに known-limits に足した行」の節に `docs/known-limits.md` の行がそのまま `tickets/<名前>/requests.md` に写される。その行に `../INSTALL.md#stop-hook` のような相対リンクがあると、`tickets/<名前>/` から見た先が無くなり、`tools/check-links.py` と全体試験（`scripts/test-all.sh`）が落ちる。close したあとは main でも落ちる。12/09 に GitHub #114 のチケットで1回起きた（d98f887 から。PM が次の全体試験の前に気づき、known-limits の行からリンクを外した）。

## 今のコードで分かったこと（main 42e9a89 と、その使い捨ての clone で確かめた）

### GitHub #178

- `checks/closed-with-acceptance.sh`（製品に入る写しは `pdh/checks/` の同じ中身）は、`tickets/done/*/ticket.md` のすべてのチケットのうち、名前に `-CANCELED-` が無く、`uses_gate` に当たるもの（`scope.md` に `## independent-acceptance` の見出しがある、`first-agreement` の行の commit がこの検査を持つ版のもの、または起票した commit がこの検査を持つ版のもの）に、HEAD の `suite-pass` を求める。12/09 の GitHub #101 のチケットは `scope.md` が空で `first-agreement` の行も無く、起票した commit がこの検査を持つ版だったので挙げられた。
- この検査は、`pdh.py next` が全体試験を起こす前の検査（`scripts/pdh_next.py` 313 行の `ticket_validation("test")` → `scripts/pdh.py` の `run_ticket_checks`）と、`./ticket.sh close` の `pre_close_command`（`pdh-ticket-ready.sh` → `pdh.py ready`）で回る。`pdh.py status` が呼ぶ `ready` だけは、`PDH_STATUS_READY` でこの検査を外す。
- 使い捨ての clone で再現した: start していないチケットを main の上で `./ticket.sh close --no-merge` で done に入れると、検査は exit 1 で上の案内を出す。`./ticket.sh reopen --dry-run` は、main の上では「Refusing to reopen on the base branch」で、そのあと start したチケットの worktree では「Not on the ticket's branch」で断られる。`./ticket.sh reopen` は、チケットを done に移した commit がそのチケットのブランチにあるときだけ使える（上流の ticket.sh の設計。ベースブランチに届いたチケットは戻さず、続きは新しいチケットにする）。
- `ready` は `first-agreement` の行が無いチケットを通さない（`scripts/pdh.py` の `check_first_agreement`）。実装の worker も初回合意の前には起きない。合意していないチケットには、`ready` が確かめる AC も版も無い。
- 今の main の `tickets/done/` の、`-CANCELED-` の無いチケット39件は、どれも `first-agreement` の行と `suite-pass` がある。

### GitHub #179

- 「合意のあとに known-limits に足した行」の節は、`scripts/pdh_status.py` の `approval_sections` が、初回合意の版から HEAD までの known-limits の文書の `git diff` の `+` の行を、ファイルにあるとおりに並べて作る。`scripts/pdh_request.py` の `write_opening` がそれを依頼の本文の最後に足し、4字下げで `tickets/<名前>/requests.md` に書く。同じ節は完了承認の番の `pdh.py status`・`next` の `needs:` にも出る（`approval_needs`）。「ファイルにあるとおり」は GitHub #159 のチケット（261208-040609-approval-request-facts-and-marks）の AC で決めたもの。
- `tools/check-links.py` は、git の管理下と管理外（ignore を除く）のすべての .md の、バッククォートで囲んだ所と、バッククォート3つの囲みの外の `[文字](先)` を調べる。4字下げの行も調べる。
- 使い捨ての clone の d98f887 で、`check-links.py` は `tickets/261208-143805-codex-trust-by-user/requests.md:132: link target does not exist: ../INSTALL.md#stop-hook` で exit 1 になった。その1か所を `Stop hook の導入手順（`INSTALL.md#stop-hook`）` に書き換えると exit 0 になり、チケットを `tickets/done/` に移したあとも exit 0 だった。相対リンクのままだと、`tickets/<名前>/` に合わせて書き直しても、close で1段深い `tickets/done/<名前>/` に移ると、また先が無くなる。

## この issue の範囲（監督から受けたもの）

- AC は PDH-agree-scope で作り、合意を聞く所で止める。2つの issue の「本来は」に当たる所を AC の起点にする。
- ticket.sh 自体（`integration/ticket.sh`）の動きは変えない（上流のものを改変せずに使う。AGENTS.md）。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行して pm-170（GitHub #170、`scripts/pdh.py`・`pdh_status.py`・`pdh_next.py`）、pm-180（GitHub #180、`product-brief.md`・`skills/pdh-file-issue/`）、pm-172（GitHub #172、`tools/check-links.py`）が動いている。`scripts/pdh_status.py` か `tools/check-links.py` を変えるなら、合意の依頼の前に監督に知らせる。承認の前の main とのぶつかりは PDH が知らせる。
- 製品を変えずに終えることになったら、`close --no-merge` は使わず、監督に聞く。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
- checklist の効き目を数える（12/09 の Q473=1）: 完了の承認の依頼を開く前に、`progress.md` に `- checklist で変えたこと（Q473）: ` で始まる1行を書く。
