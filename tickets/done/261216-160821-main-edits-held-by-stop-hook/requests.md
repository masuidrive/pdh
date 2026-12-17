## Q1 open | human | 2026-12-16T16:20:45Z#human-agreement | Q1. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを書き換えた会話を Stop hook が止める」の AC に合意してください
    Q1. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを書き換えた会話を Stop hook が止める」の AC に合意してください
    
    ## 背景と理由
    
    PDH を入れた製品で、agent がチケットも AC の合意も無いまま、main で製品のファイルを書き換えることがあります。今の Stop hook は、PDH のコマンドを一度も打っていない会話を調べないので、この書き換えを止めません。
    
    確かめたこと:
    - 再現: 使い捨ての製品の repo（今の main の配布元を install.py で導入）で、main のまま `calc.py` を書き換え、git が無視しない新しいファイルを置き、PDH のコマンドを含まない会話の記録で Stop hook を呼びました。hook は何も出さず、終了を止めませんでした。
    - 実際の agent（claude 2.1.340、`claude -p`）に、開発と言わない頼み方を2回試しました。2回とも製品の AGENTS.md の1行を読み、ファイルを変えずに合意を求めました。12/16 の失敗（製品の repo の外で1回）は、製品の repo の中では起きませんでした。走らせた2回は例として扱い、決める理由にはしません。
    
    ## 依頼者がすでに決めた向き（12/16 の会話と issue 239 の本文・コメント）
    
    - 文の決まり: 製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。main では `tickets/` の下と合意の前の `product-brief.md` だけを変える。git で自分でブランチを作らない。
    - git が無視するファイル（`./tmp/` など）は、どこでも変えてよい（issue のコメント、12/16）。
    - 仕組み: main の作業ツリーに、許したもの以外の変更（追跡しているファイルの変更と、git が無視しない新しいファイル）があれば、PDH のコマンドを打っていない会話でも Stop hook が終了を止める。
    
    ## PM が解釈して足したこと
    
    - 文の決まりは、インストーラーが製品の `CLAUDE.md` と `AGENTS.md` に足す2行目に書きます。skill には書きません。skill の説明は skill が呼ばれたときだけ効くからです（issue の本文）。`CLAUDE.md` と `AGENTS.md` は会話の始めに読まれ、clone した環境にも届きます。
    - main で止めないものに `.pdh-config.json`（PDH の設定）を足しました。`docs/known-limits.md` が「初回合意の前に commit する」と案内しており、その時点ではまだ start していないので main になるためです。依頼者の一覧には無いので、下の Q で選べるようにしました。
    - `.pdh-install.lock` を commit していないあいだ（導入や pdh-update の途中）は止めません。インストーラーは `.gitignore` やリンク先にも書き込み、pdh-update のスキルは同じ作業の中で旧い検査を直させるので、パスの一覧では書き切れないためです。
    - 止める回数は、今の「agent の番」と合わせて同じ発言への返答で3回までにし、4回目は通します（やり直しの輪には上限を置く、AGENTS.md）。人が手で置いた変更でも止まるので、出口が要ります。
    - 止めた理由の文では、この会話が変えたものでなければ戻さずに人へ知らせる、と伝えます。人や別の会話の書きかけを agent が消さないためです。
    - PreToolUse の hook は足しません。Stop hook は git の状態を見るので、どの書き方の変更も見つけます。操作の前の hook は `sed -i` や python での書き込みを見逃し、`.codex/hooks.json` の中身が変わると利用者が `/hooks` で信頼し直す必要が出ます。
    - クラウドの会話は特別に扱いません。hook はベースのブランチの作業ツリーだけを見るので、クラウドの会話がベースのブランチで動いていれば止まり、別のブランチなら文の決まりだけが残ります。会話の始めにどのブランチを使うかは、公式の文書に書かれておらず確かめていません。
    - ベースのブランチに commit してしまった変更は調べません（close の squash や PDH の記録の commit と見分ける基準が hook に無い）。known-limits に書きます。
    
    ## AC（scope.md の全文）
    
    1. 製品の checkout と、その repo の worktree のうち、ベースのブランチ（ticket.sh の設定（`.ticket-config.yaml` か `.ticket-config.yml`）の `default_branch`、無ければ `main`）を checkout している作業ツリーに、次の AC で止めないとしたもの以外の変更（追跡しているファイルの変更・削除・stage しただけの変更と、git が無視しない新しいファイル）があると、Stop hook は、その会話が PDH のコマンドを一度も実行していなくても、人の返事を待つ返答（記録した `<request>` があるときや `asked: open` のとき）でも、返答の終了を止める。止めた理由には、その作業ツリーの場所と、止めないもの以外で変わったパス（20件まで。超えた分は件数）を書き、この会話が変えたものなら、戻すか、チケットを作って合意のうえ `./ticket.sh start` で作ったブランチへ移すこと、この会話が変えたものでなければ戻さずに人に知らせることと、文の決まりの1行（下の AC の1行）を書く。Claude Code の Stop の入力でも Codex CLI の Stop の入力でも同じに止める
    2. 変わったものが次だけなら止めない: `tickets/` の下、ルートの `product-brief.md`、ルートの `.pdh-config.json`、git が無視するファイル。作業ツリーの `.pdh-install.lock` に commit していない変更（新しく作ったものを含む）があるあいだ（導入・pdh-update の途中）は、この理由では止めない
    3. この理由で止める回数は、agent の番で止める回数と合わせて、同じ発言への返答で3回まで。4回目は通す。両方に当たるときは、この理由で止める。subagent の中、`PDH_WORKER` のある worker の中、Claude Code が動いている subagent を `background_tasks` で渡したとき、git が失敗するか5秒で終わらないときは、この理由では止めない。止める変更が無いときの止め方は今と同じ
    4. 導入と更新は、製品のルートの `CLAUDE.md` と `AGENTS.md` に次の1行を足す。すでにあれば足さない。ファイルが無ければ作り、製品の repo の中を指すシンボリックリンクはたどった先に書く。リンク先が製品の repo の外か通常のファイルでなく、この1行が無いときは、導入を止めずに `note` で知らせる。1行: 「製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えてよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。」足したあとの `install.py --check` は変更の予定が空になる
    5. INSTALL.md の「Stop hook」の節に上の止め方と止めないものを、「`CLAUDE.md` と `AGENTS.md`」の節に足す1行を書く
    6. `docs/known-limits.md` に次の制約を1行ずつ書く: ベースのブランチ以外のブランチ（自分で作ったブランチ、クラウドの会話が使うブランチ）と、HEAD をベースのブランチの commit に切り離した作業ツリーでの変更を hook は調べない。ベースのブランチに commit してしまった変更を hook は調べない。`product-brief.md` は合意のあとの変更もベースのブランチで止めない。`.pdh-install.lock` を commit していないあいだは、どの変更でも止めない。git が5秒で終わらない大きな repo では止めない。4回目は変更が残っていても通す。hook が動かない会話（Codex で信頼していない hook、`codex exec` が飛ばす hook、`disableAllHooks`）では文の決まりだけが残る。人が手で置いた変更や並行する別の会話の変更でも、ベースのブランチの作業ツリーにあれば、その repo の会話を止める
    
    ## 今回やらないこと
    
    - PreToolUse の hook。自分で作ったブランチを止める仕組み（文の決まりだけ）。ベースのブランチに commit した変更の検査。合意の前の `./ticket.sh start` を止めること（ticket.sh は上流のまま使う）。
    
    ## 確かめていない前提
    
    - クラウドの Claude Code が会話の始めにブランチを作るか（公式の文書に無い）。
    - Codex CLI の実物の Stop の入力に `cwd` が必ずあるか（今の試験の入力と今のコードでは、両方の engine で同じに読んでいる）。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）: AC 1〜6 で進める。理由: Brief の「合意していない AC で作られる」と「AC に要る以上のコードを書かれる」を、頼み方によらず git の状態で止められ、PDH の設定と導入・更新は今の手順のまま main で行えるため。
    - Q1=2: `.pdh-config.json` を止めないものから外し（依頼者の一覧のとおり `tickets/` と Brief だけ）、AC 4 の1行からも消す。ほかは AC のまま。engine を変えるだけでもチケットと合意が要るようになる。
    - Q1=3: 直してほしい点を書く。
    
    返事を受けたら初回合意を記録し、`./ticket.sh start` で実装に進みます。

