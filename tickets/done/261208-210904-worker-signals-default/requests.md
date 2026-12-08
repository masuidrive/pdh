## Q1 open | human | 2026-12-08T21:17:02Z#human-agreement | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    依頼者が 12/09 に起票した issue です。導入先の製品で、`pdh.py next` の全体試験だけが、自分に SIGINT を送って終了値 130 を期待する試験で毎回落ちました（手で回すと通ります）。
    
    今のコードで確かめたこと（main の使い捨ての clone で、macOS と Ubuntu 24.04 の docker で再現しました）:
    
    - `scripts/spawn-worker.sh` は、worker の子（全体試験、実装の worker、読み手）を、job control の無い非対話の bash から `&` で起こします。そう起こされた子は SIGINT と SIGQUIT を無視して始まり、その下の製品の試験まで引き継がれます。bash の `trap` では戻せません。
    - issue の本文は、入口が supervisor を `setsid … &` で起こす所（483 行。Linux だけ）を原因に挙げていますが、supervisor が子を起こす所（285・287 行、混雑のあとの 447・452 行）も同じ `&` です。そのため `setsid` の無い macOS でも同じことが起きます。
    - `next` の全体試験の中で製品の試験が `sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` を走らせると、今は macOS でも Linux でも `$?` が 0 になり、全体試験が落ちます。手で打つと 130 と 131 です。
    - 試しに直した版（子を起こす4か所で、SIGINT と SIGQUIT を既定の扱いに戻してから `exec` する `python3 -c` を通す版。issue の「直し方の候補」の1つ目）では、macOS でも Linux でも 130 と 131 になりました。全体試験も通りました。混雑のあとの再開と起動し直しでも既定の扱いになり、`tests/spawn-worker/test-spawn-worker-resume.sh` の79件も通りました。
    
    このチケットが終わると、PDH を入れた製品の人（会話で頼む人も、`pdh.py next` を回す GitHub の bot に任せる人も）は、製品にシグナルで止めたときの終了値や後片付けを確かめる試験があっても、`next` の全体試験で手で回したときと同じ結果を受け取ります。手で回す回避策を取らずに `suite-pass` まで進めます。落ちた原因を「負荷で落ちる不安定な試験」と取り違えることもなくなります。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 会話の Q373 の答え（原文）:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。監督はこの issue をこれに当てて始めました。
    - issue 181 の本文（依頼者が書いたもの）の「影響」:「SIGINT・SIGQUIT の扱いを試す製品の試験（シグナルで止めたときの終了値・後片付けなど）が、`next` の全体試験でだけ落ちる」「`next` の経路で `suite-pass` を書けず、PM は手で回す回避策を取ることになる」。AC はこの逆を起点にしました。
    - issue 181 の本文の「直し方の候補」:「worker の子を起こす直前に、SIGINT と SIGQUIT を既定の扱いに戻す。bash 自身では戻せないので、`exec` で引き継げる外の道具を使う」（例として `python3 -c '… signal.SIG_DFL …; os.execvp(…)'` と、macOS に無い `env --default-signal`）。直し方を AC には書いていません。
    
    **完了条件（AC の全文）**
    
    - `pdh.py next` が起こす全体試験の `scripts/test-all.sh` は、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（`pdh.py next` を起こしたプロセスがそれらを無視していても同じ）。`setsid` がある Linux でも `setsid` が無い macOS でも、全体試験の中で製品の試験が `sh -c 'kill -INT $$'` を走らせるとシェルの `$?` は 130 に、`sh -c 'kill -QUIT $$'` を走らせると 131 になり、SIGINT・SIGQUIT を無視していないシェルから `./scripts/test-all.sh` を手で打ったときと同じ値になる（直す前の版では、どちらも 0）。
    - `scripts/spawn-worker.sh` が `--` のあとのコマンドとして起こすプロセスは、全体試験のほかの、実装の worker と読み手として起こす `codex`・`claude` でも、混雑のあとに再開する `codex exec` と起動し直す `codex exec review` でも、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（spawn-worker.sh を起こしたプロセスがそれらを無視していても同じ。直す前の版では、どれも無視して始まる）。
    
    **PM が解釈して足したこと**
    
    - AC1 で、製品の試験から見える値として `sh -c` の `$?`（130・131）を書きました。Ubuntu の bash 5.2 は、既定の扱いでも `bash -c 'kill -QUIT $$'` で終わらず 0 を返すので、bash ではなく `sh` にしました。
    - AC2 に、全体試験のほかに spawn-worker.sh が起こすもの（実装の worker、読み手、混雑のあとの再開と起動し直し）を入れました。issue の件名が「spawn-worker.sh が起こす worker は」で、子を起こす4か所はどれも同じ作りなので、同じ直しが要ります。実装の worker が回す製品の試験も同じ形で落ちえます。
    - AC1・AC2 に「起こしたプロセスがそれらを無視していても同じ」を入れました。呼んだ側（CI や agent の shell tool など）が無視していても同じことが起き、直し方も呼んだ側を見分けないためです。
    - 会話を引き継がない読み手に AC を読ませ、AC1 を2か所直しました。
      - 既定の扱いで始まるのを `scripts/test-all.sh` に限りました（製品の試験が自分で `&` や `nohup` を使った子は、手で打っても無視して始まるため）。
      - 比べるのを `sh -c` の `$?` だけにし、「端末から打ったときと同じ」を「手で打ったときと同じ値」に狭めました（stdin と端末の違いは known-limits にすでにあります）。
    - 読み手のほかの指摘は AC に入れず、known-limits にも書かず、起票もしません。理由は `progress.md` の `ac-read` の行にあります。
      - macOS で supervisor に SIGINT を送ると、今は子が走り続け、直すと止まります。supervisor は受けたシグナルを子へ送るように書かれているので、意図どおりになるだけで、今できていることは落ちません。
      - 呼んだ側の端末で ^C を押しても worker が止まらないことは、直すと「別の session・process group に出すこと」だけで守られます。このチケットの変更で壊していないかを確かめる場面として、試験の計画に入れます。試しの版で、呼んだ側の group に SIGINT と SIGQUIT を送っても worker が止まらないことは、macOS と Linux で確かめてあります。
    
    **今回やらないこと**
    
    - supervisor 自身のシグナルの扱い。Linux では supervisor 自身が SIGINT を無視していて、178 行の INT の trap は効きません。ただ、PDH に supervisor へ SIGINT を送る呼び出し元は無く、issue の起きることにも関わりません。
    - この repo の `pdh/scripts/spawn-worker.sh`（製品として入れた写し）。close のあとの入れ替えの commit で変わります。
    - 変えるのは `scripts/spawn-worker.sh` と試験の見込みです。DB の構造や、spawn-worker.sh の引数・出力・終了コードは変えません。`github-bot/` も変えません（bot も `pdh.py next` を通してこの直しを受けます）。
    
    **確かめられなかった前提**: 本物の `codex`・`claude` は起こしていません。AC が約束するのは spawn-worker.sh が起こすプロセスまでで、`codex`・`claude` がその下で起こす子のシグナルの扱いは確かめていません。GitHub Actions の runner の実物でも回していません（push しないため）。Linux は Ubuntu 24.04 の docker で確かめました。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。製品にシグナルを試す試験があっても、`next` の全体試験が手で回したときと同じ結果になり、回避策なしで `suite-pass` まで進めます。落ちた原因を負荷や不安定さと取り違えて時間をかけることもなくなります（Brief の「AC に要る以上の時間をかけられる」を避けます）。
    2. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T21:18:01Z@a63cf8937a2837287557d85400c93792a09a8225 | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    Q600=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) AC1 は issue 181 の『影響』の逆（next の全体試験でも、SIGINT・SIGQUIT を試す製品の試験が手で回したときと同じ結果になる）を、そのまま確かめられる形にしたもの。(2) AC2 は、依頼者が issue に書いた直し方『worker の子を起こす直前に、SIGINT と SIGQUIT を既定の扱いに戻す』の範囲で、子を起こす4か所すべてに当てたもの。(3) 依頼者が Q373 で『ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して』と決めている。(4) Brief の差分は無い（チケットの起票は Brief を変えた ee615ba のあと）。(5) 監督が確かめた: scope.md の2つの AC が依頼の文と同じ、ac-check 2行と ac-read 1行がある、main の check-links が通る。

