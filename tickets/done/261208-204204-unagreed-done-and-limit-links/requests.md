## Q1 open | human | 2026-12-08T20:55:14Z#human-agreement | PDH GitHub issue 178・179（合意していない done のチケットで後のチケットが止まる／承認の依頼に写す known-limits の行のリンクで check-links が落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 178・179（合意していない done のチケットで後のチケットが止まる／承認の依頼に写す known-limits の行のリンクで check-links が落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    12/09 に起きた2つの失敗を、1つのチケットで直します。
    
    - GitHub issue 178: 製品を変えずに終えたチケット（GitHub issue 101 のチケット。AC も合意の行も無い）を、start せずに main の上で `./ticket.sh close --no-merge` で done に入れたところ、そのあとに start したチケット（GitHub issue 171・114）で、`pdh.py next` が全体試験を起こさず、close もできなくなりました。`pdh/checks/closed-with-acceptance.sh` が、done のすべてのチケットに `suite-pass`（全体試験に通った記録）を求めるためです。検査の案内の `./ticket.sh reopen` は、main の上でもほかのチケットの worktree でも ticket.sh に断られ、案内どおりには直せませんでした（監督が 514bdfe で cancel の形に直しました）。
    - GitHub issue 179: 完了承認の依頼を `pdh.py request open` で開くと、合意のあとに known-limits に足した行がそのまま `tickets/<名前>/requests.md` に写されます。その行の相対リンク（`../INSTALL.md#stop-hook`）は `tickets/<名前>/` から見ると先が無く、`tools/check-links.py` と全体試験が落ちました（GitHub issue 114 のチケット。PM が known-limits の行からリンクを外して避けました）。
    
    今のコードで確かめたこと（main の使い捨ての clone で再現しました）:
    
    - start も合意もしていないチケットを main の上で `close --no-merge` すると、検査は exit 1 になり、そのあと start したチケットの worktree でも同じく落ちます。`./ticket.sh reopen` は、main では「Refusing to reopen on the base branch」、ほかのチケットの worktree では「Not on the ticket's branch」で断られます（ベースブランチに届いたチケットは戻さない、という上流の ticket.sh の設計です）。
    - `pdh.py ready` は、合意の行（`first-agreement`）が無いチケットを通しません。AC も合意も無いチケットには、`ready` が確かめるものがありません。今の main の done のチケット（取り消し以外の39件）は、どれも合意の行と `suite-pass` があります。
    - GitHub issue 114 のチケットで依頼を開いた commit（d98f887）で、check-links は `requests.md:132: link target does not exist: ../INSTALL.md#stop-hook` で落ちました。そのリンクを「Stop hook の導入手順（INSTALL.md#stop-hook）」の文字に書き換えると通り、チケットを `tickets/done/` に移したあとも通りました。相対リンクのまま `tickets/<名前>/` に合わせて直すと、close で1段深い `tickets/done/<名前>/` に移ったときに、また先が無くなります。
    
    このチケットが終わると、PDH を入れた製品で開発する人と、その人の agent や bot は、AC も合意も無いまま done に入ったチケットがあっても、新しいチケットの全体試験と close を止められずに進められます。合意したのに `suite-pass` が無い done のチケットは、今までどおり検査が止めます。完了承認の依頼の known-limits の節では、リンクの先を repo のルートからのパスで読め、PDH の repo では依頼を開いたあとも close のあとも check-links が通ります。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 12/09 の会話の Q469 の答え（原文）:「469=1」。その選択肢では、GitHub issue 178・179 を「1つのチケットにして、GitHub issue 170 と並行してすぐ直す」としています。直し方は決めていません。
    - 依頼者の決まり（原文）:「simpleにするのは行数とかの話じゃないよ」「coding botは触らなくていい」。監督が伝えた依頼者の決め方: ステップや読み手や検査を減らして、Brief の AC を守る力（性能）を落とさない。
    
    **issue の本文（監督が書いたもの。依頼者の言葉ではありません）**
    
    - GitHub issue 178: 案内にある `./ticket.sh reopen <名前>` は main の上では断られる。案内どおりには直せず、検査のスクリプトを読んで、done の記録を `-CANCELED-` の付いた名前に直す必要がある。コメント: 直すときは、案内の reopen が使えない場合の直し方とあわせて、どこでこの検査を回すかも見直す必要がある。
    - GitHub issue 179: 行の中の相対リンクの先が無くなり、check-links と全体試験が落ちる。close したあとは main でも落ちる。
    
    **完了条件（AC の全文）**
    
    - このチケットの版の PDH を入れた製品で、`tickets/done/` のチケットのうち、直す前の版（このチケットの初回合意の版）の `pdh/checks/closed-with-acceptance.sh` が `suite-pass` が無いと挙げるもので、HEAD の `scope.md` に `- ` で始まる行（AC の行）が無く、HEAD の `progress.md` に commit を挙げた `first-agreement` の行（`pdh.py agreement <チケット>` が `<チケット>⇥<commit>` を返す行）も無いもの（以下、AC も合意も無い done のチケット）を、`closed-with-acceptance.sh` は挙げない。そのため、`./ticket.sh start` をせず、AC の行も合意の行も無いチケットを base branch の上で `./ticket.sh close --no-merge <名前>` で `tickets/done/` に入れたあとに start したチケットの worktree で、`pdh.py next` は全体試験を起こす前の検査でそのチケットを理由に止まらずに全体試験を起こし、`./ticket.sh close` が呼ぶ `pdh.py ready` もそのチケットを理由に止まらない。
    - このチケットの版の PDH を入れた製品で、直す前の版の `closed-with-acceptance.sh` が `suite-pass` が無いと挙げる `tickets/done/` のチケットのうち、HEAD の `scope.md` に `- ` で始まる行があるものと、HEAD の `progress.md` に commit を挙げた `first-agreement` の行があるものは、今までどおり `closed-with-acceptance.sh` が挙げる（標準エラーにそのチケットのパスと `suite-pass` が無いことを出し、exit 1 で終わる）。
    - このチケットの版の PDH を入れた製品で、合意のあとに製品の known-limits の文書（`pdh/scripts/pdh-prose.txt` に載せた名前のうち `known-limits` を含むもの）に足した行に `[文字](先)` の形のリンクがあるとき、`pdh.py request open` が完了承認の依頼の本文（`requests.md` と出力の `<request>`）の `## 合意のあとに known-limits に足した行` の節に並べるその行では、そのリンクの `[文字](先)` を「文字（パス）」に置き換え、行のほかの部分（リンクの前の `!` を含む）はファイルにあるとおりにする。リンクの形は `tools/check-links.py` が調べるものと同じで、行の頭から数えて奇数番目のバッククォートとその次のバッククォートで囲んだ所（次が無いときは囲んだ所にしない）の外にあり、文字は `]` を含まず（空でもよい）、先は空白と `)` を含まず、英小文字で始まり英小文字・数字・`+`・`.`・`-` が続く語と `:`（`http:` のような scheme）でも `//` でも `/` でも始まらないもの。パスは、先の `#` の前の部分をその known-limits の文書のディレクトリから見た先として、`..` と `.` を畳んだ repo のルートからのパス（repo のルートより上を指すときは頭に `../` が残る）にし、`#` からの部分をそのまま付けたもの（先が `#` から始まるときは、その文書のパスに `#` からの部分を付けたもの）。完了承認の番の `pdh.py status` と `pdh.py next` の `needs:` に出る同じ節も、同じ中身にする。
    - pdh の repo で、前の条件の形のリンクを持つ行を合意のあとに `docs/known-limits.md` に足したチケットで、完了承認の依頼を `pdh.py request open` で開いたあとも、`python3 tools/check-links.py` はその依頼の記録（`tickets/<名前>/requests.md`）の `## 合意のあとに known-limits に足した行` の節の行を挙げず、`./ticket.sh close` で記録が `tickets/done/<名前>/requests.md` に移ったあとも挙げない。
    
    **PM が解釈して足したこと**
    
    - GitHub issue 178 は、「そもそも後のチケットが止まらない」形にしました。検査が `suite-pass` を求めるのをやめるのは、AC の行も合意の行も無い done のチケットだけです。そうしたチケットには約束した AC が無いので、done と記録しても「確かめていない AC があるのに完了と言われる」ことは起きません。AC の行か合意の行があるチケットは、今までどおり止めます（AC2）。検査を回す場所も変えません。
    - 「案内どおりに打てば直せる」形（検査は今のまま、案内に `-CANCELED-` の形へ直す手順を出す）は選びませんでした。合意したチケットの記録も同じ手順で `-CANCELED-` にでき、検査が見つけるべき「確かめずに閉じた」記録を消す道になるためです。
    - 会話を引き継がない読み手の指摘で、AC1 の対象を「合意の行が無い」から「AC の行も合意の行も無い」に狭めました。合意の行をチケットの branch にだけ書き、merge せずに base で閉じたチケットを、今までどおり挙げるためです（AC の行は、合意を聞く前に base に commit する手順です）。
    - GitHub issue 179 は、写す行のリンクを「文字（パス）」の文字にする形にしました。相対リンクのまま直すと close のあとにまた落ちるためです。今までは行を「ファイルにあるとおり」に並べていました（GitHub issue 159 のチケットで決めた形）。このチケットで変えるのはリンクの部分だけで、known-limits の文書は変えません。requests.md を GitHub で読むときはリンクをクリックで開けなくなりますが、依頼は会話で見せていて、会話では今も相対リンクを開けません。
    - 読み手のほかの指摘は、AC の文を閉じた形に直しました（repo の外を指す先、画像の `!`、空の文字、AC4 の対象を known-limits の節の行に絞ること）。bot が Issue と PR に出す本文、pdh-update で入れ替える人、の場面は AC に入れず、known-limits にも書かず、起票もしません。どれも今の版で正しく動くか、このチケットで悪くならない場面です（理由は `progress.md` の `ac-read` の行）。
    
    **今回やらないこと**
    
    - AC の行か合意の行がある done のチケットを base branch の上で `close --no-merge` したときに、後のチケットが止まり、案内の `reopen` が使えないこと（直す前の版でも同じ）。直し方（cancel の形にするか、作業中に戻すか）は決まりで1つに決まらないので、起票の候補として報告に並べます。頻度は観察なし（12/09 の1回は AC も合意も無いチケットで、このチケットで止まらなくなります）。
    - `ticket.sh`（上流のもの）と `github-bot/` は変えません。DB のスキーマも、外部が使う API・CLI の契約も変えません。
    - 変えるのは `checks/closed-with-acceptance.sh`、`scripts/pdh_status.py`（完了承認の節を作る所だけ）、試験と `INSTALL.md` の1文の見込みです。製品に入る `pdh/` の写しは、close のあとの入れ替えの commit で変わります。
    
    **確かめられなかった前提**: AC1 の後半（後のチケットで `pdh.py next` が全体試験を起こし、close が通る）は、合意の前には実際に走らせていません。`next` と `ready` がこの検査を回す道筋はコードで、実際に止まったことは GitHub issue 171・114 のチケットの記録で確かめました。実装のあとに使い捨ての clone で確かめます。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。12/09 の2つの失敗（AC も合意も無いチケット1件で全チケットが止まる、承認の依頼1回で全体試験が落ちる）が起きなくなります。合意したチケットを確かめずに閉じた記録は今までどおり検査が止めるので、Brief の許せない失敗「確かめていない AC があるのに完了と言われる」を守る力は落ちません。失うもの: 合意したチケットを base で閉じたときの案内の直しは、このチケットでは扱いません。
    2. GitHub issue 178 を「案内どおりに打てば直せる」形にする（検査は今のままにし、案内に `-CANCELED-` の形へ直す手順を出す）。得るもの: 検査が求めるものは今と同じで、合意したチケットを base で閉じたときにも直し方が案内に出ます。失うもの: 1件の記録で後のすべてのチケットが止まることは続き、直すまで並行するチケットが待ちます。合意したチケットの記録も同じ手順で `-CANCELED-` にでき、確かめずに閉じた記録を消せる道が開きます。案内の手順を書くコードと試験が増えます。
    3. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 か 3 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T20:56:28Z@805ea9e53230e909deb22d7ad4737ced3caa498a | PDH GitHub issue 178・179（合意していない done のチケットで後のチケットが止まる／承認の依頼に写す known-limits の行のリンクで check-links が落ちる）: 完了条件（AC）に合意してください。
    Q590=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) 依頼者が Q469=1 で #178・#179 を1つのチケットにしてすぐ直すと決め、Q373 で『ある条件のときだけ起きるもの…は直して』と決めている。(2) AC1・AC2 は #178 の『後のチケットが止まらない』を、AC の行か合意の行がある done のチケットへの検査を弱めずに満たす。Brief の許せない失敗『確かめていない AC があるのに完了と言われる』を守ったまま、1件の記録で後のすべてのチケットが止まる損失（Brief の『答えたあとは見張らずに待てる』に反する）を除く。選択肢2は、合意したチケットの記録も -CANCELED- に直せる道を案内に出すので選ばない。(3) AC3・AC4 は #179 の『リンクの先が無くなり check-links と全体試験が落ちる』を、known-limits の文書を変えずに直す。(4) Brief の差分は無い。(5) 監督が確かめた: scope.md の4つの AC が依頼の文と同じ、ac-check 4行と ac-read 1行がある、main の check-links が通る。

