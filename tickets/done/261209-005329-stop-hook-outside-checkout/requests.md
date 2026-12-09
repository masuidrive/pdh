## Q1 open | human | 2026-12-09T00:58:46Z#human-agreement | PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットを «会話が触ったチケット» と数えて関係の無い終了を止める誤りの直しの、完了条件（AC）に合意してください。
    PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットを «会話が触ったチケット» と数えて関係の無い終了を止める誤りの直しの、完了条件（AC）に合意してください。
    
    ## 何が起きていて、何を決めてほしいか
    
    - Stop hook は、会話の記録から «会話が触ったチケット» をチケットの名前だけで集め、コマンドがどの checkout で動いたかを見ません。そのため、製品を一時ディレクトリに clone してその中で同じ名前のチケットに触っただけで、製品のそのチケットを会話のチケットと数え、何日もあとの関係の無い終了を止めます（issue 183。導入先で 12/08 に7回止めた）。
    - main 843347b の hook で、使い捨ての製品（チケットを2つ start したもの）に issue の «再現» の2通りと、Codex の `workdir` の形と、«何が起きたか» の形（会話が別のチケットを閉じたあと、X を製品の外でだけ触っている）を渡し、4つとも «まだ止まれません（1/3 回目）» で X を調べることを再現しました。
    - 決めてほしいのは、下の7つの AC と、AC に入れない場面を known-limits に1行書くことで進めてよいかです。
    
    ## 依頼者がすでに決めた向き（出典つき）
    
    - 12/09 の会話: 「183なおしてpush」。push はこのチケットの外で、監督が扱います。
    - issue 183 は依頼者が起票したものです。末尾の «案» には、依頼者が「参考です。直し方は PDH で決めてください」と書いています。案は次の2つです。
      - 製品の checkout とその worktree の外へ `cd` したコマンド（Codex では `workdir`）は、触ったチケットに数えない。
      - この会話が `./ticket.sh close` を実行したら、それより前に触ったチケットを数えない。
    - 依頼者の決まり「coding botは触らなくていい」: `github-bot/` は変えません。
    
    ## PM が解釈して決めたこと
    
    - 案の1つ目を採ります（1つ目の AC）。issue の本文によると、導入先でこの案だけを入れて本物の記録で試したとき、止めた3つの時刻のどれでも X を選びませんでした。案の2つ目だけでは 08:22 の終了を止めたままです。
    - 案の2つ目は AC に入れず、今の版でも同じ動きの制約として `docs/known-limits.md` に1行書きます（下の «AC のほかにすること»）。issue の起きることを直すのに要らず、まれで1回の損失が小さいためです。依頼者自身の案なので、AC に入れる選択肢も下の返し方に置きました。
    - 案の1つ目を、`cd` のほかに、書き先が絶対パスのファイル（Claude Code の Write・Edit と、リダイレクトの書き先）にも当てます。clone の中の `tickets/X/` に Write で書くと、`cd` をしなくても同じ誤りが起きるためです。
    - 製品の外でだけ PDH のコマンドを実行した会話は、PDH のコマンドを実行していない会話と同じに扱います。こうしないと、issue の «再現» の記録で、hook は X を選ばなくなる代わりに «どのチケットか決められません» で1回止めます。
    - `./ticket.sh close` は、どこで動いても今までどおり数えます。close のあとで worktree を消したとき、close を製品の外と数えると、GitHub issue 112 の直し（閉じたあとに残ったチケットで止めない）が効かなくなるためです。
    - worktree は `git worktree list` が挙げるもので決めます。失敗したときと 5 秒で終わらないときは、直す前と同じに数えます（6つ目の AC）。
    - 製品の外と正しく見分けない形が残ります。直す前と同じに数える（止める側の）形が4つ、製品の中なのに外と数える（通す側の）形が2つで、7つ目の AC で known-limits に書きます。どれも issue の起きることを直すのに要らないためです。
    
    ## AC の全文（`tickets/261209-005329-stop-hook-outside-checkout/scope.md`）
    
    1. Stop hook は、会話の記録のコマンドのうち製品の外で動いた部分を、会話が触ったチケットにも、会話が実行した PDH のコマンドにも数えない。製品の外とは、hook が調べる製品の checkout と、その repo で `git worktree list` が挙げる worktree の、どれの下にも無いディレクトリ。製品の外で動いた部分は次の2つ: (1) 書き先が絶対パスのファイル（シェルのリダイレクトと `tee` の書き先、Claude Code の Write・Edit・MultiEdit・NotebookEdit、Codex の apply_patch）は、その書き先が製品の外のもの。(2) それ以外の、コマンドの中のチケットの指定（`./ticket.sh start` と `--ticket-dir` の引数）・書き込み・PDH のコマンドは、同じコマンドの中でそれより前に最後に `cd` した絶対パスが製品の外のもの（Codex の `workdir` に渡した絶対パスは、コマンドの先頭の `cd` と同じに扱う）。`./ticket.sh close` は、どこで動いても、直す前と同じく会話のチケットを閉じたものとして数える
    2. GitHub issue 183 の «再現»: 製品の checkout に、start して閉じていないチケットが2件以上あり、その1件が X で、会話の記録が `cd <製品の外の絶対パス> && python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` の1行だけのとき、Stop hook は何も出力しない（止めない）。記録の1行が `cd <製品の外の絶対パス> && echo x >> tickets/X/progress.md && ./ticket.sh start X` のときも同じ。Codex CLI の記録で、`workdir` に製品の外の絶対パスを渡して `python3 pdh/scripts/pdh.py status --ticket-dir tickets/X` を実行した1行だけのときも同じ
    3. GitHub issue 183 の «何が起きたか» の、この会話が自分のチケットを閉じたあとの終了: 2つ目の AC の製品で、会話の記録に、別のチケット A を製品の checkout で `./ticket.sh start A` と `--ticket-dir tickets/A` で指したコマンドと、A の worktree の絶対パスへ `cd` して `./ticket.sh close` を実行したコマンドがあり（A は閉じていて `status` の候補に無い）、X を指すか X に書き込んだのは製品の外の絶対パスへ `cd` したコマンドだけのとき、Stop hook は何も出力しない
    4. 会話が製品の checkout かその worktree で X を触ったときは、直す前と同じく X を調べ、X が agent の番なら止める。触り方が、X の worktree の絶対パスへ `cd` して PDH のコマンドを実行したもの、`cd` をせずに `--ticket-dir tickets/X` で指したもの、製品の checkout の中の `tickets/X/` のファイルに Claude Code の Write で書いたもの、のどれでも同じ。同じ会話が X を製品の外でも触っていても同じ
    5. GitHub issue 112 の直しを保つ: `tickets/` を探して見つけたチケットを会話が触っていないときは、直す前と同じく止めない（見つけたチケットが1件で会話がほかのチケットだけを触っている場合と、見つけたチケットが2件以上で会話が触ったチケットが候補に無い場合）。製品の中で PDH のコマンドを実行し、触ったチケットが1つも無い会話は、直す前と同じく、見つけたチケットが1件ならそれを調べ、2件以上なら会話ごとに1回だけ止めて候補を渡す
    6. 製品の checkout で `git worktree list` が失敗したときと、5 秒で終わらないときは、製品の外を見分けず、直す前と同じに数える
    7. `INSTALL.md` の «Stop hook» の節の、触ったチケットの定義と、何もしない場合の「この会話が PDH のコマンドを実行していない」に、1つ目の AC の製品の外の決め方と、製品の外で動いた部分を数えないことを書く。`docs/known-limits.md` の、Stop hook が触ったチケットとして数えるものの行に、製品の外で動いても直す前と同じに数える形（相対パスの `cd`、前のコマンドから引き継いだ作業ディレクトリ、`cd` をせずに製品の外の `pdh/scripts/pdh.py` を絶対パスで呼ぶ形、製品の checkout の下に置いた clone）と、製品の中で動いても外と数える形（subshell の `( … )` の中で `cd` したあとに書いたコマンド、hook が動くまでに消えた worktree の中で動いたコマンド）を足す
    
    ## AC のほかにすること
    
    `docs/known-limits.md` に、次の制約を1行足します（`ticket.md` の «AC のほかにすること»）。
    
    - 何が起きるか: Stop hook は、会話が製品の checkout かその worktree で前に触ったチケットを、会話が自分のチケットを `./ticket.sh close` で閉じたあとも、会話が触ったチケットに数える。見つけたチケットが2件以上で、触ったチケットが候補のうち1つだけなら、そのチケットを調べる。
    - 影響: resume や compaction を重ねて長く続く会話で、前の作業で触って閉じずに残したチケットのために、関係の無い終了を3回まで止める。PM が `next:` に従うと、そのチケットの記録を書き換えるか、そのチケットについて人に聞く。
    - 回避: 前の作業のチケットを閉じるか、新しい会話で始める。
    - 再判断条件: 閉じる前に製品で触ったチケットで止めた会話が1件報告されたら、issue 183 の案の2つ目を入れる。
    - 対象: `scripts/pdh-stop-hook.py`。見張り: `tests/test_stop_hook.py` の試験。
    
    ## 今回やらないこと
    
    - issue の案の2つ目（上の known-limits の行にする）。
    - 7つ目の AC で known-limits に書く6つの形の直し。
    
    ## 確かめられなかった前提
    
    - issue の 08:22 の終了（会話が2つのチケットを起票する前）で止めないかは、その時までに会話が製品で触ったチケットで決まります。導入先の記録は非公開の repo にあり、読んでいません。issue の本文は、案の1つ目だけで3つの時刻のどれでも X を選ばなかったと書いています。
    
    ## PM が決まりで選んだこと（`progress.md` の `ac-read` の行と「PM が選んだ」の行）
    
    - AC の読み手（ac-read-1）の指摘で、1つ目の AC に MultiEdit を足し、close は場所を見ずに数えることを書き、2つ目の AC に Codex の `workdir` の場面を、6つ目の AC に 5 秒の打ち切りを、7つ目の AC に通す側の2つの形を足しました。
    - 読み手が挙げた「自分のチケットを閉じたあとも、前に製品で触ったチケットが残る」場面は、AC に入れず known-limits に書きます（上）。起票した issue はありません（PM の決まりで GitHub には書きません）。
    
    ## 返し方
    
    - Q1=1 この AC と known-limits の1行で進めてよい（推奨）。Brief の「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」に対し、頼んでいないチケットのために止められたり、そのチケットについて聞かれたりする元を、issue の «再現» と «何が起きたか» の形で断つためです。known-limits の1行（AC に入れない場面）も受け入れることになります。
    - Q1=2 案の2つ目（この会話が `./ticket.sh close` を実行したら、それより前に触ったチケットを数えない）も AC に入れる。known-limits の1行は書きません。閉じたあとに止める場面がさらに減ります。代わりに、閉じる前に製品で本当に作業していた別のチケットが agent の番のまま残っていても、閉じたあとは止めなくなります。
    - Q1=3 AC を変えてほしい（変えたい所を書いてください）。
    - 返事を受けたら、`first-agreement` の行に記録して `./ticket.sh start` し、実装に進みます。

