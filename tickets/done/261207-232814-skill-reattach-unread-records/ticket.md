---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "SKILL.md の token 数と、要約のあとに Claude Code が付け直す長さを確かめて known-limits に書き、読まれない記録の文（時間の予算・中断の記録）を消す・縮める（GitHub issue 118・119・117）"
created_at: "2026-12-07T23:28:14Z"
started_at: 2026-12-07T23:42:23Z # Do not modify manually
closed_at: 2026-12-08T01:08:45Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# SKILL.md が要約のあとに残るかを確かめて記録し、読まれない記録の文を消す・縮める

[完了条件](scope.md)

## 解決したいこと（GitHub #118・#119・#117）

依頼者が 12/08 に、この3つを1つのチケットにまとめて進めると決めた（監督から受けた。会話の Q302=1）。

- #118: Claude Code は会話を要約（compaction）したあと、スキルを1つにつき先頭の 5,000 token まで付け直す。`skills/pdh/SKILL.md` がこれに収まるかは、`docs/known-limits.md` の「確かめていないこと」に残ったまま。収まらなければ、後ろの「質問と引き継ぎ」の節（依頼の書き方）が長い会話の途中で消える。issue のやることは、実際の tokenizer で数えて known-limits に書き、超えていれば毎回は使わない段落をスキルの外へ移すこと。
- #119: SKILL.md の「時間の予算があれば開始時刻と人に戻す時点も控える」は、読むコードが無い。過去のチケットに記録が1件も無ければ消し、使われていれば消さずに依頼者に戻す。
- #117: 中断のときに書く記録（基点・最後に動いた場面・残る条件・再開時の一手）のうち、最後に動いた場面のほかは記録から出る。SKILL.md の文を縮め、残りは `pdh.py status` と `pdh.py request show` で読むと書く。

## 今のコードで分かったこと（起票したときの main。`skills/pdh/SKILL.md` は origin/main dcf6276 と同じ）

- `skills/pdh/SKILL.md` は 8,492 文字（UTF-16 の単位も 8,492）、18,300 byte、177 行。実際の tokenizer で 6,453 token（`claude -p --output-format json` の usage の差。claude-opus-5-5。claude-sonnet-5-5 は 6,452、claude-haiku-5-5 は 6,454）。issue の見込みどおり 5,000 token を超える。
- ただし Claude Code 2.1.334 が要約のあとにスキルを付け直すときの「5,000 token」は、実際の tokenizer ではなく、本文の文字数（UTF-16 の単位）を 4 で割った見積もり。見積もりが 5,000 を超えたスキルだけを、先頭から 20,000 文字（末尾に足す「切った」印を含む）に切る。スキル全部の合計は見積もりで 25,000 まで。
  - 実物で確かめた: 使い捨ての project で、SKILL.md の写しと 24,056 文字の試験用のスキルを1つの会話で呼んでから `/compact` を打った。要約のあとの transcript の `invoked_skills` では、SKILL.md（見出しを含め 8,563 単位）は「質問と引き継ぎ」の節と最後の文まで丸ごと残り、試験用のスキル（24,185 単位）は 20,000 単位で切られて印が付いた。
  - 会話を別の process に分けて（`claude -p --resume` を3回）呼ぶと、要約のあとにスキルは付け直されなかった。どのスキルを呼んだかを process の中で覚えているため。1つの会話を続けて使う場面（対話の Claude Code）では付け直される。
  - だから今の SKILL.md は、要約のあとも後ろの節まで残る。issue の「超えていれば移す」の前提（後ろの節が消える）は、今の Claude Code では起きていない。
- 「時間の予算…」の文を読むコードは、`scripts/`・`install.py`・`migration.py` に無い（git grep）。bot の実行時間の枠（`github-bot/.github/coding-bot/run-action.sh` の Wall-clock budget）は、この文と別の仕組みで、文を読まない。
- 時間の予算の記録の数（「開始時刻」「戻す時点」「人に戻す」「予算」「budget」「期限」「deadline」で探し、当たった行を読んで分けた）:
  - pdh 自身のチケット 21 件（`tickets/done/` 18 件、作業中 3 件）の `progress.md`: 0 件。
  - pdh を入れたほかの製品の repo 3 つ（手元の main を読むだけ。中身は写さない）: `progress.md` は 373 件。この文が SKILL.md に入った 11/26 より後のチケットは 18 件で、0 件。11/26 より前（stage 版のころ）に、PM が時間の予算と人に戻す時点を書いて止まった記録が 1 件（9 月、1 つの製品）。この文が入る前で、依頼者の指示による。
