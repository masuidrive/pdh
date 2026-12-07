## Q1 open | human | 2026-12-07T14:45:10Z#human-agreement | Q1. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    Q1. PDH GitHub #140（依頼のタグを `<request action="open|update|close|cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    依頼者の言葉（12/07）:「今は `<request id="q...">` のタグと `<request-close id="..."/>` タグを使ってるけど、`<request action="open">` の方がいいかな。action=update, close, cancel にして。」
    
    今の main（8c30a87）で確かめたこと:
    - `pdh.py request` は `open`・`close`・`show` だけで、`open` は `<request id="Q1">`、`close` は `<request-close id="Q1">` を返す。出した依頼の中身を変えるコマンドは無い。
    - 返事を受けたときも、返事が要らなくなったときも `close` を使うので、取り下げが人の返事として読まれる。使い捨ての clone で、初回合意を聞く依頼を「AC を直して聞き直すので要らなくなった」で `close` すると、`status` は「人の返事（…要らなくなった）を記録に反映していない。合意なら first-agreement を記録」と返した。読み直しの上限で開いた依頼を「不要」で閉じても、もう1回読ませる許可に数えられる（コードで確かめた）。
    - Stop hook は `<request …>` を属性によらず返事待ちに数えるので、タグだけを変えると `action="close"`・`action="cancel"` も返事待ちと読む。
    
    終わると、PDH を使う人とその agent は、出した依頼を `request update` で直し、要らなくなった依頼を `request cancel` で理由つきで取り下げられます。どちらもチケットに残るので、会話が切れても次の会話は取り下げた依頼の返事を待たず、取り下げを合意や承認の返事と取り違えません。会話のタグは `<request id action>` の1つの形になり、開いた・直した・閉じた・取り下げたを `action` で見分けられます。入れ替える前の記録と前の形のタグも読まれ続けます。
    
    ## 完了条件（AC。`scope.md` の全文）
    
    - `pdh.py request` の `open`・`update`・`close`・`cancel` が会話に出すために返す依頼のタグは、どれも `<request id="Q5" action="…">` で始まり `</request>` で終わる1つの形で、`action` はコマンドの名前と同じ（`open`・`update`・`close`・`cancel`）。人間以外の宛先の依頼では、`action` のあとに `to="browser-agent"` などが付く。4つのコマンドの出力には、`action` の無い `<request id="Q5">` も `<request-close` も出ない。
    - `pdh.py request update <番号>`（本文は引数か `--file`）は、開いている依頼の本文を差し替える。本文の `Q1` は `open` と同じく番号に置き換え、件名は `open` と同じく `--subject` か新しい本文の1行目から作る。`requests.md` に `## Q5 updated` で始まる見出し（欄の並びは今の `open`・`closed` の見出しと同じ）と新しい本文を、`progress.md` に `- request` の1行（欄は番号・`updated`・宛先・件名）を足して commit し、`open` と同じく先頭に `Q5. ` を付けた新しい本文を入れた `action="update"` のタグを返す。そのあと `pdh.py request show Q5` は新しい本文と件名を出し、`pdh.py status` はその依頼を今までどおり開いている依頼として数える（人間宛てなら人の番で `asked: open Q5`）。初回合意を聞く番に人間宛ての依頼を差し替えるとき、新しい本文にも、差し替える依頼のほかの人間宛ての依頼の本文にも Brief の差分の全行がそろわなければ、`error=brief-diff` で断り、何も記録しない。
    - `pdh.py request close <番号>` は今までどおり返事を `requests.md` の `## Q5 closed` で始まる見出しで記録し、返事の1行目を入れた `action="close"` のタグを返す。
    - `pdh.py request cancel <番号>`（理由は引数か `--file`）は、開いている依頼を取り下げたことと理由を、`requests.md` に `## Q5 cancelled` で始まる見出し（欄の並びは今の見出しと同じ）で、`progress.md` に `- request` の1行（欄は番号・`cancelled`・理由の1行目）で足して commit し、理由の1行目を入れた `action="cancel"` のタグを返す（出力の1行目は `pdh-request: ticket=<名前> id=Q5 state=cancelled to=<宛先>`）。そのあと `pdh.py status` と `pdh.py next` は、その依頼を開いている依頼にも人の返事にも数えず、番号なしの `pdh.py request show` も開いている依頼の一覧に出さない。初回合意か完了承認を聞く番に取り下げたら、`status` は人の番のまま `asked: none` と、`request open` で聞くことを `needs:` に返し、返事を記録に反映する agent の番にはしない。読み直しの上限（`reread-limit`）で開いた依頼を取り下げても、もう1回読ませる許可にはならない。`pdh.py request show Q5` は、取り下げたことと理由を出す。
    - 閉じた依頼と取り下げた依頼への `update`・`close`・`cancel` は `error=closed`、無い番号は `error=no-request` で断り（終了コード 2）、何も記録しない。
    - Stop hook は、返答の中の依頼のタグのうち、`action` が `close` か `cancel` のものはその番号を閉じたものとして読み、ほかのもの（`open`・`update` と、PDH を入れ替える前の `action` の無い `<request id="…">` を含む）は、同じ返答に同じ番号を閉じるタグが無ければ今までどおり返事待ちとして数える。PDH を入れ替える前の `<request-close id="…">` も、期限を設けずにその番号を閉じたものとして読む。`requests.md` を読むときは、最後の見出しが `open` か `updated` の依頼を開いている依頼として数え、`closed` か `cancelled` の依頼は数えない。
    - PDH を入れ替える前に `## Q5 open`・`## Q5 closed` の見出しで書いた `requests.md` は、書き換えずに今までどおり `status`・`next`・`request show`・Stop hook が読む。
    - `skills/pdh/SKILL.md` の「質問と引き継ぎ」は、依頼を開く・中身を変える・返事を受けて閉じる・返事が要らなくなって取り下げるときの `pdh.py request` のコマンド（`open`・`update`・`close`・`cancel`）を書き、チケットが無いときに自分で書く形の例を `<request id="Q3" action="open">` と `<request id="Q3" action="close">` で示し、`<request-close>` を書かない。`scripts/README.md` の「人への依頼と返事を残す」、`INSTALL.md` の「Stop hook」、`USAGE.md` の `progress.md` の行の説明も同じ形を書く。`skills/pdh/SKILL.md` の文字数は、今の試験の上限（8,556 文字）を超えない。
    - 通常の試験（`bash scripts/test-all.sh`）が通る（どのチケットにも付く AC）。
    
    ## PM が決まりで選んだこと（issue が「合意のときに決めること」とした3つを含む）
    
    - `update`・`cancel` を出すコマンドと記録の形: `pdh.py request` に `update`・`cancel` を足し、`requests.md` の見出し `updated`・`cancelled` と、`progress.md` の `- request` の行で記録する。タグは同じコマンドが返す。決まり: SKILL.md 161行目（PM はコマンドが返したタグをそのまま出す）と scripts/README.md 154行目（hook は返答のタグを記録に照らす）。タグと記録を別々に書くと食い違うため。`open`・`closed` の見出しは変えない（Brief 13行目。入れ替えても今の記録をそのまま使える）。
    - 入れ替える前のタグ（`action` の無い `<request id>` と `<request-close>`）: Stop hook は期限を設けずに読み続ける。決まり: Brief 13行目と、GitHub #113 のコードレビューの定義の3（前のバージョンでできていたことを落とさない。「触らない」で直せるならそうする）。今の読み方を残すだけで、足すコードは無い。
    - GitHub の bot: 変えない。決まり: AGENTS.md 24行目（bot は SKILL.md と USAGE.md に従い、`_pdh.md` には Actions で変わる点だけを書く）。Issue のコメントを `<request>` で囲まない決まり（`_pdh.md` 12行目）は `action` によらず当てはまり、bot は Stop hook を切って動く。
    - 別の進め方の読み手（alternatives-1）は4案を返した。採ったのは今の AC の案。ほかの3案（作らない／`update` とタグの統一を外す／タグの統一を後回しにする）は、依頼者の求めた形の一部を外すので採らない。
    - AC の読み手（ac-read-1）の指摘のうち、書き足りなかった所（`update` の件名と `Q5. `、Brief の差分の検査を差し替える前の自分の本文で通さないこと、`cancel` の宛先、hook が `updated` の見出しを開いている依頼と読むこと、`action` が4つ以外の値のときは今までどおり返事待ちに数えること、取り下げた依頼が `show` の一覧から消えること）は AC を書き直した。
    - AC に入れず known-limits に書くもの（このチケットで `docs/known-limits.md` に1行足す）: `update` は番号を変えずに本文を変えるので、人が差し替える前の本文を読んで書いた返事を、差し替えたあとの本文への返事として残せる。初回合意や完了承認で起きると、見ていない AC や版への返事として記録される。回避: 合意と承認の依頼の中身を変えるときは、`update` せずに `cancel` して新しい番号で `open` する。仕組みで防ぐのは依頼の範囲を広げることになるため、known-limits に置いて受け入れを決めてもらう（Brief 11行目）。
    - AC に入れず、起票の候補にするもの: (a) `update` のあとの `request show` は今の本文だけを出し、前の本文と差し替えた日時は `requests.md` にだけ残る。(b) 前の版の PDH に戻すと、新しい `updated`・`cancelled` の見出しを読めない（依頼の本文に混ざり、開いたままと読む）。前の版へ戻すのは Brief の外部制約の場面（入れる、新しい版に入れ替える）に無い。
    - AC に入れないもの（足さずに済むもの）: チケットが無い会話で `update`・`cancel` を自分で書く書き方は、AC8 の SKILL.md の段落（4つの `action` と、チケットが無いときは同じ形で自分で書く）で足りる。known-limits の今の19行目（人間以外の宛先の開いている `<request>` を書けば hook が通す）は、`update` のタグにもそのまま当たるので変えない。
    
    ## 今回やらないこと
    
    - `github-bot/` の変更。
    - `status`・`next` の `needs:` の文で `update`・`cancel` を案内すること（コマンドは SKILL.md と scripts/README.md で知らせる）。
    - 入れ替える前の `requests.md` を書き換える仕組み（見出しを変えないので要らない）。
    - 上の起票の候補 (a)(b)。
    
    ## 確かめられなかった前提
    
    - 製品が自分のスクリプトで `pdh.py request` の出力（`<request-close>` など）を読んでいるか。PDH の中で読むのは Stop hook だけ（`git grep` で確かめた）。製品の側は確かめられない。
    - 読み直しの上限で開いた依頼を取り下げたときの振る舞いは、コード（`scripts/pdh_status.py` 186〜189行）を読んで確かめ、実行はしていない。
    - SKILL.md の文字数は、下書きで約55文字増（今 8,415、上限 8,556）。実際の文で数えるのは実装のあと。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この AC で進める。理由: Brief の困り事「会話が切れると、どこまで進んだか、何を合意したかが分からなくなる」に当たる、取り下げを合意や承認の返事と取り違える場面を、記録で見分けられるようにするため。known-limits の1行と起票の候補 (a)(b) もこのまま受け入れる。
    - Q1=2 直してほしい所がある（AC の番号と直し方を書いてください）。直して `ac-check` を確かめ直し、もう一度聞きます。
    
    返事を受けたら合意を記録し、`./ticket.sh start` で作業用の worktree を作って実装に入ります。

