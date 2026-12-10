## Q1 open | human | 2026-12-09T15:12:21Z#human-agreement | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、完了条件（AC）に合意してください。
    PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、完了条件（AC）に合意してください。
    
    ## 何が起きているか（背景）
    
    - 製品が `.ticket-config.yaml` の `worktree_copy_files` に、Git が無視していない秘密のファイル（例: `.env.local`）を載せると、`./ticket.sh start` はそのファイルを worktree に写します。worktree では、commit していない新しいファイルに見えます。
    - PM が使い捨ての repo で再現しました（main 16fbd04 のコード。`.env.local` は中身の無いダミーです）。worktree の `pdh.py ready` は `uncommitted paths must be committed before validation: '.env.local'` で止まりました。案内のとおりに commit すると、秘密が repo の記録に入ります。`./ticket.sh close` も ready より前に止まり、`git add . && git commit` を勧めました（ticket.sh は上流のものを変えずに使う決まりなので、この文は変えられません）。
    - 今の `status`・`next` は、合意のあとは commit していないファイルを見ず、ready の番まで進めます。そのあいだ `next` は実装の worker を起こし、worker には「製品と試験は commit します」と頼みます。
    - PDH の導入は、`.env` と `CLAUDE.local.md` だけを `.gitignore` に足します。ほかの名前や、導入のあとに一覧へ足した名前は確かめません。
    - この失敗は Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」に当たります。ticket.sh の `auto_push` は既定で true なので、close の中で push されます。
    
    ## 依頼者がすでに決めたこと
    
    - 12/09 の会話の Q693=1: Brief の許せない失敗に触れる4件を並行して始める。このチケットはそのうちの1件です。直し方はまだ決めていません。
    - 依頼者の決まり「coding botは触らなくていい」: `github-bot/` は変えません。
    
    GitHub issue 196 の本文（監督が書いたもので、依頼者の言葉ではありません）には、次の期待が書かれています。「写す一覧に載っていて gitignore されていないファイルを、PDH が名指しで止め、commit を勧めないはずです」。
    
    ## PM が解釈して足した部分
    
    - 止めるのは `ready` だけではありません。`status` と `next` も、どのステップでも agent の番で止め、そのあいだはどの worker も起こしません（AC1）。worker が `git add -A` で commit する前に止めるためです。
    - 一覧に載った path は、実際に写したかどうかによらず調べます。main の作業ツリーにある場合（start の前）も止めます。
    - 対処は「`.gitignore` か `.git/info/exclude` に足す」と案内します。PDH は `.gitignore` を書き換えません。`.git/info/exclude` に足せば製品のファイルを変えずに済むので、止めたときの番は agent にします。
    - チケットの branch の commit に写す一覧の path が入ったときも、`status`・`next`・`ready` が止めます（AC3）。commit のあとに別の commit で消しても履歴に残るので、分岐点から HEAD までの commit をすべて調べます。`ready` は close の中で merge と push より前に走るので、ここで止めれば main には入りません。
    - 導入（`install.py`）は変えません。導入のときの `.gitignore` に頼らず、PDH が毎回確かめます（AGENTS.md の決まり「PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、製品のファイルや製品の人に頼らない」）。
    
    ## 完了条件（AC。scope.md の全文）
    
    1. `.ticket-config.yaml` の `worktree_copy_files` の要素のうち `./ticket.sh start` が path として読むもの（以下、写す一覧の path。`pdh.py` を打った作業ツリーの `.ticket-config.yaml` を読む）が、HEAD に無く、作業ツリーにあって Git が無視していないか index に載っていると（以下、無視されていない写すファイル。main の作業ツリーでも worktree でも）、チケットを決めた `pdh.py status` と `pdh.py next` は、`error=` を返す場合を除き、どのステップでも1行目を `waiting=agent` にし、出力にその path と、commit しないことと、Git に無視させる（`.gitignore` か `.git/info/exclude` に足し、index に載っていれば index から外す）ことを出す。そのあいだ `next` はどの worker も起こさない
    2. 無視されていない写すファイルがあると、`pdh.py ready` と `pdh_coverage.py collect` は 0 でない終了コードで止まり、AC1 と同じく、その path と、commit しないことと、Git に無視させることを出す。`pdh.py status`・`next`・`ready`・`pdh_coverage.py collect` は、その path を、`uncommitted paths must be committed before validation`・`commit inputs before capture`・`製品の変更を commit していない` を含む行に載せない
    3. HEAD が close 先の branch でないとき、close 先の branch との分岐点（merge-base）から HEAD までのどれかの commit が写す一覧の path を加えていると、チケットを決めた `pdh.py status` と `pdh.py next` は、`error=` を返す場合を除き、どのステップでも1行目を `waiting=agent` にし、出力にその path と、それを加えた commit と、close しないことと、履歴から除くことと秘密を取り替えることを人に知らせることを出す。そのあいだ `next` はどの worker も起こさない。`pdh.py ready` は 0 でない終了コードで止まり、同じことを出す
    4. 写す一覧の path でも、HEAD にあって AC3 に当たらないもの（製品が前から追跡しているもの）と、Git が無視していて index に無いものでは、`pdh.py status`・`next`・`ready`・`pdh_coverage.py collect` の動きは今と同じ
    
    誰が何をできるようになるか: `worktree_copy_files` で秘密のファイルを worktree に写している製品の人は、そのファイルを Git が無視していなくても、PDH から commit を勧められなくなります。代わりに、agent が commit する前に path を名指しで止められ、Git に無視させるよう案内されます。誤って commit に入ったときも、close の前に止まるので、main への merge と push まで進みません。
    
    ## 今回やらないこと（known-limits に書く3行。どれも Brief の許せない失敗に触れるので、受け入れを決めてください）
    
    - (a) `./ticket.sh start --copy-file <path>` で写したファイルは見分けません。この引数は `.ticket-config.yaml` にも記録にも残らず、PDH には知る手段がありません。このファイルを Git が無視していないと、今と同じく `uncommitted paths must be committed` が出ます。回避: 写すファイルは `worktree_copy_files` に書く。再判断条件: `--copy-file` で写したファイルが commit された例が1件出たら見直す。
    - (b) チケットの branch で `worktree_copy_files` から外した path は、その branch の作業ツリーでは見分けません。start が読むのは start を打った作業ツリー（ふつうは main）の一覧ですが、PDH が読むのは `pdh.py` を打った作業ツリーの一覧だからです。回避: 一覧から名前を外す変更は、そのファイルを Git に無視させてから入れる。再判断条件: 一覧を変えたチケットで写したファイルが commit された例が1件出たら見直す。
    - (c) `status` に従わずに `./ticket.sh close` を打つと、ticket.sh が ready より前に止まり、`git add . && git commit` を勧めます（ticket.sh は変えない決まり）。AC1 で `status` はどのステップでも止まるので、`status` に従えば close には届きません。再判断条件: この案内に従って commit した例が1件出たら見直す。
    - `github-bot/` は変えません。bot は ready より前の run でも branch を push するので、AC3 の止めは bot の push を止めません（直す前の版も同じ）。写す一覧のファイルが bot の作業ツリーにあれば、AC1 で worker を起こす前に止まります。
    - 導入（`install.py`）は変えません。一覧に載っていて Git が無視していないファイルがある製品では、PDH を入れ替えた直後から `status` と `next` が止まり、path と対処を出します。導入のときにこれを知らせる note を出す案は、起票の候補として完了の報告に並べます。
    
    ## 確かめられなかった前提
    
    - 写す一覧の要素を ticket.sh と同じに読むこと（引用符やコメントを付けた要素は、その文字列のまま path として探す）は、7通りの書き方で `./ticket.sh start` を打って確かめました。それ以外の書き方は試していません。
    - 直したあとも、この repo とほかの PM のチケットの動きは変わらない見込みです。この repo の `.ticket-config.yaml` には `worktree_copy_files` が無いためです。全体試験で確かめます。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手（ac-read-1）の指摘で、AC1〜4 を書き直しました（対象の書き方、config の場所、どの worker も起こさない、`error=` のとき、無視させる手段、close の文との食い違い、AC3 で履歴を調べること、AC1 と AC4 の重なり）。
    - 案を並べる比べ（`next --alternatives`）はしていません。DB のスキーマ、記録の形、サブコマンドと引数は変えません。
    
    ## 返し方
    
    - Q1=1（推奨）: この AC（4つ）で合意し、known-limits の3行 (a)〜(c) を受け入れる。
      - 得るもの: PDH が案内する場面で、秘密が commit に入らなくなります。commit に入ってしまっても main への merge と push より前に止まります（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を防ぎます）。
      - 失うもの: 一覧に載っていて Git が無視していないファイルがある製品では、無視させるまで、PDH はどのステップでも進みません。保守する検査が `scripts/pdh.py` に2つ増えます。
    - Q1=2: AC3 を外し、AC1・2・4 で合意する。known-limits の3行も受け入れる。
      - 得るもの: 変えるコードと試験が減ります。
      - 失うもの: PDH の案内に従わずに commit した秘密（人の手で commit した場合など）は、close で main に merge され、`auto_push` が true なら push されます。この場面は known-limits の4行目として受け入れることになります。
    - Q1=3: 直してほしい所を書いて返す（たとえば「(a) の `--copy-file` も見分けてほしい」）。直したうえで合意を聞き直します。
    
    返事を受けたら、合意を記録し、`./ticket.sh start` で実装を始めます。

