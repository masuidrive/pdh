## 完了条件

- このチケットの版の PDH を入れた製品で、`suite-pass` を書く番（PDH-check-readiness）の `pdh.py next` が全体試験を `./scripts/test-all.sh` として起こし（起こしたときの作業ツリーの `scripts/test-all.sh` に、それを回す人の実行権限があり、1行目が `#!` で始まるとき）、その全体試験が 0 以外の終了コードで終わり、結果を受け取る `next` の HEAD が全体試験を起こした commit のままのとき、結果を受け取る `next` の `did:` と `needs:` は、全体試験の終了コードと出力の場所に加えて、その commit の `scripts/test-all.sh` の1行目と、全体試験の標準エラーの最初に1行目のプログラムの誤りがあれば本体の試験は回っておらず、1行目を直せば本体が回ることを示す（例: Linux の `#!/bin/bash -e -u` では、標準エラーの最初が `/bin/bash: - : invalid option` になる）。`suite-pass` は書かず、`scripts/test-all.sh` も1行目のプログラムも起こし直さない。
- 全体試験が 0 で終わらなかった回のうち1つ目の AC に当たらない回（`bash` で起こした全体試験（実行権限が無いか1行目が `#!` で始まらない `scripts/test-all.sh`）、終了コードが残っていない回、HEAD が変わった回）の `next` の案内と、全体試験が 0 で終わった回の `next` の動きは、前の版（bf5bb4c の scripts）と同じ。
