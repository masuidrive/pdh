## Q1 open | human | 2026-12-17T07:03:26Z#human-agreement | 件名: pdh（GitHub issue 234）: 依頼を開いた commit の件名を変えて amend しても古い依頼として扱うように直す AC で進めてよいか、known-limits に受け入れるかを決めてください（会話の Q1320）
    件名: pdh（GitHub issue 234）: 依頼を開いた commit の件名を変えて amend しても古い依頼として扱うように直す AC で進めてよいか、known-limits に受け入れるかを決めてください（会話の Q1320）
    
    ## 背景と理由
    
    PM が人宛ての依頼（初回合意・完了承認）を開いたあと、開いた commit に変更をまとめて件名を変えると（`git commit --amend -m "<別の件名>"`）、PDH はその依頼を古いものとして扱いません。依頼者が見ていない AC や文書の変更を含む版で、合意や承認が記録されることになります。PDH は開いた commit を件名（「依頼 Qn を開く:」）で探しているためです。件名を保つ amend は GitHub issue 222・231 の直しですでに数えています。
    
    今の main（b5b5168c）で再現しました（使い捨ての一時ディレクトリ）。
    - 初回合意の依頼を開き、AC を書き直して、件名を変えて amend しました。`status` は「返事を待つ」を返し、閉じたあとの `next` は `reason=answered`（返事を合意として反映する）を返しました。issue は試していないと書いていましたが、初回合意でも起きます。
    - 完了承認の依頼を開き、`docs/known-limits.md` に1行足して、同じく件名を変えて amend しました。結果は同じでした。製品のファイルをまとめた場合は、証拠の照合が前のステップに戻すので、承認までは届きません。
    
    頻度と損失:
    - PDH の手順は、開いた commit を書き換えることを求めていません（SKILL.md・USAGE.md・scripts/README.md・AGENTS.md に amend の指示は無い）。done のチケットに、件名を変えた例はありません。まれです。
    - 1回の損失は、Brief の許せない失敗（「合意していない AC で作られる」「承認していない変更を含む版で閉じられる」）に当たります。小さくはありません。
    
    ### 依頼者が言葉で決めた向き（写し）
    
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）
    - GitHub issue 234 の本文（監督が書いた）:「本来は、件名を変えても、開いたあとにまとめた変更を数えて古い依頼として扱うはず」
    
    ### PM が解釈して足したこと
    
    - 依頼を開いた commit を、件名ではなく、`requests.md` に `## Qn open |` の見出しの行を足した一番古い commit で決めます。直すのは `scripts/pdh_status.py` の `stale_request` の1か所で、件名の条件を外すのでコードは短くなります。一時ディレクトリの写しで試し、上の2つの場面が `reason=needs-human`（聞き直しの番）になることを確かめました。
    - このとき、もう1つの場面の扱いも変わります（AC 3）。`request open` の commit が hook などで断られ、見出しの行をあとで別の commit で入れた場面です。今は「開いた commit が無い」として閉じた commit からの変更だけで決めていますが、これからは見出しを入れた commit から数え、古い依頼として聞き直す側に倒れます。件名を変えた amend と形が同じで、件名を見ずに区別できないためです。この扱いを確かめている既存の試験2件の期待を書き換えます。この「断られたら閉じた commit で決める」扱いは、GitHub issue 204・222 のチケットで今の振る舞いを保つ形で入ったもので、依頼者の答えとして決まったものではありません。
    - 聞き直しが増える場面: 開いた commit を、その前の commit と squash した場合です。AC が変わっていなくても古い依頼になり、聞き直しが1回増えます。今は逆に「古くない」と判定されています。もう1つは、断られた open のあとに別の commit で見出しを入れた依頼が進行中のまま PDH を入れ替えた場合で、その依頼が古くなります。どちらも PDH の手順にない操作で、安全側への変化なので、AC には入れていません。
    - AC の読み手が見つけた、前からあるバグ: open の commit が断られたまま `request close` すると、close の commit が見出しを初めて入れます。その場合、断られた open から close までに commit した変更は、今も直したあとも数えません（コードを読んだ結論で、動かしてはいない）。このチケットでは直しません。Brief の許せない失敗に触れるので、起票の候補として監督に知らせます。
    
    ## AC（全文）
    
    1. 人宛ての初回合意の依頼（`requests.md` の見出しに `#human-agreement`）を `pdh.py request open` で開いたあと、開いた commit に `scope.md` か `product-brief.md` の変更を `git commit --amend -m "<別の件名>"` でまとめたとき（まとめたあとに `git rebase` の reword で件名を変えた場合も同じ）、件名を保つ amend と同じく、その依頼が開いたままなら `pdh.py status` と `pdh.py next` は「返事を待つ」と `request close` の案内を返さずに `request cancel <番号>` で取り下げるよう `needs:` で言い、`request close` で閉じたあとの `pdh.py next` は1行目に `reason=answered` を返さない
    2. 人宛ての完了承認の依頼（`requests.md` の見出しに `#approval`）を開いたあと、開いた commit にそのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイル（例: `docs/known-limits.md`）の変更を `git commit --amend -m "<別の件名>"` でまとめたときも、件名を保つ amend と同じく、開いたままなら `request cancel <番号>` の `needs:` を返し、`request close` で閉じたあとの `pdh.py next` は1行目に `reason=answered` を返さない
    3. 依頼を開いた commit は、そのチケットの `requests.md` に `## <番号> open |` の見出しの行を足した commit のうち、HEAD からたどって一番古いもの（`git log` で最後に出るもの）で決め、commit の件名は見ない。`request open` の commit が断られ、見出しの行をあとで別の commit で入れた場合も、その commit を開いた commit として扱い、その commit の親から数える（やめるのは、開いた commit が見つからないときに閉じた commit からの変更だけで決める代わりの道で、閉じたあとの変更を数える今の判定は残す）。見出しの行がどの commit にも無いあいだと、見出しの行を close の commit が初めて入れた場合は、今と同じ判定になる。`tests/gate/test_pdh_status.py` の `test_agreement_request_falls_back_to_close_when_open_commit_was_refused` と `test_approval_request_falls_back_to_close_when_open_commit_was_refused` は、この扱いで古い依頼になる期待に書き換える
    4. 件名を保つ amend、件名の先頭に文字を足す commit hook、チケットの記録だけをまとめた amend、開いたあとに何も変えない場合の判定は変えない。`tests/gate/test_pdh_status.py` の名前が `test_stale_` で始まる試験と `test_approval_request_allows_ticket_records_amended_into_the_opening_commit` は、変えずに通る
    5. `scripts/README.md` の、依頼を古いものとして扱う条件を書いた段落（`開いた commit の親から比べて` で始まる箇条）を、開いた commit を見出しの行で決めて件名を見ないことと、`request open` の commit が断られた場合の扱いに合わせて直す
    6. 1つ目と2つ目の AC の場面（件名を変えた amend）を確かめる試験を `tests/gate/test_pdh_status.py` に足す。直す前の版（main の b5b5168c）の `scripts/` では、どちらの試験も落ちる
    7. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の中に収まる
    8. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 案の比べ
    
    - 案 A（推奨。上の AC）: 見出しの行で開いた commit を決め、件名を見ない。
      - pros: issue の場面（初回合意・完了承認とも）を直せる。断られた open のあとに別の commit で見出しを入れた場面も、聞き直す側に直る。件名の条件を外すだけでコードが短くなり、記録の形も変えない。
      - cons: 断られた open の扱いが変わり、既存の試験2件の期待を書き換える。squash した場合に聞き直しが増える。close の commit が見出しを初めて入れた場合は直らない（前からある別のバグ）。
    - 案 C: `request open` が、開いたときの HEAD を `requests.md` の見出しに書き、そこから数える。
      - pros: 件名を変えても、squash しても、断られたまま close しても、開いたときの版から正しく数えられる。
      - cons: 記録の形が変わる。見出しに版の無い古いチケットのために、今の探し方も残す必要がある。直す所が `pdh_request.py` と `pdh_status.py` の両方に増え、試験も増える。AC を書き直して合意を聞き直す。
    - 案 K: 直さず、known-limits に受け入れる（「開いた commit の件名を変えて amend すると、古い依頼として扱わない / 回避: 開いた commit を書き換えない、まとめるなら `--no-edit` で件名を保つ / 再判断: この形を1件見たとき」）。
      - pros: コードを変えない。PDH の手順は amend を求めておらず、まだ1件も起きていない。
      - cons: 1回の損失が Brief の許せない失敗に当たる。Brief が known-limits で受け入れてよいとするのは「まれにしか起きず1回の損失が小さい」バグで、この件は損失が小さくない。依頼者の「バグチケは全部進めて」にも当たらない。
    
    ## 今回やらないこと
    
    - 記録の形を変えること（案 C）。
    - open の commit が断られたまま close した場合（close の commit が見出しを初めて入れる場合）を直すこと（別のバグとして監督に知らせる）。
    - squash と、PDH を入れ替えたときの聞き直しへの手当て。
    
    ## 確かめられなかった前提
    
    - close の commit が見出しを初めて入れる場面と、squash と PDH の入れ替えの場面は、コードを読んだ結論で、動かしていません。
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) 案 A、この AC 1〜8 で進める。issue の場面を、記録の形を変えずに一番短いコードで直せて、依頼者が見ていない変更への合意・承認（Brief の許せない失敗）を防げるため。
    - Q1=2 案 C（開いたときの版を記録する）で進める。AC を書き直して、もう一度合意を聞きます。
    - Q1=3 案 K（直さず known-limits に受け入れる）。known-limits の1行だけのチケットにして、AC を書き直します。
    - 自由記述でも受け付けます。
    
    返事を受けたら、1 なら `./ticket.sh start` して実装の worker を起こします。2・3 なら AC を書き直して、もう一度聞きます。

## Q1 closed | human | 2026-12-17T07:04:40Z@77eb618045cdfce71a8b558cee45155127a11ad8 | 件名: pdh（GitHub issue 234）: 依頼を開いた commit の件名を変えて amend しても古い依頼として扱うように直す AC で進めてよいか、known-limits に受け入れるかを決めてください（会話の Q1320）
    Q1=1（会話の Q1320=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 A: 見出しの行で開いた commit を決め、件名を見ない。AC は依頼を開いた版 77eb6180 のとおり。決まり: 依頼者の「バグチケは全部進めて」。案 K は1回の損失が Brief の許せない失敗に当たり known-limits の条件を満たさない。A と C はどちらも許せない失敗を防ぎ、A は記録の形を変えず直す所が1か所で、Brief の費用の文で A に決まる）

