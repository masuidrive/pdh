## Q1 open | human | 2026-12-13T17:27:16Z#human-agreement | pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）を決めてください
    pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）を決めてください
    
    ## 背景と理由
    
    - 起きること: gate の試験 `tests/gate/test_pdh_status.py` の `NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` が、試験が起こした worker（`implement-1` か `review-1`）を待つ前の行で落ちると、偽の `claude`・`codex` を置いた一時ディレクトリが消えたあとで、その worker が PATH の次にある本物の `claude`・`codex` を権限の確認を飛ばす引数付き（`codex exec --dangerously-bypass-approvals-and-sandbox …`、`claude -p …`）で起こす。gate の試験を直接回していると本物が動いて利用料がかかり、全体試験の中なら見張り（GitHub issue 202）が失敗にして回し直しに約5分かかる。
    - PM が今の main（b3cc13ef）で確かめた（本物の claude・codex は起こしていない。試験を途中で落とす写しを、本物を PATH から外し、呼び出しを記録する見張りを置いて回した）: `implement-1` の直後で落とすと20回中20回、`review-1` の直後で落とすと10回中9回、見張りが呼ばれた。AC の読み手も別に写しを作り、10回中10回ずつ呼ばれた。issue の見込み（「起こすことがある」）より起きやすく、この試験が worker を待つ前の行で落ちれば、ほぼ毎回起きる。この試験が今そこで落ちたことは観察していない。
    - 原因: この試験は worktree を試験の repo の外に作り、worker をその worktree の `workers.json` に記録する。後始末 `stop_workers` は試験の repo の記録だけを探すので、この worker を止めない。さらに、試験が足した worktree の削除が `stop_workers` より先に走る。
    - 直し方の見込み（実装は worker が決める）: 試験の後始末を数行直し、worktree を消す前にその worktree の記録の worker も止める。製品のコード（`scripts/`）は変えず、試験の数も変えない。写しで2つの形を試し、どちらも2か所×10回で見張りは0回だった。
    
    ## 依頼者の言葉と、監督の選択（写したもの）
    
    - 依頼者の目標（監督が渡したもの）: 「pdhをsimpleにすることです。性能をおとさずに。」
    - 依頼者の決まり: 「coding botは触らなくていい」（`github-bot/` は変えない）。
    - このチケットを始めると決めたのは監督の選択で、依頼者の答えではない（監督の決まり「見直しの時期が来た issue は監督が始めるかを決める」。12/14 に閉じた GitHub issue 211 のチケットが `NextTest` の後始末を変え、issue 210 の「いつ見直すか」に当たった）。
    - issue の本文（監督が書いたもので、依頼者の言葉ではない）: 起きること、頻度（まだ観察していない、見込み）、1回の損失（全体試験の回し直し約5分か、本物の CLI の利用料）、いつ見直すか（この試験が落ちて本物が起きたことが記録されたら、または `NextTest` の後始末を変えるときに）。
    
    ## 今回の完了条件（AC。PM が書いたもの）
    
    1. `tests/gate/test_pdh_status.py` の `NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` が、チケットの worktree の `workers.json` に記録された、`rc.txt` の無い worker を残して途中で落ちても、その worker と、それが起こす process は、PATH で偽の `claude`・`codex` の後ろにある `claude`・`codex` を起こさない。これを、macOS で、本物の `claude`・`codex` を PATH から外し（PATH にあれば試験を始めずに止まる）、呼び出しを記録する見張りの `claude`・`codex` を偽の CLI の後ろに置いて、この試験を `implement-1` を起こした直後で落とす写しと、`review-1` を起こした直後で落とす写しを、それぞれ10回回し、回し終えて3秒待ってから見張りの記録を見るチケットの試験で確かめる。直す前の版ではどちらの写しでも見張りが1回以上呼ばれ、直したあとの版では20回とも見張りが呼ばれない
    2. 直したあとの版でも、GitHub issue 208 のチケットの試験（`tickets/done/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`）を macOS と Linux のコンテナ（`--linux`）で回すとどちらも試験がすべて通って見張りの行は0行のままで、GitHub issue 211 のチケットの試験（`tickets/done/261213-162159-gate-cleanup-zombie-group/tests/test-ticket-local.sh`）を macOS で回すと終了値0で終わる
    3. このチケットの差分で、`tickets/` の外で変えるのは `tests/gate/test_pdh_status.py` だけで、`def test_` の行を足さない
    
    誰が何をできるようになるか: PDH の配布元で開発する人と、その PM・worker が、この試験が worker を起こしたまま途中で落ちても、本物の `claude`・`codex` が権限の確認なしに起きる心配なく、gate の試験と全体試験を回せる。製品に PDH を入れて使う人、GitHub bot、導入・入れ替えには直接の変化は無い。
    
    ## 今回やらないこと（PM が決まりで選んだもの）
    
    - AC1 は macOS だけで確かめる。後始末が worktree の記録を探さない原因は OS によらない。OS で違う道（Linux の `setsid` で切り離した group を止めること）は、AC2 の GitHub issue 208 のチケットの試験（`--linux`）が `NextTest` 全体で確かめる。
    - ほかの試験は直さない。試験の repo の外の worktree に worker を記録する `NextTest` の試験は今はこれだけで、ほかの試験の worker は今の後始末が見つける。起票も known-limits への記入もしない。
    - AC2 は、直し方に「`NextTest` の `def stop_workers(self):` の行を変えない」「`stop_workers()` を引数なしで、`repo` と `started` だけを置いた物から呼べる」ことを求める（208・211 のチケットの試験がそれを前提にするため）。この2つを満たす形で直せることは写しで確かめた。
    
    ## 確かめた前提
    
    - AC ごとの前提は実物で確かめた。確かめられなかった前提は無い。AC2 の 208・211 のチケットの試験は、211 のチケットの合意のとき（main 2353eca0）に通っている。直したあとの版で回すのは実装のあと。
    
    ## 選んでください
    
    - `Q1=1`（推奨）上の AC1〜3 で進める。試験が途中で落ちたときに本物の `claude`・`codex` が権限の確認なしに起きる道（Brief の「実データや認証が、許した環境と送信先の外で使われる」）と、全体試験の回し直し（Brief の「AC に要る以上の時間をかけられる」）を、試験の後始末を数行直すだけで塞ぐ。製品のコードは変わらず、試験の数も全体試験の時間も増えない。失うもの: `tests/gate/test_pdh_status.py` に小さな差分が入る。
    - `Q1=2` 直さず、docs/known-limits.md に「この試験が worker を待つ前の行で落ちると、本物の claude・codex を起こす」と書いて受け入れる。得るもの: 差分が無い。失うもの: この試験がそこで落ちたとき、ほぼ毎回本物の CLI が権限の確認なしに動く道が残る（Brief の許せない失敗に触れるので、Brief の費用の行では known-limits の代わりに起票か直すことにあたる）。
    - 自由記述: AC の文の直しや、ほかの向きがあれば書いてください。
    
    返し方: `Q1=1` のように番号で返してください。1 なら、この AC で着手し（`./ticket.sh start`）、実装と確かめのあと、完了の承認をお願いします。

