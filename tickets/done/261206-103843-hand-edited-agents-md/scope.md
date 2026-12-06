## 完了条件

- stage 版の `scripts/gen-agents-md.sh` を書き換えずに持ち、`CLAUDE.md` に、インストーラーが消す以前の版の行（`@PDH-AGENTS.md`、`@pdh-flow.md`、`<!-- pdh-workflow -->` の印で囲んだ文）が無く、`AGENTS.md` の最初の空行より後（本文）が、`CLAUDE.md` と `.claude/rules/*.md` を製品の中のファイルだけで stage 版の生成器と同じ手順で展開したものと違う製品（生成器で作ったあと `AGENTS.md` に手で書き足した製品など。`.claude/rules/*.md` があってもなくても。製品の外のファイルを取り込む製品は、製品の中だけでは展開できないので入らない）に PDH を入れると、インストーラーは `AGENTS.md:` で始まる note を出さず、`CLAUDE.md` と `AGENTS.md` のうち「作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。」の1行が無いものの末尾にだけ、その1行を足し、ほかの行は1字も変えない。導入を commit したあとの `install.py --check` は「PDH already up to date」だけを出す。
- 生成器の見出しを持つ `AGENTS.md` をインストーラーが作り直せないときに出す note（今の `AGENTS.md: PDH could not reproduce the project's generator output …`。上の場合には出ず、stage 版から書き換えた生成器を持つ製品などで出る）は1行で、`bash scripts/gen-agents-md.sh` で作り直すと `AGENTS.md` にしか無い行（手で書き足した行など）が消えることと、commit の前に `git diff AGENTS.md` で消える行を確かめることを書いている。
- `INSTALL.md` の「`CLAUDE.md` と `AGENTS.md`」の節が、上の2つの振る舞いのとおりになっている。
