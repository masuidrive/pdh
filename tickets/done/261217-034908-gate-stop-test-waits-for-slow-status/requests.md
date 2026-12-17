## Q1 open | human | 2026-12-17T04:04:52Z#human-agreement | Q1. PDH（配布元）: GitHub issue 245 の直し方と AC に合意してください（会話の Q1280）
    Q1. PDH（配布元）: GitHub issue 245 の直し方と AC に合意してください（会話の Q1280）
    
    ## 誰が何をできるようになるか
    
    PDH を開発する人と、その代わりに `bash scripts/test-all.sh` を回す agent や bot は、git の起動が遅い環境でも、Stop hook が止めることを確かめる shared gate の試験（`test_pdh_status.RequestTest.test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn`）で、実際の不具合が無いのに赤になることがなくなります。製品の Stop hook の動き（`pdh.py status` を 20 秒で打ち切り、打ち切ったら止めずに通す）は変わりません。PDH を入れた製品の利用者から見える動きも変わりません。
    
    ## 確かめたこと（合意の前）
    
    - issue 244 と同じ遅い git（PATH の先頭に「待ってから本物の git を exec する」sh の git を置く）で、この試験1つを回しました。直す前は、遅らせないと通り、1回 0.25 秒・0.5 秒遅らせると issue と同じ assert で落ちます。
    - issue が「確かめていない」と書いた所要を測りました。この試験で hook が打つ `status`（完了の承認の手前の人の番）は git を 72 回起こし、遅らせないと 1.2 秒、0.1 秒で 9.8 秒、0.25 秒で 20.1 秒かかります。20 秒の打ち切りを 0.1 秒だけ超えて、hook が止めずに通していました。
    - 試験の側だけの直しを写しで試しました。試験が hook を動かす部品 `Fixture.stop` で、hook の打ち切りを外して動かします（issue 244 で lock の待ちを変えたのと同じ形）。こうすると、この試験は遅らせなくても 0.25 秒でも通り、shared gate 全体（384 件）も通りました。
    
    ## 直すのは試験の側か製品の側か
    
    known-limits の Stop hook の 20 秒の行は、見直しの条件を「終盤で hook が止めなかった報告が出たら、打ち切ったことを見える形で残す」としています。今回は、試験が git をわざと遅らせて起きた失敗で、実際の会話で hook が止めなかった報告ではありません。条件に当たらないと PM は判断しました。そのため、推奨は試験の側だけを直す案です。
    
    - 案 1（推奨）: 試験の側だけ直す。製品の hook と known-limits の行は変えない。
      - pros: 変えるのは試験の1部品の数行だけ。製品の振る舞いが変わらない。打ち切りの動きそのものは、今の2つの試験（`tests/test_stop_hook.py` の `test_slow_status_lets_the_agent_stop`、`StatusTimeoutTest`）が見張り続ける。
      - cons: 製品で `status` が 20 秒を超えると、hook が何も言わずに通す動きは残る（known-limits で受け入れ済み）。この部品では `status` が返らないと試験が終わらない（shared gate は issue 240・244 から `pdh.py` を時間の上限なく待っており、同じ扱い）。
    - 案 2: 製品も変える。打ち切ったときに、hook がそのことを見える形で残す（例: 利用者に見える知らせを出す）。試験の側の直しも要る。
      - pros: 大きな製品や混んだ機械で hook が止めなかったことに、利用者が気づける。
      - cons: known-limits の見直しの条件に当たらないまま製品の振る舞いを変える。Claude Code と Codex CLI で、知らせを見える形にする方法を確かめる作業が増える。このチケットの範囲（試験が落ちること）を超える。
    - 案 3: 製品の打ち切りを長くする（例: 60 秒）。
      - pros: 遅い機械でも hook が止めやすくなる。
      - cons: `status` が遅いとき、返答の終わりで最大 60 秒待たされる。試験はなお機械の速さに頼り、もっと遅い git では落ちる。
    
    ## 依頼者がすでに決めた向き
    
    - 依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。issue 245 の本文は監督が書いたもので、依頼者の言葉ではありません。
    - known-limits の Stop hook の 20 秒の行（打ち切ったら止めずに通す）は、依頼者が受け入れた制約です。
    
    ## PM が解釈して足したこと
    
    - 直す前の版で落ちることは 0.5 秒で確かめ、直したあとに通ることは issue の遅さ（0.25 秒）で確かめます。0.25 秒では直す前の所要（20.1 秒）が打ち切りを 0.1 秒しか超えず、直す前が通ってしまうことがあるためです（AC を読んだ読み手の指摘）。
    - `Fixture.stop` の打ち切りは、決まった秒数ではなく「打ち切りなし」にします。issue 244 と同じ扱いです。
    - ベースのブランチの検査の 5 秒の締め切り（issue 239 で足したもの）は変えません。shared gate で `Fixture.stop` を使う試験は、どれもその指摘を確かめていません。その指摘を確かめる `tests/test_stop_hook.py` の `BaseBranchTest` は、0.25 秒遅らせても通りました。
    
    ## AC（scope.md の全文）
    
    1. git の起動が1回あたり 0.25 秒遅くても、shared gate の `test_pdh_status.RequestTest.test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` は通る。負荷だけでは確かめず、git の起動を遅らせて確かめる。手元の macOS で、チケットの試験が `tools/test-shared-gate.sh` と同じ並べ方の写しを、直す前（main と分かれた所の版）と直したあと（閉じる版）の2つ作り、試験を起こすプロセスの PATH の先頭に「決めた秒数だけ待ってから本物の git を exec する」`#!/bin/sh` の git を置いて、この試験を `tests/gate` を import の先に足した `python3 -m unittest` で1回ずつ回す。直す前は 0.5 秒遅らせて（hook の中の `status` が 20 秒を大きく超える遅さ）、「止まる前に、人に聞くことを書いてください」が見つからない assert で落ちる。直したあとは 0.25 秒遅らせて通る（skip は通ったに数えない）。直す前で通るか別の所で落ちるなら、遅らせ方が効いていないので失敗とする
    2. shared gate の試験が Stop hook を動かす部品（`tests/gate/test_pdh_status.py` の `Fixture.stop`）は、hook が `pdh.py status` を待つ打ち切り（`scripts/pdh-stop-hook.py` の `STATUS_TIMEOUT`）を外した hook を、今と同じ入力（Stop の event、`PDH_WORKER` を除いた環境、`TMPDIR`）と今と同じ cwd で動かし、今と同じこと（終了値0、標準エラーが空、出力があれば `decision` が `block`、返すのは `reason`）を確かめる。`Fixture.stop` を使う試験の assert は変えない
    3. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_status.py` だけで、変わる所は `Fixture.stop` の中だけ。製品のコード（`scripts/`、`checks/`）、`docs/known-limits.md`（Stop hook が `status` を 20 秒で打ち切り、止めずに通す行を含む）、この repo に入れた写しの `pdh/` は変わらない
    4. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 製品の Stop hook の打ち切りの長さと、打ち切ったときの動きを変えること（案 2・3）。
    - GitHub の CI（Linux）で確かめること。変えるのは試験が hook を動かす形だけで、OS に依らないためです（issue 244 と同じ）。
    - shared gate のほかの試験を遅い git で測り直すこと。時間切れで落ちる所は issue 244 で直しています。
    
    ## 起票と known-limits（AC を読んだ読み手の指摘の処置）
    
    - 新しく起票したものも、known-limits に足したものもありません。
    - 5 秒の締め切りに関わる試験は、0.25 秒で正しく動いたので、起票も記入もしません。
    - `Fixture.stop` が `status` を上限なく待つことは、shared gate の今の待ち方（issue 240・244）と同じ種類なので、known-limits に足しません。
    
    ## 確かめていない前提
    
    - 直したあとの試験を 0.5 秒で回したときの所要。直したあとは 0.25 秒で確かめます。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）: 案 1。AC 1〜4 で進める。理由: known-limits の見直しの条件に当たらず、試験だけが機械の速さに頼って落ちているためです。
    - Q1=2: 案 2（打ち切ったことを見える形で残す）。AC を作り直して聞き直します。
    - Q1=3: 案 3（製品の打ち切りを長くする）。AC を作り直して聞き直します。
    - Q1=4: 直してほしい点を書く。

## Q1 closed | human | 2026-12-17T04:05:31Z@753796d260ed752c606d3d9ee654805c64f9e125 | Q1. PDH（配布元）: GitHub issue 245 の直し方と AC に合意してください（会話の Q1280）
    Q1=1（会話の Q1280=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 1: 試験の側だけ直す。AC 1〜4 で進める。理由（監督）: known-limits の 20 秒の行の見直しの条件（終盤で hook が止めなかった報告）に当たらず、案 2 は条件に当たらないまま範囲を広げる。案 3 は返答のたびに最大 60 秒待たせ、もっと遅い git では試験がまた落ちる。案 1 は issue 240・244 と同じ待ち方で、打ち切りの動きは test_slow_status_lets_the_agent_stop と StatusTimeoutTest が見張り続ける）

## Q2 open | human | 2026-12-17T05:04:27Z#approval | Q2. PDH（配布元）: GitHub issue 245 のチケットを、候補版 27d74741dd587d0f36e6af40836eb4e811b2c84a で閉じてよいですか（会話の Q1281）
    Q2. PDH（配布元）: GitHub issue 245 のチケットを、候補版 27d74741dd587d0f36e6af40836eb4e811b2c84a で閉じてよいですか（会話の Q1281）
    
    ## このチケットで達成したこと
    
    - 対象: PDH の配布元で開発する人と、その代わりに `bash scripts/test-all.sh` を回す agent や bot。手元の macOS で確かめた。
    - できるようになったこと: git の起動が遅くても（1回あたり 0.25 秒遅らせて確かめた）、Stop hook が止めることを確かめる shared gate の試験 `test_pdh_status.RequestTest.test_cancelling_a_followup_leaves_agreement_and_approval_on_the_humans_turn` が、実際の不具合なしに落ちなくなった。直す前は、hook が `pdh.py status`（git を 72 回起こし、0.25 秒遅れで 20.1 秒）を 20 秒で打ち切って止めずに通すので落ちていた。
    - 製品の Stop hook（20 秒で打ち切り、打ち切ったら止めずに通す）と known-limits の行は変えていない（Q1280=1 の案 1）。
    - 変えたのは `tests/gate/test_pdh_status.py` の `Fixture.stop` の中だけ（26 行足し 1 行消し）。
    
    ## AC ごとの結果（証拠は evidence.md）
    
    1. 遅い git で、この試験が通る: チケットの試験で、直す前の版（main と分かれた所 0b4a175a）を git 1回 0.5 秒遅らせると「止まる前に、人に聞くことを書いてください」が見つからない assert で落ち（248.9 秒）、閉じる版は 0.25 秒遅らせて通った（213.5 秒、skip 無し）。
       - 確かめ方: チケットの worktree で、claude・codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を起こす。終了値0で、最後に直す前の FAILED と直したあとの OK が出れば成功（約 4 分）。
    2. `Fixture.stop` は打ち切りを外した hook を、今と同じ入力・cwd で動かし、今と同じことを確かめる: hook を `runpy` で `__main__` として動かし（engine の `python3 pdh/scripts/pdh-stop-hook.py` と同じく、`sys.argv[0]`・`sys.path[0]` も合わせる）、hook が `pdh.py status` を起こした子プロセスの `communicate` だけ打ち切りを外す。標準入力の event、`PDH_WORKER` を除いた環境と `TMPDIR`、cwd、終了値0・標準エラーが空・`decision` が `block` の assert は変わらない。
       - 確かめ方: `git diff main...27d74741 -- tests/gate` を読む。
    3. 差分の範囲: `git diff --stat main...HEAD -- . ':!tickets'` は `tests/gate/test_pdh_status.py` だけで、hunk は `Fixture.stop` の中の1つ。`scripts/`・`checks/`・`docs/`・`pdh/` は変わらない。
    4. 全体試験: `pdh.py next` が起こした suite-2（8a61cbe9。候補版と tickets/ の外は同じ）の `bash scripts/test-all.sh` が終了値0（共有の gate 388 tests、0 skipped）。
    
    ## 読み手の指摘と処置
    
    - 反例（review-1、5352c6bf）: needs-fix。最初の形（hook を `importlib` でモジュールとして読み、`STATUS_TIMEOUT = None`）では hook が `__main__` でなくなり、hook の出す DeprecationWarning を標準エラーの assert が見落とす。AC 2 に反するので、`__main__` として動かす形に直した（implement-2）。worktree の `pdh.py` を呼ぶ形でも打ち切りを外した（implement-3）。直した版と main を取り込んだ版で同じ場面を試し、標準エラーの assert で落ちることを確かめて ok にした。
    - 差分レビュー（review-2 は全体の差分、review-3 は修正の差分）: 指摘 0 件。
    - 起票したものも、known-limits に足したものもない。
    
    ## 途中で変わったこと
    
    - main（issue 247 などを閉じた版）を取り込んだ（ぶつかり無し）。取り込んだ版で、チケットの試験・反例の場面・全体試験を取り直した。
    - 合意を聞いた版（2248c876）から、scope.md と product-brief.md は変えていない。
    
    ## 依頼と返し方
    
    - Q2=1（推奨）: 候補版 27d74741 で閉じてよい。
    - Q2=2: 直してほしい点を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `27d74741dd587d0f36e6af40836eb4e811b2c84a`。初回合意の版 `2248c876cf772993aed8661b90b09228ac4d2e50`。
    - 全体試験を通した版（`suite-pass`）`8a61cbe95fdc51b35e56ea960b2df6c4784e419e`。その版から候補版までに変わったファイルは `tickets/261217-034908-gate-stop-test-waits-for-slow-status/checklist.md`、`tickets/261217-034908-gate-stop-test-waits-for-slow-status/coverage-results.json`、`tickets/261217-034908-gate-stop-test-waits-for-slow-status/evidence.md`、`tickets/261217-034908-gate-stop-test-waits-for-slow-status/suite-pass`、`tickets/261217-034908-gate-stop-test-waits-for-slow-status/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T06:10:03Z@d9db1bbc956837002acc3953a4edd3854d76dfdc | Q2. PDH（配布元）: GitHub issue 245 のチケットを、候補版 27d74741dd587d0f36e6af40836eb4e811b2c84a で閉じてよいですか（会話の Q1281）
    Q2=1（会話の Q1281=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 27d74741 で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」）

