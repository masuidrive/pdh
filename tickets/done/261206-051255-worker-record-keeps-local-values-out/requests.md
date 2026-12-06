## Q1 open | human | 2026-12-06T05:23:31Z#human-agreement | PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id が入る件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id が入る件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit c179762（チケット `tickets/261206-051255-worker-record-keeps-local-values-out/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を確かめた `ac-check` 2行、AC の読み手の `ac-read` の行、DONE で受け取った読み手 ac-read-1（claude）。
    
    起きていること（使い捨ての製品で、偽の claude・codex を worker として起こして確かめた）:
    
    - 読み手を起こすと、チケットの `workers.json` の `watched` に、ホームの下の `.claude/settings.json` と `.codex/config.toml` の絶対パス（OS のユーザー名を含む）と SHA-256 が入る。`wait` で受け取ると、`session` に engine の会話の id が入る。実装の worker にも `session` が入る。`workers.json` はほかの記録と一緒に commit される。
    - 依頼ファイルが repo の外にあると、`request` にその絶対パスが入る。worktree で作業していて、元の checkout にある依頼ファイルを渡したときも同じ（`start` と `next` が worktree へ回すとき、絶対パスで渡す）。Claude Code が一時ファイルの置き場として示すディレクトリは、名前に製品のパスを含むので、そこに依頼ファイルを置くとユーザー名が入る。
    - この repo の閉じたチケット2つでも、ホームのパスは `watched` の24か所、会話の id は worker 20人すべてにある。tickets/ の commit 済みファイルでホームのパスが入っているのは `workers.json` だけ。
    
    誰が何をできるようになるか: PDH を入れた製品でチケットの記録を commit して共有する人（push する人、別のマシンで続ける人）は、worker を起こしたあとの `workers.json` を、そのまま commit して公開できる。自分のホームの絶対パスも会話の id も入らない。読み手が利用者の設定を書き換えたときの知らせと、修正の差分の読み手と実装の worker が前の会話を続けることは、今までどおり働く。
    
    AC（`scope.md` の全文）:
    
    - PDH を入れた製品（インストーラーが、チケットの `tmp/` を Git に無視させる）で、チケットの worker（実装の worker と読み手。Claude で動くものも Codex で動くものも）を `pdh.py next` か `pdh.py worker start` で起こし、`pdh.py worker wait` で受け取ると、チケットの `workers.json` の worker ごとの項目は、直す前の版が同じ起こし方で書く欄から `watched`（利用者の設定ファイルの絶対パスと SHA-256）と `session`（engine の会話の id）を除いた欄だけを持ち、どの欄の値にも絶対パスが無い。依頼ファイルが repo の外にあるときも、同じ repo の別の checkout（チケットの worktree と元の checkout）にあるときも同じ。`scripts/README.md` の記録の説明は、この欄の変更のとおりになっている。
    - 読み手が利用者の設定ファイル（`~/.claude/settings.json`・`~/.codex/config.toml`。`CLAUDE_CONFIG_DIR`・`CODEX_HOME` があればその下）を書き換えたとき、`pdh.py worker wait` は今までどおり note でそのことを知らせる。前の worker の出力のディレクトリ（チケットの `tmp/workers/<名前>/`）が残っていれば、修正の差分を読む読み手（`diff-fix`）と2回目からの実装の worker は、今までどおり前の worker の会話を再開し（Claude には `--resume <会話の id>`、Codex には `exec resume <会話の id>` が渡る）、再開した worker の会話をさらに続けるとき（2回目の `diff-fix`、3回目からの実装の worker）も、最初の worker の会話の id が渡る。前の worker の出力のディレクトリが無いときは、前の会話を続けずに新しい会話で始める（直す前の版は、記録の `session` で再開した）。
    
    変わること: `workers.json` の形が変わり、`watched` と `session` の欄が無くなる（読むのは PDH の `scripts/` だけ）。チケットの `tmp/` を消したあとや、同じマシンの別の clone で続けたときは、前の会話を続けずに新しい会話で始めるので、読み手は Brief と AC から読み直す分だけ時間がかかる。別のマシンでは、今の版でも会話は続けられない（会話はそのマシンの中にある）。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。入れ替えるまでは、この repo で pdh を使うチケットのたびに、直す前の `pdh/` がパスと会話の id を書きます。チケットの中で入れ替えない理由は #126 と同じです（close は squash merge で、ブランチの commit は main に残らない）。
    
    このチケットの記録: このチケットの worker は、この repo に入っている直す前の `pdh/` が起こすので、`workers.json` に `watched` と `session` が入ります。PM は `wait` で受け取ったあと、commit の前にこの2つの欄を消します（ac-read-1 は消してから commit した）。消しても、会話の再開は出力のディレクトリから id を読むので動きます（使い捨ての製品で確かめた）。
    
    今回やらないこと:
    
    - すでに公開した閉じたチケット2つの `workers.json`。PM は AC に入れないことを推します。2つは 12/06 に公開の main（e888ca6）へ push され、履歴は書き換えないと決めた（Q146=1）ので、今の版のファイルから消しても、パスと会話の id は公開の履歴に残り、誰でも読めます。消すと、閉じたチケットの記録が、閉じたときに承認した版の記録と違うものになります。入れたい場合は 2 を選んでください。
    - push。PDH を入れた製品の、閉じたチケットの記録の後始末（PDH は製品の履歴を書き換えない）。
    - 起票の候補: チケットの `tmp/` を Git が無視しない製品で、linked worktree の `workers.json` の `dir`・`tree` に絶対パスが入る（使い捨ての製品で確かめた）。インストーラーが `/tickets/*/tmp/` を無視させるので、製品がその行を消したときだけ起きる。前の版からの動き。
    
    確かめたことと、確かめていないこと:
    
    - AC ごとに、前提にしているコードと、使い捨ての製品で起こした結果を確かめた記録がある（`progress.md` の `ac-check` 2行）。`ready` と `status` が `workers.json` から数える欄（DONE の読み手と実装の worker）は `watched`・`session` を使わないので、数え方は変わらない。
    - 未確認: 実物の Claude が `--resume` で続けたときに、同じ会話の id を出力に出すか。`claude --help` は、`--fork-session` を付けない限り元の id を使い続けると書いている（読んだだけ）。AC は、最初の worker の id が渡ることを求めるので、出力に頼らずに満たす作りにします。
    - 会話を引き継がない AC の読み手は、誰が何をできるようになるかを上と同じに答えた。指摘の4つで AC の文言を直した: 判定を「どの欄にも絶対パスが無い」と欄の列挙にした。別の checkout の依頼ファイルを含めた。チケットの `tmp/` を無視させる製品に限った。会話の再開を、出力のディレクトリが残っているときと無いときに分けて書いた。直したあとの AC には読み手を起こしていない（AC の読み手は合意の前に1回、と `pdh.py` が決めている）。
    - 出力のディレクトリのどこに何を置くかは実装で決めます。AC は、`workers.json` に入るものと、今までどおり働くことだけを決めています。
    
    1. (推奨) **この AC と、閉じたあとにすることで合意する（公開済みの閉じたチケット2つは扱わない）**。実装を始めます。これから PDH を入れた製品で作るチケットの記録に、作業した人のホームのパスと会話の id が入らなくなり、Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を起こさずに、記録を消さないまま共有できる（「あとから人や agent がたどれる」を保つ）ので推します。公開済みの2つは、消しても公開の履歴から消えないので、Brief のためには要りません。
    
    2. **公開済みの閉じたチケット2つの `workers.json` からも、`watched` と `session` を消す AC を足して合意する**。足す AC は「この repo の閉じたチケット `261205-140656-pdh-manifesto`・`261206-030741-release-skips-repo-product-files` の `workers.json` の worker ごとの項目に、`watched` と `session` の欄が無い。ほかの欄は閉じたときのまま。」です。今の版のファイルを開いた人には見えなくなりますが、公開の履歴には残ります。閉じたチケットの記録は、承認した版の記録と違うものになります。
    
    3. **直してほしい所がある**。直す所を書いてください。直して、もう一度合意をお願いします。
    
    **返し方**　`Q149=1` のように番号で答えるか、直す所を書いてください。1 か 2 なら、返事と対象の版（commit c179762。2 なら AC を足した版）を合意の記録に残し、チケットを start して、試験の計画に進みます。
    
    （記録の番号と会話の番号は違う。依頼者との会話では Q149 と呼ぶ）

