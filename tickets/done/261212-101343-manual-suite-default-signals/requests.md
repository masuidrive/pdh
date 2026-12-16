## Q1 open | human | 2026-12-12T10:19:42Z#human-agreement | pdh（GitHub issue 185）: 手で回した全体試験の記録を next が使い回す条件を直すチケットの、完了条件（AC）と直し方を決めてください
    pdh（GitHub issue 185）: 手で回した全体試験の記録を next が使い回す条件を直すチケットの、完了条件（AC）と直し方を決めてください
    
    ## 背景と理由
    
    PDH を入れた製品では、`./scripts/test-all.sh` を手で回して通ると通った記録が残り、同じ版で `pdh.py next` を打つと、next は全体試験を起こさずにその記録で `suite-pass` を書きます。next が自分で起こす全体試験は、SIGINT・SIGQUIT を既定の扱いに戻してから本体を回します（GitHub issue 181）。手で回す全体試験は、親が無視していれば無視したまま本体を回します。そのため、シグナルの扱いで結果が変わる試験を含む版は、next が回せば落ちるのに、手で回した記録で「通った」と記録されることがあります（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。
    
    今の main（0ec09752）で PM が確かめたこと:
    
    - issue の場面はまだ起きます。使い捨ての clone で、本体を「2つのシグナルが無視されているときだけ通る」ものにし、SIGINT・SIGQUIT を無視した python3 から手で回すと通って記録が残りました。続く `pdh.py next` は「全体試験の記録を使用した」を出して `suite-pass` を書き、全体試験を起こしませんでした（試験の部品で next まで通して確かめた）。
    - この agent の shell tool（Claude Code の Bash）は SIGQUIT を無視しています。PM が手で回す全体試験は、いつも「片方を無視した親」から回す形になります。
    - 本体を起こす所で子の SIGINT・SIGQUIT を既定に戻す直し（2行）を使い捨ての clone で試すと、無視した親から `./`・`bash`・`sh`・絶対パスのどの打ち方で回しても、本体の中は next の worker と同じ扱い（終了コード 130・131）になりました。2つのシグナルが無視されているときだけ通る本体は落ちて記録を残さず、既定の扱いで通る本体は通って記録を残し、次の回で使い回されました。
    
    見直す時期: issue の本文の「全体試験の記録を使い回す条件を変えるとき」は、GitHub issue 193 で条件が変わった 12/09 に来ています。
    
    ## 依頼者が決めた向き（監督が渡した 12/12 の会話の答え Q800=1）
    
    - GitHub issue 199・203・185・187 を並行して進める。199 を最初に閉じる。
    
    GitHub issue 185 の本文（監督が書いたもので、依頼者の言葉ではない）は、「本来は、next が起こす全体試験と同じ扱いで回した結果だけが使い回されるはず」と書いています。直し方は書いていません。
    
    ## PM が解釈して足したこと
    
    - 直し方を2つ比べ、手で回す全体試験も本体を SIGINT・SIGQUIT の既定の扱いで回す案（下の Q1=1）を AC にしました。もう1つは、無視した親から回した回は記録しない案（Q1=2）です。違いは「依頼と返し方」に書きました。
    - AC の3つ目で、既定の扱いで通る本体を無視した親から手で回したとき、記録を残して next が使い回すことを約束しました。PM が Claude Code から手で回した全体試験が、直したあとも使い回されることを確かめるためです。
    - `next --alternatives` は回していません。DB のスキーマも、`scripts/test-all.sh` の引数・出力・終了コードの決まりも変えないためです。
    
    ## 完了条件（AC）
    
    - ヘルパーの1行目を持つ `scripts/test-all.sh` を、SIGINT と SIGQUIT の片方か両方を無視した親から打ったとき（打ち方によらず、ヘルパーの1行目から本体が起こされる回のすべて。`./scripts/test-all.sh`、`bash scripts/test-all.sh`、`sh scripts/test-all.sh`、絶対パスはここに入る）、本体の試験の中で起こした `sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` の終了コードは、`pdh.py next` が起こす全体試験の worker の中と同じく 130 と 131 になる。どちらも無視しない親から打ったときも 130 と 131 になる（今と同じ）
    - GitHub issue 185 の場面（上の2つの終了コードがどちらも 0 のときだけ通る本体を、その版に通った記録が無いときに、SIGINT と SIGQUIT を無視した親から `PDH_SUITE_RERUN` を付けずに `./scripts/test-all.sh` で打つ）で、手で打った全体試験は 0 以外で終わり、通った記録を残さない。続けて同じ版で `pdh.py next` を打つと、「全体試験の記録を使用した」を出さず、`suite-pass` を書かず、全体試験の worker を起こす
    - 上の2つの終了コードが 130 と 131 のときに通る本体を、SIGINT と SIGQUIT を無視した親から `./scripts/test-all.sh` で打ったときは、本体が通り（今の版では本体の中が 0 と 0 になって落ちる）、手で打って通った回を記録する今の決まりのとおり通った記録を残し、続けて同じ版で打った `pdh.py next` は全体試験を起こさずに、その記録を使って `suite-pass` を書く
    
    ## 今回やらないこと
    
    - `github-bot/` は変えません（依頼者の決まり「coding botは触らなくていい」）。
    - SIGINT・SIGQUIT 以外のシグナル（SIGHUP・SIGTERM の無視など）で、手と next の扱いが食い違うかは扱いません。SIGPIPE などは手で回したときも Python が既定に戻すので食い違いません。SIGHUP・SIGTERM は確かめていないので、起票の候補として監督に報告します。
    - 製品の `scripts/test-all.sh` は変えません。製品の1行目が `pdh/scripts` のヘルパーを呼ぶので、`pdh-update` で `pdh/` を入れ替えれば直ります。
    
    ## 確かめられなかった前提
    
    - Codex CLI の shell tool と GitHub の bot（Actions）の親が、SIGINT・SIGQUIT を無視しているかは見ていません。AC は親の状態によらず同じ結果を約束するので、どちらでも AC は同じです。
    
    ## AC の読み手の指摘と扱い
    
    会話を引き継がない読み手（ac-read-1）の指摘で、AC の文を直しました: (1) 打ち方を `./` と `bash` に限らず、ヘルパーから本体が起こされる回のすべてにしました（直しは打ち方を見分けないので、AC をコードの範囲に合わせた。`sh` と絶対パスも打って確かめた）。(2) issue の場面に、その版に記録が無いことと `PDH_SUITE_RERUN` を付けないことを書きました。(3) 3つ目の AC の「今と同じく」を、今の版ではこの場面が落ちると分かる書き方にしました。
    
    読み手が挙げた、AC が扱っていない場面は AC に足していません。手で回した本体が Ctrl-C で止まるようになる点は、下の Q1=1 の失うものに書きました。SIGINT・SIGQUIT 以外のシグナルは上の「今回やらないこと」、`pdh-update` だけで直るかは上のとおり直ります。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）この AC で進める。手で回す全体試験も、本体を SIGINT・SIGQUIT の既定の扱いで回す。
      - 得るもの: 手で回した回が next の回と同じ扱いになり、残る記録はどちらで回しても同じ意味になります。PM が Claude Code から手で回して通った記録も、今までどおり使い回されます（Brief の「AC に要る以上の時間をかけられる」を避ける）。直しは本体を起こす所の1か所です。
      - 失うもの: 手で回した本体の扱いが変わります。たとえばスクリプトから `./scripts/test-all.sh &` で回して端末で Ctrl-C を押すと、今は回り続けますが、直したあとは止まります（落ちて記録が残らないだけで、誤って通ることはありません。next の worker は別のセッションで動くので影響を受けません）。
    - Q1=2 手で回す全体試験の扱いは変えず、SIGINT か SIGQUIT を無視した親から回した回は、通っても記録を残さない（AC の1つ目と3つ目をこの形に書き換える）。
      - 得るもの: 手で回した本体の扱いは今のままです。
      - 失うもの: Claude Code の Bash は SIGQUIT を無視しているので、PM が手で回して通った全体試験はすべて使い回されず、next が約 5 分の全体試験をもう1回回します（Brief の「AC に要る以上の時間をかけられる」に触れる）。
    - Q1=3 直してほしい所を書く（自由記述）。
    
    Q1=1 と返していただければ、記録して `./ticket.sh start` し、worktree で試験の計画と実装に進みます。

