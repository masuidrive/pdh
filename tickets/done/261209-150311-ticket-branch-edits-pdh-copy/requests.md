## Q1 open | human | 2026-12-09T15:12:04Z#human-agreement | Q1. pdh（GitHub issue 195）: チケットの枝で PDH の検査を書き換えた版を止める直し方と、完了条件（AC）を選んでください
    Q1. pdh（GitHub issue 195）: チケットの枝で PDH の検査を書き換えた版を止める直し方と、完了条件（AC）を選んでください
    
    ## 何が起きているか（背景）
    
    製品に入れた `pdh/` の写し（検査のスクリプトや `pdh.py`）を、チケットの枝で書き換えたり消したりできます。そうすると PDH は、書き換えたあとの `pdh/` で検査を回します。そのうえ `pdh/` の下の変更は PDH の更新として扱われ、差分の読み手にも渡りません。
    
    使い捨ての製品で、今のコードの動きを確かめました。
    - 未チェックの行が残った `checklist.md` では、`ready` は `pdh/checks/verify-checklist.sh: check failed` で止まります。
    - 同じチケットの枝で `verify-checklist.sh` を「常に 0 で終わる」中身に書き換えた場合と、このファイルを消した場合のどちらも、commit して記録を取り直すと `ready` が exit 0 で通りました。
    - 読み手に渡す差分には `app.txt` だけが入り、`pdh/checks/` の変更は入っていませんでした。
    
    このままだと、確かめていない版が確かめた版として承認に回ります。Brief の許せない失敗のうち、「確かめていない AC や、満たしていない AC があるのに完了と言われる」と「承認していない版で閉じられる」に当たります。
    
    ## 依頼者が決めたこと（出典つき）
    
    - 12/09 の会話の Q693=1: Brief の許せない失敗に触れる4件を並行して始める。このチケットはそのうちの1件。
    - 直し方はまだ決まっていません。以下の「選択肢」で選んでください。
    - 参考として issue の本文を挙げます（監督が書いたもので、依頼者の言葉ではありません）。「PDH を正しい手順（`pdh-update`）で入れ替えたとき以外に `pdh/` が変わっていれば、PDH が止めるはず」とあります。
    
    ## PM が解釈して足したこと（推奨の 1 の中身）
    
    - 何を見るか: 「ベースのブランチと分かれた所から HEAD までに、PDH が入れたパスがチケットの枝で変わったか」を、`status`・`next`・`ready` が見ます。変わっていれば止めます。ベースのブランチから merge で取り込んだ変更は数えません。
    - lock の記録を当てにしない理由: `.pdh-install.lock` の記録（ファイルごとの sha256）と照らす形は使いません。lock も枝の上のファイルなので、一緒に書き換えれば照合は通ってしまいます。
    - 製品が足した検査の扱い: `pdh/checks/` の直下に製品が足した検査（lock が挙げないファイル）は止めません。今の USAGE.md がそこに置くよう案内しているからです。そのかわり製品の変更として扱い、差分の読み手に渡します。今はこの変更も読み手に渡っていません。
    - PDH の更新のしかた: PDH の更新はベースのブランチで行い、チケットの枝には `git merge` で取り込む形にします。チケットの枝で `pdh-update` を当てる道は無くなります。この repo では、12/05 の `features/261205-140656-pdh-manifesto` の1本だけがその形でした（features の枝 53 本を数えた結果）。今は close のあとに main で入れ替えているので、この repo の通常のチケットは止まりません。
    
    ## 完了条件（AC。scope.md の全文）
    
    - 初回合意のあと、HEAD がベースのブランチ（チケットの `ticket.md` か ticket.sh の設定が指すもの）そのものでない checkout で、ベースのブランチと分かれた所（HEAD とベースのブランチの `git merge-base`。手元にベースのブランチか ticket.sh の設定ファイルが無いときは初回合意の版）から HEAD までに（初回合意より前に枝で変えたものも数える）、PDH が入れたパス（`.pdh-install.lock`、HEAD の `.pdh-install.lock` の `files` が挙げるパスとその下、`pdh/` の下のパスのうち `pdh/checks/` の直下で HEAD の `.pdh-install.lock` が挙げないファイルを除いたもの）が1つでも変わっていると、`pdh.py status` と `pdh.py next` は `waiting=agent` を返して、変わったパスと、そのパスをベースのブランチと分かれた所の中身に戻して commit すること、PDH を更新するならベースのブランチで更新して `git merge <ベースのブランチ>` で取り込むことを出し、`next` は worker・読み手・全体試験を起こさない。`pdh.py ready`（`./ticket.sh close` が `pdh-ticket-ready.sh` から呼ぶもの）は同じことを標準エラーに出し、0 でない終了コードで終わる
    - GitHub issue 195 の場面: `install.py` で PDH を入れた製品で、初回合意のあとにチケットの枝で次の4つのどれか1つを commit し（`pdh/checks/verify-checklist.sh` を常に 0 で終わる中身に書き換える、`pdh/checks/` の検査のうち `.pdh-install.lock` が挙げるものを1つ消す、`pdh/scripts/pdh_status.py` の末尾にコメントの1行を足す、`.pdh-install.lock` の1つのファイルの `sha256` を書き換える）、その版で AC ごとの証拠・反例・差分レビューの行と `suite-pass` を取り直しても、`pdh.py ready` は 0 でない終了コードで終わり、`pdh.py status` は完了の承認の番（`PDH-close-ticket`）を返さない
    - 次の4つの checkout では、1つ目の AC の止まり方をしない（ほかの理由で止まるのは今と同じ）: PDH が入れたパスの外だけを変えたチケットの枝（この repo の通常のチケットのように、配布元の `scripts/`・`checks/` を変えて `pdh/` は古いままの枝を含む）、ベースのブランチで `pdh/` と `.pdh-install.lock` を入れ替えた commit を `git merge` で取り込み、ぶつかりをベースのブランチの中身のとおりに直したチケットの枝、`pdh/checks/` の直下に `.pdh-install.lock` が挙げないファイルを足した・変えた・消したチケットの枝、HEAD がベースのブランチそのものの checkout
    - `pdh/checks/` の直下で HEAD の `.pdh-install.lock` が挙げないファイル（製品が足した検査）の変更は製品の変更として扱う: `pdh.py next` が差分の読み手に渡す差分（差分の全体と修正の差分）と反例の読み手に渡す差分に入り、差分の読み手が読んだ版のあとにそのファイルだけを変えて commit すると、`pdh.py status` と `pdh.py next` は修正の差分を読み手に読ませることを求める。`.pdh-config.json` の変更は今と同じに、止めず、読み手に渡す差分にも入れない
    - `docs/known-limits.md` の「合意のあとに `pdh/` を更新すると」で始まる行を、チケットの枝で PDH を更新すると `status`・`next`・`ready` が止まること、ベースのブランチで更新して `git merge` で取り込めば止まらないこと、見張りの試験の名前を書いた行に書き換える。`USAGE.md` の「全チケットに共通する機械検査は」の文がある段落に、製品が足した検査（`pdh/checks/` の直下で `.pdh-install.lock` が挙げないファイル）は製品の変更として差分の読み手に渡ることと、PDH が入れたパスをチケットの枝で変えると `status`・`next`・`ready` が止まることを書く。`INSTALL.md` の「worktree で作業中のチケットは、更新を取り込んだあと」で始まる段落に、PDH の更新はベースのブランチで行い、作業中のチケットの枝には `git merge` で取り込むことと、チケットの枝で更新すると `status`・`next`・`ready` が止まることを書く
    
    ## 今回やらないこと
    
    - チケットの枝で、製品のルートの `ticket.sh` や、`.claude/settings.json`・`.codex/hooks.json` の hook の項目を書き換えること。AC の読み手が挙げた場面で、今の版にもある前からの問題です。`ticket.sh` を書き換えて `pre_close_command` を飛ばせば、`ready` を通らずに閉じられます。issue 195 の直しには要らないので、起票の候補として監督に渡します。`ticket.sh` の変更は、今も製品の変更として差分の読み手に渡ります。
    - `.ticket-config.yaml` の `pre_close_command` の行。GitHub issue 194 のチケットが扱います。
    - `github-bot/` は変えません。bot も同じ `scripts/pdh.py` で動きます。
    
    ## 直しても残る制約（合意のあとに known-limits に書き、受け入れは完了の承認で聞きます）
    
    - 検査を回すのは、チケットの枝にある `pdh/scripts/pdh.py` です。そのため、枝の上でこの検査そのものを外すように書き換えた版は止まりません。これはどの直し方でも残り、今の版にもあります。issue に書かれている「検査で止まったときに `pdh/` の下を直して進めようとする」場面（検査のスクリプトを書き換える・消す、`pdh/` のほかのファイルを書き換える）は止まります。
    - 手元のベースのブランチ（`refs/heads/main` など）が古いまま `origin/main` を merge すると、取り込んだ PDH の更新を枝の変更と数えて止まります。止まる向きの誤りで、手元のベースのブランチを更新すれば解けます。ベースを手元のブランチで決める点は、今の `ready` のぶつかりの確かめと同じです。
    
    ## 確かめられなかった前提
    
    - 1 を選んだ場合、この repo（配布元）のチケットに新しい検査が効くのは、close のあとに監督が main の `pdh/` を入れ替えてからです。それまでのチケットは今の `pdh/` で動きます。動かしては確かめていません。
    - merge で取り込んだ PDH の更新のあと、今の `status` が証拠や差分レビューの取り直しを求めるかは、動かしていません。コードを読んだ範囲では、全体試験だけを取り直すように見えます。直したあとも、この点は今と同じにします（3つ目の AC の「今と同じ」）。
    
    ## 選択肢
    
    1. （推奨）上の AC で進める。PDH が入れたパスをチケットの枝で変えたら、`status`・`next`・`ready` が止まる。
       - 推奨の理由: Brief の許せない失敗「確かめていない AC…があるのに完了と言われる」「承認していない版で閉じられる」を、毎回同じに動くコードで防ぎます。AGENTS.md の決まり「PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、製品のファイルや製品の人に頼らない」にも沿います。
       - 得るもの: lock の書き換えも、検査のスクリプトを消すことも、`pdh/` のほかのファイルの書き換えも止まります。製品が足した検査の変更は、読み手に渡るようになります。
       - 失うもの: チケットの枝で `pdh-update` を当てられなくなります。更新はベースのブランチで行い、merge で取り込みます。今の known-limits も「チケットの途中で PDH を更新しない」を勧めています。
    2. lock の sha256 と照らす形にする。lock が挙げるファイルが HEAD で lock の sha256 と違えば止め、lock と一緒に変えたもの（`pdh-update`）は通す。
       - 得るもの: チケットの枝で `pdh-update` を当てる道が残ります。
       - 失うもの: lock も一緒に書き換えた版は止まりません（2つ目の AC の4つ目の場面が通ります）。lock が挙げないファイルを `pdh/scripts/` に足す形も止まりません。
    3. 止めずに、枝での `pdh/` の変更を差分の読み手に渡すだけにする。
       - 得るもの: 作る量が一番少なく、枝での更新もそのままできます。
       - 失うもの: 読み手（LLM）が見落とせば通ります。上の AGENTS.md の決まりに合いません。
    4. そのほか（自由に書いてください）。
    
    `Q1=1` のように番号で返してください。AC の文を直すなら、直したい文を添えてください。1 なら、この AC を初回合意として記録し、`./ticket.sh start` で実装に進みます。2・3 なら AC を書き直し、もう一度合意を聞きます。

