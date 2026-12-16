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

## Q2 open | human | 2026-12-16T05:51:10Z#approval | pdh（GitHub issue 225）: ベースのブランチが進んでいるときに全体試験の前に merge を求める直しを、候補版 e7ad3aeabb2da8759eb02528156fbeccc052c7b6 で閉じてよいか決めてください（会話の Q1081）
    pdh（GitHub issue 225）: ベースのブランチが進んでいるときに全体試験の前に merge を求める直しを、候補版 e7ad3aeabb2da8759eb02528156fbeccc052c7b6 で閉じてよいか決めてください（会話の Q1081）
    
    ## このチケットで達成したこと
    
    - 対象: PDH で製品を作らせる人と PM の agent。チケットの worktree で `pdh.py next` を呼ぶ場面。
    - 手元のベースのブランチ（close のベース）が先へ進み、`pdh.py ready` がベースとの照合で止まる状態（ぶつかるファイルか、合わせた版で HEAD と異なるファイルがある）なら、`next` は全体試験を起こさず、成功の記録を使い回して `suite-pass` を書くこともしない。`needs:` の行に `ready` と一字一句同じ文面（ファイル名と、worktree で `git merge <ベース>` を実行して commit すること）を出す。
      - 全体試験だけの番: worker を起こさず `step=PDH-check-readiness did=none waiting=agent` を返す。
      - 読み手と全体試験を同じ回に起こす番: 読み手だけを起こし、1行目は読み手の `did=started-worker waiting=worker` のまま。
    - 案内どおり merge して記録を取り直すと、取り込んだ版で全体試験を1回だけ起こし、通れば `ready` が通って完了承認の番に着く。
    - `ready` が止まらない場合（進んだのが `tickets/` の下か照合から除く文書だけ、HEAD がベースの先端を含む、手元のベースが無い）は、今と同じく全体試験を起こす。
    - 変えたコードは `scripts/pdh_next.py` の `suite_turn` の6行（`check_merge` を呼び、その誤りだけは文面を縮めずに返す）。`scripts/pdh.py` は変えていない。
    
    ## AC ごとの確かめ（evidence.md。版はどれも main を取り込んだ fc8f47b0、全体試験は eb07eb45）
    
    1. AC 1: gate の `test_suite_waits_for_base_merge_then_runs_once`・`test_suite_waits_for_base_merge_even_with_a_cached_pass`・`test_reader_starts_while_suite_waits_for_base_merge`・`test_reader_starts_while_suite_waits_for_conflicting_base` が通過。`ready` の最後の行と `next` の `needs:` の行が一致すること（ファイル名に空白が2つ続く場合も）、worker と `suite-pass` が無いことを見ている。
    2. AC 2: `test_suite_starts_when_advanced_base_only_changes_excluded_paths`・`test_suite_starts_without_a_local_base` が通過し、全体試験を起こした。HEAD がベースの先端を含む場合は AC 3 の試験の取り込んだあとで起こした。
    3. AC 3: `test_suite_waits_for_base_merge_then_runs_once` が通過。取り込んだ版で全体試験の worker は1つ、実行も1回、`ready` は終了値0、`status` は `step=PDH-close-ticket`。
    4. AC 4: チケットの試験 `tests/test-ticket-local.sh` を、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外して回し、終了値0。この版の scripts で6件通り、main との共通の祖先 be2a1be1 の scripts で AC 1 の4件が落ちた。
    5. AC 5: `git diff --name-only main...HEAD` の `tickets/` の外は `docs/known-limits.md`・`scripts/README.md`・`scripts/pdh_next.py`・`tests/gate/test_pdh_status.py` の4つ。`pdh/` は無い。
    6. AC 6: `next` が起こした全体試験 suite-3（eb07eb45）が終了値0、`test-all: all checks passed`。
    
    ## 読み手
    
    - 反例の読み手 review-1: ベースで足したファイル名に空白が2つ続くと、`needs:` が空白を1つに縮めて `ready` の文面と違う反例を選んだ。直して（implement-2）、`counterexample` の行は ok。
    - 差分の読み手 review-2（差分全体）・review-3（修正の差分）: 指摘なし。注記として、止めた番の1行目に `reason=test-failed` が付く（全体試験は回っていない）。直す前から同じで、GitHub issue 220 の範囲のため、このチケットでは扱っていない。
    
    ## 利用者が確かめる方法
    
    - チケットの worktree で `bash tickets/261216-050741-suite-waits-for-base-merge/tests/test-ticket-local.sh` を実行する（`claude`・`codex` を PATH から外す処理は試験の中にある）。最後に `after: 6 tests, 0 expected failures` と `before: 6 tests, 4 expected failures` が出れば成功。
    
    ## 懸念と引き継ぎ
    
    - 作業中に main に GitHub issue 186 の直しと `pdh/` の入れ替えが入り、全体試験 suite-2 を通したあとで `ready` が止まった。下の行 A の場面そのもので、ぶつからずに取り込み、証拠と全体試験を取り直した（suite-3）。合意の依頼に書いたぶつかりの見立てどおり、文字のぶつかりは無かった。
    - 最初の全体試験 suite-1 は `test_pdh.GateTest.test_suite_probe_discards_terminal_output` の1件だけで落ちた。読み手2人と同時に動いた回で、GitHub issue 224（負荷が高いと1回だけ落ちる）と同じ形。suite-2・suite-3 は通った。
    - この repo の `pdh/` の写しは変えていない（配布元の版を別の commit で入れ替える運用）。
    
    ## 依頼と返し方
    
    - Q2=1 候補版 e7ad3aeabb2da8759eb02528156fbeccc052c7b6 で閉じてよい（下の known-limits の行も受け入れる）
    - Q2=2 閉じない（理由と、戻すステップを添える）
    
    `Q2=1` のように返してください。返事を受けたら承認を記録し、close は監督の指示を待ってから行います。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 全体試験を起こしたあとに手元のベースのブランチが進むと、全体試験が通って `suite-pass` を書いたあとの `ready` がベースとの照合で止まる。`next` はベースを全体試験を起こす前にだけ照合する（12/16、GitHub issue 225 の直しのあとも残る） / 取り込んだ版で AC ごとの証拠・`counterexample` の行・全体試験を取り直し、全体試験1回分の待ちが増える / 無し / 全体試験の途中か後にベースが進んで全体試験を取り直した例が報告されたら、全体試験を受け取る `next` でもベースを照合する形を検討する / `scripts/pdh_next.py` の `suite_turn`、`scripts/pdh.py` の `BaseComparison.check_merge` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e7ad3aeabb2da8759eb02528156fbeccc052c7b6`。初回合意の版 `b9a519cc0dde89f21ac2b977e45390ce86c166aa`。
    - 全体試験を通した版（`suite-pass`）`eb07eb459f83c6c182da107d9cdfaec8cc8a31f6`。その版から候補版までに変わったファイルは `tickets/261216-050741-suite-waits-for-base-merge/coverage-results.json`、`tickets/261216-050741-suite-waits-for-base-merge/evidence.md`、`tickets/261216-050741-suite-waits-for-base-merge/progress.md`、`tickets/261216-050741-suite-waits-for-base-merge/suite-pass`、`tickets/261216-050741-suite-waits-for-base-merge/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T05:52:45Z@9a19dcf07051d8f8cfc7aa5238aa7253b1ce86c1 | pdh（GitHub issue 225）: ベースのブランチが進んでいるときに全体試験の前に merge を求める直しを、候補版 e7ad3aeabb2da8759eb02528156fbeccc052c7b6 で閉じてよいか決めてください（会話の Q1081）
    Q2=1（会話の Q1081=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 e7ad3aeabb2da8759eb02528156fbeccc052c7b6 で閉じる。known-limits の行 A も受け入れる。監督の理由: AC 1〜6 とも候補版で確かめられ、読み手の指摘も残っていない。行 A は合意（Q1080=1）で決めたもの。監督の確認: main との分かれ目からの差分は4ファイル、merge-tree は衝突なし、suite-pass の版 eb07eb45 と候補版の tickets の外の差は無し、AC の文は初回合意から変わっていない、監督の clone でチケットの試験が rc=0）