## Q1 closed | human | 2026-12-07T14:45:59Z@4f94db88fc518e408e0abf74a4bb3dcd06869aa2 | Q1. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    取り下げ（返事ではない）: 依頼の本文に載せた AC2 の文の波かっこの印を open が番号 Q1 に置き換え、AC の全文が scope.md と食い違ったため。AC2 をその印を書かない言い方に直し、次の番号で聞き直す。人には出していない

## Q2 open | human | 2026-12-07T14:46:28Z#human-agreement | Q2. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    Q2. PDH GitHub #140（依頼のタグを `<request action="open|update|close|cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    依頼者の言葉（12/07）:「今は `<request id="q...">` のタグと `<request-close id="..."/>` タグを使ってるけど、`<request action="open">` の方がいいかな。action=update, close, cancel にして。」
    
    今の main（8c30a87）で確かめたこと:
    - `pdh.py request` は `open`・`close`・`show` だけで、`open` は `<request id="Q5">`、`close` は `<request-close id="Q5">` を返す。出した依頼の中身を変えるコマンドは無い。
    - 返事を受けたときも、返事が要らなくなったときも `close` を使うので、取り下げが人の返事として読まれる。使い捨ての clone で、初回合意を聞く依頼を「AC を直して聞き直すので要らなくなった」で `close` すると、`status` は「人の返事（…要らなくなった）を記録に反映していない。合意なら first-agreement を記録」と返した。読み直しの上限で開いた依頼を「不要」で閉じても、もう1回読ませる許可に数えられる（コードで確かめた）。
    - Stop hook は `<request …>` を属性によらず返事待ちに数えるので、タグだけを変えると `action="close"`・`action="cancel"` も返事待ちと読む。
    
    終わると、PDH を使う人とその agent は、出した依頼を `request update` で直し、要らなくなった依頼を `request cancel` で理由つきで取り下げられます。どちらもチケットに残るので、会話が切れても次の会話は取り下げた依頼の返事を待たず、取り下げを合意や承認の返事と取り違えません。会話のタグは `<request id action>` の1つの形になり、開いた・直した・閉じた・取り下げたを `action` で見分けられます。入れ替える前の記録と前の形のタグも読まれ続けます。
    
    ## 完了条件（AC。`scope.md` の全文）
    
    - `pdh.py request` の `open`・`update`・`close`・`cancel` が会話に出すために返す依頼のタグは、どれも `<request id="Q5" action="…">` で始まり `</request>` で終わる1つの形で、`action` はコマンドの名前と同じ（`open`・`update`・`close`・`cancel`）。人間以外の宛先の依頼では、`action` のあとに `to="browser-agent"` などが付く。4つのコマンドの出力には、`action` の無い `<request id="Q5">` も `<request-close` も出ない。
    - `pdh.py request update <番号>`（本文は引数か `--file`）は、開いている依頼の本文を差し替える。本文の中の番号の印は `open` と同じく取った番号に置き換え、件名は `open` と同じく `--subject` か新しい本文の1行目から作る。`requests.md` に `## Q5 updated` で始まる見出し（欄の並びは今の `open`・`closed` の見出しと同じ）と新しい本文を、`progress.md` に `- request` の1行（欄は番号・`updated`・宛先・件名）を足して commit し、`open` と同じく先頭に `Q5. ` を付けた新しい本文を入れた `action="update"` のタグを返す。そのあと `pdh.py request show Q5` は新しい本文と件名を出し、`pdh.py status` はその依頼を今までどおり開いている依頼として数える（人間宛てなら人の番で `asked: open Q5`）。初回合意を聞く番に人間宛ての依頼を差し替えるとき、新しい本文にも、差し替える依頼のほかの人間宛ての依頼の本文にも Brief の差分の全行がそろわなければ、`error=brief-diff` で断り、何も記録しない。
    - `pdh.py request close <番号>` は今までどおり返事を `requests.md` の `## Q5 closed` で始まる見出しで記録し、返事の1行目を入れた `action="close"` のタグを返す。
    - `pdh.py request cancel <番号>`（理由は引数か `--file`）は、開いている依頼を取り下げたことと理由を、`requests.md` に `## Q5 cancelled` で始まる見出し（欄の並びは今の見出しと同じ）で、`progress.md` に `- request` の1行（欄は番号・`cancelled`・理由の1行目）で足して commit し、理由の1行目を入れた `action="cancel"` のタグを返す（出力の1行目は `pdh-request: ticket=<名前> id=Q5 state=cancelled to=<宛先>`）。そのあと `pdh.py status` と `pdh.py next` は、その依頼を開いている依頼にも人の返事にも数えず、番号なしの `pdh.py request show` も開いている依頼の一覧に出さない。初回合意か完了承認を聞く番に取り下げたら、`status` は人の番のまま `asked: none` と、`request open` で聞くことを `needs:` に返し、返事を記録に反映する agent の番にはしない。読み直しの上限（`reread-limit`）で開いた依頼を取り下げても、もう1回読ませる許可にはならない。`pdh.py request show Q5` は、取り下げたことと理由を出す。
    - 閉じた依頼と取り下げた依頼への `update`・`close`・`cancel` は `error=closed`、無い番号は `error=no-request` で断り（終了コード 2）、何も記録しない。
    - Stop hook は、返答の中の依頼のタグのうち、`action` が `close` か `cancel` のものはその番号を閉じたものとして読み、ほかのもの（`open`・`update` と、PDH を入れ替える前の `action` の無い `<request id="…">` を含む）は、同じ返答に同じ番号を閉じるタグが無ければ今までどおり返事待ちとして数える。PDH を入れ替える前の `<request-close id="…">` も、期限を設けずにその番号を閉じたものとして読む。`requests.md` を読むときは、最後の見出しが `open` か `updated` の依頼を開いている依頼として数え、`closed` か `cancelled` の依頼は数えない。
    - PDH を入れ替える前に `## Q5 open`・`## Q5 closed` の見出しで書いた `requests.md` は、書き換えずに今までどおり `status`・`next`・`request show`・Stop hook が読む。
    - `skills/pdh/SKILL.md` の「質問と引き継ぎ」は、依頼を開く・中身を変える・返事を受けて閉じる・返事が要らなくなって取り下げるときの `pdh.py request` のコマンド（`open`・`update`・`close`・`cancel`）を書き、チケットが無いときに自分で書く形の例を `<request id="Q3" action="open">` と `<request id="Q3" action="close">` で示し、`<request-close>` を書かない。`scripts/README.md` の「人への依頼と返事を残す」、`INSTALL.md` の「Stop hook」、`USAGE.md` の `progress.md` の行の説明も同じ形を書く。`skills/pdh/SKILL.md` の文字数は、今の試験の上限（8,556 文字）を超えない。
    - 通常の試験（`bash scripts/test-all.sh`）が通る（どのチケットにも付く AC）。
    
    ## PM が決まりで選んだこと（issue が「合意のときに決めること」とした3つを含む）
    
    - `update`・`cancel` を出すコマンドと記録の形: `pdh.py request` に `update`・`cancel` を足し、`requests.md` の見出し `updated`・`cancelled` と、`progress.md` の `- request` の行で記録する。タグは同じコマンドが返す。決まり: SKILL.md 161行目（PM はコマンドが返したタグをそのまま出す）と scripts/README.md 154行目（hook は返答のタグを記録に照らす）。タグと記録を別々に書くと食い違うため。`open`・`closed` の見出しは変えない（Brief 13行目。入れ替えても今の記録をそのまま使える）。
    - 入れ替える前のタグ（`action` の無い `<request id>` と `<request-close>`）: Stop hook は期限を設けずに読み続ける。決まり: Brief 13行目と、GitHub #113 のコードレビューの定義の3（前のバージョンでできていたことを落とさない。「触らない」で直せるならそうする）。今の読み方を残すだけで、足すコードは無い。
    - GitHub の bot: 変えない。決まり: AGENTS.md 24行目（bot は SKILL.md と USAGE.md に従い、`_pdh.md` には Actions で変わる点だけを書く）。Issue のコメントを `<request>` で囲まない決まり（`_pdh.md` 12行目）は `action` によらず当てはまり、bot は Stop hook を切って動く。
    - 別の進め方の読み手（alternatives-1）は4案を返した。採ったのは今の AC の案。ほかの3案（作らない／`update` とタグの統一を外す／タグの統一を後回しにする）は、依頼者の求めた形の一部を外すので採らない。
    - AC の読み手（ac-read-1）の指摘のうち、書き足りなかった所（`update` の件名と `Q5. `、Brief の差分の検査を差し替える前の自分の本文で通さないこと、`cancel` の宛先、hook が `updated` の見出しを開いている依頼と読むこと、`action` が4つ以外の値のときは今までどおり返事待ちに数えること、取り下げた依頼が `show` の一覧から消えること）は AC を書き直した。
    - AC に入れず known-limits に書くもの（このチケットで `docs/known-limits.md` に1行足す）: `update` は番号を変えずに本文を変えるので、人が差し替える前の本文を読んで書いた返事を、差し替えたあとの本文への返事として残せる。初回合意や完了承認で起きると、見ていない AC や版への返事として記録される。回避: 合意と承認の依頼の中身を変えるときは、`update` せずに `cancel` して新しい番号で `open` する。仕組みで防ぐのは依頼の範囲を広げることになるため、known-limits に置いて受け入れを決めてもらう（Brief 11行目）。
    - AC に入れず、起票の候補にするもの: (a) `update` のあとの `request show` は今の本文だけを出し、前の本文と差し替えた日時は `requests.md` にだけ残る。(b) 前の版の PDH に戻すと、新しい `updated`・`cancelled` の見出しを読めない（依頼の本文に混ざり、開いたままと読む）。前の版へ戻すのは Brief の外部制約の場面（入れる、新しい版に入れ替える）に無い。
    - AC に入れないもの（足さずに済むもの）: チケットが無い会話で `update`・`cancel` を自分で書く書き方は、AC8 の SKILL.md の段落（4つの `action` と、チケットが無いときは同じ形で自分で書く）で足りる。known-limits の今の19行目（人間以外の宛先の開いている `<request>` を書けば hook が通す）は、`update` のタグにもそのまま当たるので変えない。
    
    ## 今回やらないこと
    
    - `github-bot/` の変更。
    - `status`・`next` の `needs:` の文で `update`・`cancel` を案内すること（コマンドは SKILL.md と scripts/README.md で知らせる）。
    - 入れ替える前の `requests.md` を書き換える仕組み（見出しを変えないので要らない）。
    - 上の起票の候補 (a)(b)。
    
    ## 確かめられなかった前提
    
    - 製品が自分のスクリプトで `pdh.py request` の出力（`<request-close>` など）を読んでいるか。PDH の中で読むのは Stop hook だけ（`git grep` で確かめた）。製品の側は確かめられない。
    - 読み直しの上限で開いた依頼を取り下げたときの振る舞いは、コード（`scripts/pdh_status.py` 186〜189行）を読んで確かめ、実行はしていない。
    - SKILL.md の文字数は、下書きで約55文字増（今 8,415、上限 8,556）。実際の文で数えるのは実装のあと。
    
    ## 依頼と返し方
    
    - Q2=1 (推奨) この AC で進める。理由: Brief の困り事「会話が切れると、どこまで進んだか、何を合意したかが分からなくなる」に当たる、取り下げを合意や承認の返事と取り違える場面を、記録で見分けられるようにするため。known-limits の1行と起票の候補 (a)(b) もこのまま受け入れる。
    - Q2=2 直してほしい所がある（AC の番号と直し方を書いてください）。直して `ac-check` を確かめ直し、もう一度聞きます。
    
    返事を受けたら合意を記録し、`./ticket.sh start` で作業用の worktree を作って実装に入ります。