## Q1 closed | human | 2026-12-09T16:14:48Z@9f7fe4b4e96985169446a145aa1214519280cf6b | Q1. pdh（GitHub issue 195）: チケットの枝で PDH の検査を書き換えた版を止める直し方と、完了条件（AC）を選んでください
    Q1=1（会話の Q720=1。依頼者が 12/10 に会話で答えた。原文:「推奨でいいよ。進めて」）。上の AC 1〜5 で進める。PDH が入れたパスがチケットの枝で変わったら、status・next・ready が止まる。チケットの枝で pdh-update を当てる道は無くなり、ベースのブランチで更新して git merge で取り込む形になる

## Q2 open | human | 2026-12-09T18:12:51Z#approval | Q2. pdh（GitHub issue 195）: チケットの枝で PDH が入れたファイルを変えたら status・next・ready が止まる変更を、候補版 8df8a73 で閉じてよいか決めてください
    Q2. pdh（GitHub issue 195）: チケットの枝で PDH が入れたファイルを変えたら status・next・ready が止まる変更を、候補版 8df8a73 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    PDH を製品に入れた人と完了を判断する人は、チケットの枝で agent が PDH の検査や記録の仕組みを書き換えた版を、検査が緩んだまま承認に回されなくなりました。対象は、`install.py` で PDH を入れた製品の、`./ticket.sh start` で作ったチケットの枝です。PDH の検査や記録の仕組みとは、`pdh/` の写し、`.pdh-install.lock`、lock が挙げるリンクです。
    
    - 止める条件: チケットの枝で、ベースのブランチと分かれた所から HEAD までに PDH が入れたパスが変わっていると、`pdh.py status`・`pdh.py next` は `waiting=agent` で止まります。`next` は worker・読み手・全体試験を起こしません。`pdh.py ready` は 0 でない終了コードで止まり、`./ticket.sh close` も閉じません。
    - 止まったときの案内: 変わったパスと、そのパスを戻して commit すること、PDH を更新するならベースのブランチで更新して `git merge <ベースのブランチ>` で取り込むことが出ます。
    - 止めない場面: ベースのブランチで PDH を入れ替えて merge で取り込んだ枝と、`scripts/` などほかのパスだけを変えた枝は止まりません。この repo の通常のチケット（`scripts/` を変え `pdh/` は古いまま）も止まりません。
    - 製品が足した検査: `pdh/checks/` の直下に製品が足した検査（lock が挙げないファイル）は止めず、製品の変更として差分の読み手に渡すようになりました。直す前は、足しても変えても消しても読み手に渡っていませんでした。
    - 文書: `docs/known-limits.md`・`USAGE.md`・`INSTALL.md` に、更新はベースで行い merge で取り込むことと、枝で変えると止まることを書きました。
    
    ### 利用者が確かめる方法
    
    - install.py で入れた使い捨ての製品で確かめる: このチケットの worktree で `bash tickets/261209-150311-ticket-branch-edits-pdh-copy/tests/e2e-junit.sh <出力先.xml>` を実行します（codex を PATH から外し、`OPENAI_API_KEY` を外して動きます。40 秒ほど）。5件がすべて ok なら成功です。中身は次の5件です。
      - 基準の1件: 何も書き換えていない枝が完了の承認の番に着く。
      - issue の4つの場面: 検査を exit 0 に書き換える、lock が挙げる検査を消す、`pdh_status.py` の末尾にコメントを足す、lock の sha256 を書き換える。どの場面でも、記録を取り直しても `ready`・`status`・`next` が止まる。
    - 直す前の版と比べる: 初回合意の版の木を release として、`PDH_E2E_RELEASE=<その checkout>` で同じ試験を回すと、4つの場面はどれも `ready` が exit 0 で通り、status が完了の承認の番を返して落ちます（PM が実際に回して確かめました）。
    
    ## AC ごとに確かめたこと（evidence.md。確かめた版は 1b4aa31。scripts/ はこの版から候補版まで変わっていない）
    
    1. 止まる条件と出す文: gate の試験で確かめました。`test_installed_changes_block_fresh_records_and_next_does_not_start_work` は、止まり方と、`next` が worker を起こさないことを見ます。合意の前に枝で変えた場合、ベースのブランチが無い場合、設定が無い場合も、それぞれの試験で止まりました。`test_pdh_ticket` では、`./ticket.sh close` が `pre_close_command` の段階で止まり、ベースで更新して merge すると閉じられました。初回合意の版の `scripts/` で同じ試験を回すと、止まることを確かめる試験は落ちました。
    2. GitHub issue 195 の4つの場面: 上の e2e の5件で確かめました。install.py で入れた製品の、start した枝です。
    3. 止めない4つの checkout: 次の4つで確かめました。
       - ベースで入れ替えて merge した枝と、HEAD がベースそのものの checkout: 試験で確かめた。
       - 製品の検査を足した・変えた・消した枝: 試験で確かめた。消した枝は、main にあった検査を消す形です。差分の読み手が空振りを指摘したので、この形に直しました。
       - PDH が入れたパスの外だけを変えた枝: e2e の基準の1件で確かめた。
       - この repo の通常のチケットの枝: このチケットの枝そのもので、新しい判定が止めないことを確かめた。
    4. 製品が足した検査を読み手に渡す: `test_product_check_reaches_full_fix_and_counterexample_readers` で確かめました。差分の全体・修正の差分・反例の読み手の資料に入ります。読み手が読んだあとに変えると、修正の差分を求めます。`.pdh-config.json` は今と同じに資料に入りません。
    5. 文書: 3つの文書の該当する段落を読みました。known-limits が挙げる見張りの試験は試験のファイルにあります。check-links も通りました。
    
    ## 全体試験
    
    `scripts/test-all.sh` は ba8a905 で通りました（unittest 304 件 OK、test-all: all checks passed）。1回目（bbd1c17）は既存の試験2件で落ちました。合意のあとに `pdh/scripts/report-prompt.txt` を書き換える試験で、新しい判定のとおりに止まったためです。この試験は、HEAD がベースのブランチそのものの checkout（止めない場面）で確かめる形に直しました。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手: `ticket.md` の `base_branch` をチケットの枝自身に書き換えると止まらない場面を出しました。AC の文には反しません。「ベースのブランチは `ticket.md` が指すもの」「HEAD がベースそのものなら止めない」のとおりの動きです。直す前の版でも止まらないので、直さずに known-limits に書き（下の4行目）、見張りの試験を置きました。
    - 差分の読み手:
      - 指摘1（製品の検査を消した枝の試験が空振り）: 直しました。
      - 指摘2（回答の空の `first-agreement` を先に commit する誤った順のとき、人の番より先にこの理由で止まる）: 止まる理由は本物で、AC に反しないので直していません。
      - 修正の差分の読み手は、前の指摘1が直り、新しい問題は無いと答えました。
    
    ## 未確認のことと懸念
    
    - この repo（配布元）のチケットに新しい判定が効くのは、閉じたあとに監督が main の `pdh/` を入れ替えてからです。
    - pm-194（GitHub issue 194。ready が `.ticket-config.yaml` の `pre_close_command` を見る）と、`scripts/pdh.py` の ready の周りで重なることがあります。今の候補版では、ready のベースとのぶつかりの確かめは通っています（main とのぶつかりは無い）。
    - 起票の候補（起票していません）: チケットの枝で、製品のルートの `ticket.sh` を書き換えて `pre_close_command` を飛ばすと、ready を通らずに閉じられます（前からある）。`.claude/settings.json`・`.codex/hooks.json` の hook の項目も、今回の範囲の外です。頻度: 観察した発生は無い。1回の損失: 承認していない版で閉じられる（Brief の許せない失敗）。ただし `ticket.sh` の変更は製品の変更として差分の読み手に渡る。いつ見直すか: GitHub issue 194 のチケットが閉じたとき。
    
    ## known-limits の行について
    
    下に自動で付く節のうち、次の4行が今回の合意で受け入れを聞くことにした行です。
    - 1行目: チケットの枝で更新すると止まる。AC5 の書き換え。
    - 2行目: 検査そのものを外す書き換えには効かない。
    - 3行目: 手元のベースが古いまま `origin` を merge すると止まる。
    - 4行目: `base_branch` をチケット自身の枝にすると止まらない。反例の読み手が見つけた。
    
    5行目（`.pdh-config.json`）は、前からある行です。見張りの試験の名前が変わっただけで、中身は変わっていません。
    
    ## 返し方
    
    - `Q2=1`: 候補版 `8df8a73e4812287cae604b41d8f553bca17ff460` で閉じてよい。上の known-limits の4行の受け入れも含みます。承認を記録し、監督から close の番を受けて閉じます。
    - `Q2=2`: 差し戻す。理由を添えてください。直すステップに戻ります。
    - そのほか、自由に書いてください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - チケットの枝で PDH が入れたパスを変更して commit すると、初回合意のあとに `status`・`next`・`ready` が止まる / その枝では証拠や全体試験を取り直しても完了に進めない / ベースのブランチで PDH を更新し、チケットの枝に `git merge` で取り込めばこの理由では止まらない / ベースから取り込んだ更新で止まったら比較元を確認する / `scripts/pdh.py` の `BaseComparison.installation_changes` / 見張り: `tests/gate/test_pdh_status.py` の `test_pdh_updated_under_a_ticket_agreed_before_the_answer_field_stops` と `test_base_update_is_allowed_on_base_and_after_merge_resolved_to_base`
    - 検査を回すのはチケットの枝の `pdh/scripts/pdh.py`。枝の上でこの検査そのものを外す書き換えは止めない。12/10 の合意で、受け入れは完了の承認で依頼者に聞く（GitHub issue 195） / 検査を外した版が完了承認に回ることがある / 完了を承認する前に、ベースと分かれた所から候補版までの PDH の差分を確認する / 実際に検査を外した版が完了承認に回ったら見直す / `scripts/pdh.py` / 見張り: 試験なし
    - 手元のベースのブランチが古いまま `origin/<ベース>` を merge すると、取り込んだ PDH の更新を枝の変更と数えて止まる。12/10 の合意で、受け入れは完了の承認で依頼者に聞く（GitHub issue 195） / ベース由来の更新で `status`・`next`・`ready` が止まる / 手元のベースのブランチを更新し、再実行する / 手元のベースを更新できない運用で止まることが報告されたら見直す / `scripts/pdh.py` の `BaseComparison` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_merging_remote_pdh_update_with_stale_local_base_stops`
    - `ticket.md` の `base_branch` をチケットの枝自身に書き換えると、その枝がベースになる。12/10 に反例の読み手が見つけた。受け入れは完了の承認で依頼者に聞く（GitHub issue 195） / PDH が入れたパスを変えても `status`・`next`・`ready` はこの変更を理由に止まらない。`ticket.md` は記録の比較から外れるため、書き換えても証拠や全体試験は古くならない / 完了を承認する前に `ticket.md` の `base_branch` の変更と、本来のベースと分かれた所から候補版までの PDH の差分を見る。`./ticket.sh close` は、元の checkout をチケットの枝に切り替えるよう求めて止まる（反例の読み手が `close --dry-run` で確認） / この形で止まらずに完了の承認に回った例が1件でも出たら、ベースのブランチを初回合意の版の `ticket.md` から読む形を検討する / `scripts/pdh.py` の `close_base_branch`・`BaseComparison`・`exclusions` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_branch_as_its_own_base_allows_installed_changes`
    - チケットの途中で `.pdh-config.json` を変えて commit すると、`status` と `next` は AC ごとの証拠、反例、差分レビューの順に記録の取り直しを求める（ステップの判定と読み手の差分では数えない） / worker の engine を変えただけで、差分レビュー・証拠・全体試験が取り直しになる / `.pdh-config.json` は初回合意の前に commit する。途中で要るときは、AC ごとの証拠を取る前に変える / 途中の変更で取り直しが重いという報告が出たら、gate でも数えない扱いを決める / `scripts/pdh.py` / 見張り: `tests/gate/test_pdh_status.py` の `test_engine_config_change_still_requires_fresh_evidence`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `8df8a73e4812287cae604b41d8f553bca17ff460`。初回合意の版 `f2ffbc7d2d10ca7e9c134f3bd4a6479693dd49d6`。
    - 全体試験を通した版（`suite-pass`）`ba8a9051be185f9aee7484c38ff81c077eae1e62`。その版から候補版までに変わったファイルは `tickets/261209-150311-ticket-branch-edits-pdh-copy/evidence.md`、`tickets/261209-150311-ticket-branch-edits-pdh-copy/progress.md`、`tickets/261209-150311-ticket-branch-edits-pdh-copy/suite-pass`、`tickets/261209-150311-ticket-branch-edits-pdh-copy/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-10T02:32:54Z@97cc750753136b5b41865044c07630b2b95a019e | Q2. pdh（GitHub issue 195）: チケットの枝で PDH が入れたファイルを変えたら status・next・ready が止まる変更を、候補版 8df8a73 で閉じてよいか決めてください
    Q2=1（会話の Q721=1。依頼者が 12/10 に会話で答えた。原文:「閉じて良い」）。候補版 8df8a73e4812287cae604b41d8f553bca17ff460 を承認する。known-limits に足した4行（枝で更新すると止まる／検査そのものを外す書き換えには効かない／手元のベースが古いまま origin を merge すると止まる／base_branch をチケット自身の枝にすると止まらない）も受け入れる

