## 完了条件

- `skills/pdh/references/brief.md` の「作るとき」の2文が、依頼者が選んだ文に変わっている。「Brief を作るときは許せない失敗・許せる費用・外部制約と、製品の判断が変わる具体例も書く。」は「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。」に、「許せる失敗は、起きてよい頻度と1回の損失を数字で書く。」は「許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く。」になる。brief.md のほかの行と、pdh 自身の `product-brief.md`、`skills/pdh/SKILL.md` は変わらない。
- このチケットの版の PDH を `install.py` で新しく入れた製品と、前の版（main 660cf4c）の PDH を入れてからこのチケットの版に入れ替えた製品の両方で、`pdh/skills/pdh/references/brief.md` と、Claude Code と Codex のスキルのリンク（`.claude/skills/pdh`、`.agents/skills/pdh`）から読む `references/brief.md` が、1つ目の AC の新しい2文を持ち、古い2文を持たない。入れ替えのあと、もう一度 `install.py --check` を実行すると「PDH already up to date」を返す。
