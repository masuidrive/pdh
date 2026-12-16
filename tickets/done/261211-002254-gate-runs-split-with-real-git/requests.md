## Q1 open | human | 2026-12-11T00:52:36Z#human-agreement | pdh（GitHub issue 202）: 全体試験の gate の部分を速くし、偽の claude・codex を置くチケットの完了条件（AC）を決めてください
    pdh（GitHub issue 202）: 全体試験の gate の部分を速くし、偽の claude・codex を置くチケットの完了条件（AC）を決めてください
    
    ## 背景と理由
    
    macOS で全体試験（`bash scripts/test-all.sh`）を回すと、gate の試験の部分だけで 15〜30 分かかります。PM は1つのチケットで全体試験を何度も待つので、その時間がそのまま積もります（Brief の「AC に要る以上の時間をかけられる」）。
    
    今の main（2da93bfa。GitHub issue 200 の整理が入った版）で PM が確かめたこと:
    
    - `/usr/bin/git` は xcrun を通って本体の git を起こす中継で、1回 9.3〜10.5 ms かかります。本体を直接起こすと 3.6〜3.9 ms でした。
    - 本体へのシンボリックリンクだけを置くと、git が自分の場所をリンクの場所から求めるため、`git init` の枝が master になります。3つの変数（`GIT_EXEC_PATH`・`GIT_TEMPLATE_DIR`・`GIT_CONFIG_SYSTEM`）を設定すると、枝・`.git/` の中身・設定の出どころが `/usr/bin/git` と同じになりました。
    - gate の試験は 321 件です。1本の process で順に回すと 986 秒でした。8本の process に分けて本体の git で回すと 106 秒（約 11%）で、すべて通りました（同じ時刻に起こした。load average 約 18）。Docker の ubuntu のコンテナ（root でない利用者）では、8本で 37.5 秒、1本で 198 秒で、どちらもすべて通りました。
    - gate の外の残り（tests/ の unittest など）は 195 秒です。直したあとの全体試験は約 5 分になる見込みです。
    - 呼ばれたら記録して失敗する偽の `claude`・`codex` を PATH の先頭に置いて全体試験を回すと、すべて通り、偽のファイルは1回も呼ばれませんでした。今の試験の結果は変わりません。
    
    ## 依頼者が決めた向き（監督が渡した 12/11 の会話の答え Q772=1・Q773=1）
    
    - macOS で xcrun の中継を通さず git の本体を使う直しと、gate の試験を 4〜8 本の process に分けて同時に回す直しを、1枚のチケットで進める。
    - 全体試験を始めるスクリプトが、呼ばれたら名前を出して失敗する偽の claude・codex を PATH の先頭に置く直しも、このチケットに含める。
    - 場面の前半を写す案は GitHub issue 200 が入ったあとに別に決める。status が ready を子の process で起こす件は GitHub issue 203 で扱い、このチケットでは扱わない。
    
    GitHub issue 202 の本文（監督が書いたもので、依頼者の言葉ではない）は、測った直し方として、本体の git を3つの変数と一緒に PATH の先頭に置くことと、gate を 4〜8 本に分けることを挙げています。
    
    ## PM が解釈して足したこと
    
    - process の数を「`os.cpu_count()` と 8 の小さいほう」にしました。答えの上限（8 本）を守り、CPU の少ない機械で CPU より多く起こさないためです。この機械と Docker では 8 本、GitHub Actions（4 CPU）では 4 本になります。
    - 偽の `claude`・`codex` は、呼ばれた行を記録し、全体試験の最後に1行でもあれば全体試験を失敗にします。worker は背景で起こされるので、その失敗を試験が拾わずに通ることがあり、名前を出して失敗するだけでは気づけない場面が残るためです。
    - `/etc/gitconfig` がある macOS では、本体の git の直しを入れません。`GIT_CONFIG_SYSTEM` を替えると `/etc/gitconfig` を読まなくなり、中継と違う設定で試験が回るためです（この機械には `/etc/gitconfig` がありません）。
    - 試験の中身を変えないことを AC に入れました（`tests/gate/` の下のファイルを変えない、回す試験の名前の集まりが同じ、失敗を拾う場面が今と同じ）。gate が誤りを見逃す形に変わると、通っていない試験が通ったと記録されるためです（Brief の許せない失敗）。
    
    ## 完了条件（AC）
    
    - macOS（`uname -s` が `Darwin`）で、`bash scripts/test-all.sh` を起こした環境の PATH で最初に見つかる `git` が `/usr/bin/git`（xcrun を通って本体の git を起こす中継）で、`xcrun --find git` が実行できるファイル（本体）のパスを返し、`/etc/gitconfig` が無いとき、全体試験は試験を始める前に、本体へのシンボリックリンクを `git` という名前で1つだけ入れたディレクトリを PATH の先頭に置き、`GIT_EXEC_PATH` を本体の `--exec-path` の値に、`GIT_TEMPLATE_DIR` と `GIT_CONFIG_SYSTEM` を本体の2つ上のディレクトリの `share/git-core/templates` と `share/git-core/gitconfig` に設定する（git は自分の場所をリンクの場所から求めるので、3つを設定しないと `git init` の枝が master になる）。このとき、全体試験の中で PATH から起こした `git` は中継を通らずに本体が動き、空のディレクトリで `git init` すると、`git symbolic-ref HEAD` の出力、`.git/` の下のファイルの一覧と中身、`git config --list --show-origin` の出力、`git --exec-path` の出力が、同じ機械で全体試験の外から同じ HOME で `/usr/bin/git` を使って同じ操作をしたときと同じになる。上の条件のどれかが成り立たないとき（Linux と Docker のコンテナはここに入る）、全体試験は PATH の `git` と3つの変数を変えない。全体試験の中で試験が `/usr/bin/git` か本体を名指しで起こす場面と、PATH を替えて先頭のリンクを外して起こす場面では、本体が Xcode の `share/git-core/gitconfig` を2回読み、`git config --list` にその項目が2行ずつ出る（値は同じ）
    - `bash scripts/test-all.sh` は、どの OS でも、試験を始める前に、`claude` と `codex` という名前の偽の実行ファイルを PATH の先頭に置く。偽のファイルは呼ばれると、呼ばれた名前と作業ディレクトリと引数を1行で標準エラーに出し、同じ行を全体試験が作る一時ディレクトリ（全体試験が終わるときに消す）の記録のファイルに足し、0 以外で終わる。全体試験の途中で偽のファイルが1回でも呼ばれたら、全体試験は、ほかの試験が全部通っていても 0 以外で終わり、`test-all: all checks passed` を出さず、終わる前に記録の行をすべて標準エラーに出す。試験が自分で用意した `claude`・`codex` を PATH の前に足して起こす場面では、今と同じくその試験のファイルが呼ばれる
    - 全体試験の gate の部分（`tools/test-shared-gate.sh`）は、直す前の版と同じ並べ方の一時ディレクトリを1つ作り、`python3 -B -m unittest discover -s tests/gate -p 'test_pdh*.py'` が集める試験を、試験の名前ごとに、`os.cpu_count()` と 8 の小さいほうの数の process に分け、その一時ディレクトリで同時に回す。回す試験の名前の集まりは直す前の版が回す集まりと同じで、1件も重ねず抜かさない（各 process が回した試験の名前を集めて、直す前の版の discover の一覧と比べて確かめる）。`tests/gate/` の下のファイルはこのチケットで変えない
    - 分けて回した gate の部分は、1件でも試験が fail か error になったとき（import できない試験のファイルを含む）と、分けた process のどれかが0以外で終わるか signal で止まったときに、0 以外で終わり、全体試験はそこで止まる。そのとき、fail・error になった試験の名前と traceback を含む、その process の出力を表示する。全部通ったときは、process の数と、走った試験の数（skip を含む）と、skip の数を1行で出す
    - この macOS の機械で、直す前の版（このチケットの変更だけを除いた版）と直したあとの版の `PDH_SUITE_RERUN=1 bash scripts/test-all.sh`（通った記録があっても本体を回す）を同時に起こし、それぞれの全体の経過時間と、その中の gate の部分（`tools/test-shared-gate.sh` を起こしてから終わるまで）の経過時間を測り、起こしたときと終わったときの load average を添えて証拠に書く。直したあとの gate の部分が直す前の gate の部分の 4 分の 1 以下なら満たし、4 分の 1 を超えたら、止めて依頼者に戻す
    - 直したあとの版の `PDH_SUITE_RERUN=1 bash scripts/test-all.sh` が、この macOS の機械で続けて3回回して3回とも通り、Docker の ubuntu 24.04 のコンテナ（Python 3.12・git・zsh が入ったもの。root でない利用者で回す）で1回回して通る。どちらの回でも、gate の部分が出す1行の process の数が、その環境の `os.cpu_count()` と 8 の小さいほうになる（証拠に `os.cpu_count()` の値を書く）
    
    ## 今回やらないこと
    
    - `github-bot/` は変えません（依頼者の決まり「coding botは触らなくていい」）。
    - 製品に配る `scripts/`・`checks/`・`skills/` は変えません。変えるのはこの repo の全体試験の入口（`tools/`）だけです。
    - gate の外の試験（tests/ の unittest 134 件、195 秒）は分けません。git の直しは全体試験全体に効きます。
    - 場面の前半を写す案（あとで別に決める）と、GitHub issue 203（status が ready を子の process で起こす件）は扱いません。
    
    ## 確かめられなかった前提
    
    - 待ち時間の長さを見る試験（lock の待ち、stop hook の 20 秒前後など）が、分けて回したときの負荷で落ちないかは、1回ずつしか見ていません。AC の6つ目（macOS で続けて3回）で確かめます。落ちたら `tests/gate/` を変えずに直せるかを調べ、変える必要があれば止めて聞き直します。
    - Docker で全体試験の全部を回すことは、まだしていません（gate だけ回した）。
    - `/etc/gitconfig` がある macOS と、Xcode が無く Command Line Tools だけの macOS は見ていません（前者は直しを入れない条件にしました）。
    - Docker を root で回すと、書き込みの拒否を確かめる gate の試験が2件落ちます。root は書き込みを拒まれないためで、分けて回すかどうかによらず、今の版でも同じです。AC は root でない利用者で回すと書きました。
    
    ## AC の読み手の指摘と扱い
    
    会話を引き継がない読み手（ac-read-1）の指摘で、AC の文を直しました。主なもの: (1) 3つの変数を設定すると設定の項目が2行ずつ出ると指摘されました。読み手は本体を名指しで起こして測っていました。AC の形（リンクだけを入れたディレクトリ）では1行ずつで、`/usr/bin/git` と同じでした。そのことが分かるように AC を書き直しました。(2) `scripts/test-all.sh` は通った記録がある版では試験を回さずに通るので、時間の比較と3回の回に `PDH_SUITE_RERUN=1` を付けました。(3) 分けて回ったことを、gate の部分が出す1行の process の数で見るようにしました。
    
    読み手が挙げた、AC が扱っていない場面（GitHub Actions の runner、製品の全体試験、`gh` や外部の API、worker の engine）は、AC に足していません。どれも今の版で正しく動き、この issue の起きることを直すのに要らないので、起票も known-limits への記入もしません。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）この AC で進める。理由: 依頼者の決めた3つの直しをそのまま AC にし、試験の中身と失敗を拾う力を変えないことを AC で縛ります。全体試験を待つ時間が約 20 分から約 5 分に縮む見込みです（Brief の「AC に要る以上の時間をかけられる」）。
    - Q1=2 直してほしい所を書く（自由記述）。たとえば process の数を固定したい、`/etc/gitconfig` がある機械でも直しを入れたい、偽の CLI を記録せず失敗だけにしたい、など。
    
    Q1=1 と返していただければ、記録して `./ticket.sh start` し、worktree で試験の計画と実装に進みます。

