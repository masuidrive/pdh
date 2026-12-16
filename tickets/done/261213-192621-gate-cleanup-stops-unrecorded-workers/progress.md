# 経過

## 12/14 起票と再現（PM）

- 利用者（PDH の配布元で開発する人と、その PM・worker）が判断するのは、gate の試験や全体試験の結果を見て、チケットを進めるか止めるかを決めること。gate の試験を直接回していて、試験が worker を待つ前に落ちると、本物の `claude`・`codex` が権限の確認なしで起き、利用料がかかる（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。全体試験の中なら GitHub issue 202 の見張りが失敗にし、回し直しに約5分かかる（Brief の「AC に要る以上の時間をかけられる」）。
- 今の main（517c450f）で起きることを、本物の CLI を起こさない形で確かめた。gate の写し（GitHub issue 213 のチケットの試験と同じ作り: `spawn-worker.sh` の子を cd と exec の間で偽の CLI が消えるまで待たせる待ち合わせ、worker を起こした直後の `self.fail(...)`）で、`WorkerTest.test_spawn_goes_on_with_a_given_conversation` を最初の worker（`codex-run`）を起こした直後で落とした。PATH は `/usr/bin:/bin:/usr/sbin:/sbin` と python3 と、呼び出しを記録して終了値1で終わる見張りだけにした。
  - macOS: 5回中5回、見張りが呼ばれた（5行とも `codex`）。Linux のコンテナ（`pdh144-ubuntu-py:local`、`--user 65534:65534`、`--network none`、Python 3.12.3）: 5回中5回（5行とも `codex`）。どの回も差し込んだ fail だけで落ちた。
  - 原因: この試験は `spawn-worker.sh` を直接呼び、出力ディレクトリを product の隣（`codex-run`・`claude-run`・`review-run`）に置く。どの `workers.json` にも載らず、`self.started` にも載らない。後始末の `WorkerTest.stop_workers` は `self.started` の名前を記録で引いて止めるので、この worker を止めない。偽の CLI を置いた一時ディレクトリが消えたあと、worker は PATH の後ろの `codex` を起こす。
- GitHub issue 210 も同じ形だった: `NextTest.stop_workers` は `tickets/*/workers.json` と `.git/pdh-workers/workers.json` に載った worker だけを止め、試験が作った worktree の記録を見ていなかった（210 は worktree を後始末に渡す1行で塞いだ）。今の `NextTest.stop_workers` も、この2つの場所の外の記録（閉じたチケットの `tickets/done/*/workers.json`、worktree の Git ディレクトリの `pdh-workers/workers.json`）に載る worker や、記録の無い worker を止めない。
- `docs/known-limits.md` に、gate の試験の後始末に当たる行は無い。

## 12/14 直す形の比べ（PM）

監督の頼み（この試験だけを塞ぐ形と、「後始末が記録で worker を追う」形の穴をまとめて閉じる形を比べ、Brief の許せない失敗を防ぐ力と、足すコードの量で選ぶ）に沿って比べた。

