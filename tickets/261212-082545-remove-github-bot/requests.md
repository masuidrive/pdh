## Q1 open | human | 2026-12-12T08:36:47Z#human-agreement | Q1. PDH の配布元（masuidrive/pdh）の「GitHub coding-bot 固有の部分を削る」チケット（261212-082545-remove-github-bot）の完了条件に合意するかを決めてください。合意すると実装に進みます。
    Q1. PDH の配布元（masuidrive/pdh）の「GitHub coding-bot 固有の部分を削る」チケット（261212-082545-remove-github-bot）の完了条件に合意するかを決めてください。合意すると実装に進みます。
    
    ## このチケットが終わると、誰が何をできるようになるか
    
    - **PDH を入れる人・更新する人:** 更新すると、製品の `pdh/` から bot の原本（`pdh/github-bot/`、bot 用の tools と試験）が消えます。製品の `.github/`、`.ticket-config.yaml` の `github_bot` の節、Brief、進行中のチケットは変わりません。
    - **人のいない環境で PM を動かす人（外の bot の runner など）:** 特定の bot を前提にしない説明（非対話の起動、`PDH_STOP_HOOK=off`、worker の終了を待つこと、timeout の取り方）を読んで動かせます。
    - **完了を決める人:** 承認の記録は、人が承認した版の SHA だけになります。`pr-merge` を版を照らさずに通す特例は無くなります。
    - **PDH の文書を読む人と agent:** «agent» は PDH の中の PM・worker・読み手を指し、外の bot とその bot が渡す返事は人の側の入力だと分かります。
    
    ## 依頼者が決めたこと（出典: 2026-12-12 の会話の依頼の原文）
    
    - `github-bot/` を丸ごと消し、bot 用の tools と試験（`check-github-bot.sh`・`smoke-github-bot.sh`・`test-bot-attachments.sh`・`tests/scripts/coding_bot_*`・`pdh_hooks_*`・ほかの試験の bot の場面）を消す
    - `pdh_status.py` の `APPROVAL_BY_MERGE` と `pr-merge` の PR の本文の案内、`scripts/README.md` の `pr-merge` の例外を消す
    - `README.md`・`INSTALL.md`・`AGENTS.md`・`scripts/README.md`・`docs/known-limits.md` から bot の記述を消す
    - 文書の «agent» は PDH の中の PM（と worker・読み手）を指し、外の bot とその返事は人の側の入力だと明記する
    - `.ticket-config.yaml` の `github_bot` の節には PDH の文書から触れない。`pdh-hooks.sh` の gate に当たる確かめを PDH に残す必要は無い
    - 消す前に、`.github/coding-bot/` を使う製品が残っていないかを確かめる（残っていれば、その製品が先に移る）
    
    ## PM が解釈して足したこと・決まりで選んだこと
    
    1. **人のいない環境の一般の説明は残します**（依頼の 4 で「残すかを決める」とあった所）。PDH の Brief の外部制約「会話でも GitHub の bot でも動く」は、外の bot が PDH を動かす今も成り立つためです。同じ理由で、Brief は変えません
    2. **close は今のまま、承認の行を読みません。** 会話を引き継がない読み手が試して分かったことです。今の `./ticket.sh close` の検査は承認の行を読まず、`pr-merge` を版を照らさずに通しているのは `pdh.py status` だけでした。close に承認の検査を足すと全チケットの閉じ方が変わるので、範囲に入れていません
    3. **`INSTALL.md` の移行の案内を足しました。** 前の版の bot を写したまま更新した製品では、bot が `pr-merge` と書き続けて status が止まります（読み手の指摘）。その製品が何をすればよいかを書きます。旧い名前を書かないと伝わらないので、この節だけは bot の名前の grep の例外にします
    4. **«agent» の定義に帰結を書きます。** 外の bot が依頼者の返事として渡したものは、人の返事として記録してよいとします。PM・worker・読み手が自分で出した答えは、人の返事として書きません。定義だけでは何が変わるかを判断できない、という読み手の指摘によるものです
    5. **「確かめていない」の記録は残します。** `docs/known-limits.md` の「GitHub の coding-bot の run で流れを通していない」という行は、bot を名指ししない形（人のいない環境で通していない）に書き換えて残します
    6. **配布元の試験から `pr-merge` の場面を外します。** 特例が無くなれば `pr-merge` は SHA でない値の 1 つで、その判定は今の試験が持っています。特例が消えたことは、チケットの `tests/` で確かめます
    7. 別の進め方を出す worker は 3 案を返しました。「製品ごとに外の bot へ先に移し、その後に配布から削る」案を採ります（依頼の移行の注意と同じ）
    
    ## 起票のときに調べたこと（移行の注意への答え）
    
    - `.github/workflows/coding-bot.yml` が残っているのは、bot の動作確認用の masuidrive/pdh-ghbot-smoke（最後の run は 2026-09-28）と bloom-and-co/llmhub-bot-sandbox（最後に動いた run は 2026-10-19）だけで、どちらも製品ではありません。llmhub は 2026-12-09 に外の bot に移っています。hanger-cloudflare には PDH の bot の workflow がありません
    - **ただし、外の bot（megane-kun）は今も製品の `pdh/github-bot/pdh-hooks.sh` を読み、`pr-merge` の特例に頼っています。** これをやめる megane-kun のチケット 261211-060834 は合意待ちです。配布元の変更は、製品で pdh-update するまで製品には届きません。そのため、megane-kun の配備が済むまで、megane-kun を使う製品（llmhub）では pdh-update しない、という順番にします。llmhub の側には書き留めました
    
    ## 完了条件の全文（scope.md）
    
    ## 消すもの
    
    - 配布元に `github-bot/` のディレクトリが無く、`tools/check-github-bot.sh`・`tools/smoke-github-bot.sh`・`tools/test-bot-attachments.sh`・`tests/scripts/` の `coding_bot_` と `pdh_hooks_` で始まるファイルも無い。`bash scripts/test-all.sh` は消したファイルを呼ばずに最後まで通って `test-all: all checks passed` を出し、bot と関係の無い試験（`tests/scripts/spawn_worker_wait_test.sh` を含む）は今までどおり回る
    - 配布元の `tickets/`・この repo の `pdh/` の写し・`.pdh-install.lock` を除くファイルで、`git grep -n -i -E 'github-bot|coding-bot|coding_bot|github_bot|pdh-hooks|pr-merge|ROBOT[.]md'` が出すのは `INSTALL.md` の「既知の移行手順」の節の行だけになる。`tests/` の試験は、入れ子の設定や製品の既存の workflow の例に bot と関係の無い名前を使い、`pr-merge` を特別に扱う場面を持たない（この AC と次の AC は、チケットの `tests/` に置く試験で確かめる）。`README.md` の表に `github-bot/` の行が無く、`docs/known-limits.md` に GitHub の bot の run についての行が無い
    
    ## 検査の特例
    
    - `progress.md` の最後の `approval` の行の2つ目の欄が `pr-merge` のチケットで、`pdh.py status` は、ほかの SHA でない値と同じく `approval` の行の2つ目の欄が完全な commit SHA でないとして `waiting=agent` で止まり、行の形を直すよう返す（`note: 完了承認は pr-merge と記録されている` は出ない）。`pdh.py next` が完了承認の番に返す案内に、GitHub の bot と `pr-merge` の PR の本文の話が出ない。`scripts/README.md` の承認の行の表に `pr-merge` の例外が無い。`pdh.py relabel` は、旧い印の承認の行の2つ目の欄にある「PR の Merge で受ける」を書き換えない。`./ticket.sh close` が承認の行を読まないことは今のまま変えない
    
    ## 移行の案内
    
    - `INSTALL.md` の「既知の移行手順」に、この版から PDH は GitHub の bot を配らないこと、前の版から製品に写した `.github/` の bot は製品の持ち物として残り更新では変わらないこと、`approval` の行の2つ目の欄は `pr-merge` を受け付けず人が承認した版の完全な commit SHA を書くこと（`pr-merge` を書いた進行中のチケットは status が `waiting=agent` で止まり、SHA に直せば進むこと）が書かれる
    
    ## 人のいない環境と «agent» の意味
    
    - `scripts/README.md` と `INSTALL.md` に、人のいない環境で PM を動かす説明（非対話の起動の仕方、`PDH_STOP_HOOK=off` と Stop hook の振る舞い、要約のあとに出る文、worker の終了を待ってから run を終えること、job の timeout の取り方）が、特定の bot を名指ししない形で残る。Stop hook と compact hook の試験は判定を変えずに通る（コメントの言い換えだけはする）。`docs/known-limits.md` の「確かめていないこと」に、人のいない環境で非対話に起こした PM で `status`・`next`・`request` を使う流れを通していない、という行が bot を名指ししない形で残る
    - `skills/pdh/SKILL.md` と `README.md` に、PDH の文書の «agent» は PDH の中の PM と、PM が起こす worker・読み手を指すこと、外の bot と、外の bot が依頼者の代わりに返す返事は人の側の入力で PDH の agent ではないことが書かれ、その帰結として、PM は外の bot が依頼者の返事として渡したものを人の返事として `pdh.py request close` と合意・承認の行に書いてよく、PM・worker・読み手が自分で出した答えは人の返事として書かないことが書かれる
    
    ## 製品の更新
    
    - 今の main の PDH を入れ、`pdh/github-bot/` があり、製品の `.github/coding-bot/` と `.ticket-config.yaml` の `github_bot` の節を持つ使い捨ての製品の repo で、この版へ `install.py` で更新すると、`pdh/github-bot/` と、消した tools・試験の写しが製品の `pdh/` から消える。製品の `.github/`・`.ticket-config.yaml` の `github_bot` の節・`product-brief.md`・進行中のチケットはバイト単位で変わらず、2回目の更新の予定は空になる
    
    ## このチケットでやらないこと
    
    - `./ticket.sh close` に承認の行の検査を足すこと
    - 製品の `.github/coding-bot/`・`.ticket-config.yaml` の `github_bot` の節を変えること、pdh-ghbot-smoke と llmhub-bot-sandbox を片付けること
    - 外の bot に、gate と同じ確かめや進捗の一覧を持たせること（megane-kun のチケット 261211-060834 で行う）
    - この repo の `pdh/` の写しの入れ替え（close の後に、いつもの手順で行う）
    - 並行して開いているチケット 261211-002254（gate の試験を分けて回す）の範囲。どちらも `tools/test-all.sh` を触るので、後から閉じる方が取り込んで合わせます
    
    ## 確かめられなかった前提
    
    - 人のいない環境で、非対話に起こした PM が `status`・`next`・`request` の流れを最後まで通るかは、今も確かめていません（known-limits に残します）
    - 更新で製品の `pdh/github-bot/` が実際に消えるかは、コード（`install.py:489`）で読んだだけで、使い捨ての製品では実装の後に確かめます
    
    ## 費用と外への影響
    
    - 配布元の main に入ったあと、各製品が pdh-update するまで製品には届きません。外への送信や課金 API はありません
    - Brief は変えません
    
    ## 返し方
    
    - Q1=1: この完了条件で合意する。実装に進む
    - Q1=2: 直してほしい所がある。どこをどう直すか書いてください

## Q1 closed | human | 2026-12-12T09:33:23Z@16041fa363a83c6c12d9efd951bd63b454cc4be4 | Q1. PDH の配布元（masuidrive/pdh）の「GitHub coding-bot 固有の部分を削る」チケット（261212-082545-remove-github-bot）の完了条件に合意するかを決めてください。合意すると実装に進みます。
    Q1=1（依頼者の返事 2026-12-12: この完了条件で合意する。実装に進む）

