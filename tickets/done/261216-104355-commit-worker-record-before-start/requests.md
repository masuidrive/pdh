## Q1 open | human | 2026-12-16T10:51:58Z#human-agreement | 件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit し、ほかのチケットの close を止めない AC と直し方で進めてよいか決めてください（会話の Q1160。記録の番号は Q1）
    件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit し、ほかのチケットの close を止めない AC と直し方で進めてよいか決めてください（会話の Q1160。記録の番号は Q1）
    
    ## 何が起きているか（今の main b1ac9c86 で再現した）
    
    使い捨ての repo に `install.py` で PDH を入れ（`worktree_mode: true`）、チケット A を `./ticket.sh start` で worktree に移し、チケット B は start せずに main で `pdh.py next` を打った。`next` が AC の読み手を起こすと、main の作業ツリーに `?? tickets/<B>/workers.json` が残り、A の worktree の `./ticket.sh close` は `Error: Main repo has uncommitted changes` で止まった。`worker wait` が終わりを受け取るときも同じファイルを書き換えるので、また残る。issue のとおりに起きる。このチケット自身の AC の読み手を起こしたときも同じことが起き、PM が手で commit した。
    
    上流の ticket.sh の検査（`check_main_repo_ready`）は main の作業ツリーの `git status --porcelain` が空でなければ止まり、上流は改変しない決まり（AGENTS.md）。直すのは PDH の `scripts/` の側。
    
    ## 依頼者がすでに決めた向き（写し）
    
    - 依頼者の言葉「バグチケは全部進めて」（監督が渡した）。
    - issue 233 の本文（監督が書いた）:「本来は、起票中のチケットの worker の記録が、ほかのチケットの close を止めないはず」「`workers.json` はチケットの記録として commit するファイル（scripts/README.md の worker の記録の表）。PDH は、いつ commit するかを決めておらず、PM に任せている」。
    - 監督の指示: 上流の ticket.sh は改変せず `scripts/` の側で直す。直し方の候補（例: worker の記録を書いたら PDH が commit する、記録の置き場所を変える）を比べ、pros/cons をこの依頼に書く。
    
    ## 直し方の候補
    
    1. (推奨) start の前のチケットで、作業ツリーがそのチケットのベースのブランチにあるときだけ、`next` と `worker wait` が `workers.json` を書くたびにそのファイルだけを `git commit --only` で commit する。
       - pros: `workers.json` は今どおりチケットの記録として Git に残り、新しい会話・別の clone でも読める（Brief「会話が切れても…同じ意図で続く」）。`pdh.py request` が同じ作業ツリーで `requests.md`・`progress.md` を同じ形で commit しており、前例のある形。変わるのは `launch` と `wait` の書いたあとの数行と、`next` の `note:` の受け渡し。PM の手順（SKILL.md）は変えない。
       - cons: 読み手1人につき、ベースのブランチに commit が2つ（起こした・終わった）増える。commit が断られると（Git の lock の取り合い、製品の hook）今と同じくファイルが残る。そのときは `note:` で知らせ、known-limits に書く（AC 3・AC 6）。製品の commit hook が worker のたびに走る。
    2. start の前は、記録を Git の無視対象（チケットの `tmp/` か `.git/pdh-workers/`）に置き、commit しない。
       - pros: main の作業ツリーを汚さず、commit も増えない。lock の取り合いや hook も起きない。
       - cons: start の前の読み手の記録が Git に残らない。start で作る worktree には無視対象のファイルが写らないので、start のあとの `status` は、合意前の AC の読み手の記録が無いとして `note:`（「読み手を実際に起こしたかどうか」）を出し続ける。記録を2か所から読み、start で移す仕組みが要るが、start のあとに走る `post_start_command`（`pdh.py status`）は何も書かない決まりなので、移す場所が無い。`scripts/README.md` の「`workers.json` はほかの記録と一緒に commit します」という契約も変わる。
    3. `workers.json` を Git の無視対象にする（`tickets/.gitignore`）。
       - pros: どの場面でも作業ツリーを汚さない。コードの変更は最小。
       - cons: worker の記録が履歴から消え、新しい clone では、差分の読み手の記録を数える `status`・`ready` の検査（scripts/README.md の表）が成り立たない。今ある記録の扱いも決め直しになる。
    4. コードを変えず、`next` と `worker wait` の出力か SKILL.md で「`workers.json` を commit する」と PM に言う。
       - pros: コードの変更が無い。
       - cons: 今も PM に任せていて、12/16 に4回起きた。人や agent が従う文より、`scripts/` が数える・行う形を先に検討する決まり（AGENTS.md）に合わない。
    
    ## PM が解釈して足したこと
    
    - commit するのは、start の前で、作業ツリーがベースのブランチにあるときだけにした。start のあとの worktree で commit すると、全体試験や `ready` の検査のあいだに HEAD が動いて止まる（docs/known-limits.md の受け入れた制約）。A の worktree から `next --ticket-dir tickets/<B>` を打ったときなどに commit すると、B の記録が A の枝に入り close でぶつかりうる（AC の読み手の指摘）。
    - commit の件名は `[<チケットの名前>] ` で始め worker の名前を含む（AC の読み手の指摘）。
    - commit が断られたときにやり直す仕組みは足さない。`note:` で知らせ、known-limits に書く（依頼者の目標「pdhをsimpleに」）。
    
    ## AC（scope.md の全文）
    
    - AC: `worktree_mode` の製品で、チケット A を `./ticket.sh start` で worktree に移し、もう1枚のチケット B は start せずに、ベースのブランチ（B の `ticket.md` の `base_branch`。`default` なら `.ticket-config.yaml` の `default_branch`）にある main の作業ツリーで `pdh.py next` が worker（例: AC の読み手）を起こしたとき、`next` が戻ったあと（worker が走っているあいだ）も、`pdh.py worker wait` が終わった状態（`DONE`・`FAILED`・`EMPTY`・`KILLED`・`LOST` のどれか）を受け取って戻ったあとも、main の作業ツリーの `git status --porcelain` に B の `workers.json` が出ず、close に要る記録をそろえた A の `./ticket.sh close` は「Main repo has uncommitted changes」で止まらずに完了する。B の `workers.json` の、起こした記録と終わりの記録は、それぞれベースのブランチの commit に入り、その commit が変えるファイルは B の `workers.json` だけで、件名は `[<B のチケットの名前>] ` で始まり worker の名前を含む
    - AC: 同じ場面で、main の作業ツリーに PM が別のファイルを stage していたり変更していたりしても、PDH が作る commit にはそのファイルが入らず、stage と変更はそのまま残る
    - AC: 同じ場面で commit が断られたとき（例: `.git/index.lock` がある、Git の hook が失敗する）、`next` と `worker wait` は今と同じ1行目と終了値を返し（worker は起こす。終わりの記録は作業ツリーに書く）、標準出力の `note:` の行で、commit できなかったことと、commit するファイル（`tickets/<名前>/workers.json`）を1行で言う
    - AC: そのほかの場面では、`next` と `worker wait` は今と同じく `workers.json` を書くだけで commit しない（HEAD は動かない）。そのほかの場面は、`./ticket.sh start` のあとのチケットと、start の前のチケットでも作業ツリーがそのチケットのベースのブランチ以外のブランチにあるか detached のとき（例: A の worktree で `next --ticket-dir tickets/<B>` を実行したとき）
    - AC: `scripts/README.md` の worker の記録の節に、start の前のチケットの `workers.json` は、作業ツリーがベースのブランチにあれば `next` と `worker wait` が書くたびにそのファイルだけを commit すること、そのほかは今と同じくほかの記録と一緒に commit することを書く
    - AC: `docs/known-limits.md` に、commit が断られたときは `workers.json` が main の作業ツリーに残り、PM が commit するまでほかのチケットの close が止まることを1行足す
    - AC: main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_worker.py`、`scripts/pdh_next.py`、`scripts/README.md`、`docs/known-limits.md`、`tests/gate/test_pdh_worker.py`、`tests/gate/test_pdh_status.py`、`tests/gate/test_pdh_ticket.py` の中に収まる。`integration/ticket.sh`・`.ticket-config.yaml`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    - AC: 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 読み手が走っているうちに start した場面の扱い。合意の前に読み手の結果を `ac-read` の行に書く手順なので、決まりどおりなら起きない。今の版でどう動くかは確かめていない（起票するかは監督が決める）。
    - commit が断られたときのやり直し、bot・新しい clone での push（`pdh.py request` の commit と同じ扱いのまま）。
    - 署名などで commit が入力を待つ場合。`pdh.py request` の commit でも同じで、確かめていない（起票するかは監督が決める）。
    - `integration/ticket.sh`（上流）、`skills/`、`.ticket-config.yaml` の変更。
    
    ## 確かめられなかった前提
    
    - 「`tickets/` だけを変える commit がベースのブランチに入っても、ほかのチケットの読み手のやり直しや close の止まりにならない」は、`scripts/pdh.py` の `product_paths` と `check_merge` を読んだ推論。今も `pdh.py request` と起票の commit が同じ形でベースに入っているので、同じに扱われる見込み。AC 1 の試験（A の close が完了する）で確かめる。
    - AC 8 の全体試験は閉じる版で取る。
    
    ## 選んでください
    
    - Q1160=1 (推奨) 候補1（start の前に、ベースのブランチの上でだけ PDH が commit する）で、この AC 1〜8 で進める。worker の記録は今どおり Git に残り、新しい会話や clone でも同じ意図で続けられ、ほかのチケットの close を止めない。
    - Q1160=2 候補2（start の前は記録を無視対象に置く）で AC を書き直す。commit は増えないが、start の前の読み手の記録が Git に残らず、start のあとに読み手の記録が無いという note が出続ける。
    - Q1160=3 直さず、docs/known-limits.md に制約として書く（今どおり PM が commit する）。並べて進めるたびに close が止まりうる。
    
    返事の例: `Q1160=1`。1 なら `./ticket.sh start` で実装に進む。2 なら AC を書き直してもう一度聞く。

## Q1 closed | human | 2026-12-16T10:52:28Z@d9393e05a93b5484bbecb8428f545267747fbdcc | 件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit し、ほかのチケットの close を止めない AC と直し方で進めてよいか決めてください（会話の Q1160。記録の番号は Q1）
    Q1=1（会話の Q1160=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補1・AC 1〜8 で進める。監督の理由: AGENTS.md の「PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、人に頼らない」により PM に commit を頼む案は外れる。案 2 は start 前の読み手の記録が Git に残らず status の note が出続け、記録を数える仕組みを弱める。案 1 は pdh.py request が start 前にベースのブランチへ commit している前例と同じ形で、記録も今どおり残る。commit が増える点は受け入れる。範囲の外の2件（読み手が走っているうちに start、署名などで commit が入力を待つ）は試していないので今は起票しない。実装の途中で手間なく再現できたら報告に足す（直さない））

## Q2 open | human | 2026-12-16T11:49:55Z#approval | 件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit する変更を、候補版 55874e5b で閉じてよいか決めてください（会話の Q1161。記録の番号は Q2）
    件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit する変更を、候補版 55874e5b で閉じてよいか決めてください（会話の Q1161。記録の番号は Q2）
    
    ## このチケットで達成したこと
    
    - 対象: `worktree_mode` で複数のチケットを並行して進める人（PM・bot）。
    - できるようになったこと: チケット B を start する前に、main の作業ツリー（ベースのブランチ）で `pdh.py next` が AC の読み手などの worker を起こしても、`next` が戻ったあとと `worker wait` が終わりを受け取ったあとに、B の `workers.json` は main の作業ツリーに残らない。PDH がそのファイルだけを commit するので、別のチケット A の `./ticket.sh close` は「Main repo has uncommitted changes」で止まらない。12/16 に4回起きた止まりの原因が無くなる。
    - commit の条件: start の前のチケットで、作業ツリーがそのチケットのベースのブランチにあり、ほかの作業ツリーがそのチケットを持っていないときだけ。start のあとのチケット、ほかのブランチ・detached の作業ツリーでは、今までどおり書くだけで commit しない（全体試験や ready の検査のあいだに HEAD が動かない）。
    - commit が断られたとき（Git の lock、hook など）: 1行目と終了値は今までどおりで、標準出力の `note:` が commit するファイルを言う。下の known-limits の行のとおり、PM が commit するまではほかのチケットの close が止まりうる。
    - 変えたのは `scripts/pdh_worker.py`（`commit_ticket_record`・`ticket_has_other_worktree`、`launch` と `wait` からの呼び出し）、`scripts/pdh_next.py`（note の受け渡し）、`scripts/README.md`、`docs/known-limits.md`、試験2ファイル。上流の ticket.sh、SKILL.md、この repo の `pdh/` の写しは変えていない。
    
    ## AC ごとの確かめ（evidence.md の行。確かめた版はどれも 55874e5b の製品と同じ）
    
    1. 2枚の並行と close: チケットの試験（`install.py` で入れた使い捨ての製品）で、直した版は `next` の直後と `wait` の DONE の直後に `git status --porcelain` が空、B の `workers.json` だけの commit が2つ（件名に `[<B>]` と `ac-read-1`）、A の close は終了値0。直す前の版（main b1ac9c86 の scripts）は `?? workers.json` が残り、close は終了値1。FAILED・EMPTY・KILLED・LOST は gate 試験で見た。
    2. ほかの stage・変更が残る: gate 試験 `test_failed_reader_commits_keep_the_pm_changes`。
    3. 断られたとき: gate 試験 `test_constraint_refused_worker_commit_leaves_record_for_the_pm`（`.git/index.lock` と失敗する pre-commit hook）。
    4. そのほかの場面で commit しない: gate 試験4件（start のあとの worktree、別ブランチ、detached、resume path で start して main の `started_at` が null のまま別の worktree がチケットを持つ場面）。
    5. README の節: 読んで確かめた。
    6. known-limits の行: 読んで確かめた（下の節に全文）。
    7. 変わるファイル: `git diff main...HEAD` の `tickets/` の外は6つで、一覧に収まる。
    8. 全体試験: main を取り込んだ版 73a6e813 で `bash scripts/test-all.sh` が終了値0（shared gate 367 件）。suite-pass は da7fdd7e。
    
    ## 途中で見つけて直したこと
    
    - 反例の読み手が見つけた: ticket.sh の resume path（チケットのブランチを先に作ってから start）では main の `ticket.md` の `started_at` が null のまま残り、最初の候補（e8b133fe）は start のあとのチケットの記録を main に commit した。PM が再現し、ほかの作業ツリーがそのチケットを持つときは commit しない形に直した。直した版で同じ手順を回し、HEAD が動かないのを確かめた。
    
    ## 確かめていないこと・懸念
    
    - start の時刻が main に届かない経路のうち `Could not fast-forward` は試していない（同じ判定で外れる見込み）。
    - 差分の読み手の軽微な指摘: `pdh.py worker start` も同じ経路を通るので、`current-ticket` が start の前のチケットを指しベースのブランチにいれば commit する。`current-ticket` は start のあとにしかできないのでふつうは起きず、止めるにはコードを足すことになるので処置していない。
    - 範囲の外の2件（読み手が走っているうちに start、署名などで commit が入力を待つ）は試していない。監督の指示どおり、起票していない。
    - このチケットで起票した issue は無い。
    
    ## 選んでください
    
    - Q1161=1 (推奨) 候補版 55874e5b5afe5fc2f9b490b7d855156bfd25f8f7 で閉じてよい。下の known-limits の行の制約を受け入れる。並行して進めるチケットの close が、起票中のチケットの worker の記録で止まらなくなる。
    - Q1161=2 閉じない（理由を添える）。理由に対応するステップへ戻る。
    
    返事の例: `Q1161=1`。1 なら approval の行を記録し、監督の指示を待って `./ticket.sh close` する。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - start の前のチケットの `workers.json` を書いたあと、Git が commit を拒むと記録が main の作業ツリーに残る（12/16、GitHub issue 233） / PM が記録を commit するまでほかのチケットの `close` が止まる / `note:` に出た理由を解消し、案内された `workers.json` を commit する / 並行作業で commit を拒まれて close が止まった報告がもう1件出たら見直す / `scripts/pdh_worker.py` の `commit_ticket_record` / 見張り: `test_constraint_refused_worker_commit_leaves_record_for_the_pm`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `55874e5b5afe5fc2f9b490b7d855156bfd25f8f7`。初回合意の版 `fd5e16d7ab5cb46594dfd675096b077ca718e237`。
    - 全体試験を通した版（`suite-pass`）`da7fdd7e5a91857ce6b5887d75471630ea2ec4b8`。その版から候補版までに変わったファイルは `tickets/261216-104355-commit-worker-record-before-start/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T11:51:08Z@19c686bc87be67d4dbb48a0815794a496dbba2db | 件名: pdh（GitHub issue 233）: start の前のチケットで worker の記録（workers.json）を PDH が commit する変更を、候補版 55874e5b で閉じてよいか決めてください（会話の Q1161。記録の番号は Q2）
    Q2=1（会話の Q1161=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 55874e5b で閉じる。known-limits の1行を受け入れる。監督の理由: AC がすべて候補版で確かめられ、反例の読み手が見つけた resume path の件も直っている。known-limits の行は合意した案 1 のとおり。差分の読み手の軽微な指摘（worker start）は、ふつうは起きない場面なので処置しないことを受け入れる）

