## 完了条件

- stage 版の `scripts/gen-agents-md.sh` を書き換えずに持ち、`CLAUDE.md` に stage 版の入口（`@PDH-AGENTS.md`）が無く、`AGENTS.md` の最初の空行より後（本文）が、その生成器が今の `CLAUDE.md` と `.claude/rules/*.md` から作る本文と違う製品（生成器で作ったあと `AGENTS.md` に手で書き足した製品など。`.claude/rules/*.md` があってもなくても）に PDH を入れると、インストーラーは `AGENTS.md:` で始まる note を出さず、`CLAUDE.md` と `AGENTS.md` の末尾に「作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。」の1行を1回ずつ足し、ほかの行は1字も変えない。導入を commit したあとの `install.py --check` は「PDH already up to date」だけを出す。
- 上の場合のほかで、インストーラーが `AGENTS.md` を作り直せずに `AGENTS.md:` で始まる note を出すとき（stage 版から書き換えた生成器を持つ製品など）、その note は1行で、`bash scripts/gen-agents-md.sh` で作り直すと `AGENTS.md` にしか無い行（手で書き足した行など）が消えることと、commit の前に `git diff AGENTS.md` で消える行を確かめることを書いている。
- `INSTALL.md` の「`CLAUDE.md` と `AGENTS.md`」の節が、上の2つの振る舞いのとおりになっている。