- 中断の記録の4つのうち3つと質問番号は、記録とコマンドから出る（実物で確かめた）。
  - 基点: `progress.md` の `first-agreement` の行。`pdh.py agreement <チケット>` も出す。
  - 残る条件: `pdh.py status` の `missing:`。未確認の仮定は `checklist.md` の `- [ ]` の行（SKILL.md の PDH-plan-tests）。
  - 再開時の一手: `pdh.py status` の `next:`（人の返事を待つあいだは `needs:` に進められる作業）。
  - 質問番号: `pdh.py request show`（開いている依頼の番号・宛先・件名）。人に宛てた依頼が開いていれば `status` の `missing:` にも番号と件名が出る。
- `github-bot/_pdh.md` 71 行目は、bot が止まる前に「SKILL.md が中断のときに書くと決めている内容（基点、最後に動いた場面、残る条件、再開時の一手）」に質問番号を添えて書き、commit・push すると決めている。`USAGE.md` 118 行目は、`progress.md` に「中断時の次の一手」を記録すると書いている。

## この issue の範囲（監督から受けたもの）

- #117 は `skills/pdh/SKILL.md` の中断の記録の文を扱う。`github-bot/_pdh.md` は変えない（依頼者の決まり「coding botは触らなくていい」）。bot 側の文が SKILL.md と食い違うなら、起票の候補にする。
- #119 の「使われているか」は pdh 自身のチケットで調べ、ほかの製品の repo は読むだけにして、件数だけを書く。
- token 数は実際の tokenizer で数え、数えた手段を書く。数えるために送るのは、公開している SKILL.md の中身だけ。
- 消す文は、読むコードが無いこと（#119）や、`pdh.py status`・`request show` が同じことを出せること（#117）を、実物で確かめてから消す。
- 並行している GitHub #143 は `skills/pdh/references/brief.md` と `scripts/pdh_status.py` の `needs:` の文を、#144 は `docs/known-limits.md` を変えることがある。close の前に監督がぶつかりを確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- coding bot は触らなくていい（`github-bot/` は変えない）。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。ほかは known-limits に書くか起票の候補にし、どちらにしたかと理由を `progress.md` に書く。

## 結果（完了の承認を聞く時点）

依頼者は会話の Q350=1 で、時間の予算の文を消し、段落は移さず、中断の記録の文を縮めると決めた（`progress.md` の `first-agreement`）。

- `skills/pdh/SKILL.md`: 「時間の予算があれば開始時刻と人に戻す時点も控える。」を消した（#119）。中断の文を「中断するときは最後に動いた場面だけを同じファイルに書く。基点・残る条件・次の一手・依頼は `first-agreement`、`checklist.md` の `- [ ]`、`pdh.py status`・`pdh.py request show` で読む。」にした（#117）。8,556 文字で、製品の試験の上限（8,556）に収まる。
- `USAGE.md`: `progress.md` の項の「中断時の次の一手」を「中断時に最後に動いた場面」にした。
- `docs/known-limits.md`: 「確かめていないこと」の token 数の行を消し、「受け入れた制約」に1行足した（#118）。Claude Code 2.1.334 の切り方（文字数を 4 で割った見積もりが 5,000 を超えるスキルだけを 20,000 文字に切る）、SKILL.md の token 数（前 6,454、後 6,479。3つのモデルで同じ）と数えた手段、2.1.334 で SKILL.md が最後の文まで付け直されること、版を上げたときに数え直すことを書いた。
  - 起票のときの 6,453 は、2回を別々の空のディレクトリで動かした測り方の揺れ（2 ほど）だった。1つのディレクトリで数え直して直した（チケットの `tests/count_tokens.py`）。
- `github-bot/` は変えていない。

確かめたこと（`evidence.md`、`tests/coverage.tsv`）:

- AC1・3・4・6: チケットの `tests/test_docs.py`（6件）。初回合意の版の文書では5件が落ちる。token 数は `tests/count_tokens.py` で数え直して行と照合した。
- AC2: `tests/compact_check.py` を claude 2.1.334 で回し、要約のあとの `invoked_skills` に SKILL.md の本文が丸ごと入り、切った印が無いことを見た。比べる側の長いスキルは 20,000 単位に切られた。
- AC5: `tests/test_resume_from_records.py` を、この版の scripts の使い捨ての製品で回した。SHA を縮めた写し、`request show` から件名を外した写しでは落ちる。
- 反例の読み手: pdh のあとに 20,000 文字を超えるスキルを5つ呼んで `/compact` を打つと、pdh のスキルが付け直されない（Claude Code の合計の上限 25,000）。PM が試して確かめた（`tests/compact_budget_trial.py`。4つなら丸ごと付け直される）。AC の操作の外で、前の版でも同じなので直さず、起票の候補にした。
- 差分の読み手: 指摘なし。
- 起票の候補は `progress.md` の「起票の候補」にある（bot の `_pdh.md` 71 行目との食い違い、Codex CLI の要約のあと、合計の上限）。
