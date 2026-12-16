---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "失敗する読み手の試験が、偽の worker が pdh.py next より先に終わると waiting=agent reason=worker-failed を受け取って落ちる（GitHub issue 243）"
created_at: "2026-12-16T16:51:49Z"
started_at: 2026-12-16T16:59:10Z # Do not modify manually
closed_at: 2026-12-16T17:34:23Z # Do not modify manually
canceled_at: null # Do not modify manually
---


# 偽の worker が next より先に終わると、失敗する読み手の試験が落ちる

GitHub issue 243（本文は監督が書いたもので、依頼者の言葉ではない）: 全体試験の shared gate で、`tests/gate/test_pdh_status.py` の `NextTest.test_failed_reader_commits_keep_the_pm_changes` が、負荷の高いとき（12/16、issue 240 の測定で shared gate を3本並べた中、load average 約100〜130）に1回落ちた。期待は `waiting=worker` で、出たのは `waiting=agent reason=worker-failed`。issue は、偽の worker（mode=fail）が `pdh.py next` の返る前に終わり、`next` がそれを「すぐ終わった worker」と報告したためと見ており、`next` の動きは正しく、試験の前提が原因としている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。製品の範囲を広げず、ついでの直しを入れない（監督の指示）。負荷をかけて再現しない（ほかの PM の全体試験を揺らすため。監督の指示）。

## 調べたこと（12/17、合意の前）

- `scripts/pdh_next.py` の `check_early_starts` は、起こした直後に `PDH_NEXT_EARLY_SECONDS`（既定 2 秒、この試験の suite は 0）のあいだ `rc.txt` を待ち、そのあと `rc.txt` を1回読む。0 以外なら `waiting=agent reason=worker-failed` にする。待ちが 0 秒でも最後の1回は読むので、起こしてからその読みまでに偽の worker が終われば worker-failed になる。偽の claude の mode=fail は `echo` して `exit 1` するだけで、すぐ終わる。
- 仕掛けで決まって再現した（負荷なし）: 今の main（1f351b41）の `tests/gate/` と `scripts/` を `tools/test-shared-gate.sh` と同じ並べ方で置いた写しで、mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡す（`next` が worker の終わりを見てから返る。負荷で `next` が遅れたときと同じ順序）と、この試験は3回とも issue と同じ所（`advance` の1行目の比較）で `waiting=agent reason=worker-failed` を受け取って落ちた。仕掛けなしでは通る。
- 同じ file で mode=fail の `next` を待ち 0 秒で呼ぶほかの試験は2つ。`test_unreceived_suite_does_not_hold_the_readers_that_failed` は同じ仕掛けでも通った（読み手と一緒に全体試験の worker を起こすので、`post_evidence` が1行目を `waiting=worker` にする）。`check_parallel_reader_failures` は `next` の1行目を見ない。どちらも直さない。
- 直す形の下書き: この試験だけ、偽の claude を「`$FAKE_DIR/release-reader` ができるまで待ってから mode=fail の動きをする」ものに差し替え（同じ file の `test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader` と同じ形）、`next` の記録の確かめが済んでから release する。写しで、仕掛けありで3回、仕掛けなしで1回とも通った。

[完了条件](scope.md)

## 結果（12/17）

- 直したこと: `tests/gate/test_pdh_status.py` の `NextTest.test_failed_reader_commits_keep_the_pm_changes` の中だけで、偽の claude を「`$FAKE_DIR/release-reader` ができるまで待ってから mode=fail の動きをする」ものに差し替え、`next` の1行目・RUNNING の commit・PM の変更を確かめたあとで release する（4行の追加。assert は変えていない）。`next` と製品のコードは変えていない。
- 確かめたこと: チケットの試験（`tests/test-ticket-local.sh`）が、mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡して偽の worker を `next` より先に終わらせる。直す前は3回とも issue と同じ `waiting=agent reason=worker-failed` で落ち、直したあとは3回とも通り `next` は 10 秒以上待った。仕掛けなしでも通る。反例と差分の読み手は指摘なし。main を2回取り込み、そのたびに証拠と全体試験を取り直した（最後の全体試験は suite-3 で exit 0）。
- 直さなかったこと: 同じ file で mode=fail の `next` を待ち 0 秒で呼ぶほかの2つの試験は時刻に左右されない（1つは全体試験の worker も起こすので1行目が `waiting=worker` のまま、もう1つは1行目を見ない）。
