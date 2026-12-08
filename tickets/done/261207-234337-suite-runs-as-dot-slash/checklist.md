## 利用場面の試験計画

### next が回す全体試験（1つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh_status.py` の NextTest と同じ作り方で、候補の `scripts/` を `pdh/scripts/` に入れ、チケットを全体試験の番まで記録を済ませたもの）に、実行権限のある次の `scripts/test-all.sh` を commit する。本文は `$BASH`・`$-`・`LC_ALL` を出してから、その形で `./` と bash で結果が分かれる行を置く。(i) `#!/bin/bash` で、PATH の先頭に別のファイルの `bash` を置き、本文は `$BASH` がその別の bash なら 0、そうでなければ 1 で終わる。(ii) `#!/bin/sh` と process substitution。(iii) `#!/bin/zsh` と zsh だけの書き方（ヘルパーの1行なし。zsh が無い環境では skip と書く）。(iv) `#!/usr/bin/env -S LC_ALL=C bash -eu` と値の無い変数を読む行。(v) `#!/usr/bin/env -S -i bash -eu`。(vi) `#!/bin/bash -e -u` と `#!/usr/bin/env bash -eu`。(i)(ii)(iv)(v)(vi) はヘルパーの1行があるものと無いもので、PDH-check-readiness の `next` が起こした worker suite-1 を `worker wait` で待ち、続けて `next` を打つ。照合する事実: 同じ版の別の clone（記録が `next` に響かない所）で、同じ環境変数と stdin `/dev/null` で製品のルートから打った `./scripts/test-all.sh` の終了コードと標準出力。worker の rc か stdout がそれと違う、rc が 0 でないのに `next` が `suite-pass` を書く、`next` の出力に終了コードと `pdh-workers/suite-1` が出ない、のどれかなら失敗。
  basis: 667df2d の `test_suite_worker_matches_direct_launch_*` で、別 clone の直接起動と worker の終了コード・標準出力が一致した。失敗時は `next` が終了コードと出力先を表示し、`suite-pass` は付かなかった。zsh も実行した。 PM が f9c04af で同じ試験を collect し、macOS で通った（coverage-results.json）。
- [x] 前の版（ff357ec）の `scripts/` で上の行の試験を回し、(i)(ii)(iii)(iv)(v) の少なくとも1つで worker の rc が `./scripts/test-all.sh` と違って落ちることを見る（Linux では (vi) も）。前の版でもすべて通れば、試験がこのチケットの直しを確かめていないので失敗。
  basis: ff357ec では同じ試験が失敗した。PATH の Bash を使った `#!/bin/bash` で worker が 0、直接起動が 1。Ubuntu の `#!/usr/bin/env bash -eu` は worker が 1、直接起動が 127。`#!/bin/bash -e -u` は終了コードが同じでも、worker だけが本体を実行した。 PM も f9c04af の試験を GATE_SCRIPTS_REVISION=ff357ec で回し、macOS で worker の試験の with_helper・without_helper の各10の subTest と zsh が落ち、ubuntu:24.04 の container でも同じく落ちた（old-version-mac・old-version-linux）。
- [x] 実行権限が無い `scripts/test-all.sh`（`#!/bin/bash -o errexit`・`#!/bin/zsh -eu`・`#!/usr/bin/env -S LC_ALL=C bash -eu`）と、実行権限があって1行目が `#!` で始まらないもので、`next` の worker を待って `next` を打ち、候補と前の版（ff357ec）の `scripts/` で比べる。2つの版で worker の rc・stdout か `suite-pass` の有無が食い違えば失敗。今の試験（`test_suite_worker_uses_shebang_options_*_without_execute_permission` など）はこの形で残す。
  basis: 667df2d と ff357ec の `test_suite_worker_preserves_bash_fallback_*` で、実行権限なしと shebang なしの両方が同じ Bash の参照実行と一致した。終了コード・標準出力・`suite-pass` の有無を確認した。

### ヘルパーの1行が残す記録（2つ目の AC）

