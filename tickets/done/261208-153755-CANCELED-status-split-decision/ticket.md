---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: [CANCELED] scripts/pdh_status.py を振る舞いを変えずに分けると、ステップを足すときや条件を変えるときに直す場所が減るかを、実際の変更で調べ、issue のとおり分けるか、別の形にするか、分けずに閉じるかを依頼者に決めてもらう（GitHub issue 102）
created_at: "2026-12-08T15:37:55Z"
started_at: 2026-12-08T19:51:53Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: 2026-12-08T19:51:58Z # Do not modify manually
---

# pdh_status.py を分けるかを、直す場所が減るかで決める

[完了条件](scope.md)

## 結果

依頼者が会話で Q540=1（記録の Q1。原文: 「540=1」）と答え、`scripts/pdh_status.py` は分けないと決めた。製品は変えない。AC は書かず、`./ticket.sh start` のあと `./ticket.sh cancel` で記録だけを done へ移す（閉じ方は監督が決めた。`close --no-merge` は GitHub issue 178 の理由で使わない）。

数えた結果（main 7420faa。数え方は progress.md と `tests/touched_parts.py`）:

- 12/07〜12/08 に pdh_status.py を変えたチケットの commit 14件で、変わった関数を issue の3つの部分（記録の読み取り、ステップの判定、出力の組み立て）に振り分けた。11件は2つか3つの部分にまたがり、3件は1つの部分で済んだ。
- 14件のうち12件は、同じ commit でほかの Python のスクリプトも変えた。そのうち11件は `pdh_next.py`（8件）か `pdh.py`（7件）を変え、残る1件（4a1e02c）は `pdh_request.py` と `pdh-stop-hook.py` を変えた。

ステップを足すときや、ステップが待つものを変えるときに直す、`key`（`inspect` が欠けた記録ごとに付ける名前）で分かれる所の一覧。main bce0dab の行番号で取り直した。7420faa では13か所で、そのあと GitHub issue 165・171 のチケットが `settled` に分かれを1つ足して、bce0dab では14か所になった。

- `scripts/pdh_status.py`
  1. `evidence_lines`（94 行）: 119 行の、どの節の雛形を出すかの表
  2. `human_turn`（287 行）: 296・303・306 行（306 行が読む `REFLECT` の表は 278 行）
  3. `settled`（331 行）: 337 行
  4. `forms`（363 行）: 370〜444 行の `needs:` の文面
  5. `move`（880 行）: 884〜888 行の、1行目の `next=`
  6. `examine`（1289 行）: 1296・1301 行
  7. `judge`（1308 行）: 1323 行（読む `NEEDS_ROLE` の表は 1304 行）
  8. `main`（1335 行）: 1358 行
- `scripts/pdh_next.py`
  9. `suite_turn`（252 行）: 284 行
  10. `diff_turn`（330 行）: 345 行
  11. `post_evidence`（393 行）: 408・411 行
  12. `advance`（438 行）: 440〜505 行（読む `REVIEW_TURNS`・`AFTER_BUILD` の表は 80・82 行）
  13. `main`（513 行）: 557・568・581 行
- `scripts/pdh_request.py`
  14. `write_opening`（203 行）: 217・219・223 行

## 解決したいこと（GitHub issue 102 の本文。監督が書いたもので、依頼者の言葉ではない）

`scripts/pdh_status.py` は約 1,200 行あり、今のステップの判定、誰の番かの判定、gate の検査の呼び出し、`needs:` の文面、Stop hook 向けの出力が1つのファイルに入っている。

- 影響: ステップを1つ足したり条件を変えたりするとき、どこを直せばよいかが分かりにくい。試験（`tests/gate/test_pdh_status.py`）も同じ広さを1つで受けている。
- やること: 振る舞いを変えずに、記録の読み取り、ステップの判定、出力の組み立てを分ける。`tools/test-all.sh` と Linux の CI が分ける前後で同じ結果になることを確かめる。

依頼者は 12/08 に会話の Q466=1 で、simple の作業（GitHub issue 101 → 102、114）から始め、直す側も並行して進めると決めた。目的は「pdh を simple にする。性能（Brief の AC を守る力）を落とさずに」。

## 依頼者が決めたこと（このチケットで使うもの。監督が渡したもの）

- simple にするのは行数の話ではない（「simpleにするのは行数とかの話じゃないよ」）。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める。決めたことは試験で確かめる。
- coding bot は触らなくていい（`github-bot/` は変えない）。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。

## 調べて分かったこと（詳しくは progress.md）

- 今の `scripts/pdh_status.py` は 1,377 行（main 7420faa）。issue を書いたあと約 180 行増えた。
- 12/07〜12/08 に pdh_status.py を変えたチケットの commit 14件で、変わった関数を issue の3つの部分（記録の読み取り、ステップの判定、出力の組み立て）に振り分けると、2つか3つの部分にまたがったものが11件、1つの部分で済んだものが3件。issue のとおりに分けていたら、11件は2つか3つのファイルを直すことになる（今は1つ）。
- 14件のうち12件は、同じ commit で `pdh_next.py` や `pdh.py` など、ほかの Python のスクリプトも変えている。
- ステップを足したり、ステップが待つものを変えたりするときに直すのは、`inspect` が付けるステップの名前（`key`）で分かれる所で、pdh_status.py の7つの関数、`pdh_next.py` の5つの関数、`pdh_request.py` の1つの関数にある。issue のとおりに分けても、この13か所は残り、置き場が3つのファイルから5つに増える。
- 試験は、試験用の repo で `pdh.py status`・`next`・`request` を別のプロセスで実行して出力を見る。ソースを分けても試験の広さは変わらない。分けるなら、試験用の repo に写すファイルの一覧（3か所）に新しいファイル名を足す必要がある。
- 並行している GitHub issue 165 のチケットが `human_turn` と `settled` を変えている途中で、171 も同じ判定を変える予定。issue のとおりに分けると、この2つの関数は別のファイルに移る。

## このチケットで決めること

issue のとおりに分けても issue の影響（どこを直せばよいかが分かりにくい）が減らないので、分けるか、別の形にするか、分けずに閉じるかを、依頼者に会話の Q540 で聞く（記録の Q1）。Brief・PRINCIPLES.md・AGENTS.md・依頼者の決まりでは1つに決まらない。PM の推奨は「分けずに閉じる」。

- 分けずに閉じるなら、製品は変えない。調べた結果はこのチケットの記録に残し、閉じ方は監督と決める。
- 分けるか、`key` の扱いを1つの表に集めるなら、その形の AC を `scope.md` に書き、`ac-check`・`ac-read` を経て合意を聞く。振る舞いを変えないことは、今の試験が、写すファイルの一覧に新しい名前を足すほかは変えずに通ることと、分ける前と後の scripts で同じ記録に `status` と `next` を実行して出力が同じことで確かめる。

## この issue の範囲（監督から受けたもの）

- `github-bot/` は変えない。
- 並行している GitHub issue 165 のチケット（`scripts/pdh_status.py` の `settled` まわり、完了承認の聞き直し）が実装中。171（初回合意の聞き直し、同じ判定）は 165 のあとに始める予定。実装に入るときに 165 が main に入っていれば、先に main を取り込む。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で main とぶつかるかを確かめ、ぶつかるときは止めて報告する。
