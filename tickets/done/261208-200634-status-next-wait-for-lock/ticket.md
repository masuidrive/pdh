---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "同じチケットに status と next を並べて打っても、もう片方の検査を待ってから、並べずに打ったときと同じ番を返す（GitHub issue 170）"
created_at: "2026-12-08T20:06:34Z"
started_at: 2026-12-08T20:25:23Z # Do not modify manually
closed_at: 2026-12-08T21:56:46Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 同じチケットに status と next を並べて打つと、error=busy か PDH-check-readiness の番が返る

[完了条件](scope.md)

## 解決したいこと（GitHub issue 170）

PDH を入れた製品で、同じチケットについて `pdh.py status`・`pdh.py next`・`pdh.py ready` のどれかが検査を走らせているあいだに、PM か Stop hook か監督が別の `status` や `next` を打つと、後から打ったほうはもう片方を待たずに、`error=busy`（終了コード 2）を返すか、`ready` の検査がすでに走っていることを理由に `PDH-check-readiness` の agent の番を返す。PM は打ち直すか、返った番を読み違えて手を止める。

issue の本文（監督が書いたもの。依頼者の言葉ではない）は、本来の動きを「もう片方の検査が終わるのを待ち、並べずに打ったときと同じ番を返す」と書いている。完了承認の依頼を開く `pdh.py request open` は、97f038f（GitHub issue 150 の直し）から lock を 60 秒まで待つようになったが、`status` と `next` は今も待たない。

## 今のコードで分かったこと（main 4b57ea1）

- チケットの検査は、チケットのディレクトリに `flock` をかけて重ならないようにしている。lock を取るのは次の所で、`request open` 以外はどれも `LOCK_NB` で待たない。
  - `scripts/pdh.py` の `ticket_validation`（955〜982 行）。`pdh.py ready` と、`next` の全体試験を起こす前の検査が通る。lock を取れないと `validation is already running` の `GateError`（966 行）。
  - `scripts/pdh_status.py` の `run_ready`（813〜834 行）。`status` と `next` が完了承認の手前で `ready` を子のプロセスで回す前に、lock を `LOCK_NB` で確かめてすぐ離す（821〜825 行）。取れないと `Failed("busy")`（823 行）で、`status` も `next` も `error=busy`（終了コード 2）を返す。確かめたあと子の `ready` が lock を取るまでにすき間があり、そのあいだにほかの検査が lock を取ると、子の `ready` が `validation is already running` で止まり、`inspect`（1209〜1212 行）が `PDH-check-readiness` の agent の番（key `ready`）を返す。
  - `scripts/pdh_next.py` の `suite_turn`（312〜323 行）。全体試験を起こす前の検査で lock を取れないと、`reason=test-failed` と `needs: …validation is already running` を返す（全体試験が落ちたように見える）。
  - `scripts/pdh_request.py` の `ready_for_open`（182〜200 行）。lock を 60 秒まで待って取り、取ったままの file descriptor を子の `ready` に渡す（子は同じ open file description に lock をかけ直すので止まらない）。
  - `scripts/pdh_coverage.py` の `collect`・`observe`・`bind`（296〜301 行）。このチケットでは扱わない（下の「扱わないこと」）。
- 全体試験そのもの（`scripts/pdh_worker.py` の `launch_suite`）は lock を引き継がない。lock を持つのは検査のあいだだけ。
- 使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture。このチケットの `tests/repro_170.py`）で main 4b57ea1 の scripts を回した結果:
  - lock をほかのプロセスが持つあいだに、完了承認の番で `status` を打つと `error=busy`（終了コード 2）、`next` も `error=busy`、`pdh.py ready` は終了コード 1 で `validation is already running`。全体試験の番で `next` を打つと `reason=test-failed` と `needs: …validation is already running`。lock が空いたあとの `status` は完了承認の番に戻った。
  - 完了承認の番で `status` と `next` を同時に打つと、20回とも（別の回では10回とも）どちらか一方が `PDH-check-readiness`（`missing: ready が通る記録（…validation is already running）`）を返した。lock を持たせて打った `status`・`next` と違い、並べて打つと `error=busy` ではなくこちらの形になった。
  - 1つずつ打ったときの所要: `status` 約 4.1 秒、`next` 約 4.2 秒、`pdh.py ready` 約 2.0 秒（そのうち lock を持つのは `ready` の検査のあいだ）。この repo（閉じたチケット 41）で、`close` の `ready` だけが回す `checks/closed-with-acceptance.sh` は約 5.8 秒。
- `scripts/pdh-stop-hook.py` は `status` を 20 秒で打ち切り（33 行の `STATUS_TIMEOUT`）、打ち切ったときと、`status` の終了コードが番を表さないとき（`error=busy` の 2 を含む）は止まるのを許す（387〜389 行）。
- `scripts/pdh-ticket-ready.sh`（`./ticket.sh close` の pre_close）は `pdh.py ready` を直接呼ぶ（28 行）。監督によれば、12/08 に GitHub issue 142 のチケットの close で、pre_close の `ready` が監督の見張りの `status` と重なり `validation is already running` で1回止まった（打ち直して通った）。この文言を出すのは `ticket_validation` の 966 行だけなので、同じ仕組み（`LOCK_NB` で待たない lock）で起きた。

## 保証したいこと