## Q2 open | human | 2026-12-08T22:33:46Z#question | PDH GitHub issue 178・179: 初回合意のあとに main から入った Brief の変更を、このチケットの合意した版にしてよいかを選んでください。
    PDH GitHub issue 178・179: 初回合意のあとに main から入った Brief の変更を、このチケットの合意した版にしてよいかを選んでください。
    
        ## 変わったこと
    
        main の取り込み（007f206。#170 と scripts/pdh_status.py の import 行でぶつかったのを直すため）で、product-brief.md の「費用」の行が、初回合意の版 5c2277b と違うものになりました。入ってきたのは GitHub issue 180 の変更（ee615ba）で、「まれにしか起きず1回の損失が小さいバグは、起票の代わりに、再判断条件を付けて known-limits に書き、頼んだ人に受け入れを求めてよい。製品の Brief の許せない失敗に触れるバグは、まれでも起票する。」の2文が足されています。このチケットの AC と scope の文は変えていません。
    
        ## 選択肢
    
        1. 維持案: 初回合意の Brief のまま閉じる。そのためには main の Brief の変更をこのチケットで戻すことになり、依頼者が選んだ Brief とずれる。
        2. 変更案: 今の Brief を合意した版にする。AC は同じで、製品の変更も無い。

## Q2 closed | human | 2026-12-08T22:33:54Z@a07fd94d9c5edf3dcba6b1ff8406c2b5d08f0473 | PDH GitHub issue 178・179: 初回合意のあとに main から入った Brief の変更を、このチケットの合意した版にしてよいかを選んでください。
    Q591=変更案。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) 差分になっている product-brief.md の費用の行は、依頼者が会話の Q571=1 で自分で選んで合意した文（GitHub issue 180、ee615ba）で、このチケットはそれを main の取り込み（007f206、#170 とのぶつかりを直すため）で受け取っただけ。(2) 維持案は、依頼者が選んだ Brief を戻すことになり、依頼者の決定に反する。(3) このチケットの AC と scope の文は変えていない。(4) Brief と PRINCIPLES の変更は依頼者に聞く決まりだが、この Brief の文はすでに依頼者が選んだもので、新しい変更ではない。

