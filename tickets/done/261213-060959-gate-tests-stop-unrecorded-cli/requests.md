## Q1 open | human | 2026-12-13T06:33:33Z#human-agreement | pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにするチケットの、完了条件（AC）を決めてください
    pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにするチケットの、完了条件（AC）を決めてください
    
    ## 背景と理由
    
    gate の試験 `tests/gate/test_pdh_worker.py` が、試験用の偽の `claude` ではなく PATH にある本物の `claude` を起こすことがあります。全体試験の中では、偽の CLI を PATH の先頭に置く見張り（GitHub issue 202）が止めます。gate の試験を直接回すと見張りがなく、本物の claude が権限の確認なしで起きます。12/12 に GitHub issue 187 のチケットの全体試験で1回起きました。
    
    ### 依頼者がすでに決めたこと（出典つき）
    
    - 12/12 にこの issue の起票を決め、「いま進んでいる4つのチケット（GitHub issue 185・187・199・203）が閉じたらすぐ見直す」と決めた（監督が渡した依頼者の答え）。4つは 12/13 に閉じ、監督が着手を決めた。
    - 目標「pdhをsimpleにすることです。性能をおとさずに。」（依頼者の言葉）
    - 「coding botは触らなくていい」（依頼者の決まり）。`github-bot/` は変えません。
    
    issue の本文（監督が書いたもので、依頼者の言葉ではない）は、原因の見込みとして「後始末の `stop_workers` は、worker が `pid.txt` か `child-pid.txt` を書いたあとでないと止めない。止める前に一時ディレクトリが消えると、偽の `claude` がなくなり、worker が PATH の次の `claude` を起こす」と書いていました。
    
    ### PM が確かめたこと（再現。本物の CLI には届かない形で）
    
    PATH から本物の `claude`・`codex` を外し、呼ばれたら記録するだけの見張りを置いて確かめました。
    
    - 原因は issue の見込みと少し違いました。`pid.txt` は worker を起こした時点で必ずあります。止めそこねるのは、worker の supervisor（裏で CLI を起こして見張る process）が CLI の子 process を起こしたあと、その PID を `child-pid.txt` に書く前に後始末が来たときです。後始末は supervisor だけを止め、子 process は残ります。子は偽の CLI が消えたあとに `claude` を探し、PATH の次にある本物を起こします。
    - その隙間を広げた写しで、`WorkerTest` の3つの試験から見張りが3回呼ばれました（claude 2回は issue と同じ引数と作業ディレクトリ、codex 1回）。macOS と Linux のコンテナの両方で同じでした。
    - 同じ形の後始末を持つ `tests/gate/test_pdh_status.py` の `NextTest` でも、見張りが macOS で3回、Linux で12回呼ばれました。
    - 隙間を広げない写しで、全体試験と同じ並べ方の gate を5回回したときは、見張りは0回でした。まれにしか起きません。
    - 直す形の見込み: supervisor は自分の process group の先頭にいて、子もその group にいます。後始末で supervisor の PID と、その process group の両方に SIGKILL を送れば、子も止まります。この形を入れた写しでは、macOS と Linux の両方で見張りは0回でした。製品のコード（`scripts/`）は変えず、試験の数も全体試験の時間も増えません。
    
    ## 完了条件（AC）の全文
    
    1. `tests/gate/test_pdh_worker.py` の `WorkerTest` の試験が、`rc.txt` の無い worker を残して終わったとき、後始末は、偽の `claude`・`codex` を置いた一時ディレクトリを消す前に、その worker の supervisor（`pid.txt` の PID）と、supervisor が起こした process とその子孫を、`child-pid.txt` の中身によらず止める。そのため、それらの process が PATH で偽の CLI の後ろにある `claude`・`codex` を起こすことはない。これを、子を起こしてから `child-pid.txt` を書くまでの間を広げた `scripts/spawn-worker.sh` の写しを使うチケットの試験で、macOS（`setsid` の無い道）と Linux のコンテナ（`setsid` の道）の両方で確かめる
    2. `tests/gate/test_pdh_status.py` の `NextTest` の試験が、試験の repo の `tickets/*/workers.json` か `.git/pdh-workers/workers.json` に記録された、`rc.txt` の無い worker を残して終わったとき、後始末は、偽の `claude`・`codex` を置いた一時ディレクトリを消す前に、その worker の supervisor（`pid.txt` の PID）と、supervisor が起こした process とその子孫を、`child-pid.txt` の中身によらず止める。そのため、それらの process が PATH で偽の CLI の後ろにある `claude`・`codex` を起こすことはない。これを、子を起こしてから `child-pid.txt` を書くまでの間を広げた `scripts/spawn-worker.sh` の写しを使うチケットの試験で、macOS（`setsid` の無い道）と Linux のコンテナ（`setsid` の道）の両方で確かめる
    3. このチケットの差分は、`tickets/` の外では `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py` だけを変え、`def test_` の行を足さない
    
    ## 今回やらないこと
    
    - 製品のコード（`scripts/spawn-worker.sh` など）は変えません。製品の worker の supervisor は SIGKILL で止められることがなく、止められても起こすのは製品がもともと起こす本物の CLI なので、害になりません。
    - 試験は足しません。隙間を広げた再現はチケットの `tests/` に置きます（CI では回りません）。
    - `NextTest` の `test_next_from_the_original_checkout_runs_in_the_worktree` は worker を別の worktree に記録するので、後始末はそれを探しません。ただし、この試験は通るときは worker が終わるのを待ってから終わるので、issue の場面には入りません。worker が残るのは、この試験が途中で落ちたときだけで、直す前の版でも同じです。AC には入れず、起票の候補として別に報告します。
    
    ## PM が決まりで選んだこと
    
    - 試験の後始末だけを直し、試験の数と全体試験の時間を増やさない（依頼者の目標「性能をおとさずに」）。
    - AC を読んだ読み手の指摘で、AC2 の範囲を後始末が実際に探す記録に絞り、「止める」の対象を「supervisor が起こした process とその子孫」と書き、確かめる場所（macOS と Linux のコンテナ）を AC に書きました（PM 共通の決まり「AC が言う範囲は、コードが見分ける範囲と同じにする」）。
    
    ## 確かめられなかった前提
    
    - ありません。Linux の道は ubuntu 24.04 のコンテナで確かめました。
    
    ## 決めてほしいこと
    
    AC2（`NextTest`）を入れるかどうかが、決まりだけでは1つに決まりません。issue の本文が挙げているのは `tests/gate/test_pdh_worker.py` だけです。ただし `NextTest` も原因・1回の損失・直し方が同じです。
    
    - Q1=1 (推奨) AC1〜3 で進める。`NextTest` でも、gate の試験を直接回したときに本物の claude・codex が権限の確認なしで起きる場面を閉じられます（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。同じ原因の直しを1回で終えるので、別のチケットでもう一度、合意・全体試験（約5分）・完了の承認を回さずに済みます。足すのは `NextTest` の後始末の書き換えだけで、試験は増えません。
    - Q1=2 AC2 を外し、AC1 と AC3 で進める。issue の本文どおり `test_pdh_worker.py` だけを直します。`NextTest` の同じ漏れは残り、起票の候補として報告します。今回の差分は1ファイルで済みます。
    - Q1=3 AC の文を直してほしい（どこをどう直すかを書いてください）。
    
    返事の例: `Q1=1`。返事を受けたら、合意を記録して `./ticket.sh start` し、実装に入ります。

