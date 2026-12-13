## Q1 open | human | 2026-12-13T19:34:45Z#human-agreement | pdh（GitHub issue 214）: gate の試験の後始末が記録に載らない worker を止めず、本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    pdh（GitHub issue 214）: gate の試験の後始末が記録に載らない worker を止めず、本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    
    ## 何が起きているか
    
    gate の試験 `WorkerTest.test_spawn_goes_on_with_a_given_conversation`（`tests/gate/test_pdh_worker.py`）は、`scripts/spawn-worker.sh` を直接呼んで worker を起こします。この試験が worker の終わりを待つ前に落ちると、試験の後始末がその worker を止めません。偽の CLI を置いた一時ディレクトリが消えたあと、worker は PATH の後ろにある本物の `codex` を権限の確認なしで起こすことがあります（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。
    
    PM が今の main（517c450f）で確かめました。本物の CLI を PATH から外し、呼び出しを記録する見張りを置いた写しを使っています。写しでは、worker が CLI を起こす直前まで進んだのを待ってから試験を落としました。
    
    - macOS で5回中5回、Linux のコンテナで5回中5回、見張りが呼ばれました（すべて `codex`）。
    - 原因: 後始末（`WorkerTest.stop_workers`）は、`self.started` に載った名前を worker の記録（`workers.json`）で引き、その worker だけを止めます。この試験の worker は、`self.started` にも記録にも載りません。
    - 待ち合わせを入れない写しでは、PDH の AC の読み手が回したところ、直す前の版でも見張りは呼ばれませんでした（macOS 0/26、Linux 0/15）。worker は CLI を起こす前に一時ディレクトリへの `cd` と書き込みを通ります。そのため、本物に届くのは、後始末が一時ディレクトリを消している間に worker が CLI の起動へ進んだときだけです。起きる見込みは低いのですが、起きたときの損失が Brief の許せない失敗に触れるので、issue のとおりすぐ直します。
    - GitHub issue 210 も同じ形でした。`NextTest.stop_workers` は決まった2つの場所の記録だけを見ていて、試験が作った worktree の worker を見落としていました（210 は worktree を後始末に渡す1行で塞ぎました）。
    
    ## 依頼者と監督がすでに決めた向き（写し）
    
    - 依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」（依頼者の決まり）。
    - 「coding botは触らなくていい」（依頼者の決まり）。`github-bot/` は変えません。
    - 監督の頼み（依頼者の答えではありません）: 「試験が起こした worker を、後始末が記録（self.started、workers.json）で追って止める」形の穴が 210 と 214 で2回出た。今回の1件だけを塞ぐ形と、この残りをまとめて閉じる形（例: 後始末が、試験の一時ディレクトリの下にある、rc.txt の無い pid.txt をすべて探して止める）を比べ、Brief の許せない失敗を防ぐ力と足すコードの量で選ぶ。`scripts/` は変えない見込み。208・210・211・213 のチケットの試験を壊さない。
    - issue 214 の本文（監督が書いたもので、依頼者の言葉ではありません）: 「本来は、試験が落ちても、試験が起こした worker は偽の CLI を消す前に止まるはず」。
    
    ## PM が比べて選んだこと（解釈して足した部分）
    
    - 推す形 (B): 後始末が記録を引かずに、試験のディレクトリ（`WorkerTest` は試験の一時ディレクトリ全体、`NextTest` は product の repo）の下をたどります。`pid.txt` があって `rc.txt` の無いディレクトリを見つけたら、その PID とその process group を止めます。`spawn-worker.sh` は起こすたびに `pid.txt` を書いてから返り、終わると `rc.txt` を書きます。このため、試験が記録をどこに置いたか、そもそも記録があるかによらず、まだ終わっていない worker が見つかります。止め方は GitHub issue 208・211 の直しと同じです。
      - コード: 止める関数を1つにまとめ、2つの class の `stop_workers` はそれを呼ぶだけにします。`self.started` と、試験ごとにそれへ名前を書き足す決まりも無くなります。差分は試験の2ファイルで27行足して37行消します。製品のコード（`scripts/`）は変えません。
      - PM の写しで確かめた結果: 上の再現は macOS・Linux とも5回中0回になりました。記録の無いディレクトリに置いた生きた process group は、main ではどちらの class でも残り、(B) では2つとも止まりました。`WorkerTest`・`NextTest` の116件は (B) でも通り、かかった時間も変わりませんでした（main 358秒、(B) 360秒）。
    - 比べた形 (A): この試験の3つの出力ディレクトリだけを後始末に渡す形です。今の後始末は名前から記録を引くので、ディレクトリを直接受け取る道を足すことになり、行は増えます。塞ぐのはこの試験だけで、記録に載らない worker を起こす試験が増えるたびに同じ穴が開きます（210 と 214 で2回）。
    - (B) で失うもの: 2つの class の試験で、生きた process の PID を偽の `pid.txt` に書くと、後始末がその process を止めます。今その形の試験は `StatusTest` だけで、`StatusTest` はこの後始末を使いません。今の作りでも、偽の記録に載せれば同じことが起きます。
    - 通常の試験（`def test_`）は足しません。変えるのは試験の後始末で、製品の振る舞いは変えないためです（GitHub issue 210 と同じ）。確かめはチケットの試験で行います。
    - PDH の AC の読み手の指摘を受けて、AC1 に待ち合わせ（worker が CLI を起こす直前まで進んだのを待ってから落とす）を書きました。これが無いと、直す前の版でも見張りが呼ばれず、直す前と後の差を示せません。
    
    ## 完了条件（AC。scope.md の全文）
    
    1. `tests/gate/test_pdh_worker.py` の `WorkerTest.test_spawn_goes_on_with_a_given_conversation` が、`scripts/spawn-worker.sh` を直接呼んで worker を起こした直後、その worker が終わる前に落ちても、その worker と、それが起こす process は、PATH で偽の `claude`・`codex` の後ろにある `claude`・`codex` を起こさない。これを、本物の `claude`・`codex` を PATH から外し（PATH にあれば試験を始めずに止まる）、呼び出しを記録する見張りの `claude`・`codex` を偽の CLI の後ろに置いて、この試験を最初の worker（出力ディレクトリ `codex-run`）を起こした直後で落とす写し（その worker が `cd` を済ませて CLI を `exec` する直前まで進んだのを待ってから落とし、worker は偽の CLI のディレクトリが消えるまでそこで待たせる。GitHub issue 210・213 のチケットの試験と同じ待ち合わせ）を5回回し、回し終えて3秒待ってから見張りの記録を見るチケットの試験で、macOS と Linux のコンテナのそれぞれで確かめる。直す前の版では macOS と Linux のどちらでも見張りが1回以上呼ばれ、直したあとの版では10回とも見張りが呼ばれない
    2. `WorkerTest` と `tests/gate/test_pdh_status.py` の `NextTest` の後始末は、どの `workers.json` にも載っていない worker でも、後始末が見るディレクトリ（`WorkerTest` は product と偽の CLI を置いた試験の一時ディレクトリ、`NextTest` は product の repo）の下にあって、`pid.txt` があり `rc.txt` の無いディレクトリについて、`pid.txt` の PID の process とその process group を止める。これを、macOS で、2つの class それぞれについて、そのディレクトリの下の記録の無いディレクトリ（`WorkerTest` は product の隣の `codex-run`、`NextTest` は `tickets/done/x/tmp/workers/implement-1`）の `pid.txt` に、子を持つ生きた process group の頭の PID を書いて後始末を呼び、3秒のうちにその process group が無くなるかを見るチケットの試験で確かめる。直す前の版では2つとも process group が残り、直したあとの版では2つとも無くなる
    3. 直したあとの版でも、GitHub issue 208 のチケットの試験（`tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`）と GitHub issue 213 のチケットの試験（`tickets/done/261213-180809-gate-worker-path-blocks-real-cli/tests/test-ticket-local.sh`）を、本物の `claude`・`codex` を PATH から外して macOS と Linux のコンテナ（`--linux`）で回すとどれも終了値0で終わり、GitHub issue 210 のチケットの試験（`tickets/done/261213-172045-gate-next-worktree-cleanup/tests/test-ticket-local.sh`）と GitHub issue 211 のチケットの試験（`tickets/done/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh`）を macOS で回すとどちらも終了値0で終わる
    4. このチケットの差分で、`tickets/` の外で変えるのは `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけで、`def test_` の行を足さない
    
    ## 今回やらないこと
    
    - 2つの class の外で worker を起こす試験（`tests/spawn-worker/test-spawn-worker-resume.sh`、`tests/test_install_minimal.py`、`tests/test_stop_hook.py`）が途中で落ちたときに本物の CLI を起こすか。同じ穴があるかはまだ調べていません。起票の候補として監督に渡します（PDH の AC の読み手が挙げた場面）。
    - Linux での `NextTest` の後始末の確かめ（AC2 は macOS だけです）。後始末は Python の `os.kill`・`os.killpg` で、OS で分かれる道を持ちません。issue の場面は AC1 で Linux も確かめます。
    - process group の外に逃げた process（GitHub issue 213 で直した形）。後始末が process group を止めることは変えません。
    
    ## 確かめていない前提
    
    - なし。AC1・AC2・AC4 の前提は、PM が今の main と (B) の写しで確かめました。AC3 の4つの試験は候補版を引数に取るので、commit したあとに回します。目印にする行（2つの class の `    def stop_workers(self):`）と呼び方（`setUp` を通さずに `repo` を置いて `stop_workers()` を呼ぶ）を (B) が保つことは、PM がコードで確かめました（`progress.md` の `ac-check` の行）。
    
    ## 選んでください
    
    - `Q1=1`（推奨）(B) で、上の AC1〜4 のとおり進める。後始末が記録に頼らず、まだ終わっていない worker を `pid.txt` から見つけて止めます。この試験だけでなく、記録に載らない worker や、後始末の見ない場所に記録を置く worker を起こす試験が増えても、本物の CLI に届きません（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。コードは減り、試験を足す人が守る決まり（`self.started` への書き足し）も無くなります（依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」）。失うもの: 2つの class の試験が生きた PID を偽の `pid.txt` に書くと止めてしまいます（今は該当する試験がありません）。
    - `Q1=2` (A) この試験だけを塞ぐ。後始末の作りは今のまま残ります。PM が AC を書き直して読み手に読ませてから、合意を聞き直します。失うもの: 足すコードは (B) より多く、記録に載らない worker を起こす試験が増えるたびに同じ穴が開きます。
    - `Q1=3` そのほか（AC の直しや差し戻し。理由を書いてください）。
    
    返し方: `Q1=1` のように番号で返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を書き直して読み手に読ませ、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-13T19:35:36Z@846b6a649fae9fb2d2dd829d177f00446c0876d7 | pdh（GitHub issue 214）: gate の試験の後始末が記録に載らない worker を止めず、本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    Q1=1 を受け取った（会話の Q930=1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない）。(B) で AC1〜4 のとおり進める。監督が挙げた決まり: (1) (B) は記録に載らない worker をまとめて止めるので、(A) より Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を防ぐ範囲が広い、(2) (B) は試験の行を減らし（+27/−37）、依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う、(3) scripts/ を変えない。読み手の指摘の扱いも監督の手順どおりでよい。起票の候補（class の外の3つの試験が本物に届くか）は、バグを見たのではなく調べていないことなので今は起票せず、監督がこのチケットのあとに調べるかを決める。

