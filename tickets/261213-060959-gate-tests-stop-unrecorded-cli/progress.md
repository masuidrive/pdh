# 経過

## 12/13 起票と原因の再現（PM）

- 利用者（PDH の配布元で開発する人と、その PM・worker）が判断するのは、全体試験や gate の試験の結果を見て、チケットを進めるか止めるかを決めること。gate の試験が本物の `claude`・`codex` を権限の確認なしで起こすと、許していない場所で CLI が動き利用料がかかり（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）、全体試験で起きると試験の中身が通っていても失敗になって回し直しに約5分かかる（Brief の「AC に要る以上の時間をかけられる」）。
- 原因を再現で確かめた（本物の CLI には届かない形。PATH から本物の `claude`・`codex` のあるディレクトリを外し、記録して `exit 1` する見張りの `claude`・`codex` を PATH の先頭に置いた。試験は偽の CLI をさらにその前に置く）。issue の「考えられる原因」とは止めそこねる所が違った。
  - `scripts/spawn-worker.sh` の入口は、supervisor を切り離して起こし、`pid.txt` を書いてから返る（510〜523 行）。なので `pdh.py worker start` が返った時点で `pid.txt` は必ずある。後始末の `stop_workers` は `pid.txt` の supervisor を SIGKILL で止める。
  - 止めそこねるのは、supervisor が CLI の子を `&` で起こしたあと、`child-pid.txt` を書く前（314〜319 行）に SIGKILL を受けたとき。子は SIGKILL を受けず、`stop_workers` が見たときには `child-pid.txt` が無いので止められない。子はそのあと一時ディレクトリが消えてから `python3 -I -S` で `os.execvp("claude", …)` を呼び、PATH の次の `claude` を起こす。cwd は消えた `.git/pdh-workers/review-2/.tree` のまま。
  - 確かめ方: 試験が使う `spawn-worker.sh` の写しで、子を起こしてから `child-pid.txt` を書くまでに `sleep 1`、子が CLI を起こす前に `sleep 0.5` を入れ、`stop_workers` の頭に `time.sleep(0.3)` を入れた（窓を広げただけで、順序は変えていない）。`WorkerTest` の、最後に worker を起こして待たずに終わる3つの試験（`test_claude_worker_reads_stdin_and_returns_the_last_event_as_the_result`、`test_second_worker_of_a_running_role_is_not_started`、`test_implementation_is_not_started_before_the_human_agreed`）を回すと、見張りが3回呼ばれた。claude 2回は issue と同じ引数・同じ cwd（`…/product/.git/pdh-workers/review-2/.tree`）、codex 1回は implement-2（`exec --dangerously-bypass-approvals-and-sandbox …`、cwd は試験の product）。macOS と Linux（ubuntu 24.04 のコンテナ、`setsid` の道）で同じだった。
  - 同じ窓を入れて `tests/gate/test_pdh_status.py` の `NextTest`（96 試験）を回すと、見張りの `claude` が3回呼ばれた（cwd は試験の repo の `…/workers/review-2/.tree`、`…/workers/review-4/.tree`、試験の repo）。`NextTest` の `stop_workers` も同じ形（`pid.txt` と `child-pid.txt` を別々に SIGKILL）なので、同じ原因で起きうる。
  - 窓を入れない写しで、全体試験と同じ並べ方の gate（`tools/run-shared-gate.py`、8 process、325 試験）を見張りつきで続けて回した。3回とも見張りは呼ばれなかった（1回 196〜255 秒）。issue の記録（12/12 の1回）と合わせ、まれにしか起きない。
- 直し方の見込み（実装は worker が決める）: supervisor は自分の process group の先頭にいる（macOS は `set -m`、Linux は `setsid`）。`child-pid.txt` を書く前に起こした子も同じ group にいるので、後始末で `pid.txt` の PID に SIGKILL を送ったあと、同じ PID の process group にも SIGKILL を送れば止まる（PID を先に止めるのは、Linux で `setsid` を呼ぶ前の supervisor を止めるため）。上の窓を入れた写しにこの形を入れると、macOS と Linux の `WorkerTest` の3試験で見張りは呼ばれなかった。製品のコード（`scripts/`）は変えず、試験も足さない。
- PM が選んだ: 試験の数と全体試験の時間を増やさない。直す形は試験の後始末の書き換えだけで、窓を広げた再現はチケットの `tests/` に置く ticket test にする。決めた決まり: 監督が渡した依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」と、`skills/pdh/SKILL.md` の「application test は close 後も製品が守る振る舞い」（後始末は製品の振る舞いではない）。
- `NextTest` を AC に入れるかは依頼者に聞く（Q1）。issue の本文が挙げるのは `tests/gate/test_pdh_worker.py` だけで、PM 共通の決まりの「issue の起きることを直すのに要るものだけを AC に入れる」からは外れうるが、原因・1回の損失・直し方が同じで、決まりで答えが1つに決まらない。