## Q1 closed | human | 2026-12-11T01:04:21Z@408dd968795616f3b792d487043a18763c7ebd82 | pdh（GitHub issue 202）: 全体試験の gate の部分を速くし、偽の claude・codex を置くチケットの完了条件（AC）を決めてください
    Q780=1（記録の Q1。12/11、依頼者の原文「1」。この AC で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-11T02:44:19Z#question | pdh（GitHub issue 202）: 利用者の git の設定に init.templateDir があるとき、全体試験で git の本体を使う直しを入れるかを決めてください
    pdh（GitHub issue 202）: 利用者の git の設定に init.templateDir があるとき、全体試験で git の本体を使う直しを入れるかを決めてください
    
    ## 背景と理由
    
    このチケットは、合意した AC（Q780=1）で実装しました。全体試験の gate の部分は、直す前の 984 秒が 119 秒（12%）になりました。同じ時刻に起こして比べています。この macOS で3回続けて回して3回とも通り、Docker の ubuntu でも通りました。差分の読み手の指摘はありません。
    
    反例の読み手が、AC の1つ目に反する場面を1つ見つけました。PM も同じことを確かめています。
    
    - AC の1つ目は、全体試験の中で PATH から起こした git を本体へのリンクにし、`GIT_TEMPLATE_DIR` を Xcode の templates に設定すると決めています。同時に、空のディレクトリで `git init` した `.git/` の中身が、同じ HOME で `/usr/bin/git` を使ったときと同じになることも約束しています。
    - 利用者の `~/.gitconfig` に `init.templateDir`（git init で `.git/` に写す雛形の場所。チームの hook を配るのに使われる）があると、`/usr/bin/git` はその雛形を写します。一方、全体試験の中の git は環境変数の `GIT_TEMPLATE_DIR` を優先し、Xcode の雛形を写します。このため `.git/` の中身が食い違います。全体試験そのものは通ります。
    - `GIT_TEMPLATE_DIR` を設定しないと、リンクから起こした git は雛形の場所を見失います（`git init` が「templates not found」を出し、枝が master になる）。設定はやめられません。
    - 起こした環境にすでに `GIT_EXEC_PATH`・`GIT_TEMPLATE_DIR`・`GIT_CONFIG_SYSTEM` のどれかがあるときも、全体試験が上書きするので、同じ形で食い違います。コードを読んで確かめただけで、試してはいません。
    - この機械の利用者の設定に `init.templateDir` はなく、3つの変数も設定されていません。
    
    AC の文が両立しない場面なので、AC の1つ目を変える必要があります。変え方を決めてください。
    
    ## 依頼と返し方
    
    - Q2=1（推奨）AC の1つ目の条件に「起こした環境で `/usr/bin/git config --get init.templateDir` が何も出さず、3つの変数のどれも設定されていないとき」を足します。当てはまらない機械では、`/etc/gitconfig` があるときと同じく git の直しを入れず、全体試験は今の中継のまま回します。得るもの: 「全体試験の中の git は、普段の `/usr/bin/git` と同じに動く」という AC の約束が、どの機械でも守られます。この機械では今と同じく速くなります（設定がないため）。失うもの: `init.templateDir` を設定している機械では git の分だけ速くなりません（gate を分けて回す直しは効きます）。足すコードは条件の1つです。
    - Q2=2 git の直しは入れたままにし、AC の1つ目に「`init.templateDir` の設定や3つの変数があっても、全体試験の中の git は Xcode の雛形を使い、`.git/` の中身が `/usr/bin/git` と違う」と書いて、docs/known-limits.md に1行足します。得るもの: どの機械でも git の分まで速くなります。失うもの: 試験が作る repo は、利用者が普段使う git と違う雛形（チームの hook が無い）で作られます。今の gate の試験はその hook に頼っていませんが、頼る試験が足されると、全体試験の中と外で結果が変わります。
    - Q2=3 そのほか（自由記述）
    
    推奨の理由: Brief の許せない失敗は「確かめていない AC があるのに完了と言われる」です。全体試験の中の git が外と違う動きをすると、外で動くものが全体試験で確かめたことになりません。1 はその食い違いを、速さを少し譲るだけで避けられます。
    
    Q2=1 か 2 と返していただければ、AC の1つ目を書き直して再合意を記録し、実装に戻ります。Q2=1 なら条件を1つ足して試験を加え、証拠と全体試験を取り直します。Q2=2 なら known-limits の1行と、その形を見張る試験を足します。どちらの場合も、そのあと完了の承認を聞きます。

