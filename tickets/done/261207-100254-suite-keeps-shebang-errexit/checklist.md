## 利用場面の試験計画

### next が起こす全体試験（1つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh_status.py` の NextTest と同じ作り方で、候補の `scripts/` を `pdh/scripts/` に入れたもの。チケットは全体試験の番まで記録を済ませてある）に、先頭の行が `#!/bin/bash -e`、本文に `set -e` が無く、`echo "test A: fail"; false` のあとに `echo "test B: ok"` がある `scripts/test-all.sh` を commit し、2行目にヘルパーの1行があるものと無いもの、実行権限があるものと無いものの4通りで、PDH-check-readiness の `next` が起こした worker suite-1 を `worker wait` で待ち、続けて `next` を打つ。照合する事実: 同じ版で製品の人が打つ `bash -e scripts/test-all.sh`（実行権限があれば `./scripts/test-all.sh` も）の終了コード 1 と標準出力「test A: fail」だけ。worker の rc が 0 になる、worker の stdout に「test B: ok」が出る、`next` が `suite-pass` を書く、`.git/pdh-suite/` に記録ができる、`next` の出力に終了コードと `pdh-workers/suite-1` が出ない、のどれかなら失敗。
  basis: 7ddd724（製品は e364738 から同じ）で NextTest の test_suite_worker_uses_shebang_errexit_* の4件が通った。4通りとも worker suite-1 の rc.txt は bash -e scripts/test-all.sh と同じ 1、stdout は「test A: fail」だけ（0o755 では ./scripts/test-all.sh とも同じ）。next は reason=test-failed、exit 1、pdh-workers/suite-1 を返し、suite-pass と .git/pdh-suite の記録は無い（coverage-results.json）
- [x] 同じ製品で、先頭の行が `#!/usr/bin/env bash`（`-e` を渡していない）の今の試験（`test_suite_runs_and_then_the_approval_is_the_humans` の exit 3 と exit 0、`test_suite_reuses_a_manual_success_and_writes_the_current_head`）と、先頭の行が `#!/bin/bash`、途中の false と最後の echo の本文を、候補の `scripts/` と前の版（a901fa0）の `scripts/` の両方で回す。照合する事実: 前の版の worker の rc と `suite-pass` の有無。2つの版で rc か `suite-pass` の有無が食い違えば失敗。
  basis: test_suite_worker_preserves_success_without_shebang_errexit（#!/bin/bash、途中の false のあと echo）、test_suite_runs_and_then_the_approval_is_the_humans、test_suite_reuses_a_manual_success_and_writes_the_current_head が、a901fa0 の scripts（tests/gate-junit.sh に GATE_SCRIPTS_REVISION=a901fa0）と 7ddd724 の scripts の両方で通った。worker の rc と suite-pass の有無は2つの版で同じ（coverage の old-version）
- [x] 前の版（a901fa0）の `scripts/` で1行目の試験を回し、落ちる（worker の rc が 0 で `suite-pass` が書かれる）ことを見る。前の版でも通れば、試験がこのチケットの直しを確かめていないので失敗。
  basis: GATE_SCRIPTS_REVISION=a901fa0 で4件とも落ちた。rc.txt と stdout が ('0', 'test A: fail\ntest B: ok\n') で、期待の ('1', 'test A: fail\n') と違った（coverage の old-version）