同じチケットの検査（`ready` と、全体試験を起こす前の検査）は、チケットのディレクトリの lock を取ってから始め、終わるまで持つ。lock を取る `status`・`next`（と AC4 を合意したときは `pdh.py ready`）は、lock が空くまで最大 60 秒待つ。待って取った lock は検査が終わるまで持ち、`status`・`next` は取った lock を子の `ready` に渡す（`request open` が 97f038f から行っている形）。そのため、確かめてから子が取るまでのすき間が無くなり、同じチケットの検査は重ならずに1つずつ走る。並べて打ったコマンドは、lock を待っているあいだに作業ツリーと HEAD が変わらなければ、lock を取った順に1つずつ打ったときと同じ結果になる。60 秒を過ぎても空かないときは待つのをやめ、lock が空かなかったことを言って止まる（`status`・`next` は今と同じ `error=busy`）。

この保証に入らないもの: lock を 60 秒より長く持つ処理（閉じたチケットが数百ある製品の `close` の `ready`、テストを回す `pdh_coverage.py collect`）のあいだに打った `status`・`next` は、60 秒待ってから `error=busy` を返す。Stop hook の `status` は 20 秒で打ち切られ、今の `error=busy` と同じく止まるのを許す。lock を離したあとに commit するもの（`request open` は lock を離してから依頼を commit し、`./ticket.sh close` は `ready` のあとに commit する。PM が自分で commit するときも同じ）と並べたとき、その commit が `ready` の検査の途中に入ると、検査は `HEAD changed during readiness validation` で止まり、`status`・`next` は `PDH-check-readiness` の番を返す（lock を待たないことと別の起き方で、直す前の版でも起きる。下の「扱わないこと」）。

## 依頼者が決めたこと（このチケットで使うもの）

- 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（会話の Q373）。GitHub issue 170 は、issue の仕分けで、ある条件のときだけ起きるものの組に入れた。
- 「170はすすめて」（12/09、会話の Q468）。直し方は決めていない。このチケットの AC が直し方の案で、合意で決める。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub issue 113 の2つ目のコメント）。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。

## 決めたことの出典

- 依頼者の言葉は、会話の Q373 と Q468 だけ。
- GitHub issue 170 の本文（本来の動きの文を含む）は監督が起票したもので、依頼者の言葉ではない。AC1・AC2 はその文を起点にした。
- AC4（`close` の `ready`）は issue の本文に無い。監督が渡した 12/08 の1回（GitHub issue 142 のチケットの close）をもとに PM が足した。

## AC のほかにすること

- `scripts/README.md` の終了コード 2 の `busy` の説明（44 行）を、60 秒待っても lock が空かなかったときの意味に書き直す。
- `docs/known-limits.md` に、上の「この保証に入らないもの」の1つ目（lock を 60 秒より長く持つ処理のあいだは `error=busy`）を、今の行と同じ形で1行足す。

## このチケットで扱わないこと

- `scripts/pdh_coverage.py` の `collect`・`observe`・`bind` が lock を待たないこと。テストを回すあいだ lock を持つが、そのあいだに lock を要る `status`・`next`（完了承認の手前の `ready`）に来ることはふつう無い（証拠を取る番で回すので）。issue の起きることに入らない。
- `ready` の検査の途中に commit が入ると `HEAD changed during readiness validation` で止まること。main 4b57ea1 の使い捨ての製品で、0.3 秒おきに progress.md を commit しながら完了承認の番の `status` を15回打つと、15回とも `PDH-check-readiness`（`missing: ready が通る記録（HEAD changed during readiness validation）`）を返した。検査のコマンドが重なることではなく、commit と検査が重なることで起きる。起票の候補にする。
- Stop hook の `status` の打ち切り（20 秒）を変えること。
- `request open` の待ち方（97f038f で直した。60 秒）を変えること。
- `skills/pdh/SKILL.md`、`github-bot/` を変えること。
- push、PR、GitHub への書き込み。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は、これまでのチケットと同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## 結果

- `scripts/pdh.py` に `validation_lock` を足した。コマンドを打ってからの 60 秒を期限に、チケットのディレクトリの lock を待って取る（時間切れは `ValidationLockTimeout`）。`ticket_validation` と、直接打った `pdh.py ready`（`./ticket.sh close` の pre_close を含む）が使う。
- `scripts/pdh_status.py` の `run_ready` は、lock を待って取ったまま子の `ready` に fd を渡す。確かめてすぐ離していたすき間が、並べて打ったときの `error=busy` と `validation is already running` の原因だった。`status`・`next` は時間切れで `error=busy` と `detail:` を返し、`scripts/pdh_next.py` は読み手と全体試験を同じ回に起こす番だけ、読み手の結果を残して `needs:` で言う。`scripts/README.md` の `busy` の説明と `docs/known-limits.md` の1行（60 秒より長く lock を持つ処理のあいだは `busy`）を直した。
- 試験: `tests/gate/test_pdh_status.py` に10件足し、`test_cannot_run` と `ApprovalRequestTest` の lock の形を直した。足した10件は初回合意の版 cb6bafc の scripts で落ち、この版で通る。チケットの `tests/acceptance_170.py` で、並べて打つ組ごとに10回、実際の 60 秒の時間切れ（`status`・`next` 2つの番・`ready` が 60.05 秒）、`./ticket.sh close`（3秒で離すと通り、離さないと 60.39 秒で止まる）を確かめた。
- 全体試験は 0e1095a で通った（`suite-pass`）。差分の読み手は指摘なし。反例の読み手は確定した反例なし。
- 直さずに完了承認の報告に並べたもの（行き先は監督が決める）: `ready` の検査中の commit で `HEAD changed during readiness validation` になる件、`pdh_coverage.py` が lock を待たない件、全体試験の番の `next` が worker の記録の lock を時間の上限なく待つので、先取りされると約 120 秒で `busy` を返す余地がある件（11回試して0回）。
- 完了承認は Q561=1（監督が依頼者に代わって選んだ）。
