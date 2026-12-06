## 完了条件

- pdh の repo の候補版の commit を clone して配布元にし、製品に PDH を入れると、製品の `pdh/` には、その commit が追跡するファイルから pdh の repo が製品として持つもの（`pdh/`、`tickets/`、`.pdh-install.lock`、`.ticket-config.yaml`、`ticket.sh`、`current_ticket`、`.claude/`、`.agents/`、`.codex/`、`scripts/test-all.sh`）を除いたファイルが、同じ相対パス・内容・実行権限で置かれ、ほかのファイルは置かれない。ルートの `CLAUDE.md`・`AGENTS.md`・`product-brief.md` は今までどおり置かれる。PDH を入れていない製品に新しく入れたときも、公開の main（19cce4c）で入れた製品を入れ替えたときも同じで、どちらも二度目の `install.py --check` は「PDH already up to date」だけを出す。INSTALL.md の「導入後の配置」に、置かないファイルが書いてある。
- pdh の repo の候補版の clone を製品とし、候補版の commit を clone した配布元から `install.py` を実行して `pdh/` を入れ替えると、`pdh/` には1つ目の AC と同じファイルが置かれ、`pdh/pdh/`・`pdh/tickets/` などはできない。`.pdh-install.lock` の `release` は配布元にした commit を指し、二度目の `install.py --check` は「PDH already up to date」だけを出す。