## Q2 updated | human | 2026-12-11T02:44:35Z | pdh（GitHub issue 202）: 利用者の git の設定に init.templateDir があるとき、全体試験で git の本体を使う直しを入れるかを決めてください
    pdh（GitHub issue 202）: 利用者の git の設定に init.templateDir があるとき、全体試験で git の本体を使う直しを入れるかを決めてください
    
    ## 背景と理由
    
    このチケットは、合意した AC（Q780=1）で実装しました。全体試験の gate の部分は、直す前の 984 秒が 119 秒（12%）になりました。同じ時刻に起こして比べています。この macOS で3回続けて回して3回とも通り、Docker の ubuntu でも通りました。差分の読み手の指摘はありません。
    
    反例の読み手が、AC の1つ目に反する場面を1つ見つけました。PM も同じことを確かめています。
    
    - AC の1つ目は、全体試験の中で PATH から起こした git を本体へのリンクにし、`GIT_TEMPLATE_DIR` を Xcode の templates に設定すると決めています。同時に、空のディレクトリで `git init` した `.git/` の中身が、同じ HOME で `/usr/bin/git` を使ったときと同じになることも約束しています。
    - 利用者の `~/.gitconfig` に `init.templateDir`（git init で `.git/` に写す雛形の場所。チームの hook を配るのに使われる）があると、`/usr/bin/git` はその雛形を写します。一方、全体試験の中の git は環境変数の `GIT_TEMPLATE_DIR` を優先し、Xcode の雛形を写します。このため `.git/` の中身が食い違います。全体試験そのものは通ります。
    - `GIT_TEMPLATE_DIR` を設定しないと、リンクから起こした git は雛形の場所を見失います（`git init` が「templates not found」を出し、枝が master になる）。設定はやめられません。
    - 起こした環境にすでに `GIT_EXEC_PATH`・`GIT_TEMPLATE_DIR`・`GIT_CONFIG_SYSTEM` のどれかがあるときも、全体試験が上書きするので、同じ形で食い違います。コードを読んで確かめただけで、試してはいません。
    - この機械の利用者の設定に `init.templateDir` はなく、3つの変数も設定されていません。
    
    AC の文が両立しない場面なので、AC の1つ目を変える必要があります。変え方を決めてください。
    
    ## 依頼者が決めた向き（監督が渡した会話の答え）
    
    - 12/11 の Q772=1: macOS で xcrun の中継を通さず git の本体を使う直しと、gate の試験を 4〜8 本の process に分けて同時に回す直しを、1枚のチケットで進める。
    - 12/11 の Q780=1: 合意した AC で進める。AC の1つ目は、全体試験の中の git の出力と `.git/` の中身が、同じ HOME の `/usr/bin/git` と同じになることを約束している。
    
    ## PM が解釈して足したこと
    
    - 食い違いの元は、AC の1つ目が手段（`GIT_TEMPLATE_DIR` を Xcode の templates にする）と結果（`/usr/bin/git` と同じ）の両方を約束していることです。どちらを残すかで案が分かれます。
    - 3つの変数がすでに設定されている場面は、反例の読み手が挙げたものではありません。PM がコードを読んで同じ形だと見たので、同じ問いに含めました。
    
    ## 今の AC の1つ目（原文）
    
    - macOS（`uname -s` が `Darwin`）で、`bash scripts/test-all.sh` を起こした環境の PATH で最初に見つかる `git` が `/usr/bin/git`（xcrun を通って本体の git を起こす中継）で、`xcrun --find git` が実行できるファイル（本体）のパスを返し、`/etc/gitconfig` が無いとき、全体試験は試験を始める前に、本体へのシンボリックリンクを `git` という名前で1つだけ入れたディレクトリを PATH の先頭に置き、`GIT_EXEC_PATH` を本体の `--exec-path` の値に、`GIT_TEMPLATE_DIR` と `GIT_CONFIG_SYSTEM` を本体の2つ上のディレクトリの `share/git-core/templates` と `share/git-core/gitconfig` に設定する（git は自分の場所をリンクの場所から求めるので、3つを設定しないと `git init` の枝が master になる）。このとき、全体試験の中で PATH から起こした `git` は中継を通らずに本体が動き、空のディレクトリで `git init` すると、`git symbolic-ref HEAD` の出力、`.git/` の下のファイルの一覧と中身、`git config --list --show-origin` の出力、`git --exec-path` の出力が、同じ機械で全体試験の外から同じ HOME で `/usr/bin/git` を使って同じ操作をしたときと同じになる。上の条件のどれかが成り立たないとき（Linux と Docker のコンテナはここに入る）、全体試験は PATH の `git` と3つの変数を変えない。全体試験の中で試験が `/usr/bin/git` か本体を名指しで起こす場面と、PATH を替えて先頭のリンクを外して起こす場面では、本体が Xcode の `share/git-core/gitconfig` を2回読み、`git config --list` にその項目が2行ずつ出る（値は同じ）
    
    ## Q2=1 を選んだときの AC の1つ目
    
    - macOS（`uname -s` が `Darwin`）で、`bash scripts/test-all.sh` を起こした環境の PATH で最初に見つかる `git` が `/usr/bin/git`（xcrun を通って本体の git を起こす中継）で、`xcrun --find git` が実行できるファイル（本体）のパスを返し、`/etc/gitconfig` が無く、起こした環境で `/usr/bin/git config --get init.templateDir` が何も出さず、`GIT_EXEC_PATH`・`GIT_TEMPLATE_DIR`・`GIT_CONFIG_SYSTEM` のどれも設定されていないとき、全体試験は試験を始める前に、本体へのシンボリックリンクを `git` という名前で1つだけ入れたディレクトリを PATH の先頭に置き、`GIT_EXEC_PATH` を本体の `--exec-path` の値に、`GIT_TEMPLATE_DIR` と `GIT_CONFIG_SYSTEM` を本体の2つ上のディレクトリの `share/git-core/templates` と `share/git-core/gitconfig` に設定する（git は自分の場所をリンクの場所から求めるので、3つを設定しないと `git init` の枝が master になる）。このとき、全体試験の中で PATH から起こした `git` は中継を通らずに本体が動き、空のディレクトリで `git init` すると、`git symbolic-ref HEAD` の出力、`.git/` の下のファイルの一覧と中身、`git config --list --show-origin` の出力、`git --exec-path` の出力が、同じ機械で全体試験の外から同じ HOME で `/usr/bin/git` を使って同じ操作をしたときと同じになる。上の条件のどれかが成り立たないとき（Linux と Docker のコンテナはここに入る）、全体試験は PATH の `git` と3つの変数を変えない。全体試験の中で試験が `/usr/bin/git` か本体を名指しで起こす場面と、PATH を替えて先頭のリンクを外して起こす場面では、本体が Xcode の `share/git-core/gitconfig` を2回読み、`git config --list` にその項目が2行ずつ出る（値は同じ）
    
    ## Q2=2 を選んだときの AC の1つ目
    
    - macOS（`uname -s` が `Darwin`）で、`bash scripts/test-all.sh` を起こした環境の PATH で最初に見つかる `git` が `/usr/bin/git`（xcrun を通って本体の git を起こす中継）で、`xcrun --find git` が実行できるファイル（本体）のパスを返し、`/etc/gitconfig` が無いとき、全体試験は試験を始める前に、本体へのシンボリックリンクを `git` という名前で1つだけ入れたディレクトリを PATH の先頭に置き、`GIT_EXEC_PATH` を本体の `--exec-path` の値に、`GIT_TEMPLATE_DIR` と `GIT_CONFIG_SYSTEM` を本体の2つ上のディレクトリの `share/git-core/templates` と `share/git-core/gitconfig` に設定する（git は自分の場所をリンクの場所から求めるので、3つを設定しないと `git init` の枝が master になる）。このとき、全体試験の中で PATH から起こした `git` は中継を通らずに本体が動き、空のディレクトリで `git init` すると、`git symbolic-ref HEAD` の出力、`.git/` の下のファイルの一覧と中身（起こした環境の git の設定に `init.templateDir` があるときと、起こした環境に3つの変数のどれかがあるときは除く。そのとき全体試験の中の git は Xcode の雛形を写し、3つの変数は全体試験が設定した値になる）、`git config --list --show-origin` の出力、`git --exec-path` の出力が、同じ機械で全体試験の外から同じ HOME で `/usr/bin/git` を使って同じ操作をしたときと同じになる。上の条件のどれかが成り立たないとき（Linux と Docker のコンテナはここに入る）、全体試験は PATH の `git` と3つの変数を変えない。全体試験の中で試験が `/usr/bin/git` か本体を名指しで起こす場面と、PATH を替えて先頭のリンクを外して起こす場面では、本体が Xcode の `share/git-core/gitconfig` を2回読み、`git config --list` にその項目が2行ずつ出る（値は同じ）
    
    docs/known-limits.md に足す1行（Q2=2 のとき）: 「macOS の全体試験で、利用者の git の設定に `init.templateDir` があるか、3つの変数がすでにあると、全体試験の中の `git init` は Xcode の雛形を写し、`.git/` の中身が `/usr/bin/git` と違う / 試験が作る repo に利用者の雛形（チームの hook など）が入らない / 雛形に頼る試験は、試験の中で `--template` を渡す / 雛形に頼る試験が足されたら見直す / `tools/test-all.sh` / 見張り: チケットの試験に倣って通常の試験を1つ置く」
    
    ## 依頼と返し方
    
    - Q2=1（推奨）AC の1つ目の条件に「起こした環境で `/usr/bin/git config --get init.templateDir` が何も出さず、3つの変数のどれも設定されていないとき」を足します。当てはまらない機械では、`/etc/gitconfig` があるときと同じく git の直しを入れず、全体試験は今の中継のまま回します。得るもの: 「全体試験の中の git は、普段の `/usr/bin/git` と同じに動く」という AC の約束が、どの機械でも守られます。この機械では今と同じく速くなります（設定がないため）。失うもの: `init.templateDir` を設定している機械では git の分だけ速くなりません（gate を分けて回す直しは効きます）。足すコードは条件の1つです。
    - Q2=2 git の直しは入れたままにし、AC の1つ目に「`init.templateDir` の設定や3つの変数があっても、全体試験の中の git は Xcode の雛形を使い、`.git/` の中身が `/usr/bin/git` と違う」と書いて、docs/known-limits.md に1行足します。得るもの: どの機械でも git の分まで速くなります。失うもの: 試験が作る repo は、利用者が普段使う git と違う雛形（チームの hook が無い）で作られます。今の gate の試験はその hook に頼っていませんが、頼る試験が足されると、全体試験の中と外で結果が変わります。
    - Q2=3 そのほか（自由記述）
    
    推奨の理由: Brief の許せない失敗は「確かめていない AC があるのに完了と言われる」です。全体試験の中の git が外と違う動きをすると、外で動くものが全体試験で確かめたことになりません。1 はその食い違いを、速さを少し譲るだけで避けられます。
    
    Q2=1 か 2 と返していただければ、AC の1つ目を書き直して再合意を記録し、実装に戻ります。Q2=1 なら条件を1つ足して試験を加え、証拠と全体試験を取り直します。Q2=2 なら known-limits の1行と、その形を見張る試験を足します。どちらの場合も、そのあと完了の承認を聞きます。

