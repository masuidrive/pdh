## Q1 open | human | 2026-12-17T08:31:27Z#human-agreement | Q1. pdh（GitHub issue 232）: Codex の exec の入力の JavaScript の `x<<name` と改行を、Stop hook が here-document の開きと読み、後ろの文を数えない件を、下の AC で直してよいかを決めてください（AC を聞いた版 57e0126a）。
    Q1. pdh（GitHub issue 232）: Codex の exec の入力の JavaScript の `x<<name` と改行を、Stop hook が here-document の開きと読み、後ろの文を数えない件を、下の AC で直してよいかを決めてください（AC を聞いた版 57e0126a）。
    
    ## 誰が何をできるようになるか
    Codex の exec（JavaScript で道具を呼ぶ形）で作業させる人が対象です。agent の JavaScript にシフト演算子やコメントの `<<name` と改行があっても、Stop hook はその後ろの `pdh.py status --ticket-dir` や記録への書き込みを数えます。今は数えないので、止めるべき終了を通すことがあります。
    
    ## 再現（main 36deb897 の写し。本物の hook に会話の記録を当てた）
    - `./ticket.sh start A` のあと、exec の入力に `const y = x<<shift` と改行を置き、その後ろで変数で `tools.exec_command` に `status --ticket-dir tickets/X` を渡すと、hook は X を調べずに通しました。`<<shift` を消した入力と `x<<2` では X を調べて止めました。
    - `x << shift`、`x<<shift;`、行コメント、ブロックコメント、正規表現リテラル、テンプレートの `${…}` の中でも同じでした。後ろの文が記録への書き込みの場合も、`tools.exec_command` を含まない入力の文字列の場合も同じでした。
    - 文字列リテラルで `tools.exec_command` に渡した `cmd` は、issue 218 の直しで分けて読むので影響を受けませんでした。
    
    ## docs/known-limits.md の issue 218・229 の行との関係
    - その行は、変数や式で渡す `cmd` と渡さない文字列を、exec の入力のまま shell の文として読むことを受け入れています。文字列に書いた here-document の本文や `cd` を、shell の道具と同じには読めないという制約です。
    - この件は文字列ではなく、JavaScript のコード（演算子・コメント・正規表現）を here-document の開きと読む誤りで、その行には書いてありません。
    - 文字列の中の here-document で終わりの行が `EOF\`` のようにテンプレートの閉じと同じ行にある形は、今も入力の終わりまで伏せます。これはその行の制約に当たるので、このチケットでは変えません（AC 2）。
    
    ## 案
    - **A（推奨。下の AC はこの案）: exec の入力のうち JavaScript のコードの部分（文字列とテンプレートの文字の外）の `<<` を here-document の開きと読まない。**
      - pros: 止めるべき終了を通す誤りが無くなります。hook は exec の入力を JavaScript の字句で読む仕組み（`js_tokens`）をすでに持っているので、直す所は `scripts/pdh-stop-hook.py` の exec の入力を読む所に収まる見込みです。文字列の読み方（known-limits の行）は変わりません。
      - cons: 字句の読み方に頼るので、字句を読めない入力（入れ子が深すぎるなど）では今の読み方に戻ります。
    - **B: 直さず、known-limits の issue 218・229 の行に「JavaScript のコードの `<<name` と改行も here-document の開きと読む」と足して受け入れる。**
      - pros: コードを変えません。
      - cons: 止めるべき終了を通すのは Brief の許せない失敗（確かめていない AC で完了と言われる）につながるので、Brief の費用の文と pdh-file-issue の known-limits の条件（1回の損失が小さい）に合いません。
    - **C: here-document の正規表現を、shell の文の位置（コマンドの後ろの空白のあと）に限るよう狭める。**
      - pros: 直す所は正規表現1つです。
      - cons: shell の `cat<<EOF` も正しい here-document なので、空白の無い開きを読めなくなります。`x << shift` のような空白のある演算子は防げません。採れないと考えます。
    
    ## AC（scope.md の全文）
    1. Codex の exec の入力で、JavaScript のコードの部分（文字列リテラルとテンプレートリテラルの文字の部分の外。テンプレートの `${…}` の中、行コメント、ブロックコメント、正規表現リテラルを含む）に、`<<` のあとに名前が続き、そのあと実際の改行がある形（`x<<shift`、`x << shift`、`x<<shift;`、`// a<<shift`、`/* a<<shift */`、`/a<<shift/`、`` `${x<<shift}` ``）があっても、Stop hook はそのあとの入力を、その形が無い同じ入力と同じ判定で数える。その形の後ろに、変数で `tools.exec_command` に渡す `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<X>`、変数で `tools.exec_command` に渡す `tickets/<X>/progress.md` への書き込み、`tools.exec_command` を含まない入力の文字列に書いた同じ status のコマンドがあると、hook は X を調べて止める。`tests/test_stop_hook.py` の試験で本物の hook に会話の記録を当てて確かめ、同じ試験が直す前の版では（X を調べずに通すため）落ちる
    2. テンプレートリテラルの中に書いた here-document で、終わりの行（`EOF`）が単独の行にある形（実際の改行を含むテンプレート `cat >> notes.md <<'EOF'`・本文・`EOF` の行のあとでテンプレートを閉じ、変数で `tools.exec_command` に渡す）は、今と同じく、本文に書いた `--ticket-dir tickets/<X>` で X を調べず、テンプレートの後ろの `status --ticket-dir tickets/<X>` では X を調べて止める。`tests/test_stop_hook.py` の試験で確かめる。終わりの行がテンプレートの閉じと同じ行にある形（`` EOF` ``）で後ろの文を数えないのは、`docs/known-limits.md` の GitHub issue 218・229 の行（文字列に書いた here-document の制約）のとおりで、このチケットでは変えない
    3. Claude Code の Bash、Codex の shell・`exec_command` の道具、exec の入力の文字列リテラルで `tools.exec_command` に渡す `cmd` の読み方は変わらない。`docs/known-limits.md` の GitHub issue 218・229 の行とその見張りの試験 `test_constraint_codex_exec_command_variable_keeps_heredoc_text` を含め、`tests/test_stop_hook.py` の既存の試験は、このチケットで試験の関数を変えずに通る
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh-stop-hook.py` と `tests/test_stop_hook.py` の中に収まる。`product-brief.md`・`checks/`・`docs/known-limits.md`・この repo に入れた写しの `pdh/` は変わらない
    5. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - 文字列の中の here-document の読み方（known-limits の issue 218・229 の行の制約）は変えません。
    - `ticket.sh start`・`close`・`cd` が `<<name` の後ろにある場面は、今の読み方のままです。試験で確かめるのは `status --ticket-dir` と記録への書き込みです。
    - この repo の `pdh/` の写しへの反映は、閉じたあとの入れ替えで行います。
    
    ## PM が決まりで選んだこと（progress.md の ac-read の行）
    - AC の読み手の指摘に従い、AC 1 の範囲を JavaScript のコードの部分すべて（`${…}`・ブロックコメント・正規表現リテラルを含む）に広げ、後ろの文に記録への書き込みを足しました。足した形は PM が再現してから入れました。
    - AC 2 は、観察（本文の `--ticket-dir` で X を調べず、後ろの `status` で X を調べる）で書き、終わりの行が単独の行にある形に直しました。`EOF\`` の形は known-limits の既存の行に当たると書きました。
    - 起票した issue はありません。
    
    返事（例: `Q1=1`）を受けたら初回合意を記録し、start して進めます。
    1. A で、AC 1〜5 のとおり進める
    2. B（直さず known-limits に受け入れる）
    3. AC を直す（直す所を書いてください）

## Q1 closed | human | 2026-12-17T08:32:01Z@1557adfb2eadaea852bc4e5cb2b31212dd251671 | Q1. pdh（GitHub issue 232）: Codex の exec の入力の JavaScript の `x<<name` と改行を、Stop hook が here-document の開きと読み、後ろの文を数えない件を、下の AC で直してよいかを決めてください（AC を聞いた版 57e0126a）。
    Q1=1（会話の Q1370=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。A: exec の入力の JavaScript のコードの部分の << を here-document の開きと読まない。AC 1〜5 で進める。決まり: 依頼者の「バグチケは全部進めて」「全部進めて」。B は止めるべき終了を通す失敗で known-limits の条件（1回の損失が小さい）に合わない。C は shell の正しい here-document を読めなくし x << shift も防げない。A は既にある js_tokens を使い直す所が scripts/pdh-stop-hook.py に収まり known-limits の既存の行を変えない）

