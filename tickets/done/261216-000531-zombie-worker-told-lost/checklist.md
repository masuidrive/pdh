## 利用場面の試験計画

- [x] AC 1・3: チケットの試験（`tests/test-ticket-local.sh`）が、commit した版の `scripts/` を `tools/test-shared-gate.sh` と同じ配置で `git archive` し、ubuntu 24.04 + python3/git の image のコンテナで、root でない利用者・試験の `python3` を PID 1 にして gate の `test_pdh_worker` を `--init` なしと `--init` 付きで回す。全件 OK なら成功。照合する別の事実: 同じ試験で `scripts/` だけを main 0bf201be のものにした配置では、`--init` なしで `test_running_killed_and_lost_workers_are_told_apart` が kill のあとの待ちの loop（`assertLess`）で落ちる。直した版で `--init` なしの1件が落ちるか、直す前の版で落ちなければ失敗
  basis: 758521aa でチケットの試験を実行。--init なし（pid=1、uid=1000）と --init 付き（pid=7）で gate の test_pdh_worker 20件 OK。scripts/ だけ 0bf201be の配置では --init なしで対象の試験が assertLess の待ちの loop で FAIL
- [x] AC 2: 同じコンテナで PID 1 を自分の子しか回収しない `python3` にし、`spawn-worker.sh <dir> -- sleep 30` の supervisor と子を SIGKILL して、`/proc/<pid>/stat` が `Z` であることを確かめてから `spawn-worker.sh --wait <dir> 0` の出力を見る。直した版で `alive=no`、直す前の版で `alive=yes` なら成功。`Z` にならない（PID 1 が回収した）なら場面が成り立っていないので失敗
  basis: 同じ試験で supervisor（pid=14）と子（pid=23）が state=Z ppid=1 を確かめたうえで、候補版の --wait は alive=no、0bf201be は alive=yes（どちらも 75）
- [x] AC 3: 走っている worker の判断が変わらないこと。`--init` なしのコンテナで同じ試験の前半（`wait --seconds 0` が `RUNNING name=review-1 …` と 75）が通ること、差分で `/proc/<pid>/stat` の状態が `Z` のときだけ「いない」とし、`/proc` が読めない・EPERM のときは今までの判断のままであることを読む。走っている worker が LOST と出たら失敗
  basis: --init なしの 20件 OK に前半の RUNNING name=review-1 と 75 を含む。差分で、Z を読めたときだけ偽、/proc が読めない・PermissionError は従来どおり真であることを読んだ
- [x] AC 4: `git diff --stat <初回合意の版>..HEAD -- . ':!tickets'` が `scripts/pdh_worker.py` と `scripts/spawn-worker.sh` だけを挙げる。`pdh/` が出たら失敗
  basis: git diff --stat 5f6ff90f..28a56bf -- . ':!tickets' は scripts/pdh_worker.py と scripts/spawn-worker.sh だけ。pdh/ は無い
- [x] AC 5: macOS で `bash scripts/test-all.sh` が終了値 0（`next` が全体試験の番で起こす `suite-pass`）
  basis: 28a56bf で macOS の bash scripts/test-all.sh が終了値0（test-all: all checks passed）。閉じる版の記録は next の suite-pass で取る
- [x] 仮定: macOS には `/proc` が無いので、直した判断は macOS では今までどおり `kill -0` だけになる。launchd が supervisor を回収するので zombie は残らない（main の通常試験の同じ試験が macOS で通っていることで確かめる）
  basis: macOS の全体試験で test_pdh_worker が通った（/proc が無いので従来の kill -0 の判断のまま）