## Q1 closed | human | 2026-12-13T14:27:21Z@8e1bb67e71fdc9ccbe2181754f53bf87108d77cb | pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにするチケットの、完了条件（AC）を決めてください
    Q870=1（記録の Q1。12/13、依頼者の原文「推奨」。そのとき未決の問いは Q880 と Q870 の2つで、どちらも推奨は 1 なので Q870=1 と読む。AC1〜3 で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-13T15:05:27Z#approval | pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにしたチケットを、候補版 17136b70 で閉じてよいか決めてください
    pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにしたチケットを、候補版 17136b70 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    - 対象: PDH の配布元で開発する人と、その PM・worker が、gate の試験（`tests/gate/test_pdh_worker.py` の `WorkerTest` と `tests/gate/test_pdh_status.py` の `NextTest`）を、全体試験の中でも直接でも回すとき。macOS（`setsid` の無い道）と Linux（`setsid` の道）。
    - できるようになったこと: 試験が worker を走らせたまま終わっても、後始末が worker の supervisor と、それが起こした process とその子孫を、まとめて止めてから一時ディレクトリを消すようになりました。supervisor が CLI の子をもう起こしていて、その PID を `child-pid.txt` にまだ書いていない間に試験が終わっても、子は残りません。偽の `claude`・`codex` が消えたあとに、PATH の後ろにある本物の CLI が権限の確認なしで起きることはなくなります。
    - 原因: これまでの後始末は `pid.txt`（supervisor）と `child-pid.txt`（CLI の子）の PID を別々に止めていました。supervisor が子を起こしてから `child-pid.txt` を書くまでの間に後始末が来ると、supervisor だけが止まり、子は残っていました。今は supervisor の PID と、同じ番号の process group の両方に SIGKILL を送ります。supervisor は自分の process group の先頭にいて、子とその子孫は同じ group にいます。
    - 変えたのは2つの試験ファイルの `stop_workers` の本文だけです（各 +14 行・-6 行）。製品のコード（`scripts/`）は変えていません。試験の数も増えていません。
    
    ## 利用者が確かめる方法
    
    - 準備: このチケットの worktree（`features/261213-060959-gate-tests-stop-unrecorded-cli`）。Linux の確かめには docker と image `pdh144-ubuntu-py:local` が要ります。
    - 操作: `bash tickets/261213-060959-gate-tests-stop-unrecorded-cli/tests/test-ticket-local.sh`（macOS）と、同じスクリプトに `--linux` を付けたもの（Linux のコンテナ。非 root で回します）を実行します。直す前の版と比べるときは、最後に `f408f835` を付けます。
    - 成功の印: `WorkerTest watchdog lines: 0` と `NextTest watchdog lines: 0` が出て、終了値が 0。直す前の版では見張りの行が出て、終了値は 1 です。
    - このスクリプトは、supervisor が子を起こしてから `child-pid.txt` を書くまでの間を `sleep` で広げた写しを使います。PATH から本物の `claude`・`codex` を外し、呼ばれたら記録するだけの見張りを置いてから回します。本物の CLI は起きません。NextTest の全試験を回すので、macOS で約8分、Linux で約4分かかります。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. `WorkerTest` の後始末（AC1）: 候補版 458f1521 で、チケットの試験を macOS と Linux で回しました。最後に worker を起こして待たずに終わる3試験が通り、見張りは各0行でした。直す前の版 f408f835 では各3行（`review-2/.tree` での `claude -p` が2行、`implement-2` の `codex exec` が1行）でした。
    2. `NextTest` の後始末（AC2）: 同じスクリプトで、隙間を広げた写しの96試験が macOS と Linux で通り、見張りは各0行でした。直す前の版では macOS 5行、Linux 11行（すべて `claude`）でした。
    3. 差分の範囲（AC3）: start の commit 553c60ca からの差分で、`tickets/` の外で変わったのは2つの試験ファイルだけです。足した `def test_` の行は0です。確かめた版は 458f1521 です。
    - 458f1521 から候補版 17136b70 までに変えたのは `tickets/` の記録だけです。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手（cf61748a）: 判定は ok にしました。読み手は、今の `WorkerTest` には無い試験を1つ足しました。チケットが無い状態で worker を起こして終わらせ、チケットを作業中にしてから同じ名前（`review-1`）の worker を起こして、待たずに終わる試験です。この並びでは、後始末が名前で置き場を探す `run_dir` が前の置き場を返し、残った worker を止めません。今ある `WorkerTest` の18試験にはこの並びが無く、読み手も18試験で見張りが0行だったことを確かめています。名前で探す仕組みは直す前の版と同じなので、起票の候補にしました（下）。
    - 差分の読み手（cf61748a）: 指摘はありませんでした。読み手も、直す前の版と候補版でチケットの試験を macOS と Linux で回し、候補版で見張りが0行になることを確かめています。
    
    ## 全体試験
    
    suite-1（cf61748a）が通りました（`test-all: all checks passed`。全体試験の見張りの `unexpected … invocation` は0行）。cf61748a から候補版までに変えたのは `tickets/` の記録だけです。
    
    ## 起票の候補（このチケットでは直していない。どちらも直す前の版から同じ）
    
    1. `NextTest` の `test_next_from_the_original_checkout_runs_in_the_worktree` は、worker を別の worktree に記録します。そのため、この試験が worker の終わりを待つ前に落ちると、後始末は worker を止めません。頻度: その試験がもともと落ちたときだけで、まれです。1回の損失: gate を直接回していれば、本物の claude・codex が権限の確認なしで一時ディレクトリの中で動きます。全体試験の中なら、すでに落ちている全体試験に見張りの失敗が1つ加わるだけです。見直す時期の案: この試験が落ちたとき、または worktree に worker を記録する試験を足すとき。（監督が重複を探して扱いを決める、と聞いています。）
    2. `WorkerTest` の後始末は、worker の置き場を名前で探します（`run_dir`）。チケットの前と最中に同じ名前の worker を起こし、後のほうを残して終わる試験を足すと、後のほうを止めません。頻度: 今の試験には無く、その並びの試験を足したときだけ起きます。1回の損失: 上と同じです。見直す時期の案: `WorkerTest` にその並びの試験を足すとき。
    
    ## 未確認の条件と懸念
    
    - 偽の CLI が自分で新しい session や process group を作る場面は、今の偽の CLI に無いので試していません。そうする偽の CLI を足すと、その process は group ごとの停止から外れます。
    - 直す前の版で、隙間を広げない写しを使って gate を5回回したときは、見張りは0回でした。もとからまれにしか起きない現象なので、直したあとに「起きなくなった」ことは、隙間を広げた写しでだけ確かめています。
    
    ## 決めてほしいこと
    
    候補版 `17136b70`（17136b704d6b99acc2ee9c7dc53f5c59c1b9d9cb）でこのチケットを閉じてよいかを決めてください。
    
    - Q2=1 この版で閉じてよい。close の番をもらってから `./ticket.sh close` します。
    - Q2=2 差し戻す（理由を書いてください。理由に合うステップへ戻ります）。
    
    返事の例: `Q2=1`
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `17136b704d6b99acc2ee9c7dc53f5c59c1b9d9cb`。初回合意の版 `f408f835db8c27c82ad5fd7167c2b2d2469ef6e1`。
    - 全体試験を通した版（`suite-pass`）`cf61748aff18f8b4459ce3a8dcafe08959877cbe`。その版から候補版までに変わったファイルは `tickets/261213-060959-gate-tests-stop-unrecorded-cli/evidence.md`、`tickets/261213-060959-gate-tests-stop-unrecorded-cli/progress.md`、`tickets/261213-060959-gate-tests-stop-unrecorded-cli/suite-pass`、`tickets/261213-060959-gate-tests-stop-unrecorded-cli/ticket.md`、`tickets/261213-060959-gate-tests-stop-unrecorded-cli/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-13T15:30:30Z@7d58c0ccdc53a181a151168d2a085403bd09d972 | pdh（GitHub issue 208）: gate の worker の試験が本物の claude・codex を起こさないようにしたチケットを、候補版 17136b70 で閉じてよいか決めてください
    Q871=1（記録の Q2。12/14、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った: tickets の外の差分は2つの試験ファイルだけ、merge-tree でぶつからない、github-bot/ の差分なし、監督の clone でチケットの試験を macOS と Linux のコンテナで回し、候補版は見張り 0/0・rc=0、f408f835 は macOS 3/7・Linux 3/12・rc=1、suite-pass cf61748a から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている。候補版 17136b70 で閉じてよい）

