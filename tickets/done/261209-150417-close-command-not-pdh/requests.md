## Q1 open | human | 2026-12-09T15:17:37Z#human-agreement | PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないと close が PDH の検査を通らずに閉じる件について、完了条件（AC）に合意し、閉じたあとの検査を入れるかを選んでください。
    PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないと close が PDH の検査を通らずに閉じる件について、完了条件（AC）に合意し、閉じたあとの検査を入れるかを選んでください。
    
    ## 何が起きているか（背景）
    
    - PDH の close の前の検査（`ready`）は、ticket.sh の設定 `.ticket-config.yaml` の `pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` の1行だけで呼ばれます。ticket.sh は、`./ticket.sh close` を打った所（worktree を使う製品ではチケットの worktree）の設定を読みます。
    - PM が使い捨ての製品の repo（main 8278b41 の `install.py` で PDH を入れたもの）で再現しました。チケットの枝の commit で、この行を消した場合、`"true"` にした場合、`"bash pdh/scripts/pdh-ticket-ready.sh || true"` にした場合のどれも、`./ticket.sh close` は squash merge し、変更が main に入りました。行を変えない場合は、close は ready で止まりました。
    - 行を消して閉じると、squash で main の設定からも行が消えます。そのあと始めたチケットにも行が無く、あとのチケットも同じように ready を通らずに閉じます。
    - `pdh.py status`・`next` は設定を読みません。設定を変えた版で証拠・読み手・全体試験の記録を取り直すと、完了の承認と close の番を返します。
    - あとのチケットの全体試験の前に回る検査（`checks/closed-with-acceptance.sh`）は、閉じたチケットに `suite-pass` があるかだけを見ます。使い捨ての repo で、ready を通らずに閉じたチケットに `suite-pass` を足すと、何も出さずに通りました。
    - 決まりで変えられないもの: `ticket.sh` は上流のものを改変しません（AGENTS.md）。そのため、設定を変えたまま `./ticket.sh close` を直接打つと、close そのものは止められません。PDH にできるのは、close の前に status・next・ready で止めることと、閉じたあとに見つけて知らせることです。
    
    ## 依頼者がすでに決めたこと（出典）
    
    - 12/09 の会話の Q693=1: Brief の許せない失敗に触れる4件を並行して始める（このチケットを始めると決めた答え）。直し方はまだ決めていません。
    - AGENTS.md の決まり（12/09 に足したもの）:「PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、製品のファイル（`scripts/test-all.sh`、`.ticket-config.yaml` など）や製品の人に頼らない」。
    - AGENTS.md の決まり: `ticket.sh` は上流のものを改変しない。依頼者の決まり:「coding botは触らなくていい」（`github-bot/` は変えない）。
    
    GitHub issue 194 の本文（監督が書いたもので、依頼者の言葉ではありません）は、「本来は、ready を通っていないチケットは閉じられないか、少なくとも閉じる前に止まるはず」と書いています。
    
    ## PM が解釈して足した部分
    
    - 閉じる前の検査は `ready` に置きます。status・next は ready を通して、`PDH-check-readiness` の番で知らせます。ready が通らないと完了の承認と close の番は返らないので、PDH の手順どおりに進む PM は閉じられません。
    - 「PDH の1行」の決め方は、ticket.sh の設定の読み方に合わせて止まる側に倒しました。ticket.sh は字下げした行（たとえば `github_bot:` の下の `pre_close_command:`）も同じ鍵として読み、先にあればそちらを使います。そのため、`pre_close_command:` で始まる行が1つだけで行頭から始まる形に限ります。
    - ベースのブランチの設定は ready で調べません。ticket.sh の close が読むのはチケットの checkout の設定だけで、ベースだけが壊れていても、このチケットの close は ready を通ります。ベースが壊れたあとに始めたチケットは、1つ目の AC が止めます。
    - 閉じたあとの出口は、`./ticket.sh reopen` ではなく、依頼者の答えを記録する行（`closed-without-ready`）にします。PM が試したところ、reopen はベースのブランチでは断り、squash で閉じたチケットを戻せませんでした。
    
    ## 完了条件（AC。scope.md の全文）
    
    1. チケットの枝を checkout した所（worktree を使う製品ではチケットの worktree）で `pdh.py ready` を実行したとき、そのルートの設定ファイル（`.ticket-config.yaml`、無ければ `.ticket-config.yml`）の `pre_close_command` が PDH の1行でなければ、ready は 0 でない終了コードで終わり、標準エラーの最後の行に、設定ファイルの名前と、このままでは `./ticket.sh close` が PDH の検査を通らないことと、PDH の1行（`pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"`）に戻して commit することを出す。PDH の1行とは、行頭の空白を除くと `pre_close_command:` で始まる行がファイルにちょうど1つあり、その行が行頭から始まり、行末の空白と CR を除くと `pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"`、`pre_close_command: 'bash pdh/scripts/pdh-ticket-ready.sh'`、`pre_close_command: bash pdh/scripts/pdh-ticket-ready.sh` のどれかと同じであること。設定ファイルが無いときと、PDH の1行のときは、ready は今と同じに動く
    2. GitHub issue 194 の場面: チケットの枝の commit で `.ticket-config.yaml` の `pre_close_command` の行を消した場合、`pre_close_command: "true"` に書き換えた場合、`pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh || true"` に書き換えた場合のどれも、その版で AC ごとの証拠・反例・差分レビューの行と `suite-pass` を取り直しても、`pdh.py status` と `pdh.py next` は `PDH-check-readiness` の番を返し、その `missing:` に設定ファイルの名前と close が PDH の検査を通らないことを出し、完了の承認と close の番を返さない
    3. 新しく置く `pdh/checks/closed-through-ready.sh` は、`tickets/done/` の下の `-CANCELED-` の付かないチケットごとに、close の commit（HEAD から `git log --diff-filter=A -1 -- tickets/done/<名前>/ticket.md` が返す commit。merge の commit は数えない）の木に `pdh/checks/closed-through-ready.sh` と設定ファイル（`.ticket-config.yaml`、無ければ `.ticket-config.yml`）があって、その設定ファイルの `pre_close_command` が PDH の1行（1つ目の AC の決め方）でなく、HEAD の `tickets/done/<名前>/progress.md` に `closed-without-ready` の行（印を `closed-without-ready`、2つ目の欄を人の明示回答にした、progress.md のほかの記録と同じ形の行で、回答の欄が空でないもの）が無ければ、標準エラーに、そのチケットの名前と、close のときの設定が PDH の検査を呼ばなかったことと、依頼者に知らせて閉じた変更をどうするかの答えを `closed-without-ready` の行でベースのブランチの `tickets/done/<名前>/progress.md` に書いて commit し、作業中のチケットの枝には `git merge <ベースのブランチ>` で取り込むことを出し、0 でない終了コードで終わる。全体試験を起こす前の `pdh.py next` と close の `ready` はこの検査を回し、`pdh.py status` は回さない
    4. GitHub issue 194 の場面の続き: `suite-pass` を commit したチケットを、チケットの枝で `pre_close_command` の行を消すか `pre_close_command: "true"` に書き換えて `./ticket.sh close` で閉じたあと、ベースのブランチで設定を PDH の1行に戻して commit してから始めた別のチケットで、全体試験を起こす前の `pdh.py next` は全体試験を起こさず、閉じたチケットの名前と close のときの設定が PDH の検査を呼ばなかったことを出力に出し、そのチケットの `./ticket.sh close` も閉じたチケットの名前を出して止まる。ベースのブランチで閉じたチケットの `progress.md` に `closed-without-ready` の行を commit し、別のチケットの枝に `git merge` で取り込むと、`next` と close はこの検査では止まらない
    5. `INSTALL.md` の「導入後の配置」の `.ticket-config.yaml` の行に、`pre_close_command` は PDH の1行のまま置くことと、変えると `ready`（close の前に `status`・`next` が回すものと、close が回すもの）が止まることと、変えたまま閉じたチケットは、依頼者の答えを `closed-without-ready` の行に書くまで、あとのチケットの全体試験の前の `next` と close が報告して止まることを書く
    
    誰が何をできるようになるか: 完了を判断する人は、PDH の手順どおりに進んだチケットなら、設定が変えられていても、ready を通らない版で完了の承認を求められることがなくなります。設定を変えたまま直接閉じられたチケットがあれば、次のチケットの全体試験の前か close で名前を知らされ、閉じた変更をどうするかを決められます（3・4つ目の AC。下の選択で 2 を選ぶと外れます）。導入・更新する人は、INSTALL.md でこの1行を変えてはいけないことを知れます。
    
    ## 決めてほしいこと: 閉じたあとの検査（3・4つ目の AC）を入れるか
    
    ticket.sh を変えないかぎり、設定を変えたまま `./ticket.sh close` を直接打つ close は止められません。これは Brief の許せない失敗「承認していない版で閉じられる」に触れる制約なので、どう受け入れるかを選んでください。
    
    - Q1=1 (推奨) AC 1〜5 で合意する。閉じる前は ready で止め、閉じたあとは次のチケットの全体試験の前の `next` と close が報告して、依頼者の答えを記録するまで止まる。
      - 得るもの: 直接閉じられても、次のチケットまでに必ず気づき、閉じた変更の扱いを依頼者が決めます。issue の「気づくまで、そのあとのチケットもその版の上で進む」損失が、次のチケットまでに縮まります。設定をすぐ戻されても見つかります。
      - 失うもの: 検査1本と記録の印1つ（`closed-without-ready`）が増え、保守が要ります。報告が出ると、答えを記録するまで、その製品のすべてのチケットの全体試験と close が止まります。ベースのブランチで直接設定を壊したあとに閉じたチケットは、ready を通っていても報告されます（答えを書けば抜けます）。
      - 合意のあと `docs/known-limits.md` に書く1行（受け入れは完了の承認で聞き直します）:「設定（`.ticket-config.yaml`）の `pre_close_command` を PDH の1行から変えたまま `./ticket.sh close` を直接打つと、close は ready を通らずに squash する（ticket.sh を改変しないため） / 承認していない版が main に入る。あとのチケットの全体試験の前の `next` と close が `closed-through-ready.sh` で報告し、依頼者の答えを `closed-without-ready` の行に書くまで止まる。ベースのブランチで直接設定を壊したあとに閉じたチケットは、ready を通っていても報告される / `status` が close の番を返したときだけ close を打つ / そうして閉じたチケットが1件報告されたら、close そのものを止める形（agent の hook など）を検討する / `scripts/pdh.py` の `ready`、`checks/closed-through-ready.sh` / 見張り: 4つ目の AC の試験」
      - 推奨の理由: Brief の許せない失敗「承認していない版で閉じられる」が起きたとき、依頼者が知らないまま次の作業が進むのを防ぐためです。12/09 に足した AGENTS.md の決まり（確かめは PDH のコードで持ち、製品の人に頼らない）にも、2 より沿います。2 では、直接閉じないことを製品の人と agent に頼ります。
    - Q1=2 閉じる前の検査だけにする（AC 1・2 と、5 から閉じたあとの部分を外したもの。3・4 を外す）。
      - 得るもの: コードが少なく、`ready` の検査だけで済みます。新しい記録の印は増えません。
      - 失うもの: 設定を変えて直接閉じたチケットは、PDH はあとから報告しません。設定が main に残っているあいだは、あとのチケットの ready が設定の誤りで止まりますが、どのチケットが検査を通らずに閉じたかは出ません。設定を戻されたら、誰も気づきません。
      - 合意のあと `docs/known-limits.md` に書く1行:「設定の `pre_close_command` を変えたまま `./ticket.sh close` を直接打つと、close は ready を通らずに squash し、PDH はあとから報告しない / 承認していない版が main に入り、依頼者が気づかないことがある / `status` が close の番を返したときだけ close を打つ / そうして閉じたチケットが1件報告されたら、閉じたあとの検査を足す / `scripts/pdh.py` の `ready` / 見張り: 試験なし」
    - Q1=3 ほかの形（自由に書いてください）。
    
    返事は `Q1=1` のように番号で返してください。AC の文の直しも、番号と一緒に書けば受け付けます。合意を受けたら、その commit を初回合意として記録し、チケットを start して実装に入ります。
    
    ## 今回やらないこと
    
    - `ticket.sh`（`integration/ticket.sh`）と `github-bot/` は変えません。
    - 設定の誤りを、`PDH-check-readiness` より前のステップで知らせることはしません（close の番は ready が通らないと返らないので、閉じる前に止めるのに要りません）。
    - 閉じたチケットの証拠・読み手・承認の記録を、閉じたあとに検査し直すことはしません。閉じたあとの検査は、close のときの設定が PDH の検査を呼んだかだけを見ます（squash したあとでは、ready の比べ方が成り立たないため）。
    - `pdh/` の写しのスクリプト（`pdh-ticket-ready.sh` など）を書き換える場合は扱いません（GitHub issue 195 のチケットが扱います）。製品の `ticket.sh` を書き換えて `pre_close_command` を呼ばなくする場合も扱いません（下の起票の候補）。
    
    ## 確かめられなかった前提
    
    - ベースのブランチで足した `closed-without-ready` の行を作業中のチケットの枝に `git merge` で取り込んでも、証拠が古くならないこと。ready はベースから取り込んだ履歴を外して比べる（`scripts/pdh.py` の `BaseComparison`）ので、そうなる見込みです。実装で確かめます。
    - GitHub の bot（Actions）での動き。PR を merge の commit で入れたときは PR の枝の close の commit を、squash で入れたときは squash の commit を見る、とコードと git の既定の動きから見込んでいます。動かしてはいません。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘（8件）は、2つ目の AC の場面を「記録を取り直しても」に書き直す、ベースの設定を調べない、検査のファイルの名前と close の commit の決め方を AC に書く、出口を `closed-without-ready` の行にする、worktree を使わない製品も含める、で扱いました。`.ticket-config.yml` だけの製品で installer が出す設定は、installer が更新のたびに PDH の1行に置き換えるので、AC に足していません。
    - 案を並べる比べ（`next --alternatives`）はしていません。DB のスキーマも、サブコマンド・引数・記録の形も変えません（閉じたあとの検査を入れる場合は、記録の印 `closed-without-ready` が1つ増えます）。
    - 既存の試験のうち、PDH の1行の無い設定ファイルで ready を回すもの（`tests/gate/test_pdh_status.py` の 10 か所ほど）は、設定に PDH の1行を足します。
    
    ## 起票の候補（直す前の版からあるバグ。このチケットでは直しません）
    
    - `checks/closed-with-acceptance.sh` は、`suite-pass` の無い閉じたチケットに「`./ticket.sh reopen <名前>` で戻し…」と出しますが、ticket.sh の reopen はベースのブランチでは断ります（squash で閉じたチケットも、ベースのブランチで `close --no-merge` で閉じたチケットも、PM が試して断られました）。案内どおりに直せません。
    - 製品の `ticket.sh` を書き換えて `pre_close_command` を呼ばなくした場合も、close は ready を通りません。`pdh-update` は写しに戻しますが、それまでは PDH は気づきません。

