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

