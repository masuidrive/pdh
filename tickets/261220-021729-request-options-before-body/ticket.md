---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "request close・update・cancel が、番号と本文のあいだに option を置くと Python 3.11、3.12.0〜3.12.6、3.13.0 で unrecognized arguments で終わる（GitHub issue 262）"
created_at: "2026-12-20T02:17:29Z"
started_at: 2026-12-20T03:34:17Z # Do not modify manually
closed_at: null   # Do not modify manually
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