## Q1 closed | human | 2026-12-09T01:00:04Z@78baa3d07cc418c5535c1d4232fa8b354360da88 | PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットを «会話が触ったチケット» と数えて関係の無い終了を止める誤りの直しの、完了条件（AC）に合意してください。
    Q1=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) 依頼者の言葉「183なおしてpush」と、issue 183 の «案» の但し書き「参考です。直し方は PDH で決めてください」（依頼者が書いた）。(2) issue の本文によると、案の1つ目だけで、止めた3つの時刻のどれでも X を選ばなかった。issue の起きることは、案の1つ目で直る。(3) pm-common の決まり「AC の読み手が挙げた場面は、issue の起きることを直すのに要るものだけを AC に入れ、それ以外は known-limits に書くか起票する」。案の2つ目を入れると、閉じる前に製品で本当に作業していたチケットでも止めなくなり、Brief の許せない失敗を防ぐ止め方を弱める向きになる。(4) known-limits の行は、pdh-file-issue の決まりどおり、依頼者が完了の承認の依頼で見て受け入れるかを決める。

## Q2 open | human | 2026-12-09T02:43:11Z#approval | PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットで関係の無い終了を止めないようにした直しを、閉じてよいかを決めてください。known-limits に足した2行（下にそのまま載せています）を受け入れるかも、この返事で決まります。
    PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットで関係の無い終了を止めないようにした直しを、閉じてよいかを決めてください。known-limits に足した2行（下にそのまま載せています）を受け入れるかも、この返事で決まります。
    
    ## このチケットで達成したこと
    
    - PDH を入れた製品で、Claude Code か Codex CLI の会話の途中で製品を別の場所に clone し、その中でチケットを start したり記録に書いたりしても、Stop hook はそのチケットを «会話が触ったチケット» に数えなくなりました。製品にある同じ名前のチケットのために、あとの関係の無い終了を止めません。
    - 製品の checkout と、その repo の worktree（`git worktree list` が挙げるもの）の中で触ったチケットは、今までどおり調べて止めます。
    - 結果を左右する条件: hook に渡す `cwd` が製品の checkout であること、製品が git の repo であること（`git worktree list` が失敗するか5秒で終わらないときは、直す前と同じに数えます）、`status` が閉じていないチケットを2件以上返すこと（issue の場面）。
    
    ### 利用者が確かめる方法
    
    - 製品の checkout で、チケットを2つ `./ticket.sh start` し、`python3 pdh/scripts/pdh.py status` が終了コード 13 で候補を返す状態にします。
    - 会話の記録（JSONL）を、issue 183 の «再現» の1行（`cd /tmp/scratch/clone && python3 pdh/scripts/pdh.py status --ticket-dir tickets/<X>`）だけにし、issue の «再現» にある hook の入力（`cwd` は製品の checkout）を `python3 scripts/pdh-stop-hook.py` の標準入力に渡します。何も出力されなければ成功です。直す前の hook は `{"decision": "block", …}` と `pdh-status: ticket=<X>` を出します。
    - 同じことを自動で行う試験: worktree で `python3 -m unittest tickets/261209-005329-stop-hook-outside-checkout/tests/test_real_product.py`（直す前と直したあとの hook を、本物の `status` と worktree の製品で比べます。5件）と `PYTHONPATH=. python3 -m unittest tests.test_stop_hook`（43件）。
    
    ## AC ごとの確かめ（`evidence.md` の行。製品のコードは 0bdb8f6 のもの。AC の証拠は b492327、反例と差分レビューと全体試験は b369caa で確かめた。どちらも製品のコードは 0bdb8f6 と同じ）
    
    1. 製品の外で動いた部分を数えない決め方（書き先の絶対パス、最後に `cd` した絶対パス、Codex の `workdir`、close は場所を見ない）: `CheckoutScopeTest` の8つの試験（外と中の対。MultiEdit・NotebookEdit・apply_patch・tee・リダイレクト、シェルの中の apply_patch、here-document、patch の本文の cd）で確かめました。
    2. issue の «再現» の2通りと Codex の `workdir` の形で止めない: `CheckoutScopeTest` と、本物の `status` の製品のチケット試験で、直す前は X で止め、直したあとは何も出力しないことを比べました。
    3. «何が起きたか» の形（別のチケットを閉じたあと、X を外でだけ触った）で止めない: 同じく両方の試験で比べました。
    4. 製品の中で触った X は今までどおり止める（worktree へ `cd`、`--ticket-dir`、Write、外と中の両方、`$(pwd)/tickets/X` への書き込み）: 両方の試験で、直す前と直したあとの両方が X で止まりました。
    5. GitHub issue 112 の直しを保つ: 既存の29件が期待を変えずに通り、git の repo の製品でも、触ったチケットが無い会話には「決められません」で1回だけ止めました。
    6. `git worktree list` が失敗・5秒で終わらないときは直す前と同じ: 25秒 sleep する git で X を調べて止め（5秒以上20秒未満）、git の repo でない製品の既存の試験も通りました。
    7. INSTALL.md と known-limits: コードと照らして読みました（observe の docs-read）。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1）: Codex のシェルの apply_patch で `workdir` が外のとき、相対パスの書き先を中と数える → 直しました（9018425）。
    - 差分の読み手（review-2）: 上と同じもの、`$(pwd)/tickets/X` への書き込みを数えなくなった、here-document の本文にだけ `pdh.py` があるコマンドを PDH のコマンドと数えなくなった（どちらもこのチケットで壊したもの）→ 3件とも直しました（9018425）。
    - 修正の差分の読み手（review-3）: patch の本文の `cd` の文で場所を取り違える（9018425 の直しで入った）→ 直しました（0bdb8f6）。
    - 修正の差分の読み手（review-4）: 指摘なし。修正差分の自動の読み直しは上限の2回で終わりました。
    - 全体試験: 1巡目 c1ca9a6、2巡目 9835a27、3巡目 b369caa の3回とも `test-all: all checks passed`。
    
    ## known-limits に足した行（受け入れを聞きます）
    
    下の «合意のあとに known-limits に足した行» の2行です。読みやすいように中身を分けて書きます。
    
    - 1行目（今の «触ったチケットとして数えるもの» の行に足した6つの形）
      - 製品の外で動いても、直す前と同じに数える（止める側の）形: 相対パスの `cd`、前のコマンドから引き継いだ作業ディレクトリ、`cd` をせずに製品の外の `pdh/scripts/pdh.py` を絶対パスで呼ぶ形、製品の checkout の下に置いた clone。
      - 製品の中で動いても、外と数える（通す側の）形: subshell の `( … )` の中で製品の外へ `cd` したあと同じコマンドで subshell の後ろに書いた操作、hook が動くまでに消えて一覧から外れた worktree の中で動いた操作。
    - 2行目（issue の案の2つ目の場面）: 会話が製品の中で前に触ったチケットは、自分のチケットを `./ticket.sh close` で閉じたあとも数えるので、長く続く会話で関係の無い終了を3回まで止めることがある。再判断条件は「閉じる前に製品で触ったチケットで止めた会話が1件報告されたら、案の2つ目を入れる」。
    
    ## 未確認のこと
    
    - 本物の Codex CLI の記録の形（シェルの apply_patch と `workdir`）は、手で作った記録で確かめただけです。
    - 導入先の会話の本物の記録では走らせていません（非公開の repo にあるため）。issue の 08:22 の終了で止めないかは、その時までに会話が製品で触ったチケットで決まります。
    - Linux では走らせていません（macOS だけ）。
    
    ## 起票の候補（GitHub には書いていません）
    
    - Codex の exec の道具に JavaScript の文字列で apply_patch を渡す形（改行が `\n` の2文字）では、patch の本文を伏せず、本文の `cd` の文で場所を切り替えることがあります（review-4 が挙げた。AC の場面の外）。頻度は未観察、1回の損失は最悪で関係の無い終了を3回まで止めるか、止めるべき終了を通すこと、見直すのは本物の Codex CLI の記録でこの形を1件見たとき、が案です。
    
    ## 返し方
    
    - Q2=1 下の候補版で閉じてよい。known-limits の2行も受け入れる（推奨）。issue の «再現» と «何が起きたか» の場面で止めないことと、製品の中の作業では今までどおり止めることを、AC ごとに試験で確かめたためです（Brief の「確かめていない AC があるのに完了と言われる」を避ける）。
    - Q2=2 閉じない。直してほしい所か、受け入れない known-limits の行を書いてください。
    - 返事を受けたら `approval` の行に記録し、監督から close の番を受けて `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - Stop hook が会話の触ったチケットとして数えるのは、PDH のコマンドが指定したもの、シェルのリダイレクトと `tee` の書き先、Claude Code の Write・Edit・MultiEdit・NotebookEdit と Codex の apply_patch で書いたもの、`./ticket.sh close` で閉じたものだけ。`./ticket.sh new` での起票（名前の日時がコマンドに無い）や、スクリプトが書いたファイル（`python3 - "$T"` など）は数えない。相対パスの `cd`、前のコマンドから引き継いだ作業ディレクトリ、`cd` をせずに製品の外の `pdh/scripts/pdh.py` を絶対パスで呼ぶ形、製品の checkout の下に置いた clone は、製品の外で動いても従来どおり数える。subshell の `( … )` の中で製品の外へ `cd` したあと、同じコマンドの中で subshell の後ろに書いた操作や、hook が動くまでに消えて一覧から外れた worktree の中で動いた操作は、製品の中で動いても外と数える / ほかのチケットを触った会話は、こうしてだけ触ったチケットが `tickets/` を探して見つかるものなら、そのチケットが agent の番でも止められずに終わる。触ったチケットが1つも無い会話は、今までどおり止める / `pdh.py status --ticket-dir` でチケットを指定する / 止めるべき会話を hook が通した報告が出たら、数える書き方を足す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_ticket_whose_files_the_session_wrote_is_one_it_works_on`
    - Stop hook は、会話が製品の checkout かその worktree で前に触ったチケットを、会話が自分のチケットを `./ticket.sh close` で閉じたあとも、会話が触ったチケットに数える。見つけたチケットが2件以上で、触ったチケットが候補のうち1つだけなら、そのチケットを調べる / resume や compaction を重ねて長く続く会話で、前の作業で触って閉じずに残したチケットのために、関係の無い終了を3回まで止める。PM が `next:` に従うと、そのチケットの記録を書き換えるか、そのチケットについて人に聞く / 前の作業のチケットを閉じるか、新しい会話で始める / 閉じる前に製品で触ったチケットで止めた会話が1件報告されたら、`./ticket.sh close` より前に触ったチケットを数えない形（GitHub issue 183 の案の2つ目）を入れる / `scripts/pdh-stop-hook.py` の `session_tickets`・`chosen` / 見張り: `tests/test_stop_hook.py` の `test_constraint_a_close_keeps_a_ticket_touched_earlier_inside`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e8124f17a8714b0f976dd7f571a2196218bb762b`。初回合意の版 `e7d6378c64586ee8fee5521a88275d9904d6af3a`。
    - 全体試験を通した版（`suite-pass`）`b369caa2a93dae3eae46bb59a232a87229308a45`。その版から候補版までに変わったファイルは `tickets/261209-005329-stop-hook-outside-checkout/evidence.md`、`tickets/261209-005329-stop-hook-outside-checkout/progress.md`、`tickets/261209-005329-stop-hook-outside-checkout/suite-pass`、`tickets/261209-005329-stop-hook-outside-checkout/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-09T02:49:15Z@a20186c62618bb4eb632640f932e66d64eeaddb3 | PDH（GitHub issue 183）: Stop hook が、製品の外の clone で触ったチケットで関係の無い終了を止めないようにした直しを、閉じてよいかを決めてください。known-limits に足した2行（下にそのまま載せています）を受け入れるかも、この返事で決まります。
    Q641=1（原文: 推奨）。依頼者の答え。承認する。known-limits の2行（製品の外を正しく見分けられない6つの形を足した行と、issue の案の2つ目の場面の行）も受け入れる。