## Q1 closed | human | 2026-12-13T17:28:10Z@9fd6c45e6d4196163e9da6d89e65c87b0794d309 | pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直すチケットの、完了条件（AC）を決めてください
    Q910=1（記録の Q1。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: (1) 起きることが Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」に触れ、pdh-file-issue の決まりでは known-limits で受け入れられない（Q910=2 は決まりで外れる）、(2) issue 210 の見直しの条件「NextTest の後始末を変えるとき」に GitHub issue 211 が当たった、(3) 試験の後始末を数行直すだけで scripts/ も試験の数も変えない形は依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う。読み手の指摘の扱いも監督の手順どおりでよい。直し方は 208・211 のチケットの試験の前提を保つ形（progress の (b) のような形）を実装の依頼に書く。AC1〜3 で進める）

## Q2 open | human | 2026-12-13T17:52:31Z#approval | pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 e0a72a61 で閉じてよいか決めてください
    pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 e0a72a61 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    - 対象: PDH の配布元で開発する人と、その gate の試験・全体試験（`bash scripts/test-all.sh`）を回す PM・worker。macOS で確かめた。
    - できるようになったこと: gate の試験 `tests/gate/test_pdh_status.py` の `NextTest.test_next_from_the_original_checkout_runs_in_the_worktree` が、worker（`implement-1` か `review-1`）を起こしたまま途中で落ちても、後始末がその worker を止めてから偽の CLI を消す。そのため、worker が PATH の次にある本物の `claude`・`codex` を権限の確認を飛ばす引数付きで起こすことがなくなった。
    - 原因: この試験は worktree を試験の repo の外に作り、worker をその worktree の `workers.json` に記録する。後始末 `stop_workers` は試験の repo の記録しか探さず、しかも worktree の削除が `stop_workers` より先に走っていた。直す前は、worker を待つ前の行で落ちると、10回中10回本物を起こす形だった。
    - 変えたこと: `tests/gate/test_pdh_status.py` に2行足しただけ（`from types import SimpleNamespace` と、worktree を消す後始末の直後に `self.addCleanup(NextTest.stop_workers, SimpleNamespace(repo=place))`）。後から足した後始末が先に走るので、worktree を消す前に、その worktree の記録の worker を今の `stop_workers` で止める。`stop_workers`、`scripts/`、試験の数は変えていない。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. 途中で落ちても本物を起こさない（macOS）: チケットの試験 `tests/test-ticket-local.sh` で確かめた。試験は、本物の CLI が PATH にあれば始めずに止まり、偽の CLI の後ろに見張りを置き、この試験を `implement-1` の直後と `review-1` の直後で落とす写しを各10回回して、3秒後に見張りの記録を数える。PM が候補版と同じ製品の版 26eb9264 で回して、見張りは0行・0行、終了値0。初回合意の版 f0c2e4c7 では10行・10行、終了値1。実装の worker（a984792a）と差分の読み手（1baec775）も同じ結果。
    2. GitHub issue 208・211 のチケットの試験が引き続き通る: 実装の worker が 4e0fc5bf（候補版と gate の写しの中身は同じ）で回した。208 のチケットの試験は macOS と Linux のコンテナで WorkerTest 3試験と NextTest 96試験が通り、見張り各0行、終了値0。211 のチケットの試験（macOS）は2つとも例外なく生きた group を止め、終了値0。差分の読み手も 1baec775 で 208（macOS）と 211 を回して通った。
    3. 差分の範囲: 初回合意の版からの差分で、`tickets/` の外は `tests/gate/test_pdh_status.py` の2行だけ。足した `def test_` は0行。
    
    ## 読み手と全体試験
    
    - 差分の読み手 review-2（1baec775）: 指摘なし。判定は ok。
    - 反例の読み手 review-1（1baec775）: SHELLOPTS を環境に export したまま（`set -o pipefail; export SHELLOPTS` など）gate の試験を回すと、`monitor` が worker の supervisor に引き継がれ、supervisor が起こす子が別の process group に入る。後始末はそこに届かず、この試験が途中で落ちると見張りが10回・10回呼ばれた。PM が同じ写しを初回合意の版で回しても同じ（10行・10行）で、後始末の止め方（GitHub issue 208 のチケットで入った形）のほかの試験の worker にも同じに効く。このチケットの変更で起きたものではないので直さず、判定は accepted とした。Brief の許せない失敗に触れるので known-limits には書かず、起票の候補として下に挙げる。
    - 全体試験 suite-1（1baec775）は通った。その版から候補版までに変わったのはチケットの記録だけ。
    - main とのぶつかり: main は start のあと進んでいない（404ad115）。`git merge-tree` もぶつからなかった。
    
    ## 利用者が確かめる方法
    
    このチケットの worktree で、本物の claude・codex を PATH から外した shell から `bash tickets/261213-172045-gate-next-worktree-cleanup/tests/test-ticket-local.sh` を macOS で回す。`implement-1 watchdog lines: 0` と `review-1 watchdog lines: 0` が出て終了値0なら直っている。引数に `f0c2e4c7` を渡すと、直す前の版で10と10が出て終了値1になる。
    
    ## 懸念と確かめていないこと
    
    - 起票の候補（PM は GitHub に書き込まないので、起票を監督に頼みたい）: 「SHELLOPTS を export した shell から gate の試験を回すと、試験が worker を待つ前に落ちたとき、後始末が worker の子を止められず、本物の claude・codex が権限の確認なしに起きうる」。頻度: SHELLOPTS を export するのはふつうでない使い方で、まだ観察していない（反例の読み手が作った場面）。1回の損失: 本物の CLI の利用料。全体試験の中なら GitHub issue 202 の見張りが失敗にして、回し直しに約5分。いつ見直すか（案）: gate の試験の後始末か `scripts/spawn-worker.sh` の切り離し方を変えるとき、または SHELLOPTS を export した環境で試験を回したことが記録されたとき。
    - AC1 は macOS だけで確かめた。Linux でこの試験が途中で落ちる場面は試していない（OS で違う道は、AC2 の 208 のチケットの試験の Linux の実行が、NextTest 全体で確かめている）。
    - チケットの試験は、子を exec の直前で止める待ち合わせで時間をそろえている。待ち合わせなしの普通の失敗では試していない（直す前の版で、待ち合わせなしでも20回中20回起きたことは、合意の前に PM が確かめた）。
    
    ## 選んでください
    
    - `Q2=1`（推奨）候補版 e0a72a61 で閉じる。この試験が途中で落ちたときに本物の CLI が権限の確認なしに起きる道（Brief の「実データや認証が、許した環境と送信先の外で使われる」）を、試験の2行で塞いだ。製品のコードは変わっていない。
    - `Q2=2` 閉じずに差し戻す。理由を書いてください。
    
    返し方: `Q2=1` のように番号で返してください。1 なら close の番を待って `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e0a72a619bb01b4acde71907c106b30d1c796e7d`。初回合意の版 `f0c2e4c716d8c4c26891c61bfa575c38a3bf2f21`。
    - 全体試験を通した版（`suite-pass`）`1baec7756551161ad8a1367289b5e102386f01ce`。その版から候補版までに変わったファイルは `tickets/261213-172045-gate-next-worktree-cleanup/evidence.md`、`tickets/261213-172045-gate-next-worktree-cleanup/progress.md`、`tickets/261213-172045-gate-next-worktree-cleanup/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-13T17:54:33Z@a13fdaa3e21f12ae3dee8f470de01cee22863a09 | pdh（GitHub issue 210）: gate の NextTest の1つの試験が途中で落ちると本物の claude・codex を起こすことを直したチケットを、候補版 e0a72a61 で閉じてよいか決めてください
    Q911=1（記録の Q2。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。候補版 e0a72a61 で閉じてよい。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...e0a72a61 の tickets の外は tests/gate/test_pdh_status.py の import 1行と addCleanup 1行だけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、監督の clone で claude・codex を外した PATH でチケットの試験が候補版で見張り 0/0・rc=0、f0c2e4c7 で 10/10・rc=1、211 のチケットの試験も候補版で rc=0、suite-pass 1baec775 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。反例の読み手の SHELLOPTS の場面は直す前の版でも同じなので、監督の手順の「読み手の指摘の扱い」(1) により直さず、監督が起票する。監督が伝えた）

