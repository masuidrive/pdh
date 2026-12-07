---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "CLAUDE.md に stage 版の入口が残り AGENTS.md を手で書き足した製品で、導入を止めず、手で足した行を残して stage 版の手順書を消す（GitHub #130）"
created_at: "2026-12-07T13:13:15Z"
started_at: 2026-12-07T13:35:45Z # Do not modify manually
closed_at: 2026-12-07T14:53:09Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# CLAUDE.md に stage 版の入口が残り AGENTS.md を手で書き足した製品で、導入を止めず、手で足した行を残して stage 版の手順書を消す

[完了条件](scope.md)

## 解決したいこと

`CLAUDE.md` に stage 版の入口（`@PDH-AGENTS.md`）が残っていて、stage 版の `scripts/gen-agents-md.sh` で作った `AGENTS.md` に手で行を書き足した製品に PDH を入れると、インストーラーは `PDH installation stopped: AGENTS.md differs from its inputs; run bash scripts/gen-agents-md.sh first` を出して止まる。この文のとおりに作り直すと、`AGENTS.md` に手で書き足した行（Codex だけが読む指示）が消える。文は、行が消えることにも確かめ方にも触れていない。（GitHub #130）

止まったあと、利用者が `CLAUDE.md` から `@PDH-AGENTS.md` の行を手で消して commit し、もう一度入れると、導入は終わり `PDH-AGENTS.md` も消えるが、`AGENTS.md` には生成器が埋め込んだ stage 版の手順書（今は無い skill の名前 `pdh-pm` などを含む）がそのまま残る。インストーラーの出力にも、commit したあとの `install.py --check` にも、それは出ない。Codex は stage 版の手順書と PDH の指示の両方を読む。（#130 のコメント）

12/07 に、今の main（4c6eb24 と 23ee33f）を配布元にして、使い捨ての製品で確かめた（stage 版の生成器と stage 版の `PDH-AGENTS.md`（5bd6cf9 の `docs/PDH-AGENTS.md`）を置き、生成器で作った `AGENTS.md` の末尾に手で1行足した製品。`.claude/rules/*.md` があってもなくても同じ）。

- 1回目は上の文で止まり、何も書き換えない。文のとおり作り直すと、手で足した行が消える。
- 入口の行を手で消して2回目を入れると、導入は終わり、手で足した行は残るが、`AGENTS.md` に stage 版の手順書が残る（`pdh-pm` が3か所）。note は出ず、commit したあとの `--check` は「PDH already up to date」だけ。

止まるのは `migration.py` の `regenerate_stage_agents`（入口を消すとき、`CLAUDE.md` と `.claude/rules/*.md` を stage 版の手順で展開した結果が今の `AGENTS.md` と違えば止める）。入口がもう無ければ、今の `AGENTS.md` をそのまま返すので、手順書が残る。

## 直し方の考え

- 配られた stage 版の生成器は1つの版だけで、`@` で始まる行を、その取り込み先の中身に置き換えて `AGENTS.md` に写す。`PDH-AGENTS.md` は導入の時点ではまだ製品にあり（同じ導入で消す）、インストーラーはその中身を読める。`AGENTS.md` に、その中身がそのままの形で1回だけあれば、そこだけを除くと、手で書き足した行を含むほかの行を1字も変えずに stage 版の手順書を消せる。そのあとは #127 と同じく、1行が無ければ末尾に足し、note を出さない（AC の1つ目）。
- 入口の行を利用者がもう手で消していても、`PDH-AGENTS.md` が残っていれば同じことができる（AC の2つ目）。
- 手順書がそのままの形で1回だけ見つからない製品（手順書の中を手で直した製品など）では、インストーラーにはどこを消せばよいか分からないので、今までどおり止める。止まったときの文に、作り直すと `AGENTS.md` にしか無い行が消えることと、作り直してから入れ、消えた行をあとで書き戻す手順を書く（AC の3つ目）。この手順は、以前の入口が `@pdh-flow.md` のときにも同じに成り立つ（作り直した `AGENTS.md` は生成元と一致するので、導入は今の道で終わる）。AC の条件は、読み手（ac-read-1）の指摘で、手で書き足したかどうかではなく、`AGENTS.md` が生成元と違い、手順書がそのままの形で1回だけあるか、で書いた。
- 12/07 に、配布元の複製の `migration.py` にこの形を仮に入れ、上の製品（rules ありとなし）、手順書の外を手で直した製品、`CLAUDE.md` を直して作り直していない製品、入口が `@pdh-flow.md` の製品で、3つの AC のとおりになることを確かめた（AC の前提の確かめ。`progress.md` の `ac-check` の行）。

## 依頼者が決めたこと

- #127 を閉じる前に、#127 の起票の候補として依頼者が GitHub の #130 に起票した（12/06）。反例の場面（入口の行を手で消して入れ直すと手順書が残る）を #130 のコメントに書き足した。
- #127 で決めたこと（生成器を書き換えていない製品で、入口が無く `AGENTS.md` が生成元と違えば、note を出さずに末尾に1行足す）と、#125 で受け入れた「インストーラーは製品の生成器を動かさない」は変えない。

## 閉じたあとにすること

無し。このチケットで変わるのは、製品に PDH を入れるときのインストーラー（`migration.py`）と `INSTALL.md` と試験だけで、この repo で pdh flow を動かす `pdh/scripts/` は変わらないので、閉じたあとにこの repo の `pdh/` を入れ替えなくてよい。次に `pdh/` を入れ替えるときに一緒に入る。

## このチケットで扱わないこと

- 以前の版のインストーラーで、入口の行を手で消して2回目の導入をもう終えた製品（`PDH-AGENTS.md` はもう無く、`AGENTS.md` に手順書が残っている）。製品に `PDH-AGENTS.md` の中身が無いので、この版でも見つけられない。
- 生成器を書き換えた製品で入口が残るときの `custom AGENTS generator: update its input and run it before installation`。
- 入口が `@pdh-flow.md`（stage 版のあとの配布）の製品で、手で書き足した行を残したまま導入を止めずに終えること。この製品は AC の3つ目の止まる側に入り、止まったときの文のとおりにすると、手で書いた行を失わずに導入を終えられる。
- 入口の行を手で消し、手順書の中も手で直してある製品（`PDH-AGENTS.md` は残っている）。手順書がそのままの形で無いので、どこを消せばよいか分からず、今と同じく1行を足して終わる。
- agent や GitHub の bot が `pdh-update` で入れ替えて、AC の3つ目の文を受け取ったときの扱い。
- `CLAUDE.md` に残る stage 版のひな形の文（ディレクトリ構造の `PDH-AGENTS.md` の行など）。製品が書いた行として残す（`INSTALL.md` の「製品が書いた行はそのまま残す」）。
