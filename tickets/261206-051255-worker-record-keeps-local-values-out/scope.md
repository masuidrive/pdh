## 完了条件

- PDH を入れた製品で、チケットの worker（実装の worker と読み手。Claude で動くものも Codex で動くものも）を `pdh.py next` か `pdh.py worker start` で起こし、`pdh.py worker wait` で受け取ると、チケットの `workers.json` には、起こした人のマシンの中でしか意味を持たない値が入らない。`watched`（利用者の設定ファイルの絶対パスと SHA-256）と `session`（engine の会話の id）の欄は書かず、repo の外にある依頼ファイルを渡したときも、`request` に repo の外の絶対パスを書かない。ほかの欄（名前、役割、engine、commit、状態、`kind`、チケット、`resumed` など）は今までどおり書く。`scripts/README.md` の記録の説明は、この欄の変更のとおりになっている。
- 読み手が利用者の設定ファイル（`~/.claude/settings.json`・`~/.codex/config.toml`。`CLAUDE_CONFIG_DIR`・`CODEX_HOME` があればその下）を書き換えたとき、`pdh.py worker wait` は今までどおり note でそのことを知らせる。修正の差分を読む読み手（`diff-fix`）と2回目からの実装の worker は、今までどおり前の worker の会話を再開する（Claude には `--resume <前の会話の id>`、Codex には `exec resume <前の会話の id>` が渡る）。
