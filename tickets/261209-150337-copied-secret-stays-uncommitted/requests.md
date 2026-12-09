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