## Q3 open | human | 2026-12-08T23:03:04Z#approval | PDH GitHub issue 178・179: 候補版 73d69953541efee9a66471895553b677abee343d でこのチケットを閉じてよいですか。
    PDH GitHub issue 178・179: 候補版 73d69953541efee9a66471895553b677abee343d でこのチケットを閉じてよいですか。
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品で開発する人と、その人の agent や bot です。pdh の repo 自身も含みます。
    
    1. GitHub issue 178: 起票しただけで start も合意もせずに base branch の上で `./ticket.sh close --no-merge` したチケットが `tickets/done/` にあっても、後のチケットの `pdh.py next` は全体試験を起こし、`./ticket.sh close` も通ります。`checks/closed-with-acceptance.sh` は、AC の行（HEAD の `scope.md` の `- ` で始まる行）も、commit を挙げた `first-agreement` の行も無い done のチケットを挙げません。どちらかがあるチケットは、今までどおり `suite-pass` が無ければ挙げます（合意したチケットへの検査は弱めていません）。
       - 確かめる方法: 使い捨ての製品で、base の上で `./ticket.sh new x` を commit し、start せずに `./ticket.sh close --no-merge <名前>` します。そのあと別のチケットを合意して start し、その worktree で `bash pdh/checks/closed-with-acceptance.sh` を打ちます。exit 0 で何も出なければ成功です。scope.md に `- ` の行を書いてから同じことをすると、そのチケットを `suite-pass がありません` で挙げます。
    2. GitHub issue 179: 完了承認の依頼の「合意のあとに known-limits に足した行」の節で、写す行の相対リンク `[文字](先)` を「文字（repo のルートからのパス）」に置き換えます。見分け方は `tools/check-links.py` と同じです（バッククォートで囲んだ所を消してから探し、scheme・`//`・`/` で始まる先は置き換えない）。依頼の本文（`requests.md` と `<request>`）と、完了承認の番の `status`・`next` の `needs:` に同じ行が出ます。そのため、pdh の repo で依頼を開いても、close で `tickets/done/` に移しても、check-links はその行で落ちません。
       - 確かめる方法: このチケットの worktree で `bash tickets/261208-204204-unagreed-done-and-limit-links/tests/test-ticket-local.sh` を打ちます（約1分）。6件が OK なら成功です。`PRODUCT=5c2277b` を付けて打つと、直す前の製品になり、5件が落ちます。
    
    ## AC ごとの確かめ
    
    - AC1（AC も合意も無い done のチケットを挙げない。後のチケットの next と close が止まらない）: `evidence.md` の1行目。チケットの試験 `test_later_ticket_runs_suite_and_closes_after_unagreed_done` と `test_closed_check_reports_ac_only_and_agreement_only` で確かめました。最後に確かめた版は dedd658（main を取り込んだあと）です。
    - AC2（AC の行か合意の行がある done のチケットは今までどおり挙げる）: `evidence.md` の2行目。AC の行だけのチケットと合意の行だけのチケットを、exit 1 と `suite-pass がありません` で挙げました。確かめた版は dedd658 です。
    - AC3（置き換える形と、置き換えない形）: `evidence.md` の3行目。`test_approval_shows_relative_links_as_repo_paths` で、挙げた形すべてと別のディレクトリの文書、読み手が見つけた4つの形を確かめました。出た行に check-links が調べるリンクが残らないことも確かめています。確かめた版は dedd658 です。
    - AC4（pdh の repo で、依頼を開いたあとと done に移したあとに check-links が落ちない）: `evidence.md` の4行目。`LinkScenarios` の2件で確かめました。確かめた版は dedd658 です。
    - 全体試験: 15d9b3a（main を取り込んだあとの製品）で `test-all: all checks passed` でした。そのあとの commit は記録のファイルだけです。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手 review-1 と差分の読み手 review-2 が、リンクの文字の中のバッククォートの所に `]` がある行（たとえば文字が `a[0]`）を置き換えず、`requests.md` で check-links が落ちることを見つけました。直しの依頼1で直し（d419691）、試験にその形を足しました。
    - 残したもの（accepted）: 依頼に出るパスで、先の途中のスラッシュ2つが1つにまとまります。同じファイルを指すパスで、AC4 には影響しません。
    - main（#170・#181・#180 の Brief）を取り込んだあと、読み手 review-4 が import の差分を読み、新しい問題は無いとしました。
    
    ## 承認の前に知っておいてほしいこと
    
    - Brief の再合意: #170 との import 行のぶつかりを直すため main を取り込んだとき、GitHub issue 180 の Brief の変更が入りました。監督が依頼者に代わって変更案を選びました（記録の Q2、会話の Q591）。AC は変えていません。
    - 起票の候補（監督が扱う）:
      1. AC か合意の行がある done のチケットを base で閉じたときは、今も後のすべてのチケットが止まり、案内の `reopen` は base の上では使えません（#178 の残り）。頻度は観察していません。1回の損失は #178 と同じで、後のチケットの全体試験と close がすべて止まります。見直す時は、次に起きたとき、または依頼者が直し方を決めるときです。
      2. 先に合意したチケットが main を取り込むと、依頼者がほかのチケットで合意済みの Brief の変更でも、再合意を求められます。頻度は、Brief を変えたチケットが先に main に入るたびです。1回の損失は、人への問い1回と、全体試験の取り直し（約20分）です。
    - このチケットで起票した issue はありません。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `73d69953541efee9a66471895553b677abee343d`。初回合意の版 `5c2277b6369a36fab720359c3e8e8824a9ea18c9`。再合意で改訂した版 `912174f167bf9a0ddb1082eb1904f57512ce3254`。
    - 全体試験を通した版（`suite-pass`）`15d9b3a6a6841380237e4ddf2a8e4580d4c0445a`。その版から候補版までに変わったファイルは `tickets/261208-204204-unagreed-done-and-limit-links/evidence.md`、`tickets/261208-204204-unagreed-done-and-limit-links/progress.md`、`tickets/261208-204204-unagreed-done-and-limit-links/suite-pass`、`tickets/261208-204204-unagreed-done-and-limit-links/ticket.md`、`tickets/261208-204204-unagreed-done-and-limit-links/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T23:05:16Z@add30c7f4b6c46edee4d6e1b3024327e0a4aa9bf | PDH GitHub issue 178・179: 候補版 73d69953541efee9a66471895553b677abee343d でこのチケットを閉じてよいですか。
    Q592=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は INSTALL.md の1文・checks/closed-with-acceptance.sh・scripts/pdh_status.py・試験2つで、AC1〜AC4 と合う。Brief・PRINCIPLES・known-limits・github-bot/・pdh/ の差分は無い（Brief は main の取り込みで入った依頼者合意済みの分だけで、Q591 で再合意を記録した）。(2) git merge-tree で main とも、並行している #172・#180 の branch ともぶつからない。(3) チケットの試験6件は、候補版の製品で通り、PRODUCT=5c2277b（初回合意の版）では5件落ちる。(4) 全体試験 suite-3 は 15d9b3a で rc 0（test-all: all checks passed）、15d9b3a と候補版は tickets の外で同じ。(5) scope.md に『など』は無い。依頼者は Q469=1 で #178 と #179 を1つのチケットで直すと決めている。