## Q2 closed | human | 2026-12-07T14:48:39Z@1908c122c5fb46293af653776c2a883137e7a995 | Q2. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 完了条件（AC）に合意してください。
    Q2（会話の Q290）=2: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。直すこと: 初回合意と完了承認の依頼（理由の欄が human-agreement か approval）への update は断り、cancel して新しい番号で open するよう返す。known-limits の1行は足さない。選んだ理由: (1) 古い本文への返事が新しい本文への返事として残る場面は、Brief の許せない失敗『合意していない AC で作られる』『承認していない版で閉じられる』に当たる。(2) 新しく受け入れる制約を known-limits に書けるのは依頼者が受け入れたときで（依頼者の 12/07 の Q260=1『許せる失敗には、依頼者が受け入れて known-limits に書く制約の範囲を書く』）、監督は受け入れられない。(3) 前の版には update が無く、合意と承認の依頼の中身を変えるには新しい番号が要ったので、この場面は起きなかった。前の版でできていたことを落とさない（依頼者のコードレビューの定義の3）。断る分岐は、記録にある理由の欄を見るだけで済む

## Q3 open | human | 2026-12-07T14:50:50Z#human-agreement | Q3. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 直した完了条件（AC）に合意してください。
    Q3. PDH GitHub #140（依頼のタグを `<request action="open|update|close|cancel">` の1つの形にする）: 直した完了条件（AC）に合意してください。
    
    ## 前の依頼（会話の Q290）からの変更
    
    監督の Q290=2（依頼者の答えではない）を受けて、次のように直しました。
    - 初回合意か完了承認を聞く番に開いた依頼への `update` は `error=reask` で断り、`cancel` してから新しい番号で `open` するよう返す AC を足した（AC の3つ目）。
    - そのため、known-limits に足す予定だった1行（差し替える前の本文への返事が、差し替えたあとの本文への返事として残る）は足さない。この場面は起きなくなる。
    - AC2 から、合意を聞く番の `update` に Brief の差分の検査を当てる文を外した（PM が選んだ。理由は下の「PM が決まりで選んだこと」）。
    
    ## 背景と理由
    
    依頼者の言葉（12/07）:「今は `<request id="q...">` のタグと `<request-close id="..."/>` タグを使ってるけど、`<request action="open">` の方がいいかな。action=update, close, cancel にして。」
    
    今の main（8c30a87）で確かめたこと:
    - `pdh.py request` は `open`・`close`・`show` だけで、`open` は `<request id="Q5">`、`close` は `<request-close id="Q5">` を返す。出した依頼の中身を変えるコマンドは無い。
    - 返事を受けたときも、返事が要らなくなったときも `close` を使うので、取り下げが人の返事として読まれる。使い捨ての clone で、初回合意を聞く依頼を「AC を直して聞き直すので要らなくなった」で `close` すると、`status` は「人の返事（…要らなくなった）を記録に反映していない。合意なら first-agreement を記録」と返した。読み直しの上限で開いた依頼を「不要」で閉じても、もう1回読ませる許可に数えられる（コードで確かめた）。
    - Stop hook は `<request …>` を属性によらず返事待ちに数えるので、タグだけを変えると `action="close"`・`action="cancel"` も返事待ちと読む。
    
    終わると、PDH を使う人とその agent は、出した依頼を `request update` で直し、要らなくなった依頼を `request cancel` で理由つきで取り下げられます。初回合意と完了承認の依頼は直せず、取り下げて新しい番号で聞き直します。どれもチケットに残るので、会話が切れても次の会話は取り下げた依頼の返事を待たず、取り下げを合意や承認の返事と取り違えません。会話のタグは `<request id action>` の1つの形になり、開いた・直した・閉じた・取り下げたを `action` で見分けられます。入れ替える前の記録と前の形のタグも読まれ続けます。
    
    ## 完了条件（AC。`scope.md` の全文）
    
    - `pdh.py request` の `open`・`update`・`close`・`cancel` が会話に出すために返す依頼のタグは、どれも `<request id="Q5" action="…">` で始まり `</request>` で終わる1つの形で、`action` はコマンドの名前と同じ（`open`・`update`・`close`・`cancel`）。人間以外の宛先の依頼では、`action` のあとに `to="browser-agent"` などが付く。4つのコマンドの出力には、`action` の無い `<request id="Q5">` も `<request-close` も出ない。
    - `pdh.py request update <番号>`（本文は引数か `--file`）は、開いている依頼の本文を差し替える。本文の中の番号の印は `open` と同じく取った番号に置き換え、件名は `open` と同じく `--subject` か新しい本文の1行目から作る。`requests.md` に `## Q5 updated` で始まる見出し（欄の並びは今の `open`・`closed` の見出しと同じ）と新しい本文を、`progress.md` に `- request` の1行（欄は番号・`updated`・宛先・件名）を足して commit し、`open` と同じく先頭に `Q5. ` を付けた新しい本文を入れた `action="update"` のタグを返す。そのあと `pdh.py request show Q5` は新しい本文と件名を出し、`pdh.py status` はその依頼を今までどおり開いている依頼として数える（人間宛てなら人の番で `asked: open Q5`）。
    - 初回合意か完了承認を聞く番に開いた依頼（`requests.md` の `open` の見出しの時刻のあとに `#human-agreement` か `#approval` が付いたもの）への `pdh.py request update` は `error=reask` で断り（終了コード 2）、何も記録しない。断ったときの出力には、その依頼を `cancel` してから新しい番号で `open` して聞き直すことを書く。
    - `pdh.py request close <番号>` は今までどおり返事を `requests.md` の `## Q5 closed` で始まる見出しで記録し、返事の1行目を入れた `action="close"` のタグを返す。
    - `pdh.py request cancel <番号>`（理由は引数か `--file`）は、開いている依頼を取り下げたことと理由を、`requests.md` に `## Q5 cancelled` で始まる見出し（欄の並びは今の見出しと同じ）で、`progress.md` に `- request` の1行（欄は番号・`cancelled`・理由の1行目）で足して commit し、理由の1行目を入れた `action="cancel"` のタグを返す（出力の1行目は `pdh-request: ticket=<名前> id=Q5 state=cancelled to=<宛先>`）。そのあと `pdh.py status` と `pdh.py next` は、その依頼を開いている依頼にも人の返事にも数えず、番号なしの `pdh.py request show` も開いている依頼の一覧に出さない。初回合意か完了承認を聞く番に取り下げたら、`status` は人の番のまま `asked: none` と、`request open` で聞くことを `needs:` に返し、返事を記録に反映する agent の番にはしない。読み直しの上限（`reread-limit`）で開いた依頼を取り下げても、もう1回読ませる許可にはならない。`pdh.py request show Q5` は、取り下げたことと理由を出す。
    - 閉じた依頼と取り下げた依頼への `update`・`close`・`cancel` は `error=closed`、無い番号は `error=no-request` で断り（終了コード 2）、何も記録しない。
    - Stop hook は、返答の中の依頼のタグのうち、`action` が `close` か `cancel` のものはその番号を閉じたものとして読み、ほかのもの（`open`・`update` と、PDH を入れ替える前の `action` の無い `<request id="…">` を含む）は、同じ返答に同じ番号を閉じるタグが無ければ今までどおり返事待ちとして数える。PDH を入れ替える前の `<request-close id="…">` も、期限を設けずにその番号を閉じたものとして読む。`requests.md` を読むときは、最後の見出しが `open` か `updated` の依頼を開いている依頼として数え、`closed` か `cancelled` の依頼は数えない。
    - PDH を入れ替える前に `## Q5 open`・`## Q5 closed` の見出しで書いた `requests.md` は、書き換えずに今までどおり `status`・`next`・`request show`・Stop hook が読む。
    - `skills/pdh/SKILL.md` の「質問と引き継ぎ」は、依頼を開く・中身を変える・返事を受けて閉じる・返事が要らなくなって取り下げるときの `pdh.py request` のコマンド（`open`・`update`・`close`・`cancel`）を書き、チケットが無いときに自分で書く形の例を `<request id="Q3" action="open">` と `<request id="Q3" action="close">` で示し、`<request-close>` を書かない。`scripts/README.md` の「人への依頼と返事を残す」、`INSTALL.md` の「Stop hook」、`USAGE.md` の `progress.md` の行の説明も同じ形を書く。`skills/pdh/SKILL.md` の文字数は、今の試験の上限（8,556 文字）を超えない。
    - 通常の試験（`bash scripts/test-all.sh`）が通る（どのチケットにも付く AC）。
    
    ## PM が決まりで選んだこと（issue が「合意のときに決めること」とした3つを含む）
    
    - `update`・`cancel` を出すコマンドと記録の形: `pdh.py request` に `update`・`cancel` を足し、`requests.md` の見出し `updated`・`cancelled` と、`progress.md` の `- request` の行で記録する。タグは同じコマンドが返す。決まり: SKILL.md 161行目（PM はコマンドが返したタグをそのまま出す）と scripts/README.md 154行目（hook は返答のタグを記録に照らす）。タグと記録を別々に書くと食い違うため。`open`・`closed` の見出しは変えない（Brief 13行目。入れ替えても今の記録をそのまま使える）。
    - 入れ替える前のタグ（`action` の無い `<request id>` と `<request-close>`）: Stop hook は期限を設けずに読み続ける。決まり: Brief 13行目と、GitHub #113 のコードレビューの定義の3（前のバージョンでできていたことを落とさない。「触らない」で直せるならそうする）。今の読み方を残すだけで、足すコードは無い。
    - GitHub の bot: 変えない。決まり: AGENTS.md 24行目（bot は SKILL.md と USAGE.md に従い、`_pdh.md` には Actions で変わる点だけを書く）。Issue のコメントを `<request>` で囲まない決まり（`_pdh.md` 12行目）は `action` によらず当てはまり、bot は Stop hook を切って動く。
    - 断るときのラベル `error=reask`: 短い ASCII のラベルにする決まり（AGENTS.md 20行目）による。
    - AC2 から Brief の差分の検査を外したこと: 合意を聞く番に開いた依頼は、記録の理由が `human-agreement` になり、AC の3つ目で `update` できない。残るのは、ほかの番に開いた依頼を合意の番に差し替える場面だけで、その依頼は `open` のときも検査されていない（`open` の検査は合意を聞く番に開くときだけ）。外しても `open` が守っていることは落ちず、`update` は記録の理由の欄だけを見ればよくなる。決まり: Brief 10行目（AC に要る以上のコードを書かれる）と、GitHub #113 のコードレビューの定義の5（仕様より多くのことをしているコード）。
    - 別の進め方の読み手（alternatives-1）は4案を返した。採ったのは今の AC の案。ほかの3案（作らない／`update` とタグの統一を外す／タグの統一を後回しにする）は、依頼者の求めた形の一部を外すので採らない。
    - AC の読み手（ac-read-1）の指摘のうち、書き足りなかった所（`update` の件名と `Q5. `、`cancel` の宛先、hook が `updated` の見出しを開いている依頼と読むこと、`action` が4つ以外の値のときは今までどおり返事待ちに数えること、取り下げた依頼が `show` の一覧から消えること）は AC を書き直した。
    - AC に入れず、起票の候補にするもの: (a) `update` のあとの `request show` は今の本文だけを出し、前の本文と差し替えた日時は `requests.md` にだけ残る。(b) 前の版の PDH に戻すと、新しい `updated`・`cancelled` の見出しを読めない（依頼の本文に混ざり、開いたままと読む）。前の版へ戻すのは Brief の外部制約の場面（入れる、新しい版に入れ替える）に無い。
    - AC に入れないもの（足さずに済むもの）: チケットが無い会話で `update`・`cancel` を自分で書く書き方は、AC の最後の SKILL.md の段落（4つの `action` と、チケットが無いときは同じ形で自分で書く）で足りる。known-limits の今の19行目（人間以外の宛先の開いている `<request>` を書けば hook が通す）は、`update` のタグにもそのまま当たるので変えない。
    
    ## 今回やらないこと
    
    - `github-bot/` の変更。
    - `status`・`next` の `needs:` の文で `update`・`cancel` を案内すること（コマンドは SKILL.md と scripts/README.md で知らせる）。
    - 入れ替える前の `requests.md` を書き換える仕組み（見出しを変えないので要らない）。
    - known-limits への新しい行。
    - 上の起票の候補 (a)(b)。
    
    ## 確かめられなかった前提
    
    - 製品が自分のスクリプトで `pdh.py request` の出力（`<request-close>` など）を読んでいるか。PDH の中で読むのは Stop hook だけ（`git grep` で確かめた）。製品の側は確かめられない。
    - 読み直しの上限で開いた依頼を取り下げたときの振る舞いと、完了承認を聞く番に開いた依頼の見出しに `#approval` が付くことは、コード（`scripts/pdh_status.py` 186〜189行・1075行、`scripts/pdh_request.py` 173行）を読んで確かめ、実行はしていない。初回合意の番の `#human-agreement` は、このチケットの記録で確かめた。
    - SKILL.md の文字数は、下書きで約55文字増（今 8,415、上限 8,556）。実際の文で数えるのは実装のあと。
    
    ## 依頼と返し方
    
    - Q3=1 (推奨) この AC で進める。理由: Brief の困り事「会話が切れると、どこまで進んだか、何を合意したかが分からなくなる」に当たる、取り下げを合意や承認の返事と取り違える場面を記録で見分けられるようにし、合意と承認の依頼は番号ごとに1つの本文に保つため（許せない失敗「合意していない AC で作られる」「承認していない版で閉じられる」）。起票の候補 (a)(b) もこのまま受け入れる。
    - Q3=2 直してほしい所がある（AC の番号と直し方を書いてください）。直して `ac-check` を確かめ直し、もう一度聞きます。
    
    返事を受けたら合意を記録し、`./ticket.sh start` で作業用の worktree を作って実装に入ります。