- [x] 候補の `INSTALL.md` のヘルパーの1行と `install.py` の `SUITE_HEADER` が、前の版（ff357ec）とバイト単位で同じかを見る。違えば失敗（すでに入っている製品の1行で効かなくなる）。下の試験は、この1行を2行目に置いた `scripts/test-all.sh` で回す。
  basis: 667df2d の `test_helper_line_is_byte_identical` で、`INSTALL.md` のヘルパーと `install.py` の `SUITE_HEADER` がそれぞれ ff357ec とバイト単位で一致した。試験のヘルパーも INSTALL.md と一致した。
- [x] 使い捨ての製品（`tests/gate/test_pdh.py` の GateTest と同じ作り方）に、2行目がヘルパーの1行で実行権限のある `scripts/test-all.sh` を commit し、本体が動いた回数を数えるファイルを置く。次の先頭の行と起こし方で1回ずつ打ち（打つたびに tree を変える）、`.git/pdh-suite/` に記録が増えたかを見る。記録が残らないはず: `#!/bin/bash -E`・`-T`・`-C`・`-f`・`-O extglob`・`-l`・`--posix`・`+B` を `bash` で、`#!/usr/bin/env -S LC_ALL=C bash -eu` を `bash -e` で、(i) の `#!/bin/bash` を PATH の先頭の別の `bash` で、`#!/bin/sh` を `bash` で、`#!/usr/bin/env bash` を `bash -e` で打った回。記録が残るはず: 同じ先頭の行を `./scripts/test-all.sh` で打った回、`#!/usr/bin/env bash` を `bash` で打った回と `scripts/` の中で `bash test-all.sh` と打った回、`#!/bin/sh` を `sh` で打った回、`#!/usr/bin/env -S LC_ALL=C bash -eu` を `bash -eu` で打った回（受け入れた制約）、`#!/bin/bash -m` を `bash` で打った回（3つの値に出ないオプション）。Linux では、`#!/bin/bash -e -u` をどの起こし方で打っても記録が残らないはず。照合する事実: 同じ回の本体に出させた `$BASH`（リンクをたどった先）・`$-`・`set +o; shopt -p` の出力が、`./scripts/test-all.sh` の回と同じか。記録の有無がその「同じか」と食い違う、本体の回数が1回でない（もう1度起こした回で本体が動く）、のどれかなら失敗。
  basis: 667df2d の `test_suite_records_only_matching_launch_settings` で、起動方法21通りを比較し、成功して起動時の3つの値が一致した回だけに記録が残ることを確認した。本体の出力と実行回数も取り、Bash が本体で復元しない起動時フラグは、同じ shebang でヘルパーを外した補助スクリプトから観測した。 AC の例ごとの記録の有無は、PM がチケットの tests/launch-table.py（054cfc8）で表にし、macOS と ubuntu:24.04 の container の両方で AC の期待どおりだった（-E・-T・-C・-f・-O extglob・-l・--posix・+B を bash で 0、env -S LC_ALL=C bash -eu を bash -e で 0・bash -eu で 1、-m を bash で 1、PATH の別の bash で 0、#!/bin/sh を bash で 0・sh で 1、env bash を bash -e で 0・bash で 1・scripts/ の中で 1、Linux の #!/bin/bash -e -u はどの起こし方でも 0）。
- [x] 上の行のすべての起こし方で、終了コード・標準出力・標準エラーを、前の版（ff357ec）の `scripts/` で同じファイルを同じ起こし方で打った回と比べる（本体は通るものと途中で失敗するものの2つ）。食い違えば失敗。
  basis: 667df2d と ff357ec を同じ使い捨て製品に交互に入れた `test_manual_exit_and_output_match_previous_version` が macOS と Ubuntu で通った。21通りの引数と shebang を、成功・途中失敗の本体、直接起動・手動起動で比べ、終了コード・標準出力・標準エラーが一致した。