## Q1 closed | human | 2026-12-06T07:34:42Z@50cc23af16fb38ce0c8aefeaa0eeb6da49902859 | PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id が入る件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    依頼者の返事「おすすめですすめて」（会話の Q149 に 1 を選んだ）。この AC と、閉じたあとにすることで合意した。公開済みの閉じたチケット2つは扱わない。

## Q2 open | human | 2026-12-06T08:25:12Z#approval | PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id を書かない）: 対象の版 f2b57e9 で閉じることを承認してください。
    PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id を書かない）: 対象の版 f2b57e9 で閉じることを承認してください。
    
    **このチケットで達成したこと**　対象は、PDH を入れた製品（インストーラーがチケットの `tmp/` を Git に無視させる）で、チケットの記録を commit して共有する人です。どれも候補版で試験を回して確かめました。worker は偽の claude・codex で、ユーザー名を含む偽のホームを HOME に渡し、`CLAUDE_CONFIG_DIR`・`CODEX_HOME` を外した使い捨ての製品で起こしました。
    
    - worker を起こして `wait` で受け取ったあとの `workers.json` に、`watched`（設定ファイルの絶対パスと SHA-256）と `session`（会話の id）が入らなくなりました。ほかの欄は直す前の版と同じです。依頼ファイルが repo の外や元の checkout にあるときの `request` は、絶対パスではなくファイル名になります（checkout の中なら今までどおり相対パス）。
      - 確かめたこと: 直す前の版（c179762）と候補版を同じ製品に入れて同じ手順を回すチケットの試験で、4 人（PM が Claude のときと Codex のとき、読み手と実装の worker）とも、欄の差が `watched`・`session` だけで、候補版の値に絶対パスが無いことを照らしました。`next` で起こした worker と、元の checkout から worktree へ回した場合は、通常の試験（tests/gate）で照らしました。同じ試験を直す前の版で回すと、この点で 14 か所落ちます。
    - 読み手が利用者の設定を書き換えたときの `wait` の note と、修正の差分の読み手（diff-fix）と2回目からの実装の worker が前の会話を続けることは、今までどおり働きます。設定の SHA-256 は出力のディレクトリの `watched.json` に、再開した worker が使った最初の会話の id は `session.txt` に置きます（どちらも Git が無視するチケットの `tmp/` の中）。3回目の再開にも最初の id が渡ります。
      - 確かめたこと: 通常の試験で、2回目の CLI に別の id を出させても3回目に最初の id が渡ること、`CODEX_HOME` の `config.toml` とホームの `.claude/settings.json` を書き換えると note が出ることを照らしました。この部分は直す前の版でも同じ結果です。
    - `scripts/README.md` の記録の説明を、この変更のとおりに直しました（コードと照らした）。
    - 全体試験: 対象の版の製品（56e9dae と同じ）で `pdh.py test` が1回通りました（tests/gate 145 件、tests 93 件、github-bot と配布するスクリプトの検査。落ちたものは0件で、最後に `test-all: all checks passed`）。`pdh.py ready` も f2b57e9 で通りました。
    
    **利用者が確かめる方法**　チケットの worktree で `bash pdh/scripts/test-ticket-local.sh` を実行します。直す前の版と候補版を比べる試験が動き、`AC1 review-1: fields and paths` など4行と `AC2: Claude settings change reported on both revisions` が出れば成功です。AC ごとの観察は `tickets/261206-051255-worker-record-keeps-local-values-out/evidence.md` にあります。
    
    **背景と理由**　合意した AC（記録の Q1、会話の Q149=1）で実装し、差分の読み手、反例の読み手、全体試験、記録の照合まで進みました。記録にあるもの: `diff-review` の行（判定 accepted）、`counterexample` の行（判定 accepted）、AC の証拠 2 行、suite-pass、DONE で受け取った worker: implement-1（implement、codex）、review-1（diff-full、claude）、review-2（counterexample、claude）、閉じた依頼 Q1。閉じる（`./ticket.sh close`。手元の main へ squash merge し、push はしない）には、対象の版への明示の承認が要ります。作業はブランチ `features/261206-051255-worker-record-keeps-local-values-out`（worktree）にあり、手元だけです。
    
    読み手の指摘のうち、直さずに受け入れたもの（evidence.md に影響・回避・再判断の条件を書いた）:
    
    - 反例: チケットの `tmp/workers/` が消えたあと（`tmp/` を消した、worktree を作り直した、別の clone で続けた）は、合意どおり新しい会話で始めます。このとき新しい diff-fix の読み手には前の読み手の指摘が渡らず、前の指摘が直ったかを確かめる読み手がいません。`next` もそのことを出しません。会話を再開できないとき（再合意で AC が変わった、engine を変えた）は直す前の版でも同じなので、受け入れた制約として docs/known-limits.md に1行足し、起票の候補にしました。
    - 差分: (1) 読み手が走っている途中に PDH を入れ替えると、その読み手には `watched.json` が無いので、設定の書き換えを知らせません。(2) 出力のディレクトリに書けないときは、エラーの文ではなく traceback で止まります（すぐ前の `prompt.md` の書き込みも同じ）。
    
    確かめていないこと:
    
    - 実物の claude・codex で、候補版が会話を再開すること（試験は偽の CLI）。この repo の閉じたチケットに残る実物の出力では、再開した回の claude・codex も最初の会話の id を出していました（直す前の版での観察）。
    - このチケット自身の `workers.json` は、repo に入っている直す前の `pdh/` が書いたので、受け取るたびに PM が `watched` と `session` を消してから commit しました。
    
    起票の候補（今回は直さない。どれも直す前の版からある）:
    
    - 会話を再開できないときの新しい diff-fix の読み手に前の指摘が渡らず、`next` も再開しなかったことを出さない。
    - チケットの `tmp/` を Git が無視しない製品で、linked worktree の `workers.json` の `dir`・`tree` が絶対パスになる。
    - `scripts/README.md` の「再開するのは…」の条件に、読み手の `tree` があることと、再合意で AC が変わっていないことが書かれていない。
    
    閉じたあとにすること（合意済み）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を入れ替え、手元の main に commit します（push はしない）。入れ替えるまでは、この repo で pdh を使うたびに、直す前の `pdh/` が `workers.json` にパスと会話の id を書きます。
    
    対象の版: f2b57e9e268fa7ac26ecec6f22b3c1bd2180e1b8
    
    1. (推奨) **対象の版 f2b57e9 で閉じることを承認する**。`./ticket.sh close` で閉じ、続けて閉じたあとにすること（この repo の `pdh/` の入れ替え）に進みます。合意した2つの AC を、直す前の版との違いまで試験で確かめた版です。これから PDH を入れる製品のすべてで、作業した人のホームのパスと会話の id が共有の記録に入らなくなり、Brief の許せない失敗「実データや認証が、許した環境と送信先の外で使われる」を、記録を消さずに防げるので推します。
    
    2. **差し戻す**。直してほしい所か、確かめてほしいことを書いてください。対応するステップに戻ります。
    
    **返し方**　`Q2=1` か、`Q2=2` と理由で答えてください。1 なら、返事と対象の版を `progress.md` の `approval` の行に残して閉じます。

## Q2 closed | human | 2026-12-06T10:14:44Z@f79114ca65745409c0181248026a1ff9fcba6cd3 | PDH #128（worker の記録 workers.json に、起こした人のホームの絶対パスと会話の id を書かない）: 対象の版 f2b57e9 で閉じることを承認してください。
    Q2（会話の Q150）=1: 「おすすめ」。版 f2b57e9 でチケットを閉じる。チケットの tmp/workers/ が消えると、修正の差分の読み手が新しい会話で始まり、前の読み手の指摘が渡らないという制約（docs/known-limits.md の1行）も受け入れる。続けて依頼者が bot の環境ではファイルが引き継がれないことを尋ね、それを踏まえて閉じるかを聞いた会話の Q151 に「1」と答えた（版 f2b57e9 で閉じる。run をまたいだ diff-fix に前の指摘が渡らない件は、問題だけを書いて公開の repo に issue を立て、直す順番はあとで依頼者が決める）。./ticket.sh close で手元の main に入れ（push しない）、そのあと閉じたあとにすること（この repo の pdh/ の入れ替え）を行う。

