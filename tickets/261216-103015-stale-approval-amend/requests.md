## Q1 open | human | 2026-12-16T10:40:59Z#human-agreement | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    
    ## 何が起きているか（今の main 8bd2577a で再現した）
    
    完了承認の依頼を `pdh.py request open` で開いたあと、開いた commit に `docs/known-limits.md` の1行を `git commit --amend` でまとめ、依頼を「Q1=1 閉じてよい」で閉じると、`status` は `waiting=agent`（返事を記録に反映する番）、`next` は `reason=answered` を返した。依頼者が見ていない known-limits の行を含む版で完了承認が記録されうる（Brief の許せない失敗「承認していない版で閉じられる」）。同じ変更を別の commit で入れれば、GitHub issue 204 の直しが働き、古い依頼として取り下げを案内する。製品のファイルを amend でまとめた場合は、証拠が古くなるので承認までは進まないが、開いたままの依頼について「返事を待つ／request close」と誤って案内する。
    
    原因: 204 の判定は開いた commit を件名で探し、その commit 自身から比べる。amend した commit も同じ件名なので、まとめた変更が数えられない。初回合意の依頼の同じ形は GitHub issue 222（main の eb7c2215）が「開いた commit の親から比べる」ことで直した。
    
    ## 依頼者がすでに決めた向き（写し）
    
    - 依頼者の言葉「バグチケは全部進めて」（監督が渡した）。
    - issue 231 の本文（監督が書いた）: 「GitHub issue 222 のチケットが閉じたとき（初回合意の依頼での直し方を、完了承認の依頼にも当てられるか確かめる）」。
    - 監督の指示: 222 と同じく開いた commit の親から比べる形を読んでから始める。変わるファイルは `git diff main...HEAD` で書く。
    
    ## PM が解釈して足したこと
    
    - 完了承認の判定の起点を、開いた commit の親にする。`request open` の commit は requests.md と progress.md だけを入れるので、amend でまとめた変更のほかは数え方が今と同じになる。数えるファイル（このチケットの4つの記録以外のすべて）は変えない。
    - 製品のファイルを amend した PDH-verify-behavior の番の1行目も、別の commit のときと同じ `waiting=agent` にそろえる（AC 2。AC の読み手の指摘で足した）。
    
    ## AC（scope.md の全文）
    
    - AC: 人宛ての完了承認の依頼（`pdh.py request open` が完了承認の番で開き、`requests.md` の見出しに `#approval` が付いたもの）を開いた commit（`request open` が作る commit）に、`git commit --amend` で、このチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイルの変更をまとめたとき（例: 製品の `pdh/scripts/pdh-prose.txt`（配布元では `scripts/pdh-prose.txt`）に載っていて証拠を取り直さなくてよい `docs/known-limits.md` の変更）、その依頼を `pdh.py request close` で閉じてあれば、完了承認の番の `pdh.py status` と `pdh.py next` は返事を記録に反映する agent の番（`next` の `reason=answered`）を返さず、同じ変更を開いた commit のあとの別の commit で入れたときと同じく、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う
    - AC: 同じ条件で、その依頼が開いたままなら、`pdh.py status` と `pdh.py next` は、どのステップでも（例: 製品のファイルの変更をまとめて証拠が古くなった PDH-verify-behavior の番、`docs/known-limits.md` の変更をまとめた PDH-close-ticket の番）、1行目に、同じ変更を開いた commit のあとの別の commit で入れたときと同じ `waiting=`（PDH-verify-behavior の番では `waiting=agent`）を返し、その依頼について「返事を待つ」と `request close` の案内を返さず、`needs:` で、その依頼の番号を挙げて `pdh.py request cancel <番号>` で取り下げるよう言う。この `needs:` の行の文面は、別の commit で変えたときの今の文面（「候補版が変わったので、完了承認の依頼を … request cancel <番号> <理由> で取り下げる」）と同じ。PDH-close-ticket の番では、1行目に `waiting=human` を返し（`status` は `asked: none` も返す）、`needs:` で新しい依頼を `pdh.py request open` で開くよう言う
    - AC: 完了承認の依頼を開いた commit に amend でまとめたのがこのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` だけのときは、今と同じく依頼を古いものとして扱わない（開いたままなら「返事を待つ」と `request close` の案内、閉じてあれば `next` は `reason=answered`）。開いた commit のあとの別の commit・作業ツリー・未追跡の変更の判定、開いた commit が無いとき（`request open` の commit が断られたとき）の判定、初回合意の依頼の判定も今と同じ
    - AC: `scripts/README.md` の request の節の、依頼を古いものとして扱う項目に、完了承認の依頼でも、`git commit --amend` で開いた commit にまとめた変更を数えることを書く
    - AC: main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`scripts/pdh_next.py`・`scripts/pdh_request.py`・`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    - AC: 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 件名を変える amend（`--amend -m` など）や reword で開いた commit が見つからなくなる場合。初回合意の依頼でも前からある別の穴で、PM の手順では開いた commit を書き換えないので決まりどおりなら起きない。監督に報告する（起票するかは監督が決める）。
    - 古い返事で書いた `approval` の行を `ready` で止めること（`docs/known-limits.md` に受け入れ済みの制約がある）。
    - `scripts/pdh_next.py`・`scripts/pdh_request.py`・`skills/` の変更。
    
    ## 確かめられなかった前提
    
    無し（AC 1〜3 の今の振る舞いは main 8bd2577a で再現し、AC の読み手も別に再現した。AC 6 の全体試験は閉じる版で取る）。
    
    ## 選んでください
    
    - Q1150=1 (推奨) この AC 1〜6 で進める。Brief の許せない失敗「承認していない版で閉じられる」の穴を、222 と同じ起点の決め方で閉じる。数えるファイルは 204 のまま変えない。
    - Q1150=2 AC 1・2 のうち、`reason=answered` を止める AC 1 だけにする。開いたままの依頼の誤った案内（「返事を待つ」）は残る。
    - Q1150=3 直さず、docs/known-limits.md に制約として書く。PM の手順では開いた commit を書き換えないので決まりどおりなら起きないが、起きたときは見ていない版で承認が記録されうる。
    
    返事の例: `Q1150=1`。1 なら `./ticket.sh start` で実装に進む。

## Q1 closed | human | 2026-12-16T10:41:51Z@00dfc58d1b7e2ed6f47182e4c0cddb42b9d40ee0 | 件名: pdh（GitHub issue 231）: 完了承認の依頼を開いた commit に製品の変更を amend でまとめたら、その依頼を古いものとして扱う AC で進めてよいか決めてください（会話の Q1150。記録の番号は Q1）
    Q1=1（会話の Q1150=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 で進める。監督の理由: 今の main で再現し、許せない失敗（承認していない版で閉じられる）に当たる穴を、#222 と同じ起点の決め方で閉じる案で、変わるファイルも3つに収まる。範囲の外の件（件名を変える amend・reword で開いた commit を見つけられない）は試していないので今は起票しない。実装の途中で手間なく再現できたら報告に足す（直さない））