## Q1 closed | human | 2026-12-17T01:54:03Z@a37d03b772b9d5629a1dfb440dd50a4dea3043f3 | Q1. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを書き換えた会話を Stop hook が止める」の AC に合意してください
    依頼者の答え（12/17、依頼者「239推奨」を監督が伝えた。会話の Q1190）: (1) A: .pdh-config.json を main で変えてよいものに入れる。(2) B: main への commit も止める。対象は push していない main の commit のうち tickets/ の外に触るもの。./ticket.sh close の squash と PDH の記録の commit は除く。(2) で AC が変わるので初回合意は記録せず、B が仕組みで成り立つかを確かめて AC を直し、新しい番号で合意を聞き直す

## Q2 open | human | 2026-12-17T01:55:23Z#human-agreement | Q2. PDH（配布元）: GitHub issue 239 の AC を、前の答え（Q1）に合わせて直しました。この AC に合意してください（会話の Q1191）
    Q2. PDH（配布元）: GitHub issue 239 の AC を、前の答え（Q1）に合わせて直しました。この AC に合意してください（会話の Q1191）
    
    ## 何が起きたか
    
    前の依頼 Q1（会話の Q1190）への答えで、AC を2か所変えました。
    
    - A: `.pdh-config.json` を main で変えてよいものに入れる。AC 2・3・5 のとおりです（前の案のまま）。
    - B: main への commit も止める。AC 3 を新しく足し、AC 4・5・7 を合わせて直しました。
    
    ## B が仕組みで成り立つかを確かめた結果
    
    成り立ちます。Stop hook は、git の状態だけから、止める commit と止めない commit を分けられます。
    
    - この repo の main の直近 300 commit（12/16 の分）のうち、`tickets/` の外を変えた 55 件を分けました。
      - 止めない側: close の squash 26 件（どれも `tickets/done/<名前>/ticket.md` を足している）、`.pdh-install.lock` を変えた `pdh/` の入れ替え 26 件、`product-brief.md` だけの commit 1 件、origin/main を取り込んだ merge commit 1 件。
      - 止める側: 1 件だけ。チケットを通さずに main へ入れたリンクの直し（f322fd19）です。
    - PDH の記録の commit は、どれも `tickets/` の下だけを変えるので、止める側に入りません。
    - 「push していない」は、main の upstream（無ければ、どの remote-tracking ref）からたどれない commit として、使い捨ての repo で取り出せることを確かめました。git の呼び出しは1回で、200 commit 分を 0.3 秒で読みます。
    - 成り立たない所が3つあり、known-limits に書きます。
      - remote の無い repo では「push していない」を決められないので、commit を調べません。
      - push した commit は調べません。理由の文で、push しないよう伝えます。
      - merge commit は、それ自体ではなく、merge で入った commit を1つずつ調べます。
    
    ## 依頼者がすでに決めた向き
    
    - 12/16 の会話と issue 239: 文の決まり（製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。main では `tickets/` の下と合意の前の `product-brief.md` だけ。git で自分でブランチを作らない。git が無視するファイルはどこでも変えてよい）と、main の作業ツリーを見る Stop hook。
    - Q1 の答え（12/17）: A と B。
    
    ## PM が解釈して足したこと（Q1 から変わらないもの）
    
    - 文の決まりは、インストーラーが製品の `CLAUDE.md` と `AGENTS.md` に足す2行目に書きます。skill には書きません。
    - `.pdh-install.lock` を変えた commit と、ロックを commit していないあいだの作業ツリーは、導入・pdh-update の作業として止めません。
    - 止める回数は、今の「agent の番」と合わせて3回までで、4回目は通します。止めた理由の文では、自分が変えたものでなければ戻さない、commit は消さず push もせずに人に知らせる、と伝えます。
    - PreToolUse の hook は足しません。クラウドの会話も特別には扱いません。
    - 前の commit を止めるので、ベースのブランチに残った commit は、push するか人が直すまで、その repo のどの会話でも返答のたびに3回止めます。
    
    ## AC（scope.md の全文）
    
    1. 製品の checkout と、その repo の worktree のうち、ベースのブランチ（ticket.sh の設定（`.ticket-config.yaml` か `.ticket-config.yml`）の `default_branch`、無ければ `main`）を checkout している作業ツリーに、次の AC で止めないとしたもの以外の変更（追跡しているファイルの変更・削除・stage しただけの変更と、git が無視しない新しいファイル）があると、Stop hook は、その会話が PDH のコマンドを一度も実行していなくても、人の返事を待つ返答（記録した `<request>` があるときや `asked: open` のとき）でも、返答の終了を止める。止めた理由には、その作業ツリーの場所と、止めないもの以外で変わったパス（20件まで。超えた分は件数）を書き、この会話が変えたものなら、戻すか、チケットを作って合意のうえ `./ticket.sh start` で作ったブランチへ移すこと、この会話が変えたものでなければ戻さずに人に知らせることと、文の決まりの1行（下の AC の1行）を書く。Claude Code の Stop の入力でも Codex CLI の Stop の入力でも同じに止める
    2. 作業ツリーの変わったものが次だけなら止めない: `tickets/` の下、ルートの `product-brief.md`、ルートの `.pdh-config.json`、git が無視するファイル。作業ツリーの `.pdh-install.lock` に commit していない変更（新しく作ったものを含む）があるあいだ（導入・pdh-update の途中）は、作業ツリーの変更では止めない
    3. ローカルのベースのブランチにあって、その upstream（upstream の設定が無ければ、どの remote-tracking ref）からたどれない commit（push していない commit）のうち、`tickets/` の下・ルートの `product-brief.md`・ルートの `.pdh-config.json` のほかのファイルを変えたものがあると、Stop hook は上の作業ツリーの変更と同じ条件で返答の終了を止める。次の commit では止めない: `./ticket.sh close` の squash（`tickets/done/<名前>/ticket.md` を足した commit）、`.pdh-install.lock` を変えた commit（導入・pdh-update）、merge commit そのもの（merge で入った push していない commit は1つずつ調べる）。止めた理由には、その commit（20件まで。短い SHA と件名。超えた分は件数）と、commit を消したり push したりせずに人に知らせることと、文の決まりの1行を書く。remote-tracking ref が1つも無い repo では commit を調べない
    4. 上の2つの理由で止める回数は、agent の番で止める回数と合わせて、同じ発言への返答で3回まで。4回目は通す。両方に当たるときは、上の2つの理由で止める。subagent の中、`PDH_WORKER` のある worker の中、Claude Code が動いている subagent を `background_tasks` で渡したとき、git が失敗するか5秒で終わらないときは、上の2つの理由では止めない。止める変更も commit も無いときの止め方は今と同じ
    5. 導入と更新は、製品のルートの `CLAUDE.md` と `AGENTS.md` に次の1行を足す。すでにあれば足さない。ファイルが無ければ作り、製品の repo の中を指すシンボリックリンクはたどった先に書く。リンク先が製品の repo の外か通常のファイルでなく、この1行が無いときは、導入を止めずに `note` で知らせる。1行: 「製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。」足したあとの `install.py --check` は変更の予定が空になる
    6. INSTALL.md の「Stop hook」の節に上の止め方と止めないものを、「`CLAUDE.md` と `AGENTS.md`」の節に足す1行を書く
    7. `docs/known-limits.md` に次の制約を1行ずつ書く: ベースのブランチ以外のブランチ（自分で作ったブランチ、クラウドの会話が使うブランチ）と、HEAD をベースのブランチの commit に切り離した作業ツリーでの変更を hook は調べない。remote-tracking ref が無い repo の commit と、push した commit を hook は調べない。`.pdh-install.lock` を変えた commit は、ほかに何を変えていても止めず、導入・更新の作業を別の commit にすると止める。PDH を入れる前からある push していない commit も止める。`product-brief.md` は合意のあとの変更もベースのブランチで止めない。`.pdh-install.lock` を commit していないあいだは、作業ツリーのどの変更でも止めない。git が5秒で終わらない大きな repo では止めない。4回目は変更や commit が残っていても通す。hook が動かない会話（Codex で信頼していない hook、`codex exec` が飛ばす hook、`disableAllHooks`）では文の決まりだけが残る。人が手で置いた変更や commit、並行する別の会話の変更や commit でも、ベースのブランチにあれば、その repo の会話を止める
    
    ## 今回やらないこと
    
    - PreToolUse の hook。自分で作ったブランチを止める仕組み（文の決まりだけ）。合意の前の `./ticket.sh start` を止めること（ticket.sh は上流のまま使う）。
    
    ## 確かめていない前提
    
    - クラウドの Claude Code が会話の始めにブランチを作るか（公式の文書に無い）。
    - Codex CLI の実物の Stop の入力に `cwd` が必ずあるか。
    
    ## 依頼と返し方
    
    - Q2=1（推奨）: AC 1〜7 で進める。理由: Brief の「合意していない AC で作られる」を、作業ツリーの変更でも commit でも、頼み方によらず git の状態で止められるため。PDH の流れの commit は、実際の履歴で1件も止めなかった。
    - Q2=2: 直してほしい点を書く。
    
    返事を受けたら初回合意を記録し、`./ticket.sh start` で実装に進みます。