## Q2 open | human | 2026-12-08T22:16:28Z#approval | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 候補版を閉じてよいか、完了を承認してください。
    PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 候補版を閉じてよいか、完了を承認してください。
    
    **このチケットで達成したこと**
    
    - 対象: PDH を入れた製品の人。会話で頼む人も、`pdh.py next` を回す GitHub の bot に任せる人も含みます。macOS（`setsid` 無し）と Linux（`setsid` あり）の両方が当たります。
    - できるようになったこと: 製品の試験に、SIGINT・SIGQUIT で止めたときの終了値や後片付けを確かめるものがあっても、`pdh.py next` の全体試験で手で回したときと同じ結果が出ます。手で回す回避策なしで `suite-pass` まで進めます。`next` を起こした側（CI や agent の shell tool など）が SIGINT・SIGQUIT を無視していても同じです。
    - 実装の worker と読み手として起こす `codex`・`claude` も、SIGINT・SIGQUIT を無視しない既定の扱いで始まります。混雑のあとの再開と起動し直しでも同じです。
    
    **変えたこと**
    
    - `scripts/spawn-worker.sh` が子を起こす4か所（初回の起動、混雑のあとの `codex exec` の再開、`codex exec review` の起動し直し）を、新しい関数 `exec_worker` に通しました。`exec_worker` は、子の中で python3 が SIGINT と SIGQUIT を既定の扱いに戻し、同じ pid のまま目的のコマンドを `exec` します。issue の「直し方の候補」の1つ目です。
    - python3 を挟むことで変わってしまう所は、元に戻しています。
      - python3 が起動時に自分で無視する SIGPIPE・SIGXFSZ も既定の扱いに戻します。
      - `LC_ALL` を保ちます。
      - 起こすコマンドが見つからないときや実行できないときは bash に任せ、終了コード（127・126）と stderr の文面を直す前と同じにします。
    - 試験を足しました。
      - `tests/gate/test_pdh_status.py` の `test_suite_worker_starts_with_default_int_and_quit`。`next` を起こした側が SIGINT・SIGQUIT を無視している場面は `test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them` です。
      - `tests/spawn-worker/test-spawn-worker-resume.sh` の「SIGINT・SIGQUIT を無視する親から起動」の3場面（exec・review・claude）。
    - 変えていないもの: supervisor 自身のシグナルの扱い、spawn-worker.sh の引数・出力のファイル・終了コード、この repo の `pdh/` の写し（close のあとの入れ替えで変わります）、`github-bot/`、Brief、`docs/known-limits.md`。
    
    **AC ごとの証拠**（確かめた版は 671410a。そこから候補版までに変わったのはチケットの記録だけです）
    
    - AC1（`next` の全体試験の SIGINT・SIGQUIT）: 製品の入口の `pdh.py next` から全体試験を起こしました。全体試験の中の `sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` の `$?` は 130 と 131 で、手で打った回と同じ出力になり、`suite-pass` が記録されました。macOS では自動の試験2件で、Ubuntu 24.04 の docker（bash 5.2、`setsid` あり）でも同じ2件が通りました。scripts を初回合意の版 ada609a に戻すと、両方の OS で `int=0 quit=0` になり、全体試験は rc=9 で落ちます。
    - AC2（spawn-worker.sh が起こすほかのプロセス）: SIGINT・SIGQUIT を無視した親から spawn-worker.sh を起こし、偽の `codex`・`claude` に起動時の扱いを記録させました。初回、再開、起動し直しのどの回も既定の扱いでした。macOS は 82 cases、docker は 98 cases が通りました。spawn-worker.sh を ada609a に戻すと、5回とも無視して始まり、試験が落ちます。
    - 直す前と同じであることも確かめました。両方の OS で ada609a と並べて比べています。
      - 終了コード: 見つからないコマンドは 127、実行権の無いファイルは 126、shebang の無いファイルは 0。
      - そのほか: `--stdin` の中身、子の環境、子の SIGPIPE の扱い。
      - 試験: 呼んだ側の process group を止めても worker が走り続ける試験と、端末と stdin を持たない試験が通ります。
    
    **全体試験**: 671410a で `scripts/test-all.sh` が exit 0（`test-all: all checks passed`）。
    
    **レビュー**
    
    - 反例の読み手: AC の範囲内では反例を見つけられませんでした。いちばん近い候補として挙げた場面（下の起票の候補）は、PM が直す前の版と今の版で試し、同じ動きでした。AC の範囲外なので直していません。
    - 差分の読み手: コードレビューの定義の5つの観点では指摘はありませんでした。読み手は、両方の OS で、AC の試験が今の版で通り、直す前の版で落ちることを自分でも回して確かめています。指摘の外として挙げた2点（呼んだ側が SIGPIPE を無視していたときの違いと、python3 が pyenv などの shim のとき）は、AC に無い使われ方なので直していません。shim の点は、`next` の経路では直す前と変わりません（`pdh.py` 自体が同じ shim を通って起動するため）。
    
    **起票の候補**（GitHub には起票していません）
    
    1. SIGINT・SIGQUIT を無視した親から PDH のヘルパー付きの `./scripts/test-all.sh` を手で打つと、通った記録が残ります。そのあとの `next` は、全体試験を起こさずにその記録で `suite-pass` を書きます。ヘルパーが記録を使い回すかを決めるときに、シグナルの扱いは比べていないためです。直す前の版でも同じです。
       - 頻度: まれ。無視した親から手で打ち、しかもシグナルを試す試験がそこで落ちない場合だけです。130 を期待する試験なら、その回は落ちて記録が残りません。
       - 1回の損失: 小。シグナルに頼る試験の結果が、無視した親での結果のまま使われます。
       - いつ見直すか: SIGINT・SIGQUIT を無視した shell tool で手で回した記録が使い回され、`next` で回した結果と食い違った例が報告されたとき。known-limits の「環境変数などほかの値が異なる回も成功を記録する」の行と一緒に扱うのがよいと考えます。
    
    **未確認のこと**
    
    - 本物の `codex`・`claude` は起こしていません。AC が約束するのは spawn-worker.sh が起こすプロセスまでで、`codex`・`claude` がその下で起こす子のシグナルの扱いは確かめていません。
    - GitHub Actions の runner の実物では回していません（push しないため）。Linux は Ubuntu 24.04 の docker で確かめました。
    - docker の bind mount の上で gate の試験を回すと、呼んだ側の group を止める試験だけが、今の版でも直す前の版でも rc=126 で落ちました。container の中のファイルシステムに写して回すと、両方の版で通ります。実行の環境によるもので、この変更とは関係ありません。
    
    **利用者が確かめる方法**
    
    - 準備: PDH の配布元の repo で、このチケットの worktree（ブランチ `features/261208-210904-worker-signals-default`）を開きます。
    - 操作: `bash tickets/261208-210904-worker-signals-default/tests/gate-junit.sh /tmp/r.xml test_pdh_status.NextTest.test_suite_worker_starts_with_default_int_and_quit test_pdh_status.NextTest.test_suite_worker_starts_with_default_int_and_quit_when_caller_ignores_them` を打ちます。
    - 成功の印: 2件とも OK です。先頭に `GATE_SCRIPTS_REVISION=ada609a` を付けると、2件とも `int=0 quit=0` で落ちます。
    - 再開の場面は `bash tickets/261208-210904-worker-signals-default/tests/resume-junit.sh /tmp/r2.xml` で確かめられます。「SIGINT・SIGQUIT を無視する親から起動」の3行が PASS になれば成功です。
    
    **依頼と返し方**
    
    1. (推奨) 下の「機械で確かめたこと」の候補版で閉じる。シグナルを試す製品の試験が `next` の全体試験でも手で回したときと同じ結果になることを、両方の OS で、直す前の版と比べて確かめてあります。回避策なしで `suite-pass` まで進めるようになります（Brief の「AC に要る以上の時間をかけられる」を避けます）。
    2. 差し戻す（理由を書く）。
    
    `Q2=1` のように返してください。1 なら承認を記録し、監督から close の番を受けて `./ticket.sh close` します。2 なら理由に当たるステップへ戻ります。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `8ee94ad1501a12ba3652bf0184b121e061a76f53`。初回合意の版 `ada609a8255ac80d064c02ea6b935d2d41f29d4c`。
    - 全体試験を通した版（`suite-pass`）`671410a72b41af5539d2f2d9375d1870a9ab3a28`。その版から候補版までに変わったファイルは `tickets/261208-210904-worker-signals-default/evidence.md`、`tickets/261208-210904-worker-signals-default/progress.md`、`tickets/261208-210904-worker-signals-default/suite-pass`、`tickets/261208-210904-worker-signals-default/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-08T22:17:53Z@4afb2cf6db7dc90c7b53836afee185a9a9fd9a9a | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 候補版を閉じてよいか、完了を承認してください。
    Q601=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は scripts/spawn-worker.sh と試験2つだけで、AC1・AC2 と合う。Brief・PRINCIPLES・known-limits・github-bot/・pdh/ の差分は無い。(2) git merge-tree で main とも、並行している #172・#178・#180 の branch ともぶつからない。(3) チケットの gate-junit.sh で足した gate の2件を回すと、GATE_SCRIPTS_REVISION=8ee94ad では通り、ada609a（初回合意の版）では落ちる（failures=2）。(4) 全体試験 suite-1 は 671410a で rc 0（test-all: all checks passed）、671410a と 8ee94ad は tickets の外で同じ。(5) scope.md に『など』は無い。依頼者は Q373 で『ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して』と決めている。

