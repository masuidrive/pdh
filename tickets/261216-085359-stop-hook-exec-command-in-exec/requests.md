## Q1 open | human | 2026-12-16T09:06:15Z#human-agreement | Q1. PDH（配布元。チケット 261216-085359-stop-hook-exec-command-in-exec「Stop hook は、Codex の exec の中の `tools.exec_command` のコマンドを shell の道具と同じに読む」、GitHub issue 218。関係: issue 229）: 完了条件（AC）に合意し、issue 229 をこのチケットで一緒に直すかを選んでください（会話の Q1140）
    Q1. PDH（配布元。チケット 261216-085359-stop-hook-exec-command-in-exec「Stop hook は、Codex の exec の中の `tools.exec_command` のコマンドを shell の道具と同じに読む」、GitHub issue 218。関係: issue 229）: 完了条件（AC）に合意し、issue 229 をこのチケットで一緒に直すかを選んでください（会話の Q1140）
    
    ## 件名
    
    PDH の Stop hook が、Codex の exec の道具の中の `tools.exec_command({cmd: "…", workdir: "…"})` を JavaScript のソースのまま読んで判断を誤るバグ（issue 218）を直す範囲。あわせて、同じ読み方から起きる issue 229 を一緒に直すか。
    
    ## 背景と理由
    
    ### 依頼者がすでに決めた向き（出典つき）
    
    - issue 218 の本文: 「本来は、shell の道具に直接渡したコマンドと同じに読むはず」。`\n` の2文字の here-document の本文を伏せず、`cd` を認識せず、`workdir` を読まないため、書き込みの場所の判断と PDH のコマンドを実行したかの判断を誤ることがある。
    - issue 229 の本文: 「#218 を直すときに一緒に見直すとよい」。
    - 依頼（監督から受け取った依頼者の言葉）:「バグチケは全部進めて」。製品の範囲を広げない。ついでの直しを入れない。
    
    ### 今の main で確かめたこと
    
    - 今の hook（main 36fcac03）で、AC 2〜5 に書いた場面はすべて、shell の道具に同じ `cmd`・`workdir` を渡した記録と違う判断になった（使い捨ての試験で本物の hook を記録に当てて確かめた。AC の読み手も別に流して同じ結果）。誤りは両向きにある。関係の無い終了を止める（外の `cd`・`workdir`、here-document の本文のチケット名）ことも、止めるべき終了を通す（本文の `./ticket.sh close`、前の呼び出しの `cd` が後ろの書き込みに及ぶ、issue 229）こともある。
    - 利用者の手元の本物の Codex CLI の記録（12/16 まで）では、`tools.exec_command(` の呼び出し 36,203 件のうち 35,373 件（97.7%）が `cmd` を文字列リテラルで渡している。`pdh.py`・`ticket.sh`・`tickets/` を含む exec の入力 2,961 件のうち `workdir` を含むものが 1,937 件。issue 229 の形は 10 件（うち PDH の文を含むもの 6 件）。誤判定になったかは数えていない。
    
    ### PM が解釈して足したこと（決まりで選んだこと）
    
    - 直し方の範囲: `cmd`・`workdir` を文字列リテラルで渡した呼び出しだけを、shell の道具と同じに読む（AC 1）。変数・式・`${…}` を含むテンプレート文字列で渡したもの（呼び出しの 2.3% と 1.4%）は、JavaScript を実行しないと値が決まらないので今までどおり読み、制約として `docs/known-limits.md` に書く（AC 6）。この制約を受け入れることも、この合意に含まれる。
    - AC の読み手の指摘で足したこと: `max_output_tokens` などほかのキーが付いた呼び出し（記録の大半）も対象にする。`"cmd"` の書き方、`git status; cd …` と `\n` のあとの `cd`、`\"` のエスケープを場面に入れた。
    - AC に入れなかったこと: この repo の `pdh/`（写し）と製品への届き方は、今までどおり `pdh-update` の入れ替えで、このチケットでは変えない（この repo の中で動く hook は、入れ替えるまで直す前のまま）。GitHub の bot でも hook の判断は同じなので、別の場面にしない。
    - 起票や known-limits への記入をした読み手の場面: AC 6 の制約の1行だけ（新しい起票は無し）。
    
    ### issue 229 を一緒に直すか
    
    issue 218 の直し方（文字列リテラルの呼び出しを exec の入力から分けて読む）では、前の呼び出しの `\n` の2文字の here-document が残りの入力に残らないので、issue 229 の形も直る見込み（実装で確かめる。直らなければ止めて聞き直す）。
    
    - 一緒に直す（AC 5 を含める）
      - pros: 同じ直しで、文字列リテラルの呼び出しでの issue 229 が試験で見張られる。後ろのコマンドの `--ticket-dir`・`close` を見落として止めるべき終了を通す誤りが、記録の大半の形で無くなる。同じコードをあとで別のチケットでもう一度触らずに済む。
      - cons: 範囲が issue 1件分広がる（場面1つと試験1つ）。変数で渡した `cmd` などでは issue 229 が残り、その残りは AC 6 の制約として受け入れることになる。
    - 分ける（AC 5 を除く）
      - pros: 範囲が issue 218 のとおりに留まる。
      - cons: 同じ直しで issue 229 の振る舞いはおそらく変わるが、約束も見張りもしないままになる。issue 229 は開いたまま残り、確かめるにはもう1枚チケットが要る。
    
    ## AC の全文
    
    1. 共通の決まり（AC 2〜5 の「文字列リテラルで渡した」の意味）: Codex の exec の道具の入力の `tools.exec_command({…})` の呼び出しで、`cmd`（キーは `cmd` か `"cmd"`）の値が1つの JavaScript の文字列リテラル（`"…"`・`'…'`・`${…}` を含まない `` `…` ``）で、`workdir`（キーは `workdir` か `"workdir"`）が無いか同じく1つの文字列リテラルのもの。`cmd`・`workdir` 以外のキーは、値が何でも判断に使わず、あっても対象から外さない。Stop hook はこの呼び出しを、`cmd` と `workdir` の値を JavaScript の文字列リテラルの規則でエスケープを戻した文字列にして、Codex の shell の道具（function_call の `exec_command`）に同じ `cmd`・`workdir` を渡した記録と同じに判断する。同じ exec の入力の、この呼び出しの外にある文は今と同じく読み（`tools.apply_patch` に渡した patch の本文を伏せる GitHub issue 189・217 の振る舞いは変えない）、外の文の `cd` はこの呼び出しの場所を変えない。AC 2〜5 の場面の試験は、呼び出しの `cmd` の前に `max_output_tokens: 4000` を、後ろに `yield_time_ms: 1000` を置いた形で行う
    2. here-document: 文字列リテラル（`"…"`）で渡した `cmd` が `cat >> notes.md <<'EOF'\n<文>\nEOF`（改行は `\n` の2文字）のとき、本文の `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` と `echo "x" >> tickets/<名前>/progress.md`（`"` は `\"` と書く）は、そのチケットの指定にも書き込みにも数えず、本文の `./ticket.sh close` は会話がチケットを閉じたことにしない。Stop hook の判断は shell の道具に同じ `cmd` を渡した記録と同じになる。観察する場面は、`./ticket.sh close` の文は会話がほかに `./ticket.sh start` を実行していないとき（shell の道具の形では、どのチケットの作業か決められないと止める）、ほかの文は会話が別のチケットを `./ticket.sh start` で始めていて `status` が調べるチケットを1つに決められない（候補が複数ある）とき（shell の道具の形では止めずに通す）
    3. `cd`: 文字列リテラルで渡した `cmd` の中の `cd <絶対パス>` を、shell の道具と同じく、そのあとの文の場所にする。`"`・`'`・`` ` `` のそれぞれで、`cd <製品の外> && python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` と `cd <製品の外> && echo x >> tickets/<名前>/progress.md` は、AC 2 と同じ場面で、shell の道具と同じく止めずに通す。`"` で渡した `git status\ncd <製品の外> && echo x >> tickets/<名前>/progress.md`（改行は `\n` の2文字）も同じく通す。`cd <チケットの worktree> && python3 pdh/scripts/pdh.py status` と `git status; cd <チケットの worktree> && python3 pdh/scripts/pdh.py status` は、`./ticket.sh start` の無い会話で、shell の道具と同じくその worktree のチケットで止める。前の呼び出しのテンプレート文字列に実際の改行で書いた `echo a⏎cd <製品の外>⏎ls`（⏎は実際の改行）は、同じ exec の入力の後ろの呼び出しの `echo x >> tickets/<名前>/progress.md` の場所を変えず、別のチケットを `./ticket.sh start` で始めた会話で、同じ2つの `cmd` を shell の道具に2回に分けて渡した記録と同じくそのチケットで止める
    4. `workdir`: 文字列リテラルで渡した `workdir` を、shell の道具の `workdir` と同じに読む。`workdir` が製品の外のとき、`python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` と `echo x >> tickets/<名前>/progress.md` は、AC 2 と同じ場面で、shell の道具と同じく止めずに通す。キーを `"cmd"`・`"workdir"` と書いた形でも同じ。`workdir` がチケットの worktree のとき、`python3 pdh/scripts/pdh.py status` は、`./ticket.sh start` の無い会話で、shell の道具と同じくその worktree のチケットで止める
    5. issue 229: 1つの exec の入力で、前の呼び出しの文字列リテラルの `cmd` が `cat <<'EOF' > <製品の外>/msg.txt\nhi\nEOF`（改行は `\n` の2文字）で、そのあとに実際の改行を含むテンプレート文字列（`` text(`a⏎b`) ``）があり、そのあとの呼び出しの文字列リテラルの `cmd` が `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` のとき、Stop hook は後ろの呼び出しを数え、別のチケットを `./ticket.sh start` で始めた会話で、同じ2つの `cmd` を shell の道具に渡した記録と同じくそのチケットで止める
    6. `docs/known-limits.md` に、ほかの行と同じ形（制約 / 起きること / 回避 / 見直す条件 / 場所 / 見張り）で1行足す。制約: `cmd` か `workdir` を変数・式・`${…}` を含むテンプレート文字列で渡した `tools.exec_command` と、`tools.exec_command` に渡さない文字列は、今までどおり exec の入力のまま読む。起きること: その中の here-document の本文・`cd`・`workdir` を読まず、`\n` の2文字の here-document の開きのあとに実際の改行があると、入力の終わりまでを本文として伏せて後ろの文を数えない。見直す条件: この形で誤判定を1件見たとき。見張り: `tests/test_stop_hook.py` に `test_constraint_` で始まる名前の試験を1つ置き、`cmd` を変数で渡した呼び出しの here-document の本文の `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<名前>` を今の版と同じくそのチケットの指定に数えることを見張る
    7. AC 2〜5 の場面は `tests/test_stop_hook.py` の試験で見張る。足した試験（AC 6 の見張りの試験を除く）は、閉じる版の `scripts/pdh-stop-hook.py` ではすべて通り、直す前の版（main の 36fcac03 の `scripts/pdh-stop-hook.py`）では、AC 2〜5 に書いた場面のそれぞれで失敗する。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    8. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh-stop-hook.py`、`tests/test_stop_hook.py`、`docs/known-limits.md` だけ。`pdh/`（この repo に入れた写し）は変わらない
    9. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 依頼と返し方
    
    - Q1=1 (推奨): AC 9件で進める（issue 229 の AC 5 を含める。AC 6 の制約を受け入れる）。理由: Brief の「答えたあとは見張らずに待てる」は、Codex の exec で PDH を回す人には Stop hook が後ろのコマンドを見落とさないことに掛かっており、issue 229 はその見落としを起こす。同じ直しで直る見込みで、見張りの試験を置ける
    - Q1=2: AC 5 を除いた8件で進める（issue 229 は分け、別に扱う。AC 6 の制約は受け入れる）
    - Q1=3: AC を直してほしい（直す点を書いてください）
    
    返事を受けたら初回合意を記録し、`./ticket.sh start` で実装に進みます。

## Q1 closed | human | 2026-12-16T09:07:12Z@3cec18fba7a3e61542718f5d6a5f12766427d2bd | Q1. PDH（配布元。チケット 261216-085359-stop-hook-exec-command-in-exec「Stop hook は、Codex の exec の中の `tools.exec_command` のコマンドを shell の道具と同じに読む」、GitHub issue 218。関係: issue 229）: 完了条件（AC）に合意し、issue 229 をこのチケットで一緒に直すかを選んでください（会話の Q1140）
    Q1=1（会話の Q1140=1。この AC 9件で進める。issue 229 の AC 5 を含め、cmd・workdir を変数・式・${…} を含むテンプレート文字列で渡した tools.exec_command を今までどおり読む制約を known-limits に1行書くことも受け入れる）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督の理由: 依頼者の指示は「バグチケは全部進めて」で、issue 229 も起票済みのバグ。同じ関数の同じ読み方の直しで直る見込みが具体的に示されていて、製品の範囲は広がらない。実装で issue 229 が直らなければ、案のとおり止めて聞き直す。JavaScript の x<<name の件は再現していないので起票しない（実装の途中で手間なく再現できたら報告に足す。直さない）

