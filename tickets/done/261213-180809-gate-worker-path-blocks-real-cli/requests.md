## Q1 open | human | 2026-12-13T18:38:41Z#human-agreement | pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    
    ## 何が起きているか
    
    `SHELLOPTS` を環境に export した shell から gate の試験（`NextTest`・`WorkerTest`）を回し、試験が worker の終わりを待つ前に落ちると、試験の後始末が worker の子を止められず、子が PATH の後ろにある本物の `claude`・`codex` を権限の確認なしで起こします（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。
    
    PM が今の main（083dcacd）で、本物の CLI を PATH から外し、呼び出しを記録する見張りを置いた写しで確かめました。
    
    - macOS: issue の値（`SHELLOPTS=braceexpand:hashall:interactive-comments`）でも、対話の shell で export したときの値（末尾に `:monitor`）でも、3つの写しのどれも5回中5回、見張りが呼ばれました。`SHELLOPTS` を置かなければ0回です。
    - Linux（コンテナ）: issue の値では0回、`:monitor` を含む値では3つの写しのどれも5回中5回でした。
    - 原因は `scripts/spawn-worker.sh` にあります。worker を起こす bash が、環境の `SHELLOPTS` から job control（`monitor`）を受け取ります。macOS では入口の `set -m` が export された `SHELLOPTS` に乗って supervisor に移り、supervisor の子が別の process group に入ります。Linux では入口の `setsid` が自分を fork し、`pid.txt` にはすぐ終わる process の PID が書かれます。どちらでも、後始末が送る SIGKILL は子に届きません。
    - 製品の側にも同じ原因の今のバグがあります。Linux で `:monitor` を含む `SHELLOPTS` を export した shell から PM が worker を起こすと、`pid.txt` が終わった process を指し、`pdh.py worker wait` が見る生死が違います（PM が確かめました）。
    
    ## 依頼者と監督がすでに決めた向き（写し）
    
    - 依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」（依頼者の決まり）。
    - 「coding botは触らなくていい」（依頼者の決まり）。`github-bot/` は変えません。
    - 監督の頼み（依頼者の答えではありません）: この issue を1件として塞ぐ形と、この類（GitHub issue 208・211・210 と同じ「偽の CLI が消えたあとに残った process が本物を起こす」）をまとめて閉じる形を比べ、防ぐ力と足すコードの量で選ぶ。`scripts/` を変えるなら理由を書く。208・210・211 のチケットの試験を壊さない。
    - issue 213 の本文（監督が書いたもので、依頼者の言葉ではありません）: 「本来は、どの shell から回しても、試験が起こした worker とその子は、偽の CLI を消す前に止まるはず」。
    
    ## PM が比べて選んだこと（解釈して足した部分）
    
    - 推す形 (A'): `scripts/spawn-worker.sh` の1行目の直後に `set +m` を1行足し、worker を起こす前と supervisor の始めで job control を切ります。PM の写しでは、macOS と Linux の両方で、2つの値・3つの写しとも5回中0回になりました。208・210・211 のチケットの試験と `tests/spawn-worker/` の試験も通りました。
    - `scripts/`（製品のコード）を変える理由: 原因が spawn-worker.sh にあり、ここで直すと、gate の試験を回すどの経路（全体試験と CI、`tools/test-shared-gate.sh`、直接）にも効き、製品の Linux の `pid.txt` のバグも一緒に直ります。
    - まとめて閉じる形 (C) も写しで試しました。gate の試験が worker に渡す PATH で、偽の CLI のすぐ後ろに、呼ばれると何もせずに失敗する `claude`・`codex` を置く形です。後始末が worker を止めない写しでも本物には届きませんでした。ただし、AC の読み手の指摘で、全体試験と CI では gate の試験が `tests/gate/test_pdh*.py` だけを写した一時的な木で回り、終わると木ごと消えることが分かりました。その経路にも効かせるには、試験の木の外に、消えずに残る CLI のディレクトリを作る必要があります。そのため、ほかの利用者が先に作った場所を使わない確かめが要り、`/tmp` などにディレクトリが残り続けます。また、全体試験の見張り（GitHub issue 202）より先にその CLI が見つかるので、後始末の穴があっても全体試験は失敗にならず、穴に気づけなくなります。製品の `pid.txt` のバグは直りません。
    - 通常の試験を1つ足します（AC2）。(A') は製品の振る舞いを変えるので、あとでこの行が消えたときに全体試験で気づけるようにします。
    - PDH の AC の読み手が挙げた、確かめる OS が macOS だけという指摘を受け、AC1 に Linux のコンテナを足しました。見張りは偽の CLI の後ろに置くと書きました。
    
    ## 完了条件（AC。scope.md の全文）
    
    1. `tests/gate/test_pdh_status.py` の `NextTest` と `tests/gate/test_pdh_worker.py` の `WorkerTest` の試験が、worker を起こしたまま、その worker が終わる前に落ちても、試験を回す環境に `SHELLOPTS` が export されているかによらず、その worker と、それが起こす process は、PATH で偽の `claude`・`codex` の後ろにある `claude`・`codex` を起こさない。これを、本物の `claude`・`codex` を PATH から外し（PATH にあれば試験を始めずに止まる）、呼び出しを記録する見張りの `claude`・`codex` を偽の CLI の後ろに置いたチケットの試験で、macOS と Linux のコンテナのそれぞれで確かめる。写しは3つ（`NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` を `implement-1` を起こした直後で落とす写し、同じ試験を `review-1` を起こした直後で落とす写し、`WorkerTest.test_codex_worker_is_started_detached_and_its_result_is_collected` を `implement-1` を起こした直後で落とす写し）、環境は2つ（`SHELLOPTS=braceexpand:hashall:interactive-comments`、`SHELLOPTS=braceexpand:hashall:interactive-comments:monitor`）で、OS・写し・環境の組ごとに5回回し、回し終えて3秒待ってから見張りの記録を見る。直す前の版では、macOS のすべての組と、Linux の `monitor` を含む環境の組で見張りが1回以上呼ばれ、直したあとの版では60回とも見張りが呼ばれない
    2. `bash scripts/test-all.sh` が回す試験に、`SHELLOPTS=braceexpand:hashall:interactive-comments:monitor` を環境に置いて `scripts/spawn-worker.sh` で起こした worker の子が、`pid.txt` の PID の process group にいることを確かめる試験が1つあり、直したあとの版で通り、直す前の版の `scripts/spawn-worker.sh` に戻すと落ちる
    3. 直したあとの版でも、GitHub issue 208 のチケットの試験（`tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`）を macOS と Linux のコンテナ（`--linux`）で回すとどちらも試験がすべて通って見張りの行は0行のままで、GitHub issue 210 のチケットの試験（`tickets/done/261213-172045-gate-next-worktree-cleanup/tests/test-ticket-local.sh`）と GitHub issue 211 のチケットの試験（`tickets/done/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh`）を macOS で回すとどちらも終了値0で終わる
    4. このチケットの差分で、`tickets/` の外で変えるのは `scripts/spawn-worker.sh` と `tests/` の下だけで、`scripts/spawn-worker.sh` で変えるのは、worker を起こす前と supervisor の始めに job control を切る所だけ
    
    ## 今回やらないこと
    
    - 試験の後始末が worker を見落とす、ほかの起き方（たとえば後始末が走らない終わり方）は、(A') では塞ぎません。見つかったら今までどおり1件ずつ起票します（全体試験の中では GitHub issue 202 の見張りが失敗にします）。
    - `NextTest`・`WorkerTest` のほかで worker を起こす試験（`tests/spawn-worker/` の試験など）は AC に入れません。(A') は spawn-worker.sh で直すので、それらにも同じに効きます。
    
    ## 確かめていない前提
    
    - なし。AC1〜4 の前提は、PM が今の main と、(A') を足した写しで確かめました（`progress.md` の `ac-check` の行）。
    
    ## 選んでください
    
    - `Q1=1`（推奨）(A') で、上の AC1〜4 のとおり進める。原因の spawn-worker.sh を1行直すので、全体試験・CI・直接回すどの経路でも、macOS と Linux で本物の CLI が起きなくなり、製品の Linux の `pid.txt` のバグも直ります（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。足すのは製品の1行と試験1つです。失うもの: この類のほかの起き方は、今までどおり見つかるたびに直します。
    - `Q1=2` (C) で、この類をまとめて閉じる。後始末がどんな形で worker を見落としても、gate の試験からは本物に届かなくなります。PM が AC を書き直し、読み手に読ませてから、合意を聞き直します。失うもの: 試験の木の外に消えずに残るディレクトリと、その安全の確かめを足します。全体試験の見張りでは後始末の穴に気づけなくなります。製品の Linux の `pid.txt` のバグは残るので、別に起票します。
    - `Q1=3` (A') と (C) の両方。防ぐ力はいちばん強くなりますが、足すものも両方の合計になります。PM が AC を書き直してから聞き直します。
    - `Q1=4` そのほか（AC の直しや差し戻し。理由を書いてください）。
    
    返し方: `Q1=1` のように番号で返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2・3 なら AC を書き直して読み手に読ませ、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-13T18:39:44Z@bc0c256b7c2304ed4e1d4efcae1c6d0b5db95d98 | pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）と直す形を決めてください
    Q920=1（記録の Q1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。(A') で AC1〜4 のとおり進める。決まり: (1) Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を、全体試験・CI・直接回すどの経路でも macOS と Linux で防ぎ、製品の Linux の pid.txt のバグも直るのは (A') と (A')+(C)、(2) そのうち足すコードが少ないのは (A')（製品1行と通常の試験1つ）で、依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う、(3) (C) は試験の外に残るディレクトリとその安全の確かめを足し、GitHub issue 202 の見張りで後始末の穴に気づけなくなる。読み手の指摘の扱いも監督の手順どおりでよい。完了の承認の依頼には、job control を切ることで製品の worker の起こし方に他に変わる振る舞いが無いことを確かめた結果を書く。監督が伝えた）

## Q2 open | human | 2026-12-13T19:08:04Z#approval | pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 f7abe80a で閉じてよいか決めてください
    pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 f7abe80a で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    PDH の配布元で gate の試験を回す人（開発者、PM、worker）が、`SHELLOPTS` を export した shell（`set -o pipefail; export SHELLOPTS` など）から `NextTest`・`WorkerTest` を回し、試験が worker を起こしたまま途中で落ちても、本物の `claude`・`codex` が権限の確認なしに起きなくなりました。macOS と Linux の両方で、全体試験・CI・`tools/test-shared-gate.sh`・直接回すどの経路でも同じです。
    
    - 変えたこと: `scripts/spawn-worker.sh` の1行目の直後に `set +m` を1行足しました。worker を起こす bash が、環境の `SHELLOPTS` から job control（`monitor`）を受け取らなくなります。これで worker の子が supervisor の process group に残り、試験の後始末の SIGKILL が届きます。
    - 製品でも直ったこと: Linux で、`monitor` を含む `SHELLOPTS` を export した shell から worker を起こすと、`pid.txt` が終わった process を指していました（`--wait` が `alive=no` を返す）。今は supervisor を指します。
    - 通常の試験を1件足しました（`tests/spawn-worker/test-spawn-worker-resume.sh` の「退行: SHELLOPTS に monitor があっても worker の子は supervisor の process group にいる」）。あとでこの行が消えると、全体試験で落ちます。
    
    ## AC ごとの確かめ（evidence.md。製品は候補版と同じ 26b612ff と 9d0bf678 で確かめた）
    
    1. AC1（SHELLOPTS があっても見張りが呼ばれない）: PM がチケットの試験を macOS と Linux のコンテナで回しました。候補版は、3つの写し・2つの値の12組すべてで見張り0行、計60回でした。直す前の版 083dcacd では、macOS の12組すべてと Linux の monitor の3組で5行、終了値1でした。120回すべてが、差し込んだ fail だけで落ちました。
    2. AC2（通常の試験）: 候補版では macOS・Linux とも PASS しました。`spawn-worker.sh` だけを直す前の版に戻すと、その1件だけが FAIL します（PGID の不一致）。
    3. AC3（208・210・211 のチケットの試験）: 208 は macOS と `--linux` で 3件・96件 OK、見張り0行でした。210 は見張り0行・0行で終了値0、211 は終了値0でした。
    4. AC4（差分の範囲）: 初回合意の版からの `tickets/` の外の差分は、`spawn-worker.sh` の `set +m` の1行と、`tests/spawn-worker/` の13行だけです。
    
    - 全体試験: 9d0bf678 で通りました（test-all: all checks passed）。その版から候補版までに変わったのはチケットの記録だけです。
    - 差分の読み手 review-2: 指摘はありませんでした。
    - 反例の読み手 review-1: 下の「起票の候補」の1つ目を見つけました。判定は accepted です。
    - main とのぶつかり: main は start のあと進んでいません（8be0524b）。`git merge-tree` でもぶつかりませんでした。
    
    ## 製品の worker の起こし方で変わること（監督の頼み）
    
    PM が、直す前の版と候補版の `spawn-worker.sh` を、`SHELLOPTS` なし・issue の値・`:monitor` を含む値の3つの環境で比べました（macOS と Linux のコンテナ）。worker のコマンドから見える次の項目を見ました。
    - 自分の process group・session・親
    - 9つの signal（INT・QUIT・TERM・HUP・PIPE・TSTP・TTIN・TTOU・CHLD）の扱い
    - `pid.txt` の process の process group と session
    - `--wait` の1行目
    
    結果は次のとおりです。
    
    - `SHELLOPTS` なし: 2つの版ですべて同じでした。macOS の入口は、今までどおり supervisor を呼び出し側と別の process group に出し、Linux では別の session に出します。
    - `SHELLOPTS` あり: 候補版は `SHELLOPTS` なしと同じ結果になりました。違うのは、worker の CLI が受け取る `SHELLOPTS` から `monitor` が消えることだけです。
    - 非対話の bash は、もとから job control を持ちません。足した `set +m` が効くのは、`SHELLOPTS` から `monitor` を受け取ったときだけです。
    - `tests/spawn-worker/` の試験は全件 PASS で、全体試験も通りました。
    
    ## 利用者が確かめる方法
    
    このチケットの worktree で、本物の `claude`・`codex` を PATH から外した shell から `bash tickets/261213-180809-gate-worker-path-blocks-real-cli/tests/test-ticket-local.sh` を回します（Linux は `--linux` を付ける。`pdh144-ubuntu-py:local` のイメージが要る）。12組すべてで `watchdog lines: 0` が出て、終了値0なら直っています。引数に `083dcacd` を渡すと、直す前の版で `watchdog lines: 5` が出て、終了値1になります。
    
    ## 懸念と確かめていないこと
    
    - AC1 の文は「`WorkerTest` の試験が」と広く書いています。確かめたのは `SHELLOPTS` による起き方で、AC が挙げた3つの写しです。反例の読み手が見つけた後始末の見落とし（下の1つ目）は、合意の依頼（Q920）の「今回やらないこと」にあたるので、直していません。
    - 足した通常の試験は、`child-pid.txt` が現れた直後に中身を読みます。supervisor の書き込みの途中で読むと値が空になり、誤って落ちることがありえます（差分の読み手の気づき）。失敗を成功として通す向きではありません。PM と読み手の macOS・Linux の実行では起きませんでした。AC に反しないので直していません。
    - Linux はコンテナ（`pdh144-ubuntu-py:local`、非 root、`--network none`）で確かめました。GitHub の CI ではまだ回していません。
    
    ## 起票の候補（PM は GitHub に書き込まないので、起票を監督に頼みたい）
    
    1. `WorkerTest.test_spawn_goes_on_with_a_given_conversation` は `spawn-worker.sh` を直接呼んで worker を起こします。その worker は `self.started` に載らないので、後始末の `WorkerTest.stop_workers` が止めません。worker を待つ前に試験が落ちると、本物の `codex` か `claude` が権限の確認なしに起きえます。
       - 頻度: この試験が worker の終わりを待つ前に落ちたとき（`self.until` が15秒で切れたときなど）だけです。まだ観察していません。差し込んだ fail では、直す前の版も候補版も、`SHELLOPTS` や OS によらず5回中5回起きました。
       - 1回の損失: 本物の CLI の利用料です（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」に触れる）。全体試験の中では GitHub issue 202 の見張りが失敗にするので、回し直しに約5分かかります。
       - いつ見直すか（案）: すぐ（Brief の許せない失敗に触れるため）。
    2. `SHELLOPTS` を export した shell から worker を起こすと、`spawn-worker.sh` の `nounset` が export された `SHELLOPTS` に乗り、worker の CLI が起こす bash にも `set -u` が移ります。直す前の版でも候補版でも同じで、このチケットの変更によるものではありません。
       - 頻度: `SHELLOPTS` を export した shell から PM が worker を起こしたときだけです。まだ観察していません。
       - 1回の損失: worker が回す shell のコマンドが、未定義の変数で思わぬところで落ちえます。worker のやり直しの時間がかかります。
       - いつ見直すか（案）: `SHELLOPTS` を export した環境で worker のコマンドが未定義の変数で落ちたことが記録されたとき。または `spawn-worker.sh` の環境の渡し方を変えるとき。
    
    ## 選んでください
    
    - `Q2=1`（推奨）候補版 f7abe80a で閉じます。SHELLOPTS を export した shell から gate の試験を回しても、本物の CLI が権限の確認なしに起きる道（Brief の「実データや認証が、許した環境と送信先の外で使われる」）を、macOS と Linux のどの経路でも塞ぎました。変えた製品のコードは1行で、全体試験に見張りの試験を1件置きました。
    - `Q2=2` 閉じずに差し戻す。理由を書いてください。
    
    返し方: `Q2=1` のように番号で返してください。1 なら、close の番を待って `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `f7abe80a78075b26bb38092d6f82b89c987ee41b`。初回合意の版 `7bd6e4d5967c4d89dff428c4403f6bb40f0dcc30`。
    - 全体試験を通した版（`suite-pass`）`9d0bf6785744fecd2c7580eab6e33835c4a2b01e`。その版から候補版までに変わったファイルは `tickets/261213-180809-gate-worker-path-blocks-real-cli/evidence.md`、`tickets/261213-180809-gate-worker-path-blocks-real-cli/progress.md`、`tickets/261213-180809-gate-worker-path-blocks-real-cli/suite-pass`、`tickets/261213-180809-gate-worker-path-blocks-real-cli/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-13T19:10:53Z@1350f6bfd29176f557dad99f301f037786203cc5 | pdh（GitHub issue 213）: SHELLOPTS を export した shell から gate の試験を回して途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 f7abe80a で閉じてよいか決めてください
    Q921=1（記録の Q2。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。候補版 f7abe80a で閉じてよい。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...f7abe80a の tickets の外は scripts/spawn-worker.sh の1行と tests/spawn-worker の13行だけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、監督の clone で claude・codex を外した PATH でチケットの試験が候補版で macOS・Linux とも全組 0行・rc=0、7bd6e4d5 では macOS 全組と Linux の monitor の組で 5行・rc=1、suite-pass 9d0bf678 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は確かめ方まで書いて閉じている）。反例の読み手の件は直す前の版でも同じで、合意の依頼 Q920 の「今回やらないこと」に当たるので、監督の手順の「読み手の指摘の扱い」(1) により直さない。起票の候補は2件とも監督が起票した: GitHub issue 214（WorkerTest.test_spawn_goes_on_with_a_given_conversation）、215（SHELLOPTS の nounset）。監督が伝えた）

