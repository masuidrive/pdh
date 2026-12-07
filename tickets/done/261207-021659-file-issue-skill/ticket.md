---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "見つかったバグを起票するスキル pdh-file-issue を作り、起票を頻度と1回の損失で比べられる形にする（GitHub #122）"
created_at: "2026-12-07T02:16:59Z"
started_at: 2026-12-07T04:45:16Z # Do not modify manually
closed_at: 2026-12-07T05:40:59Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# バグを起票するスキルを作る

[完了条件](scope.md)

## 解決したいこと（GitHub #122 の本文）

見つかったバグを、起きる頻度と1回の損失で比べて、直す順番を人が決められるようにする。Brief の「費用」の行は「見つかったバグは、いつ見つかったものでも、放っておかずに起票する。直す順番は、起きる頻度と1回の損失から頼んだ人が決める。」と書いている。

今は起票の形が決まっていないので、次のことが起きる。

- issue ごとに書くことが違い、頻度と損失を書く欄も無いので、バグどうしを比べられない。
- 同じバグが別々の issue に書かれると、何回起きたかを数えられない。
- 起票のときに今のコードを調べて直し方まで書いても、作業を始めるころには pdh が変わっていて、調べた中身も直し方も古くなる。

## 起きたこと（#122 の本文）

- 2026-12-05 に開いている issue 19件のうち、起きる頻度か1回の損失を書いたものは0件。
- #122 を書いているときも、起票した agent は今の `install.py` を調べて、直し方を書き始めていた。作者の指摘で、問題だけを書くことにした。

## 作者が決めたこと（#122 の本文）

- スキルにする。
- 起票では問題だけを書く。作業を始めるときには pdh が変わっているかもしれないので、起票のときに今の pdh を調べて直し方を書かない。

## 今の PDH で確かめたこと（main 86452cd）

- PDH が配るスキルは `pdh` と `pdh-update` の2つ。`install.py` は配布元が追跡する `skills/` の下を全部、製品の `pdh/skills/` に写すが、`.claude/skills/` と `.agents/skills/` のリンクは `SKILL_ALIASES` に名前を書いた2つにしか作らない。そのうえ、ほかの `pdh-*` のリンクは stage 版の残りとして消す。`skills/pdh-file-issue/SKILL.md` を足した配布元を使い捨ての製品に入れると、`pdh/skills/pdh-file-issue/SKILL.md` は置かれ、リンクは置かれなかった。手で置いたリンクは、次の `install.py --check` が `delete` に挙げた。
- PDH が起票を求めるのは、`pdh.py status` と `pdh.py next` の `needs:` の3行（差分レビューの番の「known-limits に書くか起票の候補にする」、反例の番の「範囲外の欠陥は、同じ欠陥のチケットを検索してから1件ずつ起票し、close の依頼文に並べる」、読み直しの上限の番の「範囲外として起票する」）と、`PRINCIPLES.md` の4（「前からあったバグは問題だけを書いて起票し、直す順番は人が決める」）。どれも、何をどこに、どんな形で書くかを言わない。
- `USAGE.md` の「起票・再開・完了」は、default branch で `./ticket.sh new` を打つことを起票と呼ぶ（今の依頼の作業を始めるチケット）。`./ticket.sh new` が作るのは見出しだけの `scope.md` で、`status` は AC の行も `progress.md` も無いチケットを数えないので、作業を始めていないチケットを置いておける。
- pdh 自身のバグは GitHub の issue に起票している（12/07 に開いている issue は25件）。GitHub の bot も run の中で issue を作れ、タイトルに 🤖 の付いた issue はすぐに作業を始める。
- T4（#115）と #123 は、上の `needs:` の3行と、配るスキルを挙げる文書の行を変えない（`git diff main features/261207-010350-pm-writes-final-report` と #123 の `scope.md` で確かめた）。#123 の `skills/pdh/references/brief.md` は「見つかった問題は頻度によらず起票してよい。直す順番は、起きる頻度と1回の損失から依頼者が決める」を、Brief に書かないものとして挙げる。このチケットはその決まりを繰り返さず、起票の書き方だけを決める。
