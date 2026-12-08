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

