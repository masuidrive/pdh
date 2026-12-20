---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "request close・update・cancel が、番号と本文のあいだに option を置くと Python 3.11、3.12.0〜3.12.6、3.13.0 で unrecognized arguments で終わる（GitHub issue 262）"
created_at: "2026-12-20T02:17:29Z"
started_at: 2026-12-20T03:34:17Z # Do not modify manually
closed_at: 2026-12-20T06:02:12Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 依頼

GitHub issue 262 を直す。Ubuntu 24.04 の標準の Python（3.12.3）で、`pdh.py request close <番号> --ticket-dir <DIR> <本文>` が `unrecognized arguments` で終了コード 2 になり、依頼が閉じない。

依頼者の言葉（12/20、監督が中継）:「バグチケは全部進めて」。直す広さは、合意の問いで依頼者が選ぶ。

## 根本の原因（12/20、main 9bce801b のコードと、docker の Python で確かめた）

`scripts/pdh_request.py` の `main` は、`close`・`update`・`cancel` に、必須の位置引数 `番号` と、省ける位置引数 `本文`（`nargs="?"`）をこの順で置く。Python 3.12.6 まで（と 3.13.0）の argparse は、位置引数のあいだに option があると、option の前の位置引数をまとめて割り当てるときに、`本文` に0個を割り当てて使い終えたことにする。option の後ろの `本文` は割り当て先が無く、`unrecognized arguments` になる。CPython は 3.12.7 と 3.13.1 で、option の前の空の割り当てを取り消すように直した（3.12.6 と 3.12.7 の `argparse.py` の `_match_arguments_partial` を比べて確かめた）。3.11 は直っていない。

同じ原因で起きる場面（docker の python:3.11.18・3.12.6・3.12.7・3.12.12・3.13.0・3.13.18、Ubuntu 24.04 の 3.12.3、手元の macOS の 3.14.2 で、`main` の解析だけを打って確かめた）:

- 落ちる版: 3.11.18、3.12.3、3.12.6、3.13.0（AC の読み手は 3.12.0 も落ちることを確かめた）。通る版: 3.12.7、3.12.12、3.13.1（読み手）、3.13.18、3.14.2。README.md は Python 3.11 以降を求める。Debian 12 の標準は 3.11、Ubuntu 24.04 の標準は 3.12.3。
- 落ちる並び: `close`・`update`・`cancel` で、`番号` と `本文` のあいだに option（`--ticket-dir`、`--file`、`update` の `--subject`）を置いたとき。`update <番号> --file <FILE> <件名>` も、`本文` を件名に使う形なので同じに落ちる。`番号` の前とあいだの両方に option を置いた並びと、あいだに option を置いて `--` のあとに `本文` を置いた並びも落ちる（3.14.2 では通る）。
- 通る並び: option を `番号` の前か `本文` の後ろに置いたとき（`scripts/README.md` の 145〜147 行の書き方）、`open`（位置引数が `本文` の1つだけ）、`show`（位置引数が `番号` の1つだけ）。
- PDH のほかの argparse（`pdh.py` の `ready`、`pdh_next.py`・`pdh_worker.py`・`pdh_status.py`・`pdh_coverage.py`・`pdh_relabel.py`・`check_ticket_name.py`・`install.py`）には省ける位置引数が無く、この形にならない（`nargs` を使うのは `pdh_request.py` だけ）。
- 別の worktree に始めたチケットを `--ticket-dir` で指すと（`current-ticket` が無く候補がその1件だけのときも）、`main` は `--ticket-dir` を除いた引数を同じ並びのまま、その worktree の `pdh.py` に渡す（`pdh_status.elsewhere`）。直したあとも、その worktree の `pdh.py` が変える前の版なら、`--subject`・`--file` を挟んだ並びは同じに落ちる。
- CI（`.github/workflows/test-all.yml`）は `setup-python` の `3.12`（その時の最新の 3.12.x）だけで回るので、この失敗を拾わない。

## 原因の違うもの（このチケットでは直さない。監督に報告する）

- `close`・`cancel` に `本文` と `--file` を両方渡すと、`本文` を読まずにファイルの中身だけを記録し、終了値0で終わる。捨てたことは知らせない（AC の読み手が 3.14.2 で確かめた。`given()` は `--file` があると `本文` を読まない）。`open`・`update` では `本文` を件名に使う。

## 同時に進むチケット

GitHub issue 261 のチケット（261220-020920-request-number-unique-across-tickets）も `scripts/pdh_request.py` を変える見込み（番号の取り方と `open` の `--id`）。このチケットが変えるのは `main` の引数の解析で、`open` に引数を足すあちらと同じ関数に触る。

## 結果（12/20、依頼者が会話の Q1500=1 で範囲を選び、Q1501=1 で候補版 169114e2 の完了を承認した）

- `scripts/pdh_request.py` の `main` は、`close`・`update`・`cancel` だけを subparser の `parse_known_intermixed_args` で解析する。`--` のあとの語、負の数に見える語、末尾に余った `--` は、Python 3.14 と同じに扱うよう印を付けて渡す。`open`・`show` の解析は今までどおり。
- Python 3.11.18・3.12.3・3.12.6・3.13.0・3.14.2 で 30 の並びを打ち、直す前の版を 3.14.2 で打ったときと終了値・出力・記録が同じであることを確かめた（チケットの試験 `tests/test-ticket-local.sh`）。
- 通常の試験に `RequestTest.test_request_option_between_number_and_body` を足した。直す前の `scripts/` に対しては 3.11 で落ちる。
- CI の workflow は Python 3.11 と 3.12 の matrix で全体試験を回す（GitHub Actions の実物では未確認）。
- `docs/known-limits.md` に、古い `pdh.py` を持つ worktree へ `request` を回すとき、`--file`・`--subject` をあいだに置いた並びが残って断られる制約を1行足した。
- 反例と差分の読み手が挙げた1件（あいだと後ろの両方に option を置き、末尾に余った `--` を付けた並びを古い版で受け付ける）は、同じ AC のまま直した。
- 原因の違うバグ（本文と `--file` を両方渡すと本文を捨てる）は GitHub issue 264 に起票した（監督）。