### ヘルパーの1行が残す記録（2つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh.py` の GateTest と同じ作り方）に、先頭の行が `#!/bin/bash -e`、2行目がヘルパーの1行、本文が途中の false と最後の echo の `scripts/test-all.sh`（実行権限あり）を commit し、`bash scripts/test-all.sh` と `sh scripts/test-all.sh` を打ってから `./scripts/test-all.sh` を打つ。照合する事実: ヘルパーの1行を足す前の同じファイルを `bash scripts/test-all.sh` で打ったときの終了コード 0 と標準出力（「test A: fail」と「test B: ok」）、本体が動いた回数（数えるファイル）。`bash`・`sh` の回の終了コードか出力が足す前と違う、`.git/pdh-suite/` に記録ができる、そのあとの `./scripts/test-all.sh` が「Suite passed at …」を出す、のどれかなら失敗。
  basis: test_suite_preserves_shebang_options_only_when_the_shebang_is_used が 7ddd724 で通った。-e と bash、-e と sh のどちらも、足す前と足したあとの rc 0・stdout・stderr が同じで、記録は無く、そのあとの ./scripts/test-all.sh は rc 1 と「test A: fail」だけ。a901fa0 の scripts では記録が残って落ちた
- [x] 同じ形で先頭の行を `#!/bin/bash -eu` にしたファイルも、`bash scripts/test-all.sh` の回で記録が残らないことを見る。記録ができれば失敗。
  basis: 同じ試験の subTest（-eu と bash）が 7ddd724 で通り、記録は無い。a901fa0 では記録が残って落ちた
- [x] 同じ製品（NextTest の作り方）で、チケットを全体試験の番まで進めてから `bash scripts/test-all.sh` を手で打ち、`next` を打つ。照合する事実: 前の版では `next` が「全体試験の記録を使用した」を出して `suite-pass` を書く（ac-check で再現した）。候補では `next` が worker を起こす（`did=started-worker`）。「記録を使用した」が出る、`suite-pass` が書かれる、のどれかなら失敗。
  basis: test_suite_starts_a_worker_after_a_manual_run_without_shebang_errexit が 7ddd724 で通った。手で打った bash は rc 0、そのあとの next は did=started-worker で「記録を使用した」を出さず、suite-pass は無く、worker は FAILED rc=1。a901fa0 では next が did=ran-test で suite-pass を書いて落ちた
- [x] 先頭の行が `#!/bin/bash -e` で本文が通る（途中の false が無い）ファイルを `./scripts/test-all.sh` と `bash -e scripts/test-all.sh` で打つと記録が残り、2回目と、そのあとに打つ `bash scripts/test-all.sh` は本体を回さず「Suite passed at …」を出す。先頭の行が `#!/usr/bin/env bash` のファイルは、今までどおり `bash scripts/test-all.sh` の回でも記録が残る。記録が残らない、使い回さない、のどれかなら失敗。
  basis: test_suite_records_and_reuses_success_when_shebang_errexit_is_active（./ と bash -e の回で記録され、そのあとは Suite passed で本体を回さない）と test_suite_reuses_a_manual_success_and_writes_the_current_head（#!/usr/bin/env bash の本体を bash で回した記録を next が使う）が 7ddd724 で通った
- [x] 実装が依存する仮定: ヘルパーの1行が渡す `$0` は、`./scripts/test-all.sh`・`bash scripts/test-all.sh`・別のディレクトリからの `bash /絶対パス/scripts/test-all.sh` のどれでも、先頭の行を読めるファイルを指す。先頭の行を読むコードを書く前に、3つの起こし方で `$0` を出させて確かめる。読めない起こし方があれば失敗。
  basis: 12/07、実装の前に macOS で、`$0` と `head -1 "$0"` を出す `#!/bin/bash -e` のスクリプトを ./scripts/test-all.sh、bash scripts/test-all.sh、sh scripts/test-all.sh、/ から bash <絶対パス>、scripts/ から bash ../scripts/test-all.sh で起こした。$0 は ./scripts/test-all.sh、scripts/test-all.sh、scripts/test-all.sh、絶対パス、../scripts/test-all.sh で、5つとも起こした場所から先頭の行「#!/bin/bash -e」を読めた
- [x] 確かめられない前提: Linux（GitHub Actions の ubuntu）では回さない（push しないので CI は動かない）。macOS で確かめた結果だけを証拠にし、Linux は未確認と書く。
  basis: Linux では回していない。証拠はどれも macOS（Darwin 24.6.0）で取った。Linux は未確認として報告する