## Q2 closed | human | 2026-12-17T01:56:04Z@043f9446f505e59cc0d4a2865f6ada7f199882f1 | Q2. PDH（配布元）: GitHub issue 239 の AC を、前の答え（Q1）に合わせて直しました。この AC に合意してください（会話の Q1191）
    Q2=1（会話の Q1191=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜7 で進める。理由: 依頼者が Q1190 で選んだ A・B をそのまま AC にしており、B が成り立つことを実際の履歴 55 件で確かめた）

## Q3 open | human | 2026-12-17T02:42:39Z#approval | Q3. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 6ee38e4d で閉じてよいか決めてください（会話の Q1192）
    Q3. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 6ee38e4d で閉じてよいか決めてください（会話の Q1192）
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で、agent がチケットも AC の合意も無いまま、ベースのブランチ（main など）で製品のファイルを変えたり commit したりすると、Stop hook が返答の終了を止めるようになりました。PDH のコマンドを一度も打っていない会話でも、人の返事を待つ返答でも止めます。Claude Code と Codex CLI のどちらの Stop の入力でも同じです。
    
    - 作業ツリー: ベースのブランチを checkout している作業ツリー（チケットの worktree で動く会話から見た元の checkout を含む）に、`tickets/` の下・`product-brief.md`・`.pdh-config.json`・git が無視するファイルのほかの変更があれば止めます。導入・pdh-update の途中（`.pdh-install.lock` を commit していないあいだ）は止めません。
    - commit: ベースのブランチの push していない commit が、上と同じ止めないパスのほかを変えていれば止めます。close の squash、`.pdh-install.lock` を変えた commit、merge commit そのものでは止めません。remote の無い repo では commit を調べません。
    - 止めた理由の文: 作業ツリーの場所、変わったパスや commit（それぞれ20件まで）を挙げます。この会話が変えたものなら戻すか start したブランチへ移すよう伝え、そうでなければ戻さずに人に知らせるよう伝えます。commit は消さず push もせずに人に知らせるよう伝え、最後に文の決まりの1行を載せます。
    - 回数: 今の「agent の番」と合わせて3回まで止め、4回目は通します。
    - 文の決まり: 導入と更新で、製品の `CLAUDE.md` と `AGENTS.md` に次の1行が入ります。「製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。」
    - INSTALL.md の2つの節と `docs/known-limits.md` を書き直しました。
    
    結果を左右した試験の開始条件: 使い捨ての製品に候補版を `install.py` で入れ、main を bare の remote の upstream にしました。会話の記録（transcript）には PDH のコマンドを入れず、Stop の入力は Claude Code 形式と Codex CLI 形式の2つを渡しました。
    
    ## 利用者が確かめる方法
    
    1. 使い捨ての repo に `python3 <配布元>/install.py --target <repo>` で候補版を入れ、commit します。
    2. main のまま、追跡しているファイルを1つ書き換えます。
    3. その repo で Claude Code の会話を開き（フォルダを信頼する）、何か1つ質問して返答を終えさせます。
    4. 成功なら、返答の終わりに「PDH: ベースのブランチに変更があります。」と、変えたファイル名と、文の決まりの1行が出て、agent が続けます。
    5. チケットの試験 `tickets/261216-160821-main-edits-held-by-stop-hook/tests/test-ticket-local.sh` を、claude と codex を PATH から外して回すと、同じ場面を5つまとめて確かめられます。5行が出て終了コード 0 なら成功です。
    
    ## AC ごとの確かめ（どれも候補版 6ee38e4d の evidence.md の行。製品のコードは全体試験を通した 66107931 から変わっていない）
    
    1. ベースのブランチの作業ツリーの変更で止める: 使い捨ての製品で、Claude Code と Codex の両方の入力で止まり、理由の文がそろうことを確かめました。直す前の版（913a1a43）は同じ入力で止めないことも確かめています。20件の上限と、人の返事を待つ返答でも止めることは、`BaseBranchTest` の試験で確かめました。
    2. 止めないもの: 使い捨ての製品で、止めないパスだけの変更と、ロックが変わっているあいだは通ることを確かめました。
    3. push していない commit: 使い捨ての製品と `BaseBranchTest` で確かめました。止める commit で止まり、close の形・ロックの commit・`tickets/` だけ・merge・remote の内側・remote 無しでは止まりません。
    4. 回数と止めない場面: `BaseBranchTest` で確かめました。agent の番と合わせて3回で、subagent・worker・動いている subagent では止めません。git の失敗と5秒超えでも止めません。止める変更の無いときは今と同じで、既存の試験がすべて通りました。
    5. CLAUDE.md・AGENTS.md の1行: 新規導入と直す前の版からの更新で1回ずつ入り、2回目の `--check` は空でした。外を指すリンクは note を出して続きます。
    6. INSTALL.md: 2つの節を AC と照らしました。
    7. known-limits: AC 7 の項目がすべて行になっていることを照らしました。
    
    全体試験（`bash scripts/test-all.sh`）は 66107931 で通りました（159 件 OK）。反例の読み手と差分の読み手（修正の差分を含む）の判定は、どちらも今の版を覆っています。
    
    ## 承認の前に知っておいてほしいこと
    
    - AC 7 に無い known-limits の行が1行あります（submodule の行）。反例の読み手が見つけ、PM が再現しました。製品の中の git submodule に `cd` したまま返答を終えると、導入が登録した hook のコマンドが hook を見つけられず、止まりません。これはこのチケットの前から同じ振る舞いで、PDH のチケットの判定も同じく動きません。入口のコマンドを変えると Codex で hook を信頼し直す必要が出るので、このチケットでは変えず、制約として書きました。前からある入口の不具合なので、起票するかは別に決めてください。
    - 本物の Claude Code と Codex CLI の会話の上では動かしていません。確かめたのは Stop の入力の形で渡した場合だけです。
    - この配布元の repo の `pdh/` を入れ替えると、ルートの `CLAUDE.md` と `AGENTS.md` にも1行が入ります。そのあと、この repo の中を cwd にした会話は、main に止めるべき変更か push していない commit があれば止まります（worker と、repo の外を cwd にした会話は止まりません）。
    - 止める commit がベースのブランチに残っているあいだは、push するか人が直すまで、その repo のどの会話でも返答のたびに3回止まります（Q1190 の B を選んだ時点で決まっていたこと）。
    
    ## 依頼と返し方
    
    - Q3=1: 候補版 6ee38e4d で閉じてよい（known-limits に足した行も受け入れる）。
    - Q3=2: 差し戻す（理由を書く）。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - ベース以外のブランチ（自分で作ったブランチやクラウドの会話が使うブランチなど）と、ベースの commit を detached HEAD で開いた作業ツリーの変更を Stop hook は調べない / チケット外の変更があってもこの検査では止まらない / `./ticket.sh start` で作業を始める / ベース以外の作業ツリーで未合意の変更が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_base_reason_ignores_detached_and_other_branch_worktrees`
    - remote-tracking ref が無い repo の commit と、upstream に push した commit は Stop hook が調べない / ベースに commit した未合意の変更があってもこの検査では止まらない / push の前にベースの履歴を確認する / この制約で未合意の commit を見落とした例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_upstream_or_remote_refs_bound_unpublished_commits`
    - `.pdh-install.lock` を変えた commit はほかに何を変えていても止めず、導入・更新の作業を別の commit にすると止めることがある / 更新と製品変更を同じ commit にまとめると製品変更を見つけられない / 導入・更新の変更をロックと同じ commit にまとめる / 更新と製品変更の混在が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - PDH を入れる前からある未 push の commit も Stop hook は調べる / 過去の変更でいまの会話が止まる / commit を消さず push もせず人に知らせる / 導入前の履歴が原因で作業が止まった例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - `product-brief.md` は合意のあとの変更でもベースのブランチで Stop hook が止めない / Brief を変えた会話でもこの検査で止まらない / 合意後はチケットの手順に従って Brief を扱う / 合意後の Brief をベースで変えて AC と食い違った例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - 作業ツリーの `.pdh-install.lock` に未コミットの変更がある間は、Stop hook がその作業ツリーのどの変更でも止めない / 導入・更新中に別の製品変更を置いてもこの検査で止まらない / 導入・更新を commit する前に Git の差分を見る / 更新中に意図しない変更を見落とした例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - Git が5秒で終わらない大きな repo では Stop hook のベースブランチの検査を通す / ベースに変更や未 push の commit が残っていてもこの検査で止まらない / ベースの作業ツリーと履歴を Git で確認する / 5秒を超えた実例が報告されたら測り直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_timeout_or_failed_git_lets_dirty_base_stop`
    - Stop hook はベースの変更と agent の番で合わせて3回止め、4回目は変更や commit が残っていても通す / 変更が残ったまま返答が終わることがある / 終了後にベースの作業ツリーと履歴を確認する / 4回目の通過で未合意の変更が残った例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_base_changes_take_priority_and_share_the_agent_turn_limit`
    - hook が動かない会話（Codex で信頼していない hook、`codex exec` が飛ばす hook、`disableAllHooks`）では文の決まりだけが残る / ベースに変更や未 push の commit があっても終了を止められない / インストール手順に従って hook を有効にする / hook が動かない会話で未合意の変更が報告されたら見直す / `INSTALL.md` の Stop hook 節 / 見張り: 試験なし
    - 製品内の Git submodule（例: `vendor/lib`）に cwd があると、登録された Stop hook のコマンドは submodule のルートで hook を探し、見つからずに出力なしで終了コード 0 を返す。PDH のチケットの判定も動かない。Stop hook の Python スクリプトを直接呼ぶと判定は動く / submodule に `cd` したまま返答を終えた会話は、ベースのブランチに止めるべき変更があっても止まらない / 製品のルートに戻ってから返答を終える。文の決まりの1行は残る / submodule の中で止まらなかった会話が1件報告されたら、要約のあとの hook と同じように入口のコマンドが親の作業ツリーをたどる形を検討する / `migration.py` の `STOP_COMMAND` / 見張り: 試験なし
    - 人が手で置いた変更や commit、並行する別の会話の変更や commit も、ベースにあればその repo の会話を Stop hook が止める / いまの会話が作ったものかどうかは判定しない / 人や別の会話の変更は戻さず人に知らせる / 無関係な作業の停止が繰り返し報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6ee38e4de7e0f12f8d47e9991ceb780f40a1dca0`。初回合意の版 `043f9446f505e59cc0d4a2865f6ada7f199882f1`。
    - 全体試験を通した版（`suite-pass`）`661079316b6afc8f65f77744a0be0c1f29bd34dc`。その版から候補版までに変わったファイルは `tickets/261216-160821-main-edits-held-by-stop-hook/evidence.md`、`tickets/261216-160821-main-edits-held-by-stop-hook/progress.md`、`tickets/261216-160821-main-edits-held-by-stop-hook/suite-pass`、`tickets/261216-160821-main-edits-held-by-stop-hook/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 cancelled | human | 2026-12-17T03:15:30Z | Q3. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 6ee38e4d で閉じてよいか決めてください（会話の Q1192）
    main（#244 の squash d8622965 と pdh/ の入れ替え 4d5cd722）を取り込み、候補版が変わるため。監督の指示（12/17）で、記録を取り直して Q1193 で聞き直す