## Q1 closed | human | 2026-12-09T16:14:48Z@d30dc856cdb514c5a63cea3130b0d4db2c1881dc | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、完了条件（AC）に合意してください。
    Q730=1（記録の Q1。依頼者の原文:「推奨でいいよ。進めて」）。依頼者の答え。AC 4つで合意し、known-limits の3つの制約（(a) --copy-file で写したファイル、(b) チケットの branch で一覧から外した path、(c) status に従わずに close を打つと ticket.sh が commit を勧める）も受け入れる。

## Q2 open | human | 2026-12-09T18:10:12Z#approval | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、候補版を閉じてよいかを決めてください。
    PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、候補版を閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品で `.ticket-config.yaml` の `worktree_copy_files` に秘密のファイル（例: `.env.local`）を載せている人と、その製品で動く PM・worker です。main の作業ツリーでも、`./ticket.sh start` が作った worktree でも当たります。
    
    - **commit を勧めなくなりました。** 一覧に載っていて、HEAD に無く、Git が無視していないファイルが作業ツリーか index にあると、`pdh.py status` と `pdh.py next` はどのステップでも agent の番で止まり、次の文を出します。「写すファイル '.env.local' は commit しない。.gitignore か .git/info/exclude に足して Git に無視させる」。index に載っていれば「index から外す」も足します。そのあいだ `next` は worker を起こしません。直す前は、合意のあとの status がこのファイルを見ずに進み、実装の worker（commit を頼まれる）を起こし、`ready` の番で「uncommitted paths must be committed before validation」と commit を勧めていました（issue の起きること）。
    - **`ready` と `pdh_coverage.py collect` も、同じ文で止まります。** commit を勧める3つの文（`uncommitted paths must be committed before validation`・`commit inputs before capture`・`製品の変更を commit していない`）には、そのファイルを載せません。
    - **チケットの branch に commit してしまった場合も止まります。** close 先の branch との分岐点から HEAD までのどれかの commit がそのファイルを加えていると（あとの commit で消していても）、`status`・`next`・`ready` が止まり、加えた commit の SHA と、「close しない。履歴から除くことと秘密を取り替えることを人に知らせる」を出します。`ready` は close の中で merge と push より前に走るので、main には入りません。
    - 製品が前から追跡しているファイルと、Git が無視しているファイルでは、今と同じに動きます。
    - 一覧の要素は ticket.sh と同じに読みます（ブロック形式、フロー形式、先頭が `/` の要素、`worktree_copy_files :` のようにキーのあとに空白がある書き方）。
    - `install.py`・`ticket.sh`・`github-bot/` は変えていません。
    
    ## 利用者が確かめる方法
    
    1. 使い捨ての Git repo に、候補版の `install.py` で PDH を入れます（`python3 <候補版>/install.py --target .`）。
    2. `.ticket-config.yaml` に `worktree_copy_files:` と `  - .env.local` を書いて commit し、中身の無い `.env.local` を置きます（`.gitignore` には足しません）。
    3. `./ticket.sh new demo` で起票し、合意を記録して `./ticket.sh start` します。
    4. worktree で `python3 pdh/scripts/pdh.py status` を打ちます。成功していれば、1行目が `waiting=agent` で、`missing:` に「写すファイル '.env.local' は commit しない…」が出ます。
    5. `.git/info/exclude` に `/.env.local` を足して、もう一度 `status` を打ちます。止まらずに、ふだんのステップの案内に戻れば成功です。
    
    PM はこの手順を候補版で打って確かめました（`.env.local` は中身の無いダミー）。branch で commit して消した場合も、status・next・ready が SHA を出して止まりました。
    
    ## AC ごとの確かめ方（どれも evidence.md のその AC の行。確かめた版は b1ed779。製品のコードは dc292a6 と同じ）
    
    1. AC1（status・next がどのステップでも止まり、worker を起こさない）: gate の試験4件（各ステップ、index に載せた場合、全体試験のあいだに置かれた場合、ticket.sh start が写す path と PDH が読む path が同じ）と、使い捨ての製品の main・worktree での status・next。
    2. AC2（ready と collect が止まり、commit を勧める行に載せない）: gate の試験3件と、使い捨ての製品の ready。
    3. AC3（branch の commit が加えたら status・next・ready が止まる）: gate の試験3件（加えた場合と消したあと、close 先の branch の上では当てない、merge の commit が加えた場合）と、使い捨ての製品での commit して消したあとの status・next・ready。
    4. AC4（追跡しているファイルと無視しているファイルでは今と同じ）: gate の試験2件。一覧を書く前と後で、status・next・ready の終了コードと出力が同じです。
    
    足した gate の試験13件は、直す前の main 16fbd04 の scripts で回すと、新しい振る舞いを見る9件が落ちます。今と同じ振る舞いと制約を見る4件は通ります。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手（review-1）: 先頭が `/` の要素（`/.env.local`）を ticket.sh は写すのに、PDH が読まない場面を、本物の ticket.sh で再現しました。AC1 に反するので直しました（dc292a6）。
    - 差分の読み手（review-2）: `worktree_copy_files :`（キーのあとに空白）を PDH が読まない、という指摘です。AC1 に反するので同じ commit で直しました。修正の差分の読み手（review-3）は ok です（前の指摘は直り、新しい問題は無い）。
    - 直していないもの: ticket.sh が写さない path を PDH が名指す向きの食い違い（同じキーが2回ある、一覧の中で字下げが深くなる、末尾が `/`）。写したファイルを見落とすことにはならず、AC の約束に反しないためです。止まりすぎる側に倒れるだけです。
    
    ## 全体試験
    
    `scripts/test-all.sh` は 2d7b4fc で通りました（test-all: all checks passed。suite-2）。その版から候補版までに変えたのはチケットの記録だけです。
    
    ## 起票の候補（起票はしていません）
    
    - PDH を入れ替えたとき、一覧に載っていて Git が無視していないファイルがある製品では、入れ替えた直後から status と next が止まります（止まったときの出力に path と対処は出ます）。導入のときに `install.py` が note で知らせる案があります。頻度: 一覧に `.env` と `CLAUDE.local.md` 以外の名前を書き、Git に無視させていない製品だけ。1回の損失: 入れ替えた直後に PM が1回止まり、案内に従って無視させる手間。見直しの時期: 入れ替えの報告で戸惑った例が1件出たら。
    - 反例の読み手が一時の試験を回したとき、既存の試験1件が `pdh.py next` の10秒の時間切れでエラーになったと報告しました。読み手は原因を調べておらず、全体試験（2回）では起きていません。PM も再現していません。頻度: 未観察。1回の損失: 試験の偽の失敗1回。見直しの時期: 全体試験で同じ時間切れが1回出たら。
    
    ## 閉じてよいか
    
    候補版 `b6e428bcf56c8843158d2ad62fbc5f7bf70b1258` を閉じてよいかを決めてください。
    
    - Q2=1（推奨）: この版で閉じる。下の「合意のあとに known-limits に足した行」の3行（合意の依頼 Q730 で受け入れたもの）も受け入れる。AC はすべて候補版の製品のコードで確かめてあり、秘密が PDH の案内で commit に入る場面は無くなります（Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」）。
    - Q2=2: 差し戻す。直してほしい所を書いて返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - `./ticket.sh start --copy-file <path>` で渡した名前は設定や記録に残らない（12/10、GitHub issue 196） / PDH はそのファイルを見分けず、`ready` は従来どおり `uncommitted paths must be committed before validation` を出す / 写すファイルは `worktree_copy_files` に書く / `--copy-file` で写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_file_argument_is_not_in_the_configured_list`
    - チケットの branch で `worktree_copy_files` から外した path は、その branch の作業ツリーで PDH が見分けない（12/10、GitHub issue 196）。`start` と `pdh.py` はそれぞれを実行した作業ツリーの一覧を読む / 写したファイルが Git の無視対象でなければ、`ready` は従来どおり commit を勧める / 一覧から名前を外す変更は、そのファイルを Git に無視させてから入れる / 一覧を変えたチケットで写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_removed_from_feature_config_is_not_identified`
    - `status` に従わずに `./ticket.sh close` を打つと、ticket.sh は `ready` の前に作業ツリーの変更を検出する（12/10、GitHub issue 196） / Git が無視していない写すファイルがあっても、ticket.sh は `git add . && git commit` を勧める / `status` の案内に従い、名指しされたファイルを Git に無視させてから進める / ticket.sh の案内に従って commit した例が1件出たら見直す / `./ticket.sh close`、`pdh.py status` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `b6e428bcf56c8843158d2ad62fbc5f7bf70b1258`。初回合意の版 `823949b42bd9bd4118854c72eea71d00a5d67ebe`。
    - 全体試験を通した版（`suite-pass`）`2d7b4fcaafdb4e0fc137bb8af709c1974ce3ffd4`。その版から候補版までに変わったファイルは `tickets/261209-150337-copied-secret-stays-uncommitted/evidence.md`、`tickets/261209-150337-copied-secret-stays-uncommitted/progress.md`、`tickets/261209-150337-copied-secret-stays-uncommitted/suite-pass`、`tickets/261209-150337-copied-secret-stays-uncommitted/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-10T02:32:47Z@a440690c24c51e500b84a92b5178c0d5f2a397b6 | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、候補版を閉じてよいかを決めてください。
    Q731=1（記録の Q2。依頼者の原文:「閉じて良い」。会話で出した4つの問い Q701・Q711・Q721・Q731 への答え）。依頼者の答え。候補版 b6e428bcf56c8843158d2ad62fbc5f7bf70b1258 を承認する。known-limits の3行 (a)〜(c) も受け入れる。

## Q3 open | human | 2026-12-10T12:41:43Z#approval | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、main を取り込んだ候補版を閉じてよいかを決めてください（前の承認 Q731 の版から、main の取り込みで中身が変わったので聞き直します）。
    PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、main を取り込んだ候補版を閉じてよいかを決めてください（前の承認 Q731 の版から、main の取り込みで中身が変わったので聞き直します）。
    
    ## 前の承認からの変化
    
    - 前の承認（会話の Q731=1、記録の Q2）は候補版 b6e428b に対するものでした。そのあと GitHub issue 192・194・195 が先に閉じ、main（e162a04）を branch に取り込みました（merge の commit 4c7db57）。
    - ぶつかった4ファイルは、両側を残して直しました。
      - `docs/known-limits.md`: このチケットの3行と、main の行（GitHub issue 192）を両方残しました。
      - `scripts/pdh.py`: このチケットの検査と main の `pre_close_command` の検査を両方残しました。`ready` は、`pre_close_command` の行の検査、写すファイルの検査、PDH の写しの変更の検査、main とのぶつかりの検査の順に打ちます。
      - `scripts/pdh_status.py`・`scripts/pdh_next.py`: このチケットの止め方を、main がまとめた「agent が直すまで止める理由」の一覧に加えました。止まり方は前の承認の版と同じです。
    - ぶつからなかったが直したもの（試験だけ）: main の `ready` が `.ticket-config.yaml` に `pre_close_command` の行を求めるようになりました。このチケットの試験が書く設定にその行を足しました。coverage の試験は、main の試験の雛形が `.ticket-config.yaml` を追跡するようになったので、一覧を足して commit してから回す形にしました。足さないと13件中7件が落ちました。
    - 製品の振る舞い（AC1〜4 の動きと文面）は、前の承認の版から変えていません。
    
    ## このチケットで達成したこと（前の承認と同じ）
    
    対象は、PDH を入れた製品で `.ticket-config.yaml` の `worktree_copy_files` に秘密のファイル（例: `.env.local`）を載せている人と、その製品で動く PM・worker です。main の作業ツリーでも、`./ticket.sh start` が作った worktree でも当たります。
    
    - 一覧に載っていて、HEAD に無く、Git が無視していないファイルがあると、`pdh.py status` と `pdh.py next` はどのステップでも agent の番で止まります。出力は「写すファイル '.env.local' は commit しない。.gitignore か .git/info/exclude に足して Git に無視させる」です。そのあいだ worker は起こしません。
    - `ready` と `pdh_coverage.py collect` も同じ文で止まります。commit を勧める3つの文に、そのファイルは載りません。
    - チケットの branch のどれかの commit がそのファイルを加えていると（あとで消していても）、`status`・`next`・`ready` が止まります。出力は、加えた commit の SHA と「close しない。履歴から除くことと秘密を取り替えることを人に知らせる」です。
    - 製品が前から追跡しているファイルと、Git が無視しているファイルでは、今と同じに動きます。
    - `install.py`・`ticket.sh`・`github-bot/` は変えていません。
    
    ## 利用者が確かめる方法
    
    1. 使い捨ての Git repo に、候補版の `install.py` で PDH を入れます。
    2. `.ticket-config.yaml` に `worktree_copy_files:` と `  - .env.local` を書いて commit し、中身の無い `.env.local` を置きます。
    3. 起票し、合意を記録して `./ticket.sh start` します。
    4. worktree で `python3 pdh/scripts/pdh.py status` を打ちます。1行目が `waiting=agent` で、`missing:` に「写すファイル '.env.local' は commit しない…」が出れば成功です。
    5. `.git/info/exclude` に `/.env.local` を足すと、止まらずにふだんの案内に戻ります。
    
    PM は main を取り込んだ版（4c7db57）の `install.py` でこの手順を確かめました。一覧の書き方は `  - /.env.local` にしました（反例の読み手が挙げた書き方）。branch で commit して index から外した場合も、status・ready が SHA を出して止まりました。
    
    ## AC ごとの確かめ方（evidence.md のその AC の行。確かめた版は main を取り込んだあとの版で、製品のコードは 4c7db57 と同じ）
    
    1. AC1: gate の試験4件と、使い捨ての製品の main・worktree での status・next。
    2. AC2: gate の試験3件と、使い捨ての製品の ready。
    3. AC3: gate の試験3件と、使い捨ての製品で commit して消したあとの status・next・ready。
    4. AC4: gate の試験2件（一覧を書く前と後で、status・next・ready・collect の出力と終了コードが同じ）。
    
    ## 読み手と全体試験
    
    - 反例 review-1（先頭が `/` の要素）と差分 review-2（`worktree_copy_files :`）の指摘は dc292a6 で直し、review-3 は ok でした（前の承認のときに報告したもの）。
    - main の取り込みのあと、修正の差分の読み手 review-4 が、ぶつかりの直しを読みました。判定は ok です（このチケットの変更は落ちておらず、新しい問題は無い）。試験の書き換えが何かを確かめていることも、検査を壊した scripts で5件が落ちることで確かめました。
    - 全体試験は main を取り込んだ 7c7e8ac で通りました（test-all: all checks passed。suite-3）。その版から候補版までに変えたのはチケットの記録だけです。
    
    ## 起票の候補（前の承認と同じ。起票はしていません）
    
    - PDH を入れ替えた直後に止まることを、`install.py` の note で知らせる案。頻度: 写す一覧に `.env` と `CLAUDE.local.md` 以外の名前があり、Git に無視させていない製品だけ。1回の損失: 入れ替えた直後に PM が1回止まり、案内に従って無視させる手間。見直しの時期: 入れ替えの報告で戸惑った例が1件出たら。
    - 反例の読み手の一時の試験で、既存の試験1件が `pdh.py next` の10秒の時間切れでエラーになった報告。全体試験3回では起きていません。頻度: 観察していない。1回の損失: 試験の偽の失敗1回。見直しの時期: 全体試験で同じ時間切れが1回出たら。
    
    ## 閉じてよいか
    
    候補版 `6edfaba4ebb8014136e7d6e47e2972bca7218dc4` を閉じてよいかを決めてください。
    
    - Q3=1（推奨）: この版で閉じる。下の「合意のあとに known-limits に足した行」の3行（Q730 と Q731 で受け入れたもの）も受け入れる。前の承認の版から変わったのは main の取り込みとぶつかりの直しだけで、AC はすべて取り込んだ版で確かめ直してあります（Brief の許せない失敗「承認していない版で閉じられる」を避けるため、版を示して聞き直しています）。
    - Q3=2: 差し戻す。直してほしい所を書いて返してください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - `./ticket.sh start --copy-file <path>` で渡した名前は設定や記録に残らない（12/10、GitHub issue 196） / PDH はそのファイルを見分けず、`ready` は従来どおり `uncommitted paths must be committed before validation` を出す / 写すファイルは `worktree_copy_files` に書く / `--copy-file` で写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_file_argument_is_not_in_the_configured_list`
    - チケットの branch で `worktree_copy_files` から外した path は、その branch の作業ツリーで PDH が見分けない（12/10、GitHub issue 196）。`start` と `pdh.py` はそれぞれを実行した作業ツリーの一覧を読む / 写したファイルが Git の無視対象でなければ、`ready` は従来どおり commit を勧める / 一覧から名前を外す変更は、そのファイルを Git に無視させてから入れる / 一覧を変えたチケットで写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_removed_from_feature_config_is_not_identified`
    - `status` に従わずに `./ticket.sh close` を打つと、ticket.sh は `ready` の前に作業ツリーの変更を検出する（12/10、GitHub issue 196） / Git が無視していない写すファイルがあっても、ticket.sh は `git add . && git commit` を勧める / `status` の案内に従い、名指しされたファイルを Git に無視させてから進める / ticket.sh の案内に従って commit した例が1件出たら見直す / `./ticket.sh close`、`pdh.py status` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6edfaba4ebb8014136e7d6e47e2972bca7218dc4`。初回合意の版 `823949b42bd9bd4118854c72eea71d00a5d67ebe`。
    - 全体試験を通した版（`suite-pass`）`7c7e8ac7bcaf08767c27c57eb2f78d5d2e405a01`。その版から候補版までに変わったファイルは `tickets/261209-150337-copied-secret-stays-uncommitted/evidence.md`、`tickets/261209-150337-copied-secret-stays-uncommitted/progress.md`、`tickets/261209-150337-copied-secret-stays-uncommitted/suite-pass`、`tickets/261209-150337-copied-secret-stays-uncommitted/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-10T14:18:53Z@1c87d1abb042e6501bb7609416b872aadb56dfaf | PDH（GitHub issue 196）: `worktree_copy_files` で写した、Git が無視していないファイルを、PDH が名指しで止めて commit を勧めないようにする直しについて、main を取り込んだ候補版を閉じてよいかを決めてください（前の承認 Q731 の版から、main の取り込みで中身が変わったので聞き直します）。
    Q732=1。依頼者の答え（監督が伝えた原文）: 「ぜんぶ推奨」。候補版 6edfaba4ebb8014136e7d6e47e2972bca7218dc4 で閉じてよい。合意のあとに known-limits に足した3行（--copy-file、branch で一覧から外した path、status に従わずに打つ close）も受け入れる。

