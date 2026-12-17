---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "shared gate の試験の後始末が worker を止めている最中に fork された子を止めず、試験の一時ディレクトリが消えたあとにその子が PATH の次の claude（test-all の見張り）を呼んで全体試験が落ちることがある（GitHub issue 257）"
created_at: "2026-12-17T10:40:50Z"
started_at: 2026-12-17T10:51:05Z # Do not modify manually
closed_at: 2026-12-17T11:33:41Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# shared gate の後始末で、止めている最中に fork された worker の子が残り、全体試験の見張りに当たる

GitHub issue 257（本文は監督が書いたもので、依頼者の言葉ではない）: 配布元の `bash scripts/test-all.sh` が、shared gate の試験がすべて通ったあとに、`tools/test-all.sh` の「PATH の偽の claude が呼ばれた」見張りで終了値1になることがある。12/17、c8e2011b で2回中1回。見張りが出した行の cwd は `<一時>/tmp/pdh-worker-<乱数>/product/.git/pdh-workers/review-2/.tree`、引数は読み手の claude の起こし方（`-p --output-format stream-json --verbose --dangerously-skip-permissions --effort high`）。issue と監督は、issue 246 の直し（dd32c227）の試験 `test_readers_and_suite_start_together_and_block_all_new_work` が読み手を待たせたまま終わるのが原因、と見立てていた（コードを読んだだけ）。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。

## 調べたこと（12/17、合意の前）

- 見張りの行の場所: 一時ディレクトリの名前 `pdh-worker-<乱数>/product` は、`tests/gate/test_pdh_worker.py` の `WorkerTest` の作り方（`prefix="pdh-worker-"`、その下の `product`）。issue 246 の試験がある `tests/gate/test_pdh_status.py` の `Fixture` は `pdh-status-<乱数>` を直に repo にする。したがって見張りに当たった読み手は issue 246 の試験のものではない。`WorkerTest` で、読み手 review-2 を起こしてすぐ終わる試験は2つある（`test_claude_worker_reads_stdin_and_returns_the_last_event_as_the_result` と `test_second_worker_of_a_running_role_is_not_started`。どちらも最後の行が `self.start("review")`）。
- 後始末の作り: `stop_unended_workers` は、`pid.txt` があり `rc.txt` が無い run ごとに、supervisor を SIGKILL し、続けてその process group を1回 SIGKILL する（f1b9f974、12/14 から）。supervisor は `spawn-worker.sh` が `set -m` で起こした group の leader で、worker の子はその group にいる。
- 仕組みの確かめ（手元の macOS、試験の写し main b099fc02）:
  - `spawn-worker.sh` で `sleep 0.5; 印を書く` を起こし、0.02〜0.08 秒後に同じ2回の SIGKILL を送った。2000 回のうち 13 回、子が残って印を書いた（0.04〜0.06 秒で多く、負荷を掛けると 600 回で 1 回だった）。同じ条件で group へ空になるまで送り直すと 1000 回で 0 回。残った子の process group は supervisor の PID と同じで、親は 1 だった。supervisor が子を fork している最中に SIGKILL が届くと、group へ送った時点にまだ無かった子が、そのあとで group に入って残る。
  - fork し続ける leader（`while :; do (sleep 0.3; 印) & done`、別 session）を 0.05 秒後に同じ2回の SIGKILL で止めると、100 回中 42 回で子が残った。group が空になるまで 0.01 秒ごとに送り直すと、100 回中 0 回。
- 全体試験と同じ壊れ方の再現: 試験の写しで、`WorkerTest` を継いで `self.start("review")` のあとに決めた秒数だけ待って終わる試験を、PATH に見張りの claude を置いて回した。負荷を掛けずに 600 回は 0 回。CPU を回すプロセス 10 個で負荷を掛けて 240 回で 1 回、issue と同じ形の行（cwd が `pdh-worker-<乱数>/product/.git/pdh-workers/review-1/.tree`、引数が読み手の claude）が出た。実際の2つの試験は、負荷なしで 80 回、`test_pdh_worker` の全体を 8 並列で 16 回回して 0 回。頻度は負荷と時間の重なりで決まり、全体試験の1回でどれだけ起きるかは測っていない。
- Linux での振る舞い（Docker の `python:3.12-slim`）: fork し続ける leader を今の2回の SIGKILL で止めても、子が残ったのは 100 回中 0 回。Linux の kernel は fork の途中に届いた group への signal を取りこぼさないので、この競り合いは macOS で起きる。zombie だけが残った group への `killpg` は、macOS では `PermissionError` だが Linux では成功を返す。そのため「エラーが返るまで送り直す」だけだと、zombie を回収しない環境（PID 1 が回収しないコンテナ）では毎回上限まで待つ。この image には `ps` が無く、`/proc` はある。GitHub の CI（`.github/workflows/test-all.yml`）は `ubuntu-latest` で全体試験を回す。
- AC を読む読み手（ac-read-1）の指摘で、AC 1 を直し方の手順から結果の形に書き直し、上限の値と、上限に達したときに試験を失敗にすることと、Linux の zombie の扱いを足した。チケットの下の試験は全体試験に入らず、閉じたあとに戻っても見張るものが無いので、shared gate に試験を足す形にした（AC 2）。
- issue 246 の直し（dd32c227）との関係: issue 246 の試験の読み手は、後始末のはるか前に fork を終えているので、この競り合いには当たらない。issue の「dd32c227 のあとの版」は起きた版を書いたもので、原因ではない。後始末の作りは 12/14 から同じなので、それより前の版でも起きうる。
- issue 255（Ctrl-C で偽の読み手が残る）との関係: 255 は試験を Ctrl-C で止めると後始末そのものが走らない件で、この直し（後始末の中の送り直し）では直らない。逆に 255 を直しても、後始末の中の競り合いは残る。別の件として扱う。
- 製品のコードにも同じ形がある: `scripts/pdh.py`（全体試験の前の検査の時間切れ、1133 行）と `scripts/pdh-stop-hook.py`（status の時間切れ、710 行）は、時間切れの group へ SIGKILL を1回だけ送る。fork し続ける leader へ group の SIGKILL を1回だけ送ると、100 回中 40 回で子が残った。製品の時間切れの場面で起きるかは確かめていない。このチケットでは直さず、起票するかを監督に知らせる。

[完了条件](scope.md)