## Q2 closed | human | 2026-12-11T05:49:09Z@7e472236e78d9eb01d8331e9176b3cec9985eac3 | pdh（GitHub issue 202）: 利用者の git の設定に init.templateDir があるとき、全体試験で git の本体を使う直しを入れるかを決めてください
    Q781=1（記録の Q2。12/11、依頼者の原文「1」。AC1 の条件に、起こした環境で /usr/bin/git config --get init.templateDir が何も出さず、3つの変数のどれも設定されていないことを足す。監督が伝えた依頼者の答え）

## Q3 open | human | 2026-12-11T06:35:36Z#approval | pdh（GitHub issue 202）: 全体試験の gate を分けて回し、macOS で git の本体を使い、偽の claude・codex を置くチケットを閉じてよいか決めてください
    pdh（GitHub issue 202）: 全体試験の gate を分けて回し、macOS で git の本体を使い、偽の claude・codex を置くチケットを閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    対象: pdh を直す人が、この repo の worktree で `bash scripts/test-all.sh`（全体試験）を回す場面。製品に配る `scripts/`・`checks/`・`skills/`、`pdh/`、`github-bot/`、`tests/gate/` は変えていません。変えたのは `tools/`（全体試験の入口）と、通常の試験 `tests/test_shared_gate_runner.py` 1件の追加です。
    
    1. gate の部分（321 件）を、`os.cpu_count()` と 8 の小さいほうの数の process に分けて同時に回します。この macOS では、同じ時刻に起こして比べた gate の部分が、直す前の 1041.8 秒から 161.1 秒（15.5%）になり、全体試験は 310.4 秒で通りました。続けて回した3回は 231〜248 秒です。
    2. macOS で条件がそろうとき（PATH の git が `/usr/bin/git`、Xcode の本体がある、`/etc/gitconfig` が無い、利用者の設定に `init.templateDir` が無い、`GIT_EXEC_PATH`・`GIT_TEMPLATE_DIR`・`GIT_CONFIG_SYSTEM` のどれも無い）、全体試験の中の git は xcrun の中継を通らずに本体を起こします。結果は `/usr/bin/git` と同じです。条件がそろわない機械では、今の中継のまま回します（12/11 の Q781=1 で足した条件を含む）。
    3. 全体試験は偽の `claude`・`codex` を PATH の先頭に置きます。試験が本物を呼ぶと、呼ばれた名前・作業ディレクトリ・引数を記録し、ほかが全部通っていても全体試験を失敗にします。今の試験は1回も呼びませんでした。
    4. gate の試験が1件でも fail・error になったとき（import できないファイルを含む）や、分けた process が signal で止まったときは、全体試験がそこで止まり、その process の出力を表示します。
    
    ## 利用者が確かめる方法
    
    - この worktree（または close 後の main）で `PDH_SUITE_RERUN=1 bash scripts/test-all.sh` を打ちます。最後に `test-all: all checks passed` が出て、途中に `shared gate: 8 processes, 321 tests, 0 skipped`（CPU が 8 未満の機械では CPU の数）が出れば成功です。この macOS で約4〜5分です。
    - git の本体が使われていることは、チケットの試験 `bash tickets/261211-002254-gate-runs-split-with-real-git/tests/test-ticket-local.sh` で確かめられます（9件、約100秒。macOS 向けの4件は Linux では一部 skip します）。
    
    ## AC ごとの証拠（候補版 0e352b5c で観察。製品のコードは今の版まで同じ）
    
    - AC1（git の本体）: チケットの試験4件が通りました。条件がそろうと4つの出力と `.git/` の中身が `/usr/bin/git` と同じでした。条件の外の5つの形（Linux、別の git、xcrun の失敗2つ、`/etc/gitconfig`）と、改訂で足した6つの形（3つの変数のどれか、空の `GIT_TEMPLATE_DIR`、HOME と `XDG_CONFIG_HOME` の `init.templateDir`）では、PATH の git も変数も変えませんでした。反例の場面（`init.templateDir` の雛形の `hooks/pre-commit`）も、全体試験の中で `/usr/bin/git` と同じに入りました。判定を1つずつ外した写しでは、試験が落ちました。
    - AC2（偽の CLI）: 直接呼ぶ形と、背景で呼んで失敗を捨てる形の両方で全体試験が 0 以外で終わりました。合格の行は出ず、記録の行が出て、一時ディレクトリは消えました。試験が自分で用意した claude・codex は、そのまま呼ばれました。
    - AC3（分け方）: 分けた process が回した名前は、直す前の discover の一覧と同じ 321 件で、重なりも抜けもありませんでした。process は8本（`os.cpu_count()` 16）です。`tests/gate` の差分は空です。
    - AC4（失敗を拾う力）: fail、error、import できないファイル、SIGKILL の4つとも全体試験が止まりました。前の3つでは試験の名前と traceback が出ました。全部通ると process・試験・skip の数の1行が出ました。
    - AC5（時間）: gate の部分は直す前 1041.8 秒、直したあと 161.1 秒（15.5%）で、4分の1以下です。load average は起こしたとき 13.3、終わったとき 8.2（直す前）と 8.4（直したあと）でした。直す前の版は `PDH_SUITE_RERUN=1` が内側の試験に伝わって 21 件が落ち、そこで止まります（直す前の版では毎回）。
    - AC6（安定）: この macOS で3回続けて通りました。Docker の ubuntu 24.04（root でない利用者、jq を足し `--init`）でも1回通り、`shared gate: 8 processes, 321 tests, 1 skipped` でした（`os.cpu_count()` 16）。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手（review-1）は、利用者の設定に `init.templateDir` があると全体試験の中の雛形が違うことを見つけました。依頼者の Q781=1 で AC1 を改訂し、直しました。修正の読み手（review-3）の指摘は0件です。判定を1つずつ外した写しで、試験が落ちることも確かめています。
    - 差分の読み手（review-2）の指摘は0件です。review-2 は確かめる途中で本物の claude を引数 `a b` で1回起こしました（前の報告に書いたとおり）。
    
    ## 全体試験
    
    `pdh.py next` の suite-2 が 49c5ba60 で全体試験を回し、通りました（`shared gate: 8 processes, 321 tests, 0 skipped`）。
    
    ## 承認の前に知っておいてほしいこと
    
    - 改訂の前の候補版で、この macOS で回した7回のうち1回、gate の8本の1本が signal 15 で止まり、全体試験が失敗しました。送り手は分かっていません。改訂のあとの6回（AC5、AC6 の3回、Docker、suite-2）では起きていません。起きても全体試験は失敗として止まり、通ったことにはなりません。困るのは回し直しの時間（約4分）です。もう一度起きたら、止まった process と同じ時刻に動いていた process を調べます。
    - `/etc/gitconfig` がある macOS、Command Line Tools だけの macOS、`init.templateDir` を設定した実際の機械での全体試験の通しは見ていません（チケットの試験で条件の外に入ることだけを確かめました）。
    - Linux で、チケットの新しい試験が偽の `uname`・`xcrun` で通ることは試していません。Docker の全体試験は通っています。
    
    ## 起票の候補（監督が依頼者に聞くので、PM は起票していません）
    
    - Docker の ubuntu のイメージ（pdh144-ubuntu-py:local）に jq が無く、tools/test-bot-attachments.sh が `jq: command not found` で落ちる。頻度: Docker で全体試験を回すたび。1回の損失: 全体試験がそこで止まり、残りを確かめられない（約2分）。回避: `apt-get install jq`。見直す時: Docker で全体試験を回す手順を常設するとき。
    - `docker run` を `--init` 無しで回すと、PID 1 が子を回収しないので、`test_pdh_worker.WorkerTest.test_running_killed_and_lost_workers_are_told_apart` が zombie のまま RUNNING で 10 秒たって落ちる（直す前の版でも同じ）。頻度: `--init` 無しで回すたび。1回の損失: その1件が落ちて全体試験が止まる。回避: `docker run --init`。見直す時: Docker か CI のコンテナで全体試験を回す手順を常設するとき。
    
    ## 依頼と返し方
    
    - Q3=1（推奨）承認して閉じる。理由: AC の6つすべてに今の版の証拠があり、全体試験を待つ時間が約20分（gate の約17分と残りの約3分）から約5分になりました。PM が全体試験を待つ時間が減ります（Brief の「AC に要る以上の時間をかけられる」）。試験の中身と失敗を拾う力は変えていません。
    - Q3=2 直してほしい所を書く（自由記述）。
    
    Q3=1 と返していただければ、承認を記録し、監督が示す手順で close します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fb61557ef73f99d7ae3d03b02a7919e4d6639382`。初回合意の版 `3ed96fd31993acd44fb409e71ead65611e73bf10`。再合意で改訂した版 `ffc02f03ab9220b218b6bcfff3d3c22a50dd3019`。
    - 全体試験を通した版（`suite-pass`）`49c5ba60d5ebbfe33b5e878e64e36c05ab2d8c47`。その版から候補版までに変わったファイルは `tickets/261211-002254-gate-runs-split-with-real-git/evidence.md`、`tickets/261211-002254-gate-runs-split-with-real-git/progress.md`、`tickets/261211-002254-gate-runs-split-with-real-git/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-12T09:52:27Z@5b14cccc17b0200066dcf8106310e9ae594522f8 | pdh（GitHub issue 202）: 全体試験の gate を分けて回し、macOS で git の本体を使い、偽の claude・codex を置くチケットを閉じてよいか決めてください
    Q782=1（記録の Q3。12/12、依頼者の原文「782=1」。承認して閉じる。監督が伝えた依頼者の答え）