## Q1 closed | human | 2026-12-12T10:44:05Z@2ed88d72cf3c71d51511e3ad4e720211da39b56f | pdh（GitHub issue 185）: 手で回した全体試験の記録を next が使い回す条件を直すチケットの、完了条件（AC）と直し方を決めてください
    Q1=1（会話の Q830=1。12/12、依頼者の原文「推奨」。Q810・Q820・Q830・Q840 をまとめて推奨で答えた。この AC で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-12T11:01:11Z#approval | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 30daf8f8 で閉じてよいかを決めてください
    pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 30daf8f8 で閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で全体試験を手で回す PM や利用者のための変更です。SIGINT・SIGQUIT を無視した親（Claude Code の Bash は SIGQUIT を無視しています。CI、非対話シェルの `&` も同じ）から `scripts/test-all.sh` を手で回しても、本体の試験は `pdh.py next` が起こす全体試験と同じく、2つのシグナルを既定の扱いで受け取るようになりました。そのため next が使い回す手の記録は、next が回しても同じ結果になる回だけになります。シグナルの扱いで結果が変わる試験を含む版が、手で回した記録で「通った」と記録されることはなくなりました（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。
    
    - 打ち方は問いません。ヘルパーの1行目から本体が起こされる回のすべて（`./scripts/test-all.sh`、`bash`、`sh`、絶対パス）が対象です。
    - 既定の扱いで通る本体なら、手で回して通った記録はこれまでどおり残り、next が全体試験を起こさずに使い回します。Claude Code から手で回した全体試験も、待ち時間は増えません。
    - 変えたのは `scripts/pdh.py` の `suite_entry` の、本体を起こす1か所です（子の SIGINT・SIGQUIT を既定に戻す4行）。記録のキー、記録を書く条件、`scripts/spawn-worker.sh`、`scripts/pdh_next.py` は変えていません。製品の `scripts/test-all.sh` も変えないので、`pdh-update` で `pdh/` を入れ替えれば効きます。
    
    利用者が確かめる方法: 候補版の作業ツリーで、`tests/gate/test_pdh_status.py` の3つの試験（下の表）を `bash tickets/261212-101343-manual-suite-default-signals/tests/gate-junit.sh <出力先.xml> test_pdh_status.NextTest.<試験の名前>` で回すと、3つとも通ります。同じコマンドに `GATE_SCRIPTS_REVISION=304072f9`（初回合意の版の scripts）を付けて回すと、3つとも落ちます。
    
    ## AC ごとの確かめ（evidence.md。確かめた版は 538f0de9、製品は e5e4708f から変わっていない）
    
    | AC | 確かめたこと |
    |---|---|
    | 1. 無視した親から打っても本体の中が 130・131 | `test_manual_suite_starts_with_default_int_and_quit` が通った。親の状態4つ×打ち方4つの16通りすべてで `int=130 quit=131`。比べる相手の next の worker の中も 130・131。直す前の scripts では、無視した12通りで 0 が出て落ちた。Docker の ubuntu 24.04（sh は dash）でも通った |
    | 2. issue の場面で手の回が落ち、next が worker を起こす | `test_failed_manual_signal_suite_starts_a_worker_on_next` が通った。手の回は 0 以外で終わり、記録は0件。next は「全体試験の記録を使用した」を出さず、suite-pass を書かずに worker を起こし、その worker は exit 9 で落ちた。直す前の scripts では、手の回が通って記録が使い回された（issue の場面） |
    | 3. 既定の扱いで通る本体は記録が残り、next が使い回す | `test_successful_manual_signal_suite_is_reused_on_next` が通った。手の回は 0 で終わり、記録が残った。next は worker を起こさず、記録を使って suite-pass に HEAD を書いた。手の記録を使い回す既存の試験も通った。直す前の scripts では、手の回が落ちて記録が残らなかった |
    
    全体試験: 530f434d で next が回し、exit 0（`test-all: all checks passed`）で終わりました。suite-pass は 530f434d で、そのあとに変えたのはチケットの記録だけです。
    
    ## レビューの指摘と扱い
    
    - 差分の読み手（review-2）: 指摘なし。
    - 反例の読み手（review-1）: 15通りの打ち方と擬似端末の回を試し、AC を破る場面はありませんでした（判定 ok）。いちばん近い候補は、Linux で core の上限が unlimited で、core を作業ツリーに書く設定の環境です。この環境で `ulimit -c 0` の無い本体を回すと、SIGQUIT で死んだ `sh` が製品のルートに `core` を書きます。ヘルパーは「試験のあいだに tickets/ の外が変わった」を出して 1 で終わり、記録は残りません。これは、本体のあいだに作業ツリーが変わった回を記録しない今の決まり（GitHub issue 193）によるもので、記録しない側に倒れるだけです。誤って通る向きではありません。無視しない親から回した回は、直す前の版でも同じように落ちます。そのため PM の判断で、起票も known-limits への記入もしていません。回避は、本体で `ulimit -c 0` を打つことです。
    
    ## 未確認のことと懸念
    
    - 手で回した本体の扱いが変わりました。スクリプトから `./scripts/test-all.sh &` で回して端末で Ctrl-C を押すと、今までは回り続けましたが、これからは止まります（合意の問い Q830=1 で示した失うもの）。端末で実際に押して確かめてはいません。止まると落ちて記録が残らないだけです。
    - Codex CLI の shell tool と GitHub の bot（Actions）の親がシグナルを無視しているかは見ていません。AC は親の状態によらず同じ結果を約束するので、どちらでも結果は同じです。
    - このチケットで起票した issue はありません（SIGHUP・SIGTERM の候補は、監督の指示で起票していません）。
    
    ## 依頼と返し方
    
    - Q2=1 候補版 30daf8f8 で閉じてよい。
    - Q2=2 差し戻す（理由を書く）。
    
    Q2=1 と返していただければ、承認を記録し、監督から close の番を受けたあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `30daf8f8a7fff2710c5f9a4970097a838480deae`。初回合意の版 `304072f93863dd7cfa9b5d926a0bf08d69f1291b`。
    - 全体試験を通した版（`suite-pass`）`530f434de5112bc80adf29c21ea5b605f7c47a09`。その版から候補版までに変わったファイルは `tickets/261212-101343-manual-suite-default-signals/evidence.md`、`tickets/261212-101343-manual-suite-default-signals/progress.md`、`tickets/261212-101343-manual-suite-default-signals/suite-pass`、`tickets/261212-101343-manual-suite-default-signals/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-12T15:08:25Z | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 30daf8f8 で閉じてよいかを決めてください
    完了の承認を出す前に GitHub issue 199 が main に入ったので取り下げる。main を取り込み、取り直した候補版で出し直す（監督の指示、12/13）

## Q3 open | human | 2026-12-12T15:17:58Z#approval | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 1be36247 で閉じてよいかを決めてください（GitHub issue 199 を取り込んで取り直した版）
    pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 1be36247 で閉じてよいかを決めてください（GitHub issue 199 を取り込んで取り直した版）
    
    ## このチケットで達成したこと
    
    前に用意した承認の依頼（記録の Q2）は、依頼者に出す前に GitHub issue 199 が main に入ったので取り下げました。main（2be78f7e）を取り込み（ぶつかりなし。`product-brief.md` は変わっていない）、証拠・反例の確かめ・全体試験を取り直したのがこの候補版です。
    
    PDH を入れた製品で全体試験を手で回す PM や利用者のための変更です。SIGINT・SIGQUIT を無視した親（Claude Code の Bash は SIGQUIT を無視しています。CI、非対話シェルの `&` も同じ）から `scripts/test-all.sh` を手で回しても、本体の試験は `pdh.py next` が起こす全体試験と同じく、2つのシグナルを既定の扱いで受け取るようになりました。そのため next が使い回す手の記録は、next が回しても同じ結果になる回だけになります。シグナルの扱いで結果が変わる試験を含む版が、手で回した記録で「通った」と記録されることはなくなりました（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。
    
    - 打ち方は問いません。ヘルパーの1行目から本体が起こされる回のすべて（`./scripts/test-all.sh`、`bash`、`sh`、絶対パス）が対象です。
    - 既定の扱いで通る本体なら、手で回して通った記録はこれまでどおり残り、next が全体試験を起こさずに使い回します。Claude Code から手で回した全体試験も、待ち時間は増えません。
    - 変えたのは `scripts/pdh.py` の `suite_entry` の、本体を起こす1か所です（子の SIGINT・SIGQUIT を既定に戻す4行）。記録のキー、記録を書く条件、`scripts/spawn-worker.sh`、`scripts/pdh_next.py` は変えていません。製品の `scripts/test-all.sh` も変えないので、`pdh-update` で `pdh/` を入れ替えれば効きます。
    
    利用者が確かめる方法: 候補版の作業ツリーで、`tests/gate/test_pdh_status.py` の3つの試験（下の表）を `bash tickets/261212-101343-manual-suite-default-signals/tests/gate-junit.sh <出力先.xml> test_pdh_status.NextTest.<試験の名前>` で回すと、3つとも通ります。同じコマンドに `GATE_SCRIPTS_REVISION=2be78f7e`（取り込んだ main の scripts。このチケットの直しが無い）を付けて回すと、3つとも落ちます。
    
    ## AC ごとの確かめ（evidence.md。確かめた版は main を取り込んだあとの e35c203e）
    
    | AC | 確かめたこと |
    |---|---|
    | 1. 無視した親から打っても本体の中が 130・131 | `test_manual_suite_starts_with_default_int_and_quit` が通った。親の状態4つ×打ち方4つの16通りすべてで `int=130 quit=131`。比べる相手の next の worker の中も 130・131。直す前の scripts（2be78f7e） では、無視した12通りで 0 が出て落ちた。Docker の ubuntu 24.04（sh は dash）でも通った |
    | 2. issue の場面で手の回が落ち、next が worker を起こす | `test_failed_manual_signal_suite_starts_a_worker_on_next` が通った。手の回は 0 以外で終わり、記録は0件。next は「全体試験の記録を使用した」を出さず、suite-pass を書かずに worker を起こし、その worker は exit 9 で落ちた。直す前の scripts では、手の回が通って記録が使い回された（issue の場面） |
    | 3. 既定の扱いで通る本体は記録が残り、next が使い回す | `test_successful_manual_signal_suite_is_reused_on_next` が通った。手の回は 0 で終わり、記録が残った。next は worker を起こさず、記録を使って suite-pass に HEAD を書いた。手の記録を使い回す既存の試験も通った。直す前の scripts では、手の回が落ちて記録が残らなかった |
    
    全体試験: main を取り込んだあとの 10cb72f8 で next が回し、exit 0（`test-all: all checks passed`）で終わりました。suite-pass は 10cb72f8 で、そのあとに変えたのはチケットの記録だけです。
    
    ## レビューの指摘と扱い
    
    - 差分の読み手（review-2、取り込む前の 530f434d）: 指摘なし。取り込んだ変更はこのチケットの差分ではないので、next がこの結果をそのまま受け取りました。
    - 反例の読み手（review-1、取り込む前の 530f434d）: 15通りの打ち方と擬似端末の回を試し、AC を破る場面はありませんでした（判定 ok）。取り込んだあと、next の案内に従って読み手は起こし直さず、選ばれた場面を PM が取り込んだ版で試し直して同じ結果を見ました。いちばん近い候補は、Linux で core の上限が unlimited で、core を作業ツリーに書く設定の環境です。この環境で `ulimit -c 0` の無い本体を回すと、SIGQUIT で死んだ `sh` が製品のルートに `core` を書きます。ヘルパーは「試験のあいだに tickets/ の外が変わった」を出して 1 で終わり、記録は残りません。これは、本体のあいだに作業ツリーが変わった回を記録しない今の決まり（GitHub issue 193）によるもので、記録しない側に倒れるだけです。誤って通る向きではありません。無視しない親から回した回は、直す前の版でも同じように落ちます。そのため PM の判断で、起票も known-limits への記入もしていません。回避は、本体で `ulimit -c 0` を打つことです。
    
    ## 未確認のことと懸念
    
    - 手で回した本体の扱いが変わりました。スクリプトから `./scripts/test-all.sh &` で回して端末で Ctrl-C を押すと、今までは回り続けましたが、これからは止まります（合意の問い Q830=1 で示した失うもの）。端末で実際に押して確かめてはいません。止まると落ちて記録が残らないだけです。
    - Codex CLI の shell tool と GitHub の bot（Actions）の親がシグナルを無視しているかは見ていません。AC は親の状態によらず同じ結果を約束するので、どちらでも結果は同じです。
    - このチケットで起票した issue はありません（SIGHUP・SIGTERM の候補は、監督の指示で起票していません）。
    
    ## 依頼と返し方
    
    - Q3=1 候補版 1be36247 で閉じてよい。
    - Q3=2 差し戻す（理由を書く）。
    
    Q3=1 と返していただければ、承認を記録し、監督から close の番を受けたあとに `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `1be3624753f8738d3dbbec7658b3e2b6fc3acdba`。初回合意の版 `304072f93863dd7cfa9b5d926a0bf08d69f1291b`。
    - 全体試験を通した版（`suite-pass`）`10cb72f8fa020a04d435a534e112d2230b609245`。その版から候補版までに変わったファイルは `tickets/261212-101343-manual-suite-default-signals/progress.md`、`tickets/261212-101343-manual-suite-default-signals/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-12T15:20:09Z@2b44d1a3e1bda7cac69c8e508391304c25059b81 | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 1be36247 で閉じてよいかを決めてください（GitHub issue 199 を取り込んで取り直した版）
    Q3=1（会話の Q832=1。12/13、依頼者の原文「1」。候補版 1be36247 で閉じてよい。監督が伝えた依頼者の答え）