## Q1 closed | human | 2026-12-09T16:15:07Z@7f9cf4b7a97796ef44bc79386c5e4d0145c3cec8 | PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないと close が PDH の検査を通らずに閉じる件について、完了条件（AC）に合意し、閉じたあとの検査を入れるかを選んでください。
    Q1=2（会話の Q710=1。監督が会話に出した番号の並びは記録と逆だった）。依頼者の答え（12/10 の会話。原文:「推奨でいいよ。進めて」）。閉じる前の検査だけにする: AC 1・2 と、5 から閉じたあとの部分を外したもので合意。閉じたあとの検査（closed-through-ready.sh、closed-without-ready の行、AC 3・4）は入れない。close そのものは止められないことの known-limits の行は合意のあとに書き、受け入れは完了の承認で聞く

## Q2 open | human | 2026-12-09T18:05:00Z#approval | PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないときに、PDH が close の前に止まるようにした直しについて、候補版 e61c69aa332feb673e0d4e491d8546a20d4427ad を閉じてよいかを決めてください。
    PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないときに、PDH が close の前に止まるようにした直しについて、候補版 e61c69aa332feb673e0d4e491d8546a20d4427ad を閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品で、チケットの worktree（worktree を使わない製品ではチケットの枝を checkout した所）で作業する PM と、完了を判断する依頼者です。
    
    - 前は、`.ticket-config.yaml` の `pre_close_command` の行を消すか、`"true"` や `"bash pdh/scripts/pdh-ticket-ready.sh || true"` に書き換えると、その版で記録を取り直せば、`pdh.py status`・`next` が完了の承認と close の番を返していました。`./ticket.sh close` は PDH の検査（`ready`）を通らずに squash merge しました（PM が使い捨ての製品の repo で3つとも再現しました）。
    - 今は `pdh.py ready` が、チケットの checkout の設定ファイル（`.ticket-config.yaml`、無ければ `.ticket-config.yml`）を調べます。`pre_close_command` が PDH の1行でなければ、0 でない終了コードで止まり、最後の行に次のように出します: `pdh: .ticket-config.yaml: このままでは ./ticket.sh close が PDH の検査を通りません。`pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` の1行に戻して commit してください。`
    - `status`・`next` は、この理由を `PDH-check-readiness` の番の `missing:` に出し、完了の承認と close の番を返しません。AC の証拠の一部を後回し（`deferred:`）にしているときも、費用のかかる確認より先に設定の誤りを出します（反例の読み手の指摘で直しました）。
    - 「PDH の1行」の決め方は、ticket.sh の設定の読み方に合わせて止まる側に倒しています。`pre_close_command:` で始まる行がちょうど1つで、行頭から始まり、値が `bash pdh/scripts/pdh-ticket-ready.sh`（二重・一重の引用符、引用符なしのどれか）の形だけを通します。字下げした同じ鍵がある形、同じ鍵が2つある形、値の後ろにコメントがある形は止めます。
    - 設定が PDH の1行のときと、設定ファイルが無いとき（ticket.sh はこのとき close を始めません）は、前と同じに動きます。
    - INSTALL.md の「導入後の配置」の `.ticket-config.yaml` の行に、この1行を変えないことと、変えると `ready` が止まることを書きました。
    
    利用者が確かめる方法:
    - PDH を入れた製品のチケットの worktree で、`.ticket-config.yaml` の `pre_close_command` を `"true"` にして commit し、`python3 pdh/scripts/pdh.py ready tickets/<名前> <初回合意の SHA>` を打ちます。最後の行に上の文が出て、終了コードが 1 なら成功です。PDH の1行に戻して commit すると、この理由では止まりません。
    - 試験で見るなら、候補版の worktree で `bash tickets/261209-150417-close-command-not-pdh/tests/gate-junit.sh <出力先の xml>` を打ちます（約3分。AC の試験5本が PASS）。
    
    ## AC ごとの確かめ（どれも候補版の系列で確かめた。証拠の版は 9db686e、試験の版は e61c69a と同じ製品）
    
    1. `ready` の判定: `tests/gate/test_pdh_status.py` の `test_ready_requires_a_single_top_level_pdh_pre_close_command` で確かめました。止まる形9つは exit 1 で、最後の行に設定ファイルの名前・理由・PDH の1行が出ます。通る形6つと、設定ファイルが無いときは exit 0 です。直す前の版の scripts では、この試験は落ちます。候補版の `install.py` で入れた使い捨ての製品でも、`"true"` の場合と行を消した場合に、同じ最後の行が出ることを確かめました。
    2. issue 194 の場面: `test_changed_pre_close_command_blocks_status_and_next_before_approval` で確かめました。3つの書き換えごとに記録を取り直しても、status と next は `PDH-check-readiness` を返し、`missing:` に `.ticket-config.yaml` と理由が出ます。後回しの証拠があるときは、`test_invalid_pre_close_command_is_reported_before_deferred_evidence` で確かめました。どちらも、直す前の版の scripts では落ちます。標準の設定で承認のあと `./ticket.sh close` が ready を回して閉じることは、`test_pdh_ticket` の `test_ticket_worktree_restore_and_normal_close` で、前と後のどちらでも通りました。
    3. INSTALL.md: 行を読んで確かめました。`tools/check-links.py` も通ります。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手 review-1: 後回し（`deferred:`）の証拠があると、`missing:` が後回しの証拠だけを挙げ、設定の誤りを出さないことを挙げました。2つ目の AC を満たしていないと読み、needs-fix にしました。implement-2 で直し、同じ場面の試験を足しました（直したあとの判定は ok）。
    - 差分の読み手 review-2（差分の全体）と review-3（修正の差分）: 指摘はありませんでした。
    
    ## 全体試験
    
    `suite-pass` は cca5227dada6bc05f787bf5c505ee8d39d8d85ca です（`test-all: all checks passed`）。そのあとの commit は、このチケットの記録だけです。`ready` は、ベースのブランチ（main）とのぶつかりを報告していません。
    
    ## 未確認のことと懸念
    
    - GitHub の bot（Actions）の上では動かしていません。ready の検査は bot でも同じ所を通ると、コードから見込んでいます。
    - 設定を変えたまま、`status` を見ずに `./ticket.sh close` を直接打つ close そのものは、止められません（ticket.sh を改変しないため）。12/10 の合意（会話の Q710=1）で、閉じたあとの検査は入れないと決めました。そのため、下の known-limits の1行を足しました。
    
    ## 起票の候補（直す前の版からあるバグ。このチケットでは直していません）
    
    1. `checks/closed-with-acceptance.sh` は、`suite-pass` の無い閉じたチケットに「`./ticket.sh reopen <名前>` で戻し…」と出します。しかし ticket.sh の reopen はベースのブランチでは断るので、案内どおりに直せません（PM が使い捨ての repo で確かめました）。
       - 頻度: ベースのブランチで閉じたときだけで、まれです。
       - 1回の損失: 報告が出ると、その製品のすべてのチケットの全体試験と close が止まり、出口がありません。
       - 見直す時期の案: このチケットを閉じたあと。
    2. 製品の `ticket.sh` を書き換えて `pre_close_command` を呼ばなくした場合も、close は ready を通りません。`pdh-update` で写しに戻るまで、PDH は気づきません。
       - 頻度: 観察した発生はありません（ticket.sh を直す人がいるときだけ）。
       - 1回の損失: issue 194 と同じで、承認していない版が main に入ります。
       - 見直す時期の案: このチケットを閉じたあと。
    
    ## 決めてほしいこと
    
    - Q2=1 候補版 e61c69aa332feb673e0d4e491d8546a20d4427ad を閉じてよい。下の known-limits の1行も受け入れる。
    - Q2=2 差し戻す（理由を書いてください。直す所に戻ります）。
    
    返事は `Q2=1` のように番号で返してください。1 なら承認を記録し、監督が渡す close の番で `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 設定（`.ticket-config.yaml`）の `pre_close_command` を PDH の1行から変えたまま `./ticket.sh close` を直接打つと、close は ready を通らずに squash し、PDH はあとから報告しない（ticket.sh を改変しないため。12/10 の合意で、閉じたあとの検査は入れないと決めた。GitHub issue 194） / 承認していない版が main に入り、依頼者が気づかないことがある。設定が main に残っているあいだは、あとのチケットの ready が設定の誤りで止まる / `status` が close の番を返したときだけ close を打つ / そうして閉じたチケットが1件報告されたら、閉じたあとの検査を足す / `scripts/pdh.py` の `ready` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e61c69aa332feb673e0d4e491d8546a20d4427ad`。初回合意の版 `a48e61463fd905f7e8a96ef542a60bbd219e0cff`。
    - 全体試験を通した版（`suite-pass`）`cca5227dada6bc05f787bf5c505ee8d39d8d85ca`。その版から候補版までに変わったファイルは `tickets/261209-150417-close-command-not-pdh/evidence.md`、`tickets/261209-150417-close-command-not-pdh/progress.md`、`tickets/261209-150417-close-command-not-pdh/suite-pass`、`tickets/261209-150417-close-command-not-pdh/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-10T02:32:45Z@dca40ea05de22aaa684d83b4374e69844a7258ab | PDH（GitHub issue 194）: 製品の `.ticket-config.yaml` の `pre_close_command` が PDH の1行でないときに、PDH が close の前に止まるようにした直しについて、候補版 e61c69aa332feb673e0d4e491d8546a20d4427ad を閉じてよいかを決めてください。
    Q2=1（会話の Q711=1。依頼者の原文:「閉じて良い」。会話で出した4つの問い Q701・Q711・Q721・Q731 への答え）。依頼者の答え。候補版 e61c69aa332feb673e0d4e491d8546a20d4427ad を承認する。known-limits に足した1行（設定を変えたまま ./ticket.sh close を直接打つと ready を通らず、あとから報告しない）も受け入れる。

