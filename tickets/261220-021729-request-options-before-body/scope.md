# 完了条件

- 変えたあとの `pdh.py` で、`request close`・`update`・`cancel` は、`番号` と `本文` のあいだに option（`--ticket-dir <DIR>`、`--ticket-dir=<DIR>`、`--file <FILE>`、`update` の `--subject <件名>`）を置いても、option を `本文` の後ろに置いたときと同じ出力と終了値を返し、同じ記録を書いて commit する。Python 3.11.18、3.12.3（Ubuntu 24.04 の標準）、3.12.6、手元の macOS の 3.14.2 で打つ。変える前の版（9bce801b61508aa9574bfcac5d7cbfb05cfd3ee4。このチケットを起票したときの main。試すときはこの版のファイルを組にして使う）が 3.11.18・3.12.3・3.12.6 で同じ並びを `unrecognized arguments` と終了値 2 で断ることも、同じ手順で記録する
- 変える前の版で通る並び（option を `番号` の前か `本文` の後ろに置いたもの、`open`、`show`）は、変えたあとも上の4つの版で変える前の版と同じ出力・終了値・記録になる。引数の誤り（`番号` が無い、位置引数が多すぎる、知らない option、`--help`）も、変える前の版と同じ終了値で断るか案内する
- 通常の試験に、`番号` と `本文` のあいだに option を置いた `close`・`update`・`cancel` の試験を足す。その試験は、変える前の版に対して Python 3.11 で落ち、変えたあとの版で通る
- `.github/workflows/test-all.yml` は、今の Python 3.12 に加えて、README.md が求める最低の版の Python 3.11 でも `scripts/test-all.sh` を回す。push しないので GitHub Actions の実物では確かめず、同じ手順を docker の python:3.11 で回して、閉じる版の `scripts/test-all.sh` が終了値0で終わることを確かめる
- `docs/known-limits.md` に1行足す: 変えたあとの `pdh.py` から、変える前の版の `pdh.py` を持つ worktree のチケットを `--ticket-dir` で指すと、その worktree の `pdh.py` が同じ並びのまま受け取るので、`--file`・`--subject` を `番号` と `本文` のあいだに置いた並びは、Python 3.11 と 3.12.0〜3.12.6 では変わらず `unrecognized arguments` で断られる（その worktree がベースを取り込むまで）。見直す条件を付ける
- 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
