---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "依頼の番号を、チケットごとではなく同じ clone のチケットをまたいで重ならないように取る（GitHub issue 261）"
created_at: "2026-12-20T02:09:20Z"
started_at: 2026-12-20T02:26:43Z # Do not modify manually
closed_at: 2026-12-20T04:32:18Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 依頼

GitHub issue 261 を直す。1つの会話で2枚以上のチケットを進めると、`pdh.py request open` がチケットごとに Q1 から番号を振り直すので、依頼者には同じ番号の問いが届き、番号だけではどのチケットへの答えか決まらない。

依頼者の言葉（12/20、監督が中継）:「Qは会話の中で一意になるようにして」。依頼者は会話の Q1490=1 で、PDH の本体の issue にすることを選んだ。直し方は、合意の前に案として出す。

## 根本の原因（12/20、main 26234411 のコードと記録、使い捨ての clone で確かめた）

問いの番号を振る範囲が「チケット」で、依頼者が答える範囲（会話）より狭い。`scripts/pdh_request.py` の `write_opening` は、そのチケットの `requests.md` だけを読み、その最大の番号に1を足す。会話の中で問いの番号を振る所は3つあり、互いの番号を知らない。

1. `pdh.py request open`（チケットごとに Q1 から）。
2. チケットが無いときに agent が手で書く `<request id="Q3">`（`skills/pdh/SKILL.md` の「質問と引き継ぎ」）。
3. PDH の外で監督が振る会話の番号（この repo の Q1490 など）。今は監督と PM が、会話の番号と記録の番号の対応を手で残している。

同じ原因から起きている場面:

- 2枚のチケットで `request open` を打つと、どちらも `id=Q1` を返す（使い捨ての clone で再現）。`tickets/done/` の 123 枚のうち 123 枚に Q1 がある。
- 依頼者があるチケットの Q1 に返した答えを、別のチケットで `request close Q1` しても、PDH は断らずに記録する（使い捨ての clone で再現）。合意や承認の問いなら、依頼者が答えていない合意・承認として記録される見込みがある。
- チケットが無いときに手で振った番号と、そのあと起票したチケットの番号が重なる見込みがある（コードから推定。起きた例は見ていない）。

開いている issue のうち同じ原因のものは無い。#77（監督の設計メモ）は、project をまたいで問いを集め、答えを各 project のチケットへ戻す形を扱い、repo をまたぐ番号はそこに入る。known-limits に同じ原因の行は無い（72・73 行は1枚のチケットの中の番号の順で番を決める話で、原因が違う）。

## 範囲の外

- 監督が PM に渡す共通の指示（配布元の外のファイル）の、会話の番号と記録の番号の対応を手で残す決まり。直したあとの見直しは監督に報告する。
- repo をまたいで番号を重ならないようにすること（#77）。

## 結果（12/20、候補版 733797e3 を依頼者が承認。Q1492=1、Q1493=1）

- `pdh.py request open` は、同じ clone の作業ツリーで読める記録（打った作業ツリーの `tickets/` と `tickets/done/`、ほかの作業ツリーの `tickets/` 直下）の最大+1 を取る。clone で共有する lock（Git の共通ディレクトリの `pdh-request.lock`）で、数えてから書くまでを順に並べる。lock を開けないとき、一覧や共通ディレクトリを読めないとき、main の作業ツリーの場所が分からないときも依頼は記録し、`note:` で知らせる。
- `request open --id Q<n>` で、会話の側で振った番号を記録の番号に使える。記録の最大以下と形の違う値は `error=bad-id` で断る。
- 別のチケットの番号への返事は `no-request` で断る。記録の形は変えていないので、閉じたチケットの記録は前と同じに読める。
- 読み手の指摘で、submodule の main の作業ツリー（`core.worktree`）、Git 2.36 より前の `-z`、誤った note を直した。残る制約（別の clone、古い `pdh.py`、場所の分からない作業ツリーなど）は `docs/known-limits.md` の1行にあり、依頼者が承認で受け入れた。
