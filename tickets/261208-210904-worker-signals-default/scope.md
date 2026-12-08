## 完了条件

- `pdh.py next` が起こす全体試験の中で、`scripts/test-all.sh` と、その下で製品の試験が起こすプロセスは、SIGINT と SIGQUIT を無視しない既定の扱いで始まり、それを無視していないシェルの端末から `./scripts/test-all.sh` を打ったときと同じになる。`setsid` がある Linux でも `setsid` が無い macOS でも、全体試験の中で打った `sh -c 'kill -INT $$'` は終了コード 130、`sh -c 'kill -QUIT $$'` は終了コード 131 で終わる（直す前の版では、どちらも 0）。
- `scripts/spawn-worker.sh` が `--` のあとのコマンドとして起こすプロセスは、全体試験のほかの、実装の worker と読み手として起こす `codex`・`claude` でも、混雑のあとに再開する `codex exec` と起動し直す `codex exec review` でも、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（直す前の版では、どれも無視して始まる）。