- (A) この試験だけを塞ぐ: この試験が起こす3つの出力ディレクトリを後始末に渡す（たとえば `self.addCleanup` で出力ディレクトリの `pid.txt` を止める）。後始末が名前から記録を引く今の作りでは、出力ディレクトリを直接受け取る道を足す必要があり、行は増える。塞ぐのはこの試験だけで、`spawn-worker.sh` を直接呼ぶ試験や、記録が後始末の見ない場所に置かれる試験を足すたびに、同じ穴が開く（210 と 214 で2回）。
- (B) まとめて閉じる: 後始末が、記録を引かずに、後始末が見るディレクトリ（`WorkerTest` は試験の一時ディレクトリ全体、`NextTest` は product の repo。210 の1行で渡す worktree も同じ）の下を `os.walk` でたどり、`pid.txt` があって `rc.txt` の無いディレクトリの PID とその process group に SIGKILL を送る。`spawn-worker.sh` は起こすたびに出力ディレクトリに `pid.txt` を書いてから返り、終わると `rc.txt` を書くので、記録の有無と場所によらず、試験が起こしたまだ終わっていない worker が見つかる。止め方（supervisor、次に process group、`ProcessLookupError`・`PermissionError` を見逃す）は 208・211 の直しと同じ。
  - 写しの差分（scratch の patch）: `tests/gate/test_pdh_worker.py` に止める関数を1つ置き、`WorkerTest.stop_workers` と `NextTest.stop_workers` はそれを呼ぶだけにする。`self.started` とその3か所の書き足しを消す。2ファイルで27行足して37行消す（同じ止め方が2つの class に重ねて書かれていたのが1つになる）。
  - 写しで確かめた: 上の再現の写しで、macOS 5回中0回、Linux 5回中0回。記録の無いディレクトリに生きた process group の頭の PID を書いて後始末を呼ぶと、main では `NextTest`・`WorkerTest` とも process group が残り、(B) では2つとも無くなった。`WorkerTest` 全件と `NextTest` 全件（116件）は main と (B) の両方で通り、見張り0行、かかった時間は 358 秒と 360 秒（2つを同時に回した）。
  - `os.walk` にしたのは、走っている worker がディレクトリを消しても、たどる途中で止まらないため（`os.walk` は既定で、読めないディレクトリを例外にせず飛ばすと Python の文書にある。`Path.rglob` の扱いは確かめていない）。
  - (B) で失うもの: 2つの class の試験が、生きた process の PID を偽の `pid.txt` に書くと、後始末がその process を止める。今その形の試験は `StatusTest`（`pid_txt=os.getpid()`）だけで、`StatusTest` は `stop_workers` を使わない。今の作りでも、偽の記録に載せれば同じことが起きる。
  - (B) が覆わない所: 後始末が見るディレクトリの外で worker を起こす試験（`tests/spawn-worker/` の試験は自分の偽の CLI と後始末を持つ）。process group の外に逃げた process（213 で直した `SHELLOPTS` の形）。
- PM が選んだ: (B)。決めた決まり: 監督の頼み（防ぐ力と足すコードの量で選ぶ）と、依頼者の決まり「pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める」。保証したいのは「試験が起こした、まだ終わっていない worker は、偽の CLI が消える前に止まる」で、(B) は `spawn-worker.sh` が必ず書く `pid.txt` と `rc.txt` だけで成り立ち、試験が記録をどこに置くかに頼らない。(A) より防ぐ範囲が広く、足すコードは (A) より少ない（行が減り、`self.started` の書き足しという、試験を足す人が忘れうる決まりが無くなる）。製品のコード（`scripts/`）は変えない。
- 前のチケットの試験との関わり: 208 のチケットの試験は、2つの class に `    def stop_workers(self):` の行が1つずつあることを前提に、その直後に待ちを差し込む。211 のチケットの試験は、`setUp` を通さずに class を作り、`repo` と `started` を置いて `stop_workers()` を呼ぶ。(B) は2つのメソッドを残し、`self.repo` だけを読むので、どちらの前提も保つ（`WorkerTest` で `repo` の親を見るので、211 の試験では試験の作業ディレクトリをたどる）。210・213 のチケットの試験は試験の本文と `spawn-worker.sh` の行を目印にするので、(B) の差分は当たらない。AC3 で4つとも回す。
- PM が選んだ: 通常の試験（`def test_`）は足さない。決めた決まり: `skills/pdh/SKILL.md` の「application test は close 後も製品が守る振る舞いを通常スイートで検査する」。今回変えるのは試験の後始末で、製品の振る舞いは変えない（GitHub issue 210 と同じ）。確かめはチケットの試験に置く。

