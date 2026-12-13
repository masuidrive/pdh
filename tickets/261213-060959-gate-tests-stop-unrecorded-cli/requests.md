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