- [x] 前の版（ff357ec）の `scripts/` で、記録が残らないはずの起こし方の試験を回し、記録が残って落ちることを見る。前の版でも通れば失敗。
  basis: ff357ec の `test_suite_records_only_matching_launch_settings` は、たとえば `#!/bin/bash -E` をオプションなしで起動した回の記録数が期待の 0 に対して 1 となり失敗した。667df2d で通った。
- [x] NextTest の作り方で、ヘルパーの1行と通る本文の `scripts/test-all.sh`（`#!/usr/bin/env bash` と `#!/bin/bash -E`、実行権限あり）を、`next` が起こした worker で回す。照合する事実: worker の rc 0、`next` が `suite-pass` に HEAD を書き、`.git/pdh-suite/` に記録が1つ残る。記録が無い、`suite-pass` が書かれない、のどれかなら失敗。続けて、`#!/bin/bash -E` のファイルを手で `bash` で打ってから `next` を打つと、`next` は記録を使わず worker を起こす（`did=started-worker`）。「記録を使用した」が出れば失敗。
  basis: 667df2d の `test_suite_worker_matches_direct_launch_with_helper` で env bash と bash -E の成功が `suite-pass` の HEAD とキャッシュ1件になった。`test_suite_starts_a_worker_after_a_manual_run_without_shebang_errtrace` は 667df2d で worker を開始し、ff357ec は手動起動の記録を使って失敗した。
- [x] 実行権限が無い `scripts/test-all.sh` と、1行目が `#!` で始まらないもので、ヘルパーの1行の記録の有無と終了コードを、候補と前の版（ff357ec）で比べる（今の `test_suite_reuses_a_pass_from_a_non_executable_script_run_with_dash`、`test_suite_preserves_dash_errexit_and_leaves_no_record` と、5つのオプションを見る試験を実行権限の無いファイルで回したもの）。食い違えば失敗。
  basis: 667df2d と ff357ec の `test_suite_fallback_preserves_recording_without_the_checked_options`、5オプションと dash の試験がともに通った。実行権限なしと shebang なしで終了コード・記録の有無を確認した。
- [x] 通った記録がある tree で、`bash`・`bash -e`・`./scripts/test-all.sh`・`next` のどれで回しても、本体を回さずに「Suite passed at …」を出すか、`next` が記録を使う。本体が動く（数えるファイルが増える）、もう1度起こす回が起きる、のどれかなら失敗。
  basis: 667df2d の `test_constraint_suite_probe_reads_bash_env_only_on_a_cache_miss` と `test_suite_reuses_a_manual_success_and_writes_the_current_head` が通った。手動3経路は本体も比較用の再起動も行わず、`next` は worker を起こさず現 HEAD を記録した。ff357ec も既存記録を `next` で再利用した。

- [x] 再合意（Q2）で足した: 実行権限のある `#!/usr/bin/env bash` とヘルパーの1行の `scripts/test-all.sh`（通る本体）で、`BASH_ENV` のファイルが PATH の先頭に別のファイルの bash のあるディレクトリを足す環境から `./scripts/test-all.sh` を2回打つ。照合する事実: 同じ別の bash を初めから PATH の先頭に置いた対照（起動ファイルなし）では記録が1つ残り2回目は「Suite passed at …」。対象の回で rc が 0 でない、記録が残る、2回目に本体が回らない、のどれかなら失敗（直した AC の例外のとおりでない）。前の版（ff357ec）では記録が残ることも見る。見張りの試験として製品の試験に置き、`docs/known-limits.md` の行から名前で指す。
  basis: 9e28188 の test_constraint_suite_does_not_record_when_startup_changes_bash_path が de76e38 で macOS と ubuntu:24.04 の container の両方で通った（BASH_ENV が PATH を変えた回は2回とも rc 0、記録0、本体2回。対照は記録1で Suite passed）。GATE_SCRIPTS_REVISION=ff357ec では記録が残って両 OS で落ちた。docs/known-limits.md の行が見張りの欄でこの試験を指す。tests/repro-startup-path.sh でも macOS の #!/usr/bin/env bash -l を含めて同じ（startup-path-repro）