- ac-check | `tests/gate/test_pdh_worker.py` の `WorkerTest.test_spawn_goes_on_with_a_given_conversation` が、`scripts/spawn-worker.sh` を直接呼んで worker を起こした直後、その worker が終わる前に落ちても、その worker と、それが起こす process は、PATH で偽の `claude`・`codex` の後ろにある `claude`・`codex` を起こさない。これを、本物の `claude`・`codex` を PATH から外し（PATH にあれば試験を始めずに止まる）、呼び出しを記録する見張りの `claude`・`codex` を偽の CLI の後ろに置いて、この試験を最初の worker（出力ディレクトリ `codex-run`）を起こした直後で落とす写し（その worker が `cd` を済ませて CLI を `exec` する直前まで進んだのを待ってから落とし、worker は偽の CLI のディレクトリが消えるまでそこで待たせる。GitHub issue 210・213 のチケットの試験と同じ待ち合わせ）を5回回し、回し終えて3秒待ってから見張りの記録を見るチケットの試験で、macOS と Linux のコンテナのそれぞれで確かめる。直す前の版では macOS と Linux のどちらでも見張りが1回以上呼ばれ、直したあとの版では10回とも見張りが呼ばれない | main 517c450f の gate の写し（GitHub issue 213 のチケットの試験と同じ作りで、写す試験だけを替えた）を、本物の `claude`・`codex` を PATH から外して、macOS と `pdh144-ubuntu-py:local` のコンテナ（`--user 65534:65534`、`--network none`）で各5回回した。(B) の写し（scratch の patch を当てた版）でも同じく回した | main: macOS 5回中5回、Linux 5回中5回、見張りが呼ばれた（すべて `codex`）。(B): macOS・Linux とも5回中0回。どの回も差し込んだ fail だけで落ちた
- ac-check | `WorkerTest` と `tests/gate/test_pdh_status.py` の `NextTest` の後始末は、どの `workers.json` にも載っていない worker でも、後始末が見るディレクトリ（`WorkerTest` は product と偽の CLI を置いた試験の一時ディレクトリ、`NextTest` は product の repo）の下にあって、`pid.txt` があり `rc.txt` の無いディレクトリについて、`pid.txt` の PID の process とその process group を止める。これを、macOS で、2つの class それぞれについて、そのディレクトリの下の記録の無いディレクトリ（`WorkerTest` は product の隣の `codex-run`、`NextTest` は `tickets/done/x/tmp/workers/implement-1`）の `pid.txt` に、子を持つ生きた process group の頭の PID を書いて後始末を呼び、3秒のうちにその process group が無くなるかを見るチケットの試験で確かめる。直す前の版では2つとも process group が残り、直したあとの版では2つとも無くなる | main 517c450f と (B) の写しの gate で、`setUp` を通さずに2つの class を作り（`repo` と `started = []` を置く）、記録の無いディレクトリに `bash -c 'sleep 60 & …; wait'` を `start_new_session=True` で起こした process の PID を書いて `stop_workers()` を呼び、`os.killpg(pid, 0)` で3秒見た（GitHub issue 211 のチケットの試験と同じ見方） | main: `NextTest`・`WorkerTest` とも例外なしで process group が残った。(B): 2つとも例外なしで process group が無くなった
- ac-check | 直したあとの版でも、GitHub issue 208 のチケットの試験（`tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`）と GitHub issue 213 のチケットの試験（`tickets/done/261213-180809-gate-worker-path-blocks-real-cli/tests/test-ticket-local.sh`）を、本物の `claude`・`codex` を PATH から外して macOS と Linux のコンテナ（`--linux`）で回すとどれも終了値0で終わり、GitHub issue 210 のチケットの試験（`tickets/done/261213-172045-gate-next-worktree-cleanup/tests/test-ticket-local.sh`）と GitHub issue 211 のチケットの試験（`tickets/done/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh`）を macOS で回すとどちらも終了値0で終わる | 4つの試験の中身（どれも引数の版を `git archive` で写して回す。208 は2つの class の `    def stop_workers(self):` の行を目印にし、211 は `setUp` を通さずに class を作って `repo`・`started` を置き `stop_workers()` を呼び、210・213 は試験の本文と `spawn-worker.sh` の行を目印にする）と、(B) の差分 | (B) は2つの `stop_workers(self)` を残して `self.repo` だけを読むので、4つの試験の目印と呼び方は保たれる。回すのは候補版を commit したあと（4つとも版を引数に取るため）
- ac-check | このチケットの差分で、`tickets/` の外で変えるのは `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけで、`def test_` の行を足さない | (B) の写しの差分 | 差分は2つのファイルだけで、`def test_` の行は足さない（足すのは module の関数1つ）

## 12/14 AC の読み手 ac-read-1 の指摘と扱い（PM）

ac-read-1（6cc66a91）の指摘を、PM 共通の決まりの読み手の指摘の扱いに照らした。

- (1) AC1 の手順に、worker が CLI を起こす直前まで進むのを待つ条件が無い。ac-read-1 が待ち合わせなしの写しを回すと、直す前の版でも見張りは macOS 0/26、Linux 0/15 だった。PM の再現の写しは GitHub issue 210・213 のチケットの試験と同じ待ち合わせを入れていた（上の「起票と再現」）。PM が選んだ: AC1 の文に待ち合わせを書いた。決めた決まり: AC の文は閉じた言い方にし、コードが見分ける範囲と同じにする（PM 共通の決まり「AC の書き方」）。直す前と後の差を示す手順を AC から読めるようにするため。
  - 分かったこと: 待ち合わせが無いと、worker は CLI を起こす前に試験の一時ディレクトリへの `cd` と出力の書き込みを通るので、一時ディレクトリが消えたあとは CLI に届かない。届くのは、後始末が一時ディレクトリを消している間に worker が `exec` に進んだときだけ。issue の「頻度」（まだ観察していない）と合う。起きる見込みは低いが、起きたときの損失は Brief の許せない失敗に触れるので、issue の「いつ見直すか」（すぐ）のまま進める。
- (2) AC2 は手段（`pid.txt` と `rc.txt` で探す）を書いている。PM が選んだ: 直さない。決めた決まり: 読み手の指摘の扱い (2)（AC の文に照らして満たしていないと言えない）。監督の頼みが、記録で追う形と探す形を比べて選ぶことなので、選んだ形を AC に書いて合意を求める。
- (3) AC2 の範囲は `repo` だけから決める必要がある（211 の試験は `setUp` を通さず相対の `repo` を置き、210 の1行は `SimpleNamespace(repo=place)` で呼ぶ）。208 の試験は2つの class に `    def stop_workers(self):` の行が1つずつあることを前提にする。PM が選んだ: AC は変えない。(B) は2つのメソッドを残し、`self.repo` だけから探す範囲を決める（上の「前のチケットの試験との関わり」）。AC3 で4つの試験を回して確かめる。
- (4) AC が扱っていない場面: Linux での `NextTest` の後始末（AC2 は macOS だけ）。PM が選んだ: AC に足さない。決めた決まり: PM 共通の決まり「この issue の起きることを直すのに要るものだけを AC に入れる」。issue の場面（`WorkerTest` の1つの試験）は AC1 で Linux も確かめる。後始末は Python の `os.kill`・`os.killpg` で、OS で分かれる道を持たない。
- (5) AC が扱っていない場面: 2つの class の外で worker を起こす試験（`tests/spawn-worker/test-spawn-worker-resume.sh`、`tests/test_install_minimal.py`、`tests/test_stop_hook.py`）が途中で落ちたときに本物の CLI を起こすか。PM が選んだ: AC に足さず、起票の候補として監督に報告する（同じ穴があるかは調べていない）。決めた決まり: (4) と同じ。
- (6) AC が扱っていない場面: 製品に入れた PDH の gate の試験を製品の人が直接回す場面。PM が選んだ: AC に足さない。製品の gate の試験は配布元の `tests/gate/` と同じファイルなので、入れ替えで同じ直しが入る。決めた決まり: (4) と同じ。

- ac-read | PDH を使う人と PDH 自体を直す人が、gate の試験（`WorkerTest`・`NextTest`）を全体試験を通さずに直接回し、試験が worker を起こしたあと待つ前に落ちても、本物の `claude`・`codex` は起動しない。後始末は、どの `workers.json` にも載っていない worker も止める。全体試験の中で GitHub issue 202 の見張りが失敗にすることによる約5分の回し直しもなくなる（ac-read-1、6cc66a91） | (1) AC1 の手順に、worker が CLI を起こす直前まで進むのを待つ条件が無く、待ち合わせなしの写しでは直す前の版でも見張りが呼ばれない（macOS 0/26、Linux 0/15）。(2) AC2 は手段を書いている。(3) AC2 の範囲は `repo` だけから決める必要があり、208 の試験は `    def stop_workers(self):` の行を前提にする。(4) Linux での `NextTest` の後始末を確かめない。(5) 2つの class の外で worker を起こす試験を扱っていない。(6) 製品に入れた gate の試験を製品の人が直接回す場面を確かめていない | (1) AC1 に待ち合わせを書いた。(2)・(3) AC は変えない（AC3 で確かめる）。(4)・(6) AC に足さない。(5) 起票の候補として報告する。理由は上の各行
- request | Q1 | open | human | pdh（GitHub issue 214）: gate の試験の後始末が記録に載らない worker を止めず、本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
- request | Q1 | closed | Q1=1 を受け取った（会話の Q930=1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）。(B) で AC1〜4 のとおり進める。監督が挙げた決まり: (1) (B) は記録に載らない worker をまとめて止めるので、(A) より Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を防ぐ範囲が広い、(2) (B) は試験の行を減らし（+27/−37）、依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う、(3) scripts/ を変えない。読み手の指摘の扱いも監督の手順どおりでよい。起票の候補（class の外の3つの試験が本物に届くか）は、バグを見たのではなく調べていないことなので今は起票せず、監督がこのチケットのあとに調べるかを決める。

- first-agreement | 809b4324259b42c1ecbd52b73b2e36d3ca966bbe | Q1=1（会話の Q930=1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。(B) で AC1〜4 のとおり進める。決まり: (1) (B) は記録に載らない worker をまとめて止めるので、(A) より Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を防ぐ範囲が広い、(2) (B) は試験の行を減らし、依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う、(3) scripts/ を変えない）

## 12/14 start と実装の依頼（PM）

- Q930=1 を受けて、request close Q1・first-agreement を記録し（f39ae4cb・e273032f）、`./ticket.sh start` した（422b27eb）。試す操作を checklist.md に書いた。実装の依頼（`tmp/request-implement-1.md`。下書きの差分 `tmp/patch-b.diff`、写しの試験の下書き `tmp/probe.sh`・`tmp/unrecorded.py` を添えた）で implement-1 を起こす。

## 12/14 実装での故障再現

- `tests/test-ticket-local.sh` を実行。worker 起動直後に差し込んだ失敗は各5回とも狙った位置で発生した。修正前の `517c450f` は macOS・Linux とも見張り5行で終了値1、macOS の未記録グループは2つとも残った。候補版 `0a32941c` は両環境で見張り0行・終了値0、macOS の未記録グループは両方停止した。

## 12/14 確かめ（PM）

- implement-1（codex、0a32941c・b309071f）の差分は下書きの (B) と同じで、`test_pdh_status.py` の使わなくなった `suppress` の import も外した。config.toml の sha256 は変わっていない。
- PM が候補版 75dcdbb4 で AC1〜4 を確かめた（evidence.md）。AC3 の4つのチケットの試験は6回とも終了値0。
- checklist の「通常の試験」の行は外した。全体試験は `next` が起こす `suite-pass` の記録で PDH-check-readiness が照らすので、checklist に二重に持たない。

## 12/14 読み手の結果と扱い（PM）

- 全体試験 suite-1（9e9e92a2）は exit 0（`test-all: all checks passed`）。
- 差分の読み手 review-2: 指摘なし（ok）。
- 反例の読み手 review-1: 先に訪れる `pid.txt` が C の int に収まらない数だと、`os.kill` の `OverflowError` で走査が止まり、その下の記録に載らない生きた worker が止まらない。PM も候補版で再現した（`OverflowError`、group が残る）。読み手は `PermissionError`・`IsADirectoryError`・`UnicodeDecodeError`（`pid.txt` を読むとき）でも同じ道になると読んだ（試していない）。
- PM が選んだ: needs-fix で実装に戻す。決めた決まり: PM 共通の決まりの読み手の指摘の扱い (2)・(3)。AC2 の文（`pid.txt` があり `rc.txt` の無いディレクトリについて止める）に照らして、2つ目のディレクトリについて満たしていないと言える。(1)（直す前の版でも同じ動きなら直さない）は当てはめない: AC2 はこのチケットが新しく約束する振る舞いで、直す前の版にはこの約束が無い。今の試験に壊れた `pid.txt` を書く道は無く、起きる見込みは低いが、起きたときの損失は Brief の許せない失敗に触れ、直しは例外の受け止めを広げるだけで小さい。

## 12/14 反例の再現と修正

- AC2 のチケット試験で、正常な PID の親ディレクトリに範囲外の PID を置いた。macOS の `4d55ba17` は追加した2ケースだけが `OverflowError` で失敗し、グループが残った。候補版 `7687112a` は例外なしで全4ケースのグループが停止し、macOS・Linux とも見張り0行で終了値0。最初の版 `517c450f` は macOS で見張り5行、全4ケースのグループが残り、終了値1。

## 12/14 反例の直しと確かめ直し（PM）

- implement-2（codex、7687112a・26ea250a）: `stop_unended_workers` が `pid.txt` を読むときの `OSError`・`ValueError` と kill のときの `OverflowError` を受け止め、そのディレクトリだけを飛ばす。`pid.txt` はファイル一覧で見る。チケットの試験の AC2 に、親に壊れた `pid.txt` を置く場面を2つの class で足した。config.toml の sha256 は変わっていない。
- PM が候補版 a886afbb で AC1〜4 と反例を確かめ直した（evidence.md）。AC3 の4つのチケットの試験は6回とも終了値0。反例は ok（候補版で止まり、4d55ba17 では足した場面だけ残る）。
- 差分の読み手 review-3（修正の差分）: 指摘なし。全体試験 suite-2（e8659560）は exit 0。
- request | Q2 | open | human | pdh（GitHub issue 214）: gate の試験の後始末が記録に載らない worker も止めるようにしたチケットを、候補版 936750d4 で閉じてよいかを決めてください
- request | Q2 | closed | Q2=1 を受け取った（会話の Q931=1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）。候補版 936750d4 で閉じてよい。監督が挙げた決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...936750d4 の tickets の外は tests/gate の2ファイルだけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、後始末がたどるのは試験ごとの一時ディレクトリの下だけでほかの試験の worker を止めない、監督の clone で claude・codex を外した PATH でチケットの試験が候補版で macOS・Linux とも AC1 見張り 0行・AC2 4場面とも止まる・rc=0、809b4324 では AC1 5行・AC2 4場面とも残る・rc=1、suite-pass e8659560 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。

- approval | 936750d4254914f4999da6200fce4c443eb08d1c | Q2=1 を受け取った（会話の Q931=1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）。候補版 936750d4 で閉じてよい。監督が挙げた決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...936750d4 の tickets の外は tests/gate の2ファイルだけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、後始末がたどるのは試験ごとの一時ディレクトリの下だけでほかの試験の worker を止めない、監督の clone で claude・codex を外した PATH でチケットの試験が候補版で macOS・Linux とも AC1 見張り 0行・AC2 4場面とも止まる・rc=0、809b4324 では AC1 5行・AC2 4場面とも残る・rc=1、suite-pass e8659560 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。
