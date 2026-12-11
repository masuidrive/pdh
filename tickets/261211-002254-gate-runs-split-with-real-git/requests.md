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