- [x] 再合意（Q3）で足した: 実行権限のある `scripts/test-all.sh`（2行目にヘルパーの1行、本体は通る）を、擬似端末を制御端末にして `./scripts/test-all.sh` と打つ。1行目は `#!/bin/bash -i` と `#!/bin/bash -m` と `#!/bin/bash`。照合する事実: どれも記録が1つ残り、2回目は「Suite passed at …」。記録が残らなければ失敗（前の版 ff357ec は記録した。候補 7bb947d では macOS の `-i` と Linux の `-m` で記録0だった）。
  basis: 973273a の test_suite_records_and_reuses_direct_passes_on_a_terminal が fc0b09f で macOS と ubuntu:24.04 の container の両方で通った（-i・-m・#!/bin/bash のどれも記録1と Suite passed）。GATE_SCRIPTS_REVISION=7bb947d では macOS の -i と Linux の -m で記録0で落ちた。tests/repro-tty.sh でも同じ（terminal-repro）
- [x] 再合意（Q3）で足した: `#!/bin/bash -m` のファイルを、擬似端末から `bash scripts/test-all.sh`（`-m` を付けない）で打つ。照合する事実: ヘルパーの1行を持たない別のファイルで、同じ擬似端末から `./` と `bash` で打った回の3つの値を取り、同じなら記録1、違えば記録0（ubuntu:24.04 の bash 5.2 では違うので記録0、macOS の `/bin/bash` 3.2 では同じ）。期待を OS ごとに書き分けず、取った値から決める。食い違えば失敗。
  basis: test_suite_records_a_manual_terminal_pass_only_if_settings_match が fc0b09f で両 OS で通った。期待はヘルパーの無いファイルを同じ擬似端末から ./ と /bin/bash で打った値から決めている。ubuntu:24.04 では記録0、macOS では記録1。7bb947d と ff357ec では Linux で記録1が残って落ちた
- [x] 再合意（Q3）で足した: 擬似端末から打った回の終了コードと出力（標準出力と標準エラー）が、前の版 ff357ec の scripts で同じく打った回と同じ。もう1度起こす回の出力（`#!/bin/bash -x` のトレース、`BASH_ENV` のファイルが標準エラーに書く行）が、その回の出力に出ない。照合する事実: 前の版の出力。違えば失敗。
  basis: compare-suites の test_terminal_exit_and_output_match_previous_version（PM が足した、ff357ec と今の版を同じ擬似端末から比べる試験）と test_suite_probe_discards_terminal_output が fc0b09f で両 OS で通った。implement-3 は、読み捨てを外すと後者が落ちることを確かめた
- [x] 再合意（Q3）で足した: もう1度起こす回が上限の時間で終わらないと記録しない。上限を短くした `scripts/pdh.py` の値で、起動ファイルが上限より長くかかる回を試す（10 秒待たない）。照合する事実: 本体は1回回り、終了コード 0、記録0。見張りの試験として製品の試験に置き、`docs/known-limits.md` の行から名前で指す。
  basis: test_constraint_suite_probe_timeout_leaves_no_record（implement-4 で端末なしと擬似端末の2つの subTest にした）が fc0b09f で両 OS で通り、ff357ec では両方の subTest が記録が残って落ちた。docs/known-limits.md の Q3 の行が見張りの欄でこの試験を指す
- [x] 再合意（Q3）で足した: 擬似端末を作れない環境（GitHub の bot の runner や container で `/dev/ptmx` が無いとき）でも全体試験が通る。擬似端末を使う試験は、`os.openpty()` が失敗するときだけ飛ばし、飛ばす条件を試験の docstring と evidence に書く。標準エラーが端末でない回（`next` を含む）は、前の実装と同じく端末なしでもう1度起こす（今の試験がそのまま通る）。
  basis: /dev/pts を tmpfs で空にした ubuntu:24.04 の container（os.openpty が FileNotFoundError）で、擬似端末の部分だけが飛び（skipped 7、理由は os.openpty failed）、ほかは通った（no-pty-linux）。test_constraint_suite_does_not_record_when_the_probe_cannot_open_a_terminal が、試験の擬似端末はあり、もう1度起こす回の擬似端末だけを作れないとき、端末から打った回は記録0、端末なしで打った回は擬似端末を作ろうとせず記録1になることを両 OS で確かめた（読み手 review-3 の指摘で、端末なしで比べ直す形から直した）。docker の -t なしの container では擬似端末の試験も飛ばずに通った。GitHub の Actions では確かめていない

