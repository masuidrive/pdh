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