## Q3 closed | human | 2026-12-07T14:52:21Z@8c53def20f3a9b12dfbb9a2ded90bd754df465b9 | Q3. PDH GitHub #140（依頼のタグを `<request action="open／update／close／cancel">` の1つの形にする）: 直した完了条件（AC）に合意してください。
    Q3（会話の Q291）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: Q290=2 で求めた直し（初回合意と完了承認の依頼への update を error=reask で断り、cancel して新しい番号で open するよう返す）が AC の2つ目に入り、known-limits の新しい行は無くなった。ほかの AC は依頼者が #140 で求めた形（action=open・update・close・cancel の1つのタグ）のとおり

## Q4 open | human | 2026-12-07T15:51:07Z#approval | GitHub #140（依頼のタグを action の付いた1つの形にする）を閉じてよいか、承認をお願いします。
    GitHub #140（依頼のタグを action の付いた1つの形にする）を閉じてよいか、承認をお願いします。
    
    ■ このチケットで達成したこと
    PDH を入れた製品で、PM（agent）が `pdh.py request` で人や browser-agent に聞くとき、会話に出すタグが4つのコマンドで1つの形になりました。
    - `open`・`update`・`close`・`cancel` のどれも `<request id="Q5" action="open">`…`</request>` の形を返し、`action` はコマンド名と同じです。人間以外の宛先なら、`action` のあとに `to="browser-agent"` などが付きます。`<request-close>` は出しません。
    - `request update <番号>` で、開いている依頼の本文と件名を差し替えられます。番号の印の置き換えと件名の作り方は `open` と同じです。記録には `## Q5 updated` の見出しが付きます。ただし、初回合意と完了承認の依頼は `error=reask` で断り、`cancel` してから新しい番号で `open` するよう返します。
    - `request cancel <番号>` で、返事が要らなくなった依頼を理由と一緒に取り下げられます。記録には `## Q5 cancelled` の見出しが付きます。取り下げた依頼は、開いている依頼にも人の返事にも数えません。合意や承認の依頼を取り下げると、人の番（`asked: none`）のまま `request open` を求めます。これまでのように、`close` で取り下げたせいで「人の返事を記録に反映していない」agent の番になることはありません。読み直しの上限で聞いた依頼を取り下げても、もう1回読ませる許可にはなりません。
    - Stop hook は `action="close"`・`action="cancel"` をその番号を閉じたものとして読み、記録の最後の見出しが `updated` なら開いている、`cancelled` なら開いていないと読みます。入れ替える前の形（`action` の無い `<request id>`、`<request-close>`、`## Q5 open`・`## Q5 closed` の記録）も、今までどおり読みます。
    - SKILL.md の「質問と引き継ぎ」、scripts/README.md、INSTALL.md の Stop hook、USAGE.md が、この形を書いています。
    
    ■ 利用者が確かめる方法
    PDH を入れた使い捨ての製品で、チケットの実装の番に、次を順に打ちます。
    1. `python3 pdh/scripts/pdh.py request open "表示順を選んでください。"` → 出力のタグが `<request id="Q1" action="open">` で始まる。
    2. `python3 pdh/scripts/pdh.py request update Q1 "昇順か降順か選んでください。"` → `action="update"` のタグ。`request show Q1` が新しい本文を出す。
    3. `python3 pdh/scripts/pdh.py request cancel Q1 "不要になった"` → `action="cancel"` のタグ。`request show` の一覧に Q1 が出ない。
    初回合意を聞く番では、1 のあとに 2 を打つと `error=reask`（終了コード 2）で断られます。3 のあとの `pdh.py status` は `waiting=human` と `asked: none` を返します。
    同じ確かめは、チケットの worktree で `bash tickets/261207-143547-request-tag-action/tests/gate-junit.sh <JUnit の出力先（絶対パス）> test_pdh_status.RequestTest` を打つと再実行できます。
    
    ■ AC ごとの確かめ方（どれも evidence.md の行。版は 563076c。そのあとの commit は記録だけ）
    1. タグの形: 4つのコマンドと人間・browser-agent 宛ての出力が `action` の付いた形で、`action` の無いタグも `<request-close` も出ない（RequestTest の5件）。
    2. update: 番号の印の置き換え、件名、`updated` の見出しと progress の行、2つのファイルだけの commit、show の新しい本文、`asked: open Q1` を確かめた。
    3. 合意・承認の依頼の update の断り: 両方の番で `error=reask`・終了コード 2・聞き直し方の案内を確かめ、HEAD も記録も変わらなかった。理由の付かない依頼の update は通る。
    4. close: `## Q1 closed` の記録と、返事の1行目を入れた `action="close"` のタグ。
    5. cancel: 両方の番で人の番・`asked: none`・`request open` を確かめた。返事で閉じた依頼のあとに開いた依頼を取り下げる場面（反例の読み手が挙げたもの）でも、人の番に戻る。読み直しの上限の依頼を取り下げても、読み手は起きない。
    6. 閉じた依頼・取り下げた依頼・無い番号への3つの操作: 9通りとも `error=closed` か `error=no-request`・終了コード 2 で、何も記録しない。
    7. Stop hook: 偽の status を使う29件と、本物の記録を使う1件。
    8. 前の版の記録: main 8c30a87 の `pdh.py request` が書いた open・closed の記録を、前の版と今の版の status・next・show・Stop hook で読み、出力が同じだった（チケットの試験）。
    9. 文書: 4つの文書の形をチケットの試験で確かめた。SKILL.md は 8,492 文字（上限 8,556）。github-bot/ は変えていない。
    足した・書き直した試験は、直す前の版（ede4398）の scripts・hook・文書では落ちることを確かめました。
    
    ■ レビューの指摘と扱い
    - 反例の読み手: 人の返事で閉じた Q1 のあとに同じ番で開いた Q2 を取り下げると、合意・承認の番が人の番に戻らず、Q1 の返事を反映する agent の番になる、という指摘でした。再現しました。前の版には cancel が無いので、前の版からある振る舞いではありません。5つ目の AC の文に反するので直しました（scripts/pdh_status.py の human_turn。試験を1件足した）。
    - 差分の全体を読む読み手: 指摘はありませんでした。
    
    ■ 全体試験
    b537522（製品は今と同じ）で、`next` が起こした `bash scripts/test-all.sh` が終了コード 0 で通りました（最後の行は test-all: all checks passed）。
    
    ■ PM が決まりで選んだこと（progress.md に根拠の行があります）
    - 前の版 8c30a87 との読み比べはチケットの試験に置き、製品の通常スイートには置かない（USAGE.md 121 行）。前の形の見出しを読み続けることは、製品の今までの試験が見張ります。
    - 反例の直しは、初回合意と完了承認の番だけに効かせる（AC5 の文と、コードレビューの定義の (5)）。
    - github-bot/ は変えない（AGENTS.md 24 行。bot は PDH_STOP_HOOK=off で動き、Issue のコメントをタグで囲まない）。
    
    ■ 未確認のことと、起票の候補（起票はしていません）
    (a) update のあとの `request show` は最新の本文だけを出します。前の本文は requests.md にだけ残ります。
    (b) PDH を前の版へ戻すと、前の版は `updated`・`cancelled` の見出しを読めず、取り下げた依頼を開いたままと読みます。
    (c) 初回合意か完了承認の番に人間宛ての依頼を2つ開いておき、後の番号を取り下げてから前の番号に返事を受けると、status は返事を反映する agent の番ではなく、人の番（`asked: none`）を返します（観察済み）。番号の順で最後の依頼を選ぶ判定は前の版からあり、AC はこの順序の場面を書いていないので、直していません。Stop hook が1回止めて `request open` を求めますが、誤って閉じることにはなりません。
    実際の Claude Code・Codex の会話で Stop hook を動かす確かめはしていません。試験の土台から hook を呼んで確かめました。
    
    ■ 対象の版
    features/261207-143547-request-tag-action の 63ac9af60ae772f00cb37fad2c0e94439d199fd4
    
    ■ 返し方
    Q4=1 この版で閉じてよい（推奨）。#140 で求めた形（action=open・update・close・cancel の1つのタグ）と、合意・承認の聞き直しの断りが、9つの AC のとおりに入っています。(a)(b)(c) は起票の候補として残ります。
    Q4=2 差し戻す。直してほしいこと（AC のどれか、または (a)(b)(c) のどれを今回直すか）を添えてください。そのステップに戻ります。(a)(b)(c) を今回直すなら AC が増えるので、合意を聞き直します。

## Q4 closed | human | 2026-12-07T15:52:34Z@7335d8dd8e7940eac41dcef15ab4788adac7ed93 | GitHub #140（依頼のタグを action の付いた1つの形にする）を閉じてよいか、承認をお願いします。
    Q4（会話の Q292）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言い、#140 で <request action="open|update|close|cancel"> の形を求めた。監督が確かめたこと: update は理由の欄が human-agreement か approval の依頼を error=reask で断る（write_update）。Stop hook は action が close・cancel のタグを閉じたものと読み、requests.md の最後の見出しが open・updated なら開いていると読み、前の形の <request-close> と open・closed の見出しも読む。status の cancelled_followup は AC5 の反例の直しで、合意と承認の番だけに効く。(c) は返事を取り違えず聞き直す向きに働き、cancel は前の版に無かったので、起票の候補とする