## Q4 open | human | 2026-12-17T03:24:16Z#approval | Q4. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 da130fc3 で閉じてよいか決めてください（会話の Q1193。Q1192 は main を取り込んだので取り下げた）
    Q4. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 da130fc3 で閉じてよいか決めてください（会話の Q1193。Q1192 は main を取り込んだので取り下げた）
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で、agent がチケットも AC の合意も無いまま、ベースのブランチ（main など）で製品のファイルを変えたり commit したりすると、Stop hook が返答の終了を止めるようになりました。PDH のコマンドを一度も打っていない会話でも、人の返事を待つ返答でも止めます。Claude Code と Codex CLI のどちらの Stop の入力でも同じです。
    
    - 作業ツリー: ベースのブランチを checkout している作業ツリー（チケットの worktree で動く会話から見た元の checkout を含む）に、`tickets/` の下・`product-brief.md`・`.pdh-config.json`・git が無視するファイルのほかの変更があれば止めます。導入・pdh-update の途中（`.pdh-install.lock` を commit していないあいだ）は止めません。
    - commit: ベースのブランチの push していない commit が、上と同じ止めないパスのほかを変えていれば止めます。close の squash、`.pdh-install.lock` を変えた commit、merge commit そのものでは止めません。remote の無い repo では commit を調べません。
    - 止めた理由の文: 作業ツリーの場所、変わったパスや commit（それぞれ20件まで）を挙げます。この会話が変えたものなら戻すか start したブランチへ移すよう伝え、そうでなければ戻さずに人に知らせるよう伝えます。commit は消さず push もせずに人に知らせるよう伝え、最後に文の決まりの1行を載せます。
    - 回数: 今の「agent の番」と合わせて3回まで止め、4回目は通します。
    - 文の決まり: 導入と更新で、製品の `CLAUDE.md` と `AGENTS.md` に次の1行が入ります。「製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。」
    - INSTALL.md の2つの節と `docs/known-limits.md` を書き直しました。
    
    結果を左右した試験の開始条件: 使い捨ての製品に候補版を `install.py` で入れ、main を bare の remote の upstream にしました。会話の記録（transcript）には PDH のコマンドを入れず、Stop の入力は Claude Code 形式と Codex CLI 形式の2つを渡しました。
    
    ## 利用者が確かめる方法
    
    1. 使い捨ての repo に `python3 <配布元>/install.py --target <repo>` で候補版を入れ、commit します。
    2. main のまま、追跡しているファイルを1つ書き換えます。
    3. その repo で Claude Code の会話を開き（フォルダを信頼する）、何か1つ質問して返答を終えさせます。
    4. 成功なら、返答の終わりに「PDH: ベースのブランチに変更があります。」と、変えたファイル名と、文の決まりの1行が出て、agent が続けます。
    5. チケットの試験 `tickets/261216-160821-main-edits-held-by-stop-hook/tests/test-ticket-local.sh` を、claude と codex を PATH から外して回すと、同じ場面を5つまとめて確かめられます。5行が出て終了コード 0 なら成功です。
    
    ## main の取り込み
    
    Q1192 で示した 6ee38e4d のあと、main に #244 の squash（d8622965）と `pdh/` の入れ替え（4d5cd722）が入りました。#244 も、このチケットと同じ `tests/gate/test_pdh_status.py` と `tests/gate/test_pdh_ticket.py` を変えています。チケットの枝で `git merge main` を行いました（01752db1、ぶつかり無し）。取り込んだ main は `scripts/`・`INSTALL.md`・`docs/`・`migration.py`・`install.py` を変えていません。取り込んだ版で、関連の試験 136 件、チケットの試験、coverage、AC ごとの証拠、反例、全体試験を取り直しました。
    
    ## AC ごとの確かめ（どれも候補版 da130fc3 の evidence.md の行。証拠は main を取り込んだ版で取り直した）
    
    1. ベースのブランチの作業ツリーの変更で止める: 使い捨ての製品で、Claude Code と Codex の両方の入力で止まり、理由の文がそろうことを確かめました。直す前の版（913a1a43）は同じ入力で止めないことも確かめています。20件の上限と、人の返事を待つ返答でも止めることは、`BaseBranchTest` の試験で確かめました。
    2. 止めないもの: 使い捨ての製品で、止めないパスだけの変更と、ロックが変わっているあいだは通ることを確かめました。
    3. push していない commit: 使い捨ての製品と `BaseBranchTest` で確かめました。止める commit で止まり、close の形・ロックの commit・`tickets/` だけ・merge・remote の内側・remote 無しでは止まりません。
    4. 回数と止めない場面: `BaseBranchTest` で確かめました。agent の番と合わせて3回で、subagent・worker・動いている subagent では止めません。git の失敗と5秒超えでも止めません。止める変更の無いときは今と同じで、既存の試験がすべて通りました。
    5. CLAUDE.md・AGENTS.md の1行: 新規導入と直す前の版からの更新で1回ずつ入り、2回目の `--check` は空でした。外を指すリンクは note を出して続きます。
    6. INSTALL.md: 2つの節を AC と照らしました。
    7. known-limits: AC 7 の項目がすべて行になっていることを照らしました。
    
    全体試験（`bash scripts/test-all.sh`）は、main を取り込んだ ebb2fc76 で通りました。そのあと候補版までに変わったのは `suite-pass` だけです。
    
    前の報告に「159 件」と書いたのは、全体試験の一部の件数でした。全体試験（`tools/test-all.sh`）は次の順に回します。
    
    - shared gate（`tools/test-shared-gate.sh`）: 384 件。#244 の 384 件と同じ。
    - `tests/` の unittest（`python3 -m unittest discover -s tests`）: 159 件。
    - fast-checks（2回）、リンクの検査（661 ファイル）、配布する scripts の試験、spawn-worker の再開の試験（84 件）、shell の構文の検査。
    
    159 件は、ログの最後に出る unittest の行を写したものです。ebb2fc76 でも 66107931 でも、384 件・159 件とも通り、最後に `test-all: all checks passed` が出ました。
    
    反例の読み手と差分の読み手（修正の差分を含む）の判定は、どちらも今の版を覆っています。main の取り込みでは製品のコードが変わらないので、読み手は起こし直していません（`status`・`next` も求めない）。反例は取り込んだ版で試し直しました。
    
    ## 承認の前に知っておいてほしいこと
    
    - AC 7 に無い known-limits の行が1行あります（submodule の行）。前からある入口の不具合の要点は次のとおりです（起票は監督がします）。
      - 起きること: 製品の中の git submodule（例 `vendor/lib`）に `cd` したまま返答を終えると、導入が `.claude/settings.json` と `.codex/hooks.json` に登録した Stop hook のコマンド（`migration.py` の `STOP_COMMAND`）が止めません。このコマンドは `git rev-parse --show-toplevel` で hook を探すので、submodule のルートを見て hook が無いと判断し、何も出さずに `exit 0` で終わります。
      - 影響: ベースのブランチに止めるべき変更があっても止まりません。PDH のチケットの判定（agent の番など）も、このチケットの前から同じく動きません。`pdh-stop-hook.py` を直接呼べば、submodule の中からでも止めます。
      - 確かめ: 反例の読み手が見つけ、PM が使い捨ての製品で再現しました（製品のルートでは止まり、`vendor/lib` では何も出ない）。取り込んだ版でも同じでした。
      - 直し方の案: 要約のあとの hook の入口のように、`--show-superproject-working-tree` で親の作業ツリーをたどります。入口のコマンドを変えると `.codex/hooks.json` の中身が変わり、Codex で hook を信頼し直す必要が出るので、このチケットでは変えていません。
    - 本物の Claude Code と Codex CLI の会話の上では動かしていません。確かめたのは Stop の入力の形で渡した場合だけです。
    - この配布元の repo の `pdh/` を入れ替えると、ルートの `CLAUDE.md` と `AGENTS.md` にも1行が入ります。そのあと、この repo の中を cwd にした会話は、main に止めるべき変更か push していない commit があれば止まります（worker と、repo の外を cwd にした会話は止まりません）。
    - 止める commit がベースのブランチに残っているあいだは、push するか人が直すまで、その repo のどの会話でも返答のたびに3回止まります（Q1190 の B を選んだ時点で決まっていたこと）。
    
    ## 依頼と返し方
    
    - Q4=1: 候補版 da130fc3 で閉じてよい（known-limits に足した行も受け入れる）。
    - Q4=2: 差し戻す（理由を書く）。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - ベース以外のブランチ（自分で作ったブランチやクラウドの会話が使うブランチなど）と、ベースの commit を detached HEAD で開いた作業ツリーの変更を Stop hook は調べない / チケット外の変更があってもこの検査では止まらない / `./ticket.sh start` で作業を始める / ベース以外の作業ツリーで未合意の変更が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_base_reason_ignores_detached_and_other_branch_worktrees`
    - remote-tracking ref が無い repo の commit と、upstream に push した commit は Stop hook が調べない / ベースに commit した未合意の変更があってもこの検査では止まらない / push の前にベースの履歴を確認する / この制約で未合意の commit を見落とした例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_upstream_or_remote_refs_bound_unpublished_commits`
    - `.pdh-install.lock` を変えた commit はほかに何を変えていても止めず、導入・更新の作業を別の commit にすると止めることがある / 更新と製品変更を同じ commit にまとめると製品変更を見つけられない / 導入・更新の変更をロックと同じ commit にまとめる / 更新と製品変更の混在が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - PDH を入れる前からある未 push の commit も Stop hook は調べる / 過去の変更でいまの会話が止まる / commit を消さず push もせず人に知らせる / 導入前の履歴が原因で作業が止まった例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - `product-brief.md` は合意のあとの変更でもベースのブランチで Stop hook が止めない / Brief を変えた会話でもこの検査で止まらない / 合意後はチケットの手順に従って Brief を扱う / 合意後の Brief をベースで変えて AC と食い違った例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - 作業ツリーの `.pdh-install.lock` に未コミットの変更がある間は、Stop hook がその作業ツリーのどの変更でも止めない / 導入・更新中に別の製品変更を置いてもこの検査で止まらない / 導入・更新を commit する前に Git の差分を見る / 更新中に意図しない変更を見落とした例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    - Git が5秒で終わらない大きな repo では Stop hook のベースブランチの検査を通す / ベースに変更や未 push の commit が残っていてもこの検査で止まらない / ベースの作業ツリーと履歴を Git で確認する / 5秒を超えた実例が報告されたら測り直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_timeout_or_failed_git_lets_dirty_base_stop`
    - Stop hook はベースの変更と agent の番で合わせて3回止め、4回目は変更や commit が残っていても通す / 変更が残ったまま返答が終わることがある / 終了後にベースの作業ツリーと履歴を確認する / 4回目の通過で未合意の変更が残った例が報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: `test_constraint_base_changes_take_priority_and_share_the_agent_turn_limit`
    - hook が動かない会話（Codex で信頼していない hook、`codex exec` が飛ばす hook、`disableAllHooks`）では文の決まりだけが残る / ベースに変更や未 push の commit があっても終了を止められない / インストール手順に従って hook を有効にする / hook が動かない会話で未合意の変更が報告されたら見直す / `INSTALL.md` の Stop hook 節 / 見張り: 試験なし
    - 製品内の Git submodule（例: `vendor/lib`）に cwd があると、登録された Stop hook のコマンドは submodule のルートで hook を探し、見つからずに出力なしで終了コード 0 を返す。PDH のチケットの判定も動かない。Stop hook の Python スクリプトを直接呼ぶと判定は動く / submodule に `cd` したまま返答を終えた会話は、ベースのブランチに止めるべき変更があっても止まらない / 製品のルートに戻ってから返答を終える。文の決まりの1行は残る / submodule の中で止まらなかった会話が1件報告されたら、要約のあとの hook と同じように入口のコマンドが親の作業ツリーをたどる形を検討する / `migration.py` の `STOP_COMMAND` / 見張り: 試験なし
    - 人が手で置いた変更や commit、並行する別の会話の変更や commit も、ベースにあればその repo の会話を Stop hook が止める / いまの会話が作ったものかどうかは判定しない / 人や別の会話の変更は戻さず人に知らせる / 無関係な作業の停止が繰り返し報告されたら見直す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `da130fc3cbaa522a4df6fa63e5553d434c087d4a`。初回合意の版 `043f9446f505e59cc0d4a2865f6ada7f199882f1`。
    - 全体試験を通した版（`suite-pass`）`ebb2fc76dfa93608067c458b90d67d670bcbaffa`。その版から候補版までに変わったファイルは `tickets/261216-160821-main-edits-held-by-stop-hook/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-17T03:25:29Z@fff58842604cd9669ce3fd5a38c0aa199bd27391 | Q4. PDH（配布元）: GitHub issue 239「ベースのブランチで製品のファイルを変えた会話を Stop hook が止める」のチケットを、候補版 da130fc3 で閉じてよいか決めてください（会話の Q1193。Q1192 は main を取り込んだので取り下げた）
    Q4=1（会話の Q1193=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 da130fc3 で閉じてよい。known-limits に足した行も受け入れる）

