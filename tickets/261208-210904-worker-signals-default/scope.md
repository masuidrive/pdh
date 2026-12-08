## 完了条件

- `pdh.py next` が起こす全体試験の `scripts/test-all.sh` は、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（`pdh.py next` を起こしたプロセスがそれらを無視していても同じ）。`setsid` がある Linux でも `setsid` が無い macOS でも、全体試験の中で製品の試験が `sh -c 'kill -INT $$'` を走らせるとシェルの `$?` は 130 に、`sh -c 'kill -QUIT $$'` を走らせると 131 になり、SIGINT・SIGQUIT を無視していないシェルから `./scripts/test-all.sh` を手で打ったときと同じ値になる（直す前の版では、どちらも 0）。
- `scripts/spawn-worker.sh` が `--` のあとのコマンドとして起こすプロセスは、全体試験のほかの、実装の worker と読み手として起こす `codex`・`claude` でも、混雑のあとに再開する `codex exec` と起動し直す `codex exec review` でも、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（spawn-worker.sh を起こしたプロセスがそれらを無視していても同じ。直す前の版では、どれも無視して始まる）。
