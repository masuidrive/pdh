## 利用場面の試験計画

- [x] bot の run を始めた版（合意も完了条件も無い）から、agent が同じ run でチケットの `scope.md` と `first-agreement` の行を commit した使い捨ての repo（`tests/scripts/pdh_hooks_gate_test.sh` が作るのと同じ形）で、`pdh-hooks.sh gate <start> HEAD push 1` を回す。照合する事実は AC の文字列「完了条件の合意: <チケット名> に `first-agreement` を記録していますが、」で、stdout の違反の行がこれで始まり、stderr が空であること。違反の行に「に  を」（語の抜け）が出るか、stderr に `command not found` が出れば失敗。
  basis: e6241da の tests/reproduce.sh で、gate の stdout が AC の文字列で始まり stderr は空。広げた gate の試験の4場面も通った。evidence.md の1行目、coverage の entrances-repro
- [x] 同じ repo で、gh を偽物にして `CODING_BOT_START_SHA=<start>` で `pdh-hooks.sh final 1 agent/issue-1 100` を回し、Issue に出す最終レポートを読む（人が読む場面）。「### ⚠ 人の確認より先に進んだ記録があります」の節に、`- ` のあとが上と同じ文の行が1つあり、stderr（Actions の log にあたる）に `command not found` が無いこと。節の行の語が抜けるか、stderr にエラーが出れば失敗。
  basis: 同じ再現で、最終レポートの節に AC の文字列の行が1つ、stderr は pdh-hooks の log だけ。evidence.md の1行目
- [x] bot の run の初めと同じく、`run-action.sh` から抜き出した `install_pdh_pre_push_hook` を `CODING_BOT_START_SHA` と `ISSUE_NUMBER` を渡して動かし（試験と同じ抜き出し方）、hook を置く。stderr が空で、置いた hook の取り消し方の文に「`first-agreement` の行を消す」が入り、gate を呼ぶ行には `pdh-hooks.sh` の場所と start の SHA が展開されて入っていること（heredoc を引用符なしのまま保つ）。続けて合意を先に記録した commit を push し、push が断られ、出力（agent が読む）に上と同じ違反の行と取り消し方の文があり、`command not found` が無いこと。hook が置けない、push が通る、語が抜ける、エラーが出る、のどれかなら失敗。
  basis: 同じ再現で、hook を置くときの stderr は空、置いた hook と push の出力に「`first-agreement` の行を消す」、gate を呼ぶ行に場所と SHA が入り、push は断られた。evidence.md の2行目
- [x] `tests/scripts/pdh_hooks_gate_test.sh` を、上の3つ（違反の行の全文の先頭、gate と final と hook を置くときの stderr、hook の取り消し方の文）を数えるように広げる。直す前の `pdh-hooks.sh` 145行目と `run-action.sh` 66行目に戻すと、その検査が語の抜けか stderr の理由で落ち、直した版で通ること。直す前の版で落ちなければ失敗（検査が見逃している）。
  basis: tests/scripts/pdh_hooks_gate_test.sh は 32 から 55 checks。製品の2行を b37e165 の版に戻すと15件、145行目だけで12件、66行目だけで3件が、語の抜けか command not found で落ち、直した版で 0 failures。coverage の mutation-check
- [x] 候補版の worktree で、`next` が起こす全体試験（`bash scripts/test-all.sh`）の出力を読み、`first-agreement: command not found` の行を数える。照合する事実は main 4c6eb24 で、同じ全体試験の中の `tools/test-distributed-scripts.sh` が2行出したこと。1行でもあれば失敗。全体試験が通らなければ失敗。
  basis: e7832b0 の bash scripts/test-all.sh は終了コード 0、first-agreement: command not found は0行。evidence.md の3行目、coverage の full-suite-output
