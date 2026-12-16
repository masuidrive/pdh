## Q1 open | human | 2026-12-16T03:25:38Z#human-agreement | Q1. PDH（GitHub issue 198「チケットの枝で製品のルートの ticket.sh を書き換えると、close は PDH の検査を通らずに squash し、PDH は気づかない」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1040）
    Q1. PDH（GitHub issue 198「チケットの枝で製品のルートの ticket.sh を書き換えると、close は PDH の検査を通らずに squash し、PDH は気づかない」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1040）
    
    ## 背景と理由
    
    PDH を入れた製品では、PDH が入れたパス（`pdh/` の下、`.pdh-install.lock`、lock が挙げるファイル）をチケットの枝で変えると、`status`・`next`・`ready` が止まり、完了の承認の番が来ません（GitHub issue 195）。ところが製品のルートの `ticket.sh` は、インストーラーが毎回写しに置き換えるのに lock の `files` に入っていないため、この検査から漏れています。チケットの枝で `ticket.sh` から `pre_close_command` を呼ぶ所を外して commit すると、PDH は何も言わずに完了の承認へ進み、その `ticket.sh` で close すると `ready` を通らずに squash されます（Brief の許せない失敗「承認していない版で閉じられる」）。
    
    今の main（3db53858）で再現しました。lock を入れた使い捨ての製品で、チケットの枝で製品のコードを変えて証拠と全体試験をそろえたあと、ルートの `ticket.sh` を書き換えて commit し、証拠と全体試験を取り直すと、`pdh.py ready` は終了コード 0、`pdh.py status` は `step=PDH-close-ticket waiting=human`（完了の承認の番）を返しました。
    
    合意の前に、会話を引き継がない読み手に Brief と AC だけを読ませ、指摘に合わせて AC を書き直しました（戻し方の文面、手元にベースのブランチが無い checkout、`install.py` 以外で入れた製品、close を防ぐのは `status` だけであること、ベースに入ったあとの影響）。
    
    ## 依頼者がすでに決めた向き（写した部分）
    
    - 依頼の原文（監督が渡した）:「バグチケは全部進めて」。
    - issue 198 の本文:「本来は、承認していない版が、PDH の検査を通らずに main に入らないはずです」。見直す時として「製品のルートの `ticket.sh` を PDH が入れたパスとして扱うかを依頼者が決めるとき」を挙げている。この問いがその決定にあたります。
    - issue 194 のチケットの合意（12/10）: `pre_close_command` を変えた設定で直接 close したとき、閉じたあとの検査は入れない。
    
    ## PM が解釈して足した部分
    
    - 製品のルートの `ticket.sh` を、PDH が入れたほかのパスと同じに数える。止まり方・文面・戻し方・比べる範囲は issue 195 で入れたものをそのまま使う（新しい仕組みは足さない）。lock の有無を問わない（今も `pdh/` の下は lock の有無を問わず数えている）。
    - `ticket.sh` は上流のものを改変せずに使う決まり（AGENTS.md）なので、書き換えた `ticket.sh` で直接 close する道は PDH では止められない。これは known-limits に書く（AC3）。
    - この配布元の repo も PDH を入れた製品なので、配布元のチケットの枝でルートの `ticket.sh` を変えても止まる。配布元が `ticket.sh` を入れ替えるのは、写しの `integration/ticket.sh` の更新と main での自己導入なので、今の手順は変わらない。
    
    ## AC（全文）
    
    1. PDH を入れた製品で（`.pdh-install.lock` の有無を問わない）、初回合意のあと、HEAD がベースのブランチ（チケットの `ticket.md` か ticket.sh の設定が指すもの）そのものでない checkout で、ベースのブランチと分かれた所（手元にベースのブランチか ticket.sh の設定ファイルが無いときは初回合意の版）から HEAD までに製品のルートの `ticket.sh` が変わっている（中身の変更、実行権の変更、消したものを含む。初回合意より前に枝で変えたものも数える）と、PDH が入れたほかのパスを変えたときと同じく、`pdh.py status` と `pdh.py next` は `waiting=agent` を返して、`チケットの枝で PDH が入れたパスが変わった` の理由に `'ticket.sh'` を挙げ、そのパスを比べ始めた所（ベースのブランチと分かれた所。それを使えないときは初回合意の版）の中身に戻して commit すること、PDH を更新するならベースのブランチで更新して `git merge <ベースのブランチ>` で取り込むことを出し、完了の承認の番（`PDH-close-ticket`）を返さず、`next` は worker・読み手・全体試験を起こさない。`pdh.py ready`（`./ticket.sh close` が `pdh-ticket-ready.sh` から呼ぶもの）は同じことを標準エラーに出し、0 でない終了コードで終わる。GitHub issue 198 の場面（チケットの枝で `ticket.sh` から `pre_close_command` を呼ぶ所を外して commit し、その版で AC ごとの証拠・反例・差分レビューの行と `suite-pass` を取り直す）でも、`ready` と `status` は同じく止まる（この場面の `./ticket.sh close` は `ready` を呼ばないので、close を防ぐのは `status` が完了の承認の番を返さないことだけ。残る道は3つ目の AC の known-limits の行に書く）
    2. 次の2つの checkout では、1つ目の AC の止まり方をしない（ほかの理由で止まるのは合意の時点の main と同じ）: 手元にベースのブランチと ticket.sh の設定ファイルがある checkout で、ベースのブランチで製品のルートの `ticket.sh` を変えた commit（`pdh-update` が写しに置き換えた commit も、手で変えた commit も同じ）を `git merge` で取り込み、そのあとチケットの枝で `ticket.sh` を変えていない枝、HEAD がベースのブランチそのものの checkout
    3. `docs/known-limits.md` の「チケットの枝で PDH が入れたパスを変更して commit すると」で始まる行に、製品のルートの `ticket.sh` もそのパスに入ることを書く。同じファイルに、チケットの worktree の `ticket.sh`（commit していない変更を含む）が `pre_close_command` を呼ばない中身のまま `./ticket.sh close` を直接打つと、close は `ready` を通らずに squash し、PDH は止められない（`ticket.sh` を改変しないため）ことと、影響として、そうして書き換えた `ticket.sh` がベースのブランチに入ると、そこから切ったあとのチケットでも close は `ready` を通らず、`pdh-update` で写しに戻るまで `status`・`next` もそれに気づかないことを、設定の `pre_close_command` を変えた場合の行（GitHub issue 194）と同じ欄の形（何が起きるか / 影響 / 回避 / 再判断条件 / 対象 / 見張り）で1行書く
    
    ## 今回やらないこと
    
    - 書き換えた `ticket.sh` がすでにベースのブランチに入ったあとに気づく検査（たとえば `install.py` が lock に `ticket.sh` の sha256 を記録し、`status` が照合する形）は入れない。issue 194 の合意（閉じたあとの検査は入れない）と同じ扱いで、AC3 の known-limits の行に影響として書く。
    - 手元にベースのブランチか ticket.sh の設定ファイルが無い checkout（bot など）では、ベースから merge した `ticket.sh` の変更も初回合意の版から数えて止まる。今の版でも `pdh/` の下で同じで、`docs/known-limits.md` の「手元のベースのブランチか ticket.sh の設定ファイルが無い」の行にすでにあるので、新しく書かない。
    
    ## 確かめられなかった前提
    
    ありません（AC ごとの確かめは progress.md の ac-check の行）。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) AC 3件で進める。チケットの枝で `ticket.sh` を変えた版は完了の承認に回らなくなり、依頼者が承認の場で見落としても検査を外した `ticket.sh` では閉じられない。PDH が入れたほかのパスと同じ道に乗せるだけなので、製品の開発手順と、ベースのブランチで `pdh-update` する入れ替えの手順は変わらない。
    - Q1=2 AC 3件に加え、ベースのブランチに入ったあとの書き換えにも気づく（`install.py` が lock に `ticket.sh` の sha256 を記録し、`status`・`next` が照合して知らせる）。直接 close された後のチケットでも気づけるが、lock の形とインストーラーが変わり、`ticket.sh selfupdate` や `PDH_TICKET_SH` で別の `ticket.sh` を入れた製品でも知らせが出る。issue 194 で入れないと決めた「閉じたあとの検査」にあたる。
    - Q1=3 直さずに、この道を known-limits に書いて受け入れる（観察した発生は0件）。
    - Q1=4 ほか（自由記述。AC の直し方を書いてください）。
    
    返事を受けたら first-agreement の行に記録し、`./ticket.sh start` で実装に進みます。

## Q1 closed | human | 2026-12-16T03:26:23Z@7eecbbc8e53577e4281cd8fd07f6ead58ab46874 | Q1. PDH（GitHub issue 198「チケットの枝で製品のルートの ticket.sh を書き換えると、close は PDH の検査を通らずに squash し、PDH は気づかない」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1040）
    Q1=1（会話の Q1040=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 3件で進める。直接 close する道とその後のチケットも気づかないことは known-limits に書く。監督の理由: issue 195 で入れた仕組みに ticket.sh を数え入れるだけで規則も手順も変わらない。Q1040=2 は issue 194 で入れないと決めた「閉じたあとの検査」にあたり、lock の形も変わる。Q1040=3 は依頼者の「バグチケは全部進めて」に合わない）

