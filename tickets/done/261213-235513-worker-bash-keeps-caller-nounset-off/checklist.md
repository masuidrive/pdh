## 利用場面の試験計画

- [x] チケットの試験 `tests/test-ticket-local.sh`（macOS と `--linux`）: 呼び出し側の shell に見立てて `env -i` に PATH（`/usr/bin:/bin:/usr/sbin:/sbin` と偽の CLI の置き場だけ）・HOME・書き出し先と `SHELLOPTS` を置き、直す前の版（main 15de5d85 の `scripts/spawn-worker.sh`）と直したあとの版（試験する revision）の `spawn-worker.sh` で、`claude` の名前の偽の CLI（python3。受け取った環境を並べて書き出し、`bash -c` で `$-` と未定義の変数を読む）を起こし、`--wait` で終わりを待つ。照合する事実は、偽の CLI の `bash -c` が出す `$-` と終了値、2つの版の環境の書き出しの `diff`。直したあとの版で `$-` に `u` があるか、終了値が0でないか、`diff` に `SHELLOPTS` の `nounset` の1語のほかの違いがあれば失敗。直す前の版で `u` が付かなければ、試験が問題を見分けていないので失敗。本物の `claude`・`codex` が PATH にあれば始めずに止まる
  basis: 両 OS（macOS と --linux）で、15de5d85 の版は comments・pipefail・pipefail:monitor・nounset の環境で `$-=huBc` rc=127、この版は `$-=hBc` rc=0。試験の終了値は両 OS で0（evidence.md の1行目、coverage の worker-bash-nounset）
- [x] 同じチケットの試験で環境は4つ（`SHELLOPTS` 無し、`braceexpand:hashall:interactive-comments`、`…:pipefail:monitor`、`…:nounset`）と、AC 1 の `…:pipefail` を回す。`SHELLOPTS` 無しで、どちらかの版の CLI の環境に `SHELLOPTS` があれば失敗。`…:pipefail:monitor` で、CLI の `SHELLOPTS` に `pipefail` が無いか `monitor` があれば失敗
  basis: 両 OS で、SHELLOPTS 無しは両版とも SHELLOPTS が無く環境は同じ。ほかの環境は SHELLOPTS の nounset の1語だけが違う。pipefail:monitor は両版とも pipefail あり monitor なし（evidence.md の2行目、coverage の worker-env-diff）
- [x] 全体試験の場面: `tests/spawn-worker/test-spawn-worker-resume.sh` に、`env -i PATH=… SHELLOPTS=braceexpand:hashall:interactive-comments` で起こした worker の CLI の `SHELLOPTS` に `nounset` が無いことを確かめる場面を足す。`bash tests/spawn-worker/test-spawn-worker-resume.sh` が直したあとの版で通り、`scripts/spawn-worker.sh` だけを直す前の版に戻すと、その場面の理由で落ちることを見る。戻した版で通れば失敗
  basis: この版で足した場面が PASS、終了値0。spawn-worker.sh だけ 15de5d85 に替えた写しで、その場面が `worker の SHELLOPTS に nounset がある` で FAIL、終了値1（evidence.md の3行目）
- [x] GitHub issue 213 のチケットの試験 `tickets/done/261213-180809-gate-worker-path-blocks-real-cli/tests/test-ticket-local.sh` を、claude・codex を PATH から外し、直したあとの commit を revision に渡して macOS と `--linux` で回す。終了値0と、見張りの行がすべて0行であることを見る。どちらかが0以外か、見張りの行が1行でもあれば失敗
  basis: この版を渡して macOS と --linux で回し、6組とも注入した失敗 5/5、見張りの行0、終了値0（evidence.md の4行目）
- [x] `git diff main...HEAD -- . ':!tickets'` で、変えたのが `scripts/spawn-worker.sh` の `exec_worker` の始めの1行と `tests/` の下だけであることを見る。ほかのファイルか、`spawn-worker.sh` のほかの行が変わっていれば失敗
  basis: tickets/ の外の差分は spawn-worker.sh の exec_worker の始めの1行と tests/spawn-worker/test-spawn-worker-resume.sh の12行だけ（evidence.md の5行目）
- [x] 仮定: Linux のコンテナ `pdh144-ubuntu-py:local` に python3 が `/usr/bin/python3` にあり、`--network none` で動く（合意の前の ac-check で1回動いた。試験の初めに無ければ止まる）
  basis: コンテナの中に /usr/bin/python3 があり、--network none で偽の CLI が動いた（チケットの試験と GitHub issue 213 の試験の --linux の回）