### 仮定と確かめられない前提

- [x] 実装が依存する仮定: ヘルパーがファイルをもう1度起こすときに付ける引数の印は、OS と1行目のプログラム（`env -S`、`env -S -i`）を通ってヘルパーの1行まで届く。記録を決めるコードを書く前に、macOS と ubuntu:24.04 で `#!/usr/bin/env -S -i bash -eu` のファイルに印を付けて起こし、ヘルパーの1行の `"$@"` に印が出るかを見る。届かない、もう1度起こすことが入れ子で続く、のどれかなら失敗。
  basis: 実装前に macOS と Ubuntu 24.04 で `env -S -i bash -eu` の `"$@"` に印と後続引数が届いた。667df2d のヘルパー付き試験でも直接起動が終了し、本体は1回で記録が残った。
- [x] 実装が依存する仮定: `-m` は、端末の無い所では `$-` にもコマンド置換の中の `set +o` にも出ない（macOS の bash 3.2 と ubuntu:24.04 の bash 5.2）。試験の「記録が残るはず」の `-m` の行の前に確かめる。出れば、その行の期待を直す。
  basis: 実装前に端末なしで /bin/bash の通常起動と `-m` を比較し、macOS の Bash 3.2 と Ubuntu の Bash 5.2 の両方で `$-` と `set +o; shopt -p` が一致した。667df2d でも `-m` を省いた回に記録が残った。
- [x] Linux: 上の試験のうち全体試験とヘルパーの試験を、ubuntu:24.04 の container（bash 5.2、/bin/sh は dash、zsh を入れる）で候補の `scripts/` で回す。落ちれば失敗。GitHub の bot の runner と GitHub Actions では回さない（push しないので動かない）。未確認と書く。
  basis: Ubuntu 24.04.5（Bash 5.2.21、dash、zsh 5.9）のコンテナで 667df2d の対象 gate 試験16件と互換性比較2件が通った。ff357ec では直接起動との差と誤記録を再現し、フォールバック試験は通った。GitHub の bot runner と Actions は未実行。 PM も 054cfc8 を container の中に写して回し、同じ試験 21 件（時間の1件は skip）と launch-table が通った（linux-candidate・launch-table-linux。repo を bind mount のまま回すと、root の os.access が実行権限の無いファイルにも真を返して 126 で落ちたので、container の中に写した）。
- [x] もう1度起こす分の時間を、中身の無い本体の `scripts/test-all.sh` で、候補と前の版（ff357ec）の `bash scripts/test-all.sh` を各10回打って中央値で比べる（macOS）。差が 0.5 秒を超えれば止めて PM に戻す。
  basis: macOS の `test_probe_overhead` で両版を各10回実行した。中央値は ff357ec が 0.273 秒、667df2d が 0.389 秒で、差は 0.117 秒だった。 PM が 97ad768 の前の版で collect した回は差 0.077 秒（ff357ec 0.168 秒、候補 0.244 秒）。

### 文書

- [x] `docs/known-limits.md` を ticket.md の「AC のほかにすること」のとおりに直す（全体試験の2行を実行権限が無いか `#!` で始まらないファイルに限った行にし、3つの値のほかのものが違う回の記録、もう1度起こすことで起動ファイルが読まれること、stdin と端末の3行を同じ形で足す）。見張りの欄の試験の名前が実在しなければ失敗。
  basis: 667df2d の `docs/known-limits.md` で既存2行を対象のフォールバックに絞り、Q1・再起動・stdin と端末の3行を追加した。5行の区切りと、見張り欄の試験名が実在することを確認した。
