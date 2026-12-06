---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AGENTS.md を手で書き足した製品に、作り直すと書き足した分が消える note を出さない（GitHub #127）"
created_at: "2026-12-06T10:38:43Z"
started_at: 2026-12-06T11:21:22Z # Do not modify manually
closed_at: 2026-12-06T13:19:40Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# AGENTS.md を手で書き足した製品に、作り直すと書き足した分が消える note を出さない

[完了条件](scope.md)

## 解決したいこと

stage 版の `scripts/gen-agents-md.sh` で `AGENTS.md` を作り、そのあと `AGENTS.md` を手で書き足した製品に PDH を入れると、インストーラーは `CLAUDE.md` と `AGENTS.md` の末尾に「作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。」の1行を足し、`note	AGENTS.md: … if the project checks AGENTS.md against its inputs, run bash scripts/gen-agents-md.sh and commit the result.` を出す。note のとおりに作り直すと、`AGENTS.md` に手で書き足した行が消える。（GitHub #127）

この note は #125 で、stage 版の生成器を書き換えて本文の出力まで変えた製品のために足した（`docs/known-limits.md` の #125 の行）。インストーラーは製品の生成器を動かさないので、`AGENTS.md` の本文が stage 版の手順で `CLAUDE.md` と `.claude/rules/*.md` を展開したものと違うと、なぜ違うのか（生成器の出力が違うのか、手で書き足したのか）を見分けずに、この note を出す。

12/06 に、今の main（98ac8c5）を配布元にして、使い捨ての製品で確かめた（チケットの `tmp/reproduce-hand-edit.sh`）。

- 生成器を書き換えていない製品、`.claude/rules/*.md` が無い製品、生成器の末尾にコメントを1行足しただけの製品のどれでも、この note が出て、note のとおりに作り直すと手で書き足した行が消えた。導入の直後は、手で書き足した行も1行も残っていて、二度目の `install.py --check` は「PDH already up to date」だけだった。
- #125 の前の main（1f6a289）のインストーラーは、`CLAUDE.md` と `AGENTS.md` に触らず、note も出さない。手で書き足した製品の `gen-agents-md.sh --check` は、PDH を入れる前から落ちている。

## 直し方の考え

- 配られた stage 版の生成器は1つの版だけ（90c5554 で足し、cc95056 で消すまで変わっていない。sha256 は `migration.py` にある `d12a3147…`）。この生成器を書き換えずに持つ製品なら、インストーラーは生成器を動かさなくても、その出力を作れる（`migration.py` の stage 版の手順の展開）。`AGENTS.md` がその出力と違うなら、PDH を入れる前から生成器の `--check` は落ちていて、作り直すと `AGENTS.md` にしか無い行が消える。このときは note を出さない（AC の1つ目）。手で書き足したかどうかは見分けず、「PDH が生成器の出力を作れて、`AGENTS.md` がそれと違う」ことで決める。`CLAUDE.md` を直したあと作り直していない製品も同じに扱う（この製品も、導入の前から `--check` が落ちている）。
- 生成器を書き換えた製品では、`AGENTS.md` が展開と違う理由が、生成器の出力が違うからか、手で書き足したからか、インストーラーには分からない（#125 で受け入れた「インストーラーは製品の生成器を動かさない」）。note は今までどおり出し、作り直すと `AGENTS.md` にしか無い行が消えることと、commit の前に `git diff AGENTS.md` で消える行を確かめることを、同じ note に書く（AC の2つ目）。生成器の末尾にコメントを足しただけの製品で手で書き足した場合も、ここに入る。

## 依頼者が決めたこと

- #125 を閉じる前に、残る問題として #127 を起票した（問題だけを書いた）。
- T2 の前に、#128、#127 の順で直す（12/06、会話の Q147=1）。
- #127 を pdh flow で始める。PM が起票して AC を作り、合意を聞くところで止まる（12/06、会話の Q153=1「おすすめで」）。
- #125・#126・#128 で決めたことは変えない（#125 の known-limits の行で受け入れた「インストーラーは製品の生成器を動かさない」など）。

## 閉じたあとにすること

無し。このチケットで変わるのは、製品に PDH を入れるときのインストーラー（`migration.py`）と `INSTALL.md` と試験だけで、この repo で pdh flow を動かす `pdh/scripts/` は変わらないので、閉じたあとにこの repo の `pdh/` を入れ替えなくてよい。次に `pdh/` を入れ替えるときに一緒に入る。

## このチケットで扱わないこと

- 生成器を書き換えた製品で、手で書き足した行と生成器の出力の違いを見分けること。製品の生成器を動かさない限り分からない。
- `CLAUDE.md` に、インストーラーが消す以前の版の行（`@PDH-AGENTS.md` など）が残っていて、`AGENTS.md` を手で書き足した製品。導入が「run bash scripts/gen-agents-md.sh first」で止まり、そのとおりに作り直すと手で書き足した行が消える。#125 の前からの動き（依頼者が GitHub の #130 に起票した）。
- 生成器の見出しを持つ `AGENTS.md` があるのに `scripts/gen-agents-md.sh` を消した製品で、note が無いスクリプトを動かすよう書くこと（今の版からの動きで、手で書いた指示を失う場面ではない）。
- `docs/known-limits.md` の #125 の行（本文の出力まで書き換えた生成器）の扱い。
