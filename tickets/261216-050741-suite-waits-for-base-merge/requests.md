## Q1 open | human | 2026-12-16T05:13:52Z#human-agreement | pdh（GitHub issue 225）: ベースのブランチが進んでいるときに、全体試験を起こす前に merge を求める AC で進めてよいか決めてください（会話の Q1080）
    pdh（GitHub issue 225）: ベースのブランチが進んでいるときに、全体試験を起こす前に merge を求める AC で進めてよいか決めてください（会話の Q1080）
    
    ## 件名
    
    PDH の配布元、チケット 261216-050741-suite-waits-for-base-merge（GitHub issue 225）。下の AC 1〜6 で実装に進んでよいかを決めてください。
    
    ## 背景と理由
    
    ### 依頼者の言葉と issue の本文
    
    - 依頼者の言葉（監督が渡した）:「バグチケは全部進めて」
    - issue 225 の本文（監督が書いた）: PM が提出の準備で `pdh.py next` を呼ぶと、ベースのブランチ（main）が先へ進んでいても、`next` はそれを知らせずに全体試験を起こす。全体試験が通ったあとで `ready` が `git merge main` を求めて止まり、merge したあと証拠と全体試験を取り直すことになる。issue の書いた直し方は「全体試験を起こす前にベースのずれが分かり、merge してから 1 回だけ全体試験を回せる」こと。全体試験1回分の待ち（その製品では 25〜50 分）が無駄になる。
    
    ### 確かめたこと
    
    - 今の main（544ac1ff）の scripts で、使い捨ての repo で再現した。main に別のファイル（`other.txt`）の commit を足してから `next` を呼ぶと、全体試験だけの番でも、読み手と同時に起こす番でも全体試験を起こした。全体試験が通って `suite-pass` を commit したあとの `next` は、`ready` の「ベースのブランチを合わせた版で HEAD と異なるファイルは 'other.txt'。worktree で `git merge main` を実行し…」で止まった。
    - 原因: ベースとの照合（`scripts/pdh.py` の `BaseComparison.check_merge`）は `ready` だけが行い、`next` が全体試験を起こす前の検査では行わない。
    - issue の「merge すると差分の判定も取り直す」は、ぶつからない取り込みでは起きない（既存の試験が、取り込みのあとも `diff-review` の行が通り、取り直すのは AC ごとの証拠・`counterexample` の行・`suite-pass` だけであることを見張っている）。このチケットでは、取り込んだあとに取り直す記録は変えない。
    
    ### PM が解釈して足したこと（依頼者の言葉ではない）
    
    - 止める条件は、`ready` がベースとの照合で止まる条件と同じにする（新しい条件を作らない）。
    - 読み手と全体試験を同じ回に起こす番では、読み手は起こし、全体試験だけを止める。ぶつからない取り込みのあとも読み手の結果は使える（上の既存の試験）ので、読み手まで止めると待ちが延びるだけになるため。
    - `next --alternatives`（別の進め方）は回していない。DB も、外部が使う API・CLI の契約（出力の行の形、終了コード、引数）も変えないため。
    
    ### AC（scope.md の全文）
    
    1. チケットの枝で、手元のベースのブランチ（`ready` が close のベースとして読むもの。`ticket.md` の `base_branch` か `merge_to`、どちらも無いか `default` なら `.ticket-config.yaml` の `default_branch`）が HEAD より先へ進み、`pdh.py ready` がベースとの照合で止まるのと同じ条件（`scripts/pdh.py` の `BaseComparison.check_merge` が止める差がある）のとき、`pdh.py next` は全体試験を起こさず、成功の記録を使い回して `suite-pass` を書くこともしない。全体試験だけの番では worker を1つも起こさずに `step=PDH-check-readiness waiting=agent` を返す。読み手と全体試験を同じ回に起こす番では読み手だけを起こし、1行目は今と同じく読み手の `did=started-worker waiting=worker` を返す。どちらの番でも、出力の `needs:` の行に、`ready` が止まるときと同じ文面（ファイル名と、worktree で `git merge <ベース>` を実行して commit すること）を出す
    2. ベースのブランチが進んでいても `pdh.py ready` がベースとの照合で止まらない場合（たとえば、ぶつからずに合わさり、合わせた版と HEAD の違いが `tickets/` の下か照合から除く文書だけのとき、HEAD がベースの先端を含むとき、手元のベースのブランチか `.ticket-config.yaml` が無いとき）は、`pdh.py next` は今と同じく全体試験を起こす
    3. AC 1 の場面で、案内どおりに `git merge <ベース>` を実行して commit し、`pdh.py status` に従って取り込んだ版で記録を取り直すと、`pdh.py next` は取り込んだ版で全体試験を起こす。その全体試験が通って `suite-pass` を commit すると、ほかの記録がそろっていれば `pdh.py ready` は通り、`pdh.py status` は完了承認の番（`step=PDH-close-ticket`）を返す。この流れで全体試験を起こすのは1回だけ
    4. AC 1〜3 の場面は `tests/gate/` の試験で見張る。足した試験は閉じる版の `scripts/` ではすべて通り、直す前の版（main との共通の祖先）の `scripts/` では AC 1 の2つの番（全体試験だけの番と、読み手と同時に起こす番）で失敗する。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_next.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ### 今回やらないこと
    
    - 全体試験を起こしたあと（実行中と、`suite-pass` を書いたあと）にベースが進む場面。今と同じく `ready` で止まる。下の known-limits の行 A として受け入れを求める。
    - 全体試験の番の `pdh.py status` の文面。`status` はその番で `next=` に `pdh.py next` を返し、`next` が取り込みを案内するので、次の一手は分かる。
    - 取り込んだあとに取り直す記録（証拠・反例の行・全体試験）の決まり。
    - `next` の1行目の reason（GitHub issue 220。監督の指示で扱わない）。
    - この repo の `pdh/` の写し（配布元の版を別の commit で入れ替える運用）。
    
    ### 合意のあとに known-limits に書く行（行 A）
    
    `- 全体試験を起こしたあとに手元のベースのブランチが進むと、全体試験が通って suite-pass を書いたあとの ready がベースとの照合で止まる。next はベースを全体試験を起こす前にだけ照合する（12/16、GitHub issue 225 の直しのあとも残る） / 取り込んだ版で AC ごとの証拠・counterexample の行・全体試験を取り直し、全体試験1回分の待ちが増える / 無し / 全体試験の途中か後にベースが進んで全体試験を取り直した例が報告されたら、全体試験を受け取る next でもベースを照合する形を検討する / scripts/pdh_next.py の suite_turn、scripts/pdh.py の BaseComparison.check_merge / 見張り: 試験なし`
    
    （実際の行では、コマンドやファイル名をバッククォートで囲む）
    
    ### 確かめられなかった前提
    
    - 無し。止める条件・文面・全体試験を起こす2か所は、コードと再現で確かめた。実物の Claude Code・Codex と GitHub の bot では試さない（変えるのは `next` が全体試験を起こすかの分かれ目だけで、engine によらない）。
    
    ### 並行するチケット（GitHub issue 186、261216-043101-base-brief-keeps-agreement）とぶつかりそうな所
    
    - `scripts/pdh.py`: 186 は `check_tree` の引数（`head=` を `comparison=` に）と `ticket_validation` を変える。このチケットは `scripts/pdh.py` を変えず、`scripts/pdh_next.py` から既存の `BaseComparison(work, head).check_merge(work)` を呼ぶだけなので、どちらが先に入っても文字のぶつかりも振る舞いの食い違いも無い見込み。
    - `docs/known-limits.md`: 186 は「手元のベースのブランチか ticket.sh の設定ファイルが無い」の行の直後に2行足す。このチケットの行 A は、離れた所（読み手と全体試験が同時に動く行のあと）に置き、merge でぶつからないようにする。
    - `scripts/README.md`: 186 は状態の表の Brief の行（53 行）、このチケットは `next` の表の `suite-pass` の行（105 行）を変える。離れているのでぶつからない見込み。
    - `tests/gate/test_pdh_status.py`: 186 は 3592 行付近（`test_base_update_is_allowed_on_base_and_after_merge_resolved_to_base` のあと）に試験を足す。このチケットは 4374 行付近（`test_base_merge_keeps_the_review_but_conflict_resolution_goes_to_the_fix_reader` のあと）に足す。
    - 186 が先に main に入ったら、このチケットの枝に main を取り込んでから全体試験を回す（このチケットの直しそのものが、その順を案内する）。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この AC 1〜6 で進め、合意のあとに known-limits へ行 A を書く。issue が求める「merge してから全体試験を1回だけ回す」が、`ready` と同じ条件・同じ文面で、`next` の1か所を変えるだけで満たせる。全体試験を起こしたあとにベースが進む場面は、照合しても全体試験の取り直しは避けられないので、制約として残す。
    - Q1=2 AC 1 を変え、読み手と同時に起こす番でも読み手を起こさずに、先に merge を求める。案内は「merge してから next」の1通りになるが、読み手の結果は取り込みのあとも使えるので、読み手の待ちだけ延びる。
    - Q1=3 行 A を受け入れず、全体試験を受け取る `next` でもベースを照合して知らせる AC を足す。受け取った時点で全体試験はもう終わっているので取り直しは減らず、知らせが早まるだけで、コードと試験が増える。
    
    `Q1=1` のように番号で返してください。自由な返答も受け付けます。返事を受けたら合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-16T05:14:37Z@f9de309f40da123c0fcf48579b8d25b55d672415 | pdh（GitHub issue 225）: ベースのブランチが進んでいるときに、全体試験を起こす前に merge を求める AC で進めてよいか決めてください（会話の Q1080）
    Q1=1（会話の Q1080=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 で進め、合意のあとに known-limits へ行 A を書く。監督の理由: issue は「全体試験を起こす前にベースのずれが分かり、merge してから1回だけ全体試験を回せる」ことを求めていて、1 がそのまま当たる。ready と同じ条件と文面で、変えるのは1か所。読み手の結果は取り込んだあとも使えるので、読み手まで止める 2 は待ちを延ばすだけ。行 A（起こしたあとのベースの進み）は issue の求めの外。#186 とのぶつかりの見立ても依頼に書いたとおりでよい）

