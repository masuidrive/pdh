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

## Q2 open | human | 2026-12-17T08:35:49Z#approval | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1321）
    Q2. PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1321）
    
    ## このチケットで達成したこと
    
    PDH を使う依頼者は、PM が初回合意か完了承認の依頼を開いたあと、開いた commit に AC や製品の変更をまとめ、件名を変えて amend しても、見ていない AC や版への返事として扱われなくなりました。PDH は依頼が古いと判定し、開いているあいだは `request cancel` で取り下げるよう、閉じたあとは新しい依頼で聞き直すよう PM に言います。
    
    - 対象: PDH の `status` と `next`（`scripts/pdh_status.py` の `stale_request`）。依頼を開いた commit を、`requests.md` に `## <番号> open |` の見出しを足した commit のうち一番古いもので決めます。commit の件名は見なくなりました。
    - `request open` の commit が hook に断られ、あとで別の commit が見出しを入れた場合は、その commit を開いた commit として数えます。前はこの場合も閉じたあとの変更だけを数えていました。
    - 依頼者が確かめる方法: 配布元の checkout で、claude と codex を PATH から外して `bash scripts/test-all.sh` を回します。shared gate の `RequestTest` にある `test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit` と `test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit` が通れば成功です。手で試すなら、試しのチケットで初回合意の依頼を開き、`scope.md` を書き直してから `git commit --amend -m "別の件名"` を打ち、`python3 pdh/scripts/pdh.py status` を打ちます。`needs:` に `request cancel Q1` が出れば直っています。前の版では「返事を待つ」が出ていました。
    
    ## AC ごとの確かめ（どれも候補版の1つ前の記録の版 f3857b60 で確かめた。そのあとは記録の commit だけ）
    
    1. 件名を変えた amend の初回合意: 足した試験がこの版で通りました。試験のファイルはそのままで `scripts/` だけを直す前の b5b5168c に戻すと、4つの subTest が落ちます（evidence.md の1行目）。
    2. 件名を変えた amend の完了承認（`docs/known-limits.md` に1行足す場面）: 同じく、この版で通り、b5b5168c では落ちます（2行目）。
    3. 開いた commit の決め方: コードを読み、件名を見ないことと、閉じたあとの判定が残ることを確かめました。断られた open の2つの試験は、古い依頼として扱う期待に書き換えました。名前も中身に合わせて `..._uses_the_commit_saving_a_refused_open` に変えています（3行目）。
    4. 変えない判定: `test_stale_` で始まる試験と、件名の先頭に文字を足す hook、記録だけの amend の試験は、どれも変えずに通りました（4行目）。
    5. `scripts/README.md` の箇条を直し、「従来の判定に戻ります」の文は消えました（5行目）。
    6. 足した2つの試験は直す前の `scripts/` で落ちます。書き換えた2つも落ちます（6行目）。
    7. `tickets/` の外で変わったのは `scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の3つだけです（7行目）。
    8. 全体試験はこの版で終了値0でした（400 tests、0 skipped。`suite-pass` に記録）。
    
    ## 読み手の結果と直したこと
    
    - 差分の読み手が1件指摘しました。最初の実装は `git log` に `--diff-merges=first-parent` を付けていました。このオプションは Git 2.31 で入ったもので、それより古い Git では、依頼を開いたままの `status` と `next` が `error=internal` で止まります。implement-2 で外しました。`--diff-merges` を断る git の包みを PATH の先頭に置くと、直す前の版は6件が落ち、今の版は6件とも通ります。修正の差分を読んだ読み手は、新しい問題は無いとしました。
    - 反例の読み手は、open と close の commit がどちらも断られた場面を挙げました。残った記録を別の commit X で入れ、未追跡のファイルを置くと、`reason=answered` が出るという指摘です。PM が同じ手順を打ったところ、今の版でも直す前の版でも `ready` が未追跡のファイルで止まり、`reason=answered` は出ませんでした。ファイルを commit すると検証のステップに戻ります。そのため直していません（判定 ok）。
    
    ## 承認の前に知っておいてほしいこと
    
    - コードでは、X の親が `closed_at` と同じなので、上の場面の X を「close の commit が初めて見出しを入れた場合」と同じに扱います。X の親から数える場合との違いは、未追跡のファイルを数えるかどうかだけです。未追跡のファイルは `ready` が止めるので、利用者から見える違いはありません。README の文は「close の commit が初めて見出しを入れた場合」とだけ書いていて、この場面には触れていません。影響: 見える違いは無い見込み。再判断: `ready` が未追跡のファイルを止めなくなったとき。
    - 本物の Git 2.31 未満では試していません。git の包みで真似ただけです。
    - `git rebase` の reword で件名を変える場面の試験はありません。コードは件名を見ないので同じ扱いになります。実装の worker は手で確かめたと報告しています。
    - main（#246 の試験を含む）を取り込んだ1つ前の版 c8e2011b では、全体試験の1回目が終了値1でした。原因は、main から入った `test_readers_and_suite_start_together_and_block_all_new_work` の読み手の起動が遅れ、試験が終わったあとに test-all の見張りの claude を呼んだことです。2回目と、今の版の全体試験は通っています。このチケットの変更とは別の件として、監督に知らせました。
    - 別のバグとして GitHub issue 249 を起票しました。open の commit が断られたまま close すると、open から close までの変更を数えないという件です。このチケットでは直していません。
    
    候補版 b29c226982077e65154bd8d181a1944eb7cf8aab で閉じてよいですか。
    1. 閉じてよい
    2. 直してほしいことがある（内容を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `b29c226982077e65154bd8d181a1944eb7cf8aab`。初回合意の版 `77eb618045cdfce71a8b558cee45155127a11ad8`。
    - 全体試験を通した版（`suite-pass`）`eff686a8195bf9cbe016ca3b90622c492fdf7525`。その版から候補版までに変わったファイルは `tickets/261217-064658-reworded-open-commit-stays-stale/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-17T08:36:42Z | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1321）
    全体試験の一過性の失敗を GitHub issue 257 に起票したので、その番号を書いた依頼で聞き直す（監督の指示、12/17）。依頼者はまだ答えていない

## Q3 open | human | 2026-12-17T08:36:55Z#approval | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1322。Q1321 は全体試験の失敗の起票番号を足すために取り下げた）
    Q3. PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1322。Q1321 は全体試験の失敗の起票番号を足すために取り下げた）
    
    ## このチケットで達成したこと
    
    PDH を使う依頼者は、PM が初回合意か完了承認の依頼を開いたあと、開いた commit に AC や製品の変更をまとめ、件名を変えて amend しても、見ていない AC や版への返事として扱われなくなりました。PDH は依頼が古いと判定し、開いているあいだは `request cancel` で取り下げるよう、閉じたあとは新しい依頼で聞き直すよう PM に言います。
    
    - 対象: PDH の `status` と `next`（`scripts/pdh_status.py` の `stale_request`）。依頼を開いた commit を、`requests.md` に `## <番号> open |` の見出しを足した commit のうち一番古いもので決めます。commit の件名は見なくなりました。
    - `request open` の commit が hook に断られ、あとで別の commit が見出しを入れた場合は、その commit を開いた commit として数えます。前はこの場合も閉じたあとの変更だけを数えていました。
    - 依頼者が確かめる方法: 配布元の checkout で、claude と codex を PATH から外して `bash scripts/test-all.sh` を回します。shared gate の `RequestTest` にある `test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit` と `test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit` が通れば成功です。手で試すなら、試しのチケットで初回合意の依頼を開き、`scope.md` を書き直してから `git commit --amend -m "別の件名"` を打ち、`python3 pdh/scripts/pdh.py status` を打ちます。`needs:` に `request cancel Q1` が出れば直っています。前の版では「返事を待つ」が出ていました。
    
    ## AC ごとの確かめ（どれも候補版の1つ前の記録の版 f3857b60 で確かめた。そのあとは記録の commit だけ）
    
    1. 件名を変えた amend の初回合意: 足した試験がこの版で通りました。試験のファイルはそのままで `scripts/` だけを直す前の b5b5168c に戻すと、4つの subTest が落ちます（evidence.md の1行目）。
    2. 件名を変えた amend の完了承認（`docs/known-limits.md` に1行足す場面）: 同じく、この版で通り、b5b5168c では落ちます（2行目）。
    3. 開いた commit の決め方: コードを読み、件名を見ないことと、閉じたあとの判定が残ることを確かめました。断られた open の2つの試験は、古い依頼として扱う期待に書き換えました。名前も中身に合わせて `..._uses_the_commit_saving_a_refused_open` に変えています（3行目）。
    4. 変えない判定: `test_stale_` で始まる試験と、件名の先頭に文字を足す hook、記録だけの amend の試験は、どれも変えずに通りました（4行目）。
    5. `scripts/README.md` の箇条を直し、「従来の判定に戻ります」の文は消えました（5行目）。
    6. 足した2つの試験は直す前の `scripts/` で落ちます。書き換えた2つも落ちます（6行目）。
    7. `tickets/` の外で変わったのは `scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の3つだけです（7行目）。
    8. 全体試験はこの版で終了値0でした（400 tests、0 skipped。`suite-pass` に記録）。
    
    ## 読み手の結果と直したこと
    
    - 差分の読み手が1件指摘しました。最初の実装は `git log` に `--diff-merges=first-parent` を付けていました。このオプションは Git 2.31 で入ったもので、それより古い Git では、依頼を開いたままの `status` と `next` が `error=internal` で止まります。implement-2 で外しました。`--diff-merges` を断る git の包みを PATH の先頭に置くと、直す前の版は6件が落ち、今の版は6件とも通ります。修正の差分を読んだ読み手は、新しい問題は無いとしました。
    - 反例の読み手は、open と close の commit がどちらも断られた場面を挙げました。残った記録を別の commit X で入れ、未追跡のファイルを置くと、`reason=answered` が出るという指摘です。PM が同じ手順を打ったところ、今の版でも直す前の版でも `ready` が未追跡のファイルで止まり、`reason=answered` は出ませんでした。ファイルを commit すると検証のステップに戻ります。そのため直していません（判定 ok）。
    
    ## 承認の前に知っておいてほしいこと
    
    - コードでは、X の親が `closed_at` と同じなので、上の場面の X を「close の commit が初めて見出しを入れた場合」と同じに扱います。X の親から数える場合との違いは、未追跡のファイルを数えるかどうかだけです。未追跡のファイルは `ready` が止めるので、利用者から見える違いはありません。README の文は「close の commit が初めて見出しを入れた場合」とだけ書いていて、この場面には触れていません。影響: 見える違いは無い見込み。再判断: `ready` が未追跡のファイルを止めなくなったとき。
    - 本物の Git 2.31 未満では試していません。git の包みで真似ただけです。
    - `git rebase` の reword で件名を変える場面の試験はありません。コードは件名を見ないので同じ扱いになります。実装の worker は手で確かめたと報告しています。
    - main（#246 の試験を含む）を取り込んだ1つ前の版 c8e2011b では、全体試験の1回目が終了値1でした。原因は、main から入った `test_readers_and_suite_start_together_and_block_all_new_work` の読み手の起動が遅れ、試験が終わったあとに test-all の見張りの claude を呼んだことです。2回目と、今の版の全体試験は通っています。このチケットの変更とは別の件として、監督の指示で GitHub issue 257 に起票しました。
    - 別のバグとして GitHub issue 249 を起票しました。open の commit が断られたまま close すると、open から close までの変更を数えないという件です。このチケットでは直していません。
    
    候補版 b29c226982077e65154bd8d181a1944eb7cf8aab で閉じてよいですか。
    1. 閉じてよい
    2. 直してほしいことがある（内容を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `5f559a0fae7d538620d0c623fac337386bde0b73`。初回合意の版 `77eb618045cdfce71a8b558cee45155127a11ad8`。
    - 全体試験を通した版（`suite-pass`）`eff686a8195bf9cbe016ca3b90622c492fdf7525`。その版から候補版までに変わったファイルは `tickets/261217-064658-reworded-open-commit-stays-stale/progress.md`、`tickets/261217-064658-reworded-open-commit-stays-stale/requests.md`、`tickets/261217-064658-reworded-open-commit-stays-stale/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 cancelled | human | 2026-12-17T08:37:06Z | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 b29c2269 で閉じてよいですか。（会話の番号は Q1322。Q1321 は全体試験の失敗の起票番号を足すために取り下げた）
    本文の候補版 b29c2269 が、機械の節の候補版（記録の commit を足した版）と違い、全体試験の失敗の原因を見立てと書いていなかった。直して聞き直す（12/17）。依頼者はまだ答えていない

## Q4 open | human | 2026-12-17T08:37:15Z#approval | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 fc7ddb4e で閉じてよいですか。（会話の番号は Q1323。Q1321 と Q1322 は取り下げた）
    Q4. PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 fc7ddb4e で閉じてよいですか。（会話の番号は Q1323。Q1321 と Q1322 は取り下げた）
    
    ## このチケットで達成したこと
    
    PDH を使う依頼者は、PM が初回合意か完了承認の依頼を開いたあと、開いた commit に AC や製品の変更をまとめ、件名を変えて amend しても、見ていない AC や版への返事として扱われなくなりました。PDH は依頼が古いと判定し、開いているあいだは `request cancel` で取り下げるよう、閉じたあとは新しい依頼で聞き直すよう PM に言います。
    
    - 対象: PDH の `status` と `next`（`scripts/pdh_status.py` の `stale_request`）。依頼を開いた commit を、`requests.md` に `## <番号> open |` の見出しを足した commit のうち一番古いもので決めます。commit の件名は見なくなりました。
    - `request open` の commit が hook に断られ、あとで別の commit が見出しを入れた場合は、その commit を開いた commit として数えます。前はこの場合も閉じたあとの変更だけを数えていました。
    - 依頼者が確かめる方法: 配布元の checkout で、claude と codex を PATH から外して `bash scripts/test-all.sh` を回します。shared gate の `RequestTest` にある `test_agreement_request_is_stale_after_amending_and_rewording_the_opening_commit` と `test_approval_request_is_stale_after_amending_and_rewording_the_opening_commit` が通れば成功です。手で試すなら、試しのチケットで初回合意の依頼を開き、`scope.md` を書き直してから `git commit --amend -m "別の件名"` を打ち、`python3 pdh/scripts/pdh.py status` を打ちます。`needs:` に `request cancel Q1` が出れば直っています。前の版では「返事を待つ」が出ていました。
    
    ## AC ごとの確かめ（どれも f3857b60 で確かめた。そこから候補版までは、チケットの記録の commit だけ）
    
    1. 件名を変えた amend の初回合意: 足した試験がこの版で通りました。試験のファイルはそのままで `scripts/` だけを直す前の b5b5168c に戻すと、4つの subTest が落ちます（evidence.md の1行目）。
    2. 件名を変えた amend の完了承認（`docs/known-limits.md` に1行足す場面）: 同じく、この版で通り、b5b5168c では落ちます（2行目）。
    3. 開いた commit の決め方: コードを読み、件名を見ないことと、閉じたあとの判定が残ることを確かめました。断られた open の2つの試験は、古い依頼として扱う期待に書き換えました。名前も中身に合わせて `..._uses_the_commit_saving_a_refused_open` に変えています（3行目）。
    4. 変えない判定: `test_stale_` で始まる試験と、件名の先頭に文字を足す hook、記録だけの amend の試験は、どれも変えずに通りました（4行目）。
    5. `scripts/README.md` の箇条を直し、「従来の判定に戻ります」の文は消えました（5行目）。
    6. 足した2つの試験は直す前の `scripts/` で落ちます。書き換えた2つも落ちます（6行目）。
    7. `tickets/` の外で変わったのは `scripts/pdh_status.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` の3つだけです（7行目）。
    8. 全体試験はこの版で終了値0でした（400 tests、0 skipped。`suite-pass` に記録）。
    
    ## 読み手の結果と直したこと
    
    - 差分の読み手が1件指摘しました。最初の実装は `git log` に `--diff-merges=first-parent` を付けていました。このオプションは Git 2.31 で入ったもので、それより古い Git では、依頼を開いたままの `status` と `next` が `error=internal` で止まります。implement-2 で外しました。`--diff-merges` を断る git の包みを PATH の先頭に置くと、直す前の版は6件が落ち、今の版は6件とも通ります。修正の差分を読んだ読み手は、新しい問題は無いとしました。
    - 反例の読み手は、open と close の commit がどちらも断られた場面を挙げました。残った記録を別の commit X で入れ、未追跡のファイルを置くと、`reason=answered` が出るという指摘です。PM が同じ手順を打ったところ、今の版でも直す前の版でも `ready` が未追跡のファイルで止まり、`reason=answered` は出ませんでした。ファイルを commit すると検証のステップに戻ります。そのため直していません（判定 ok）。
    
    ## 承認の前に知っておいてほしいこと
    
    - コードでは、X の親が `closed_at` と同じなので、上の場面の X を「close の commit が初めて見出しを入れた場合」と同じに扱います。X の親から数える場合との違いは、未追跡のファイルを数えるかどうかだけです。未追跡のファイルは `ready` が止めるので、利用者から見える違いはありません。README の文は「close の commit が初めて見出しを入れた場合」とだけ書いていて、この場面には触れていません。影響: 見える違いは無い見込み。再判断: `ready` が未追跡のファイルを止めなくなったとき。
    - 本物の Git 2.31 未満では試していません。git の包みで真似ただけです。
    - `git rebase` の reword で件名を変える場面の試験はありません。コードは件名を見ないので同じ扱いになります。実装の worker は手で確かめたと報告しています。
    - main（#246 の試験を含む）を取り込んだ1つ前の版 c8e2011b では、全体試験の1回目が終了値1でした。見立ては、main から入った `test_readers_and_suite_start_together_and_block_all_new_work` の読み手の起動が遅れ、試験が終わったあとに test-all の見張りの claude を呼んだ、というものです（コードを読んだだけで、再現はしていません）。2回目と、今の版の全体試験は通っています。このチケットの変更とは別の件として、監督の指示で GitHub issue 257 に起票しました。
    - 別のバグとして GitHub issue 249 を起票しました。open の commit が断られたまま close すると、open から close までの変更を数えないという件です。このチケットでは直していません。
    
    候補版 fc7ddb4e96805d8eaddcd31d0e5d09dc0705c4bf で閉じてよいですか。
    1. 閉じてよい
    2. 直してほしいことがある（内容を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fc7ddb4e96805d8eaddcd31d0e5d09dc0705c4bf`。初回合意の版 `77eb618045cdfce71a8b558cee45155127a11ad8`。
    - 全体試験を通した版（`suite-pass`）`eff686a8195bf9cbe016ca3b90622c492fdf7525`。その版から候補版までに変わったファイルは `tickets/261217-064658-reworded-open-commit-stays-stale/progress.md`、`tickets/261217-064658-reworded-open-commit-stays-stale/requests.md`、`tickets/261217-064658-reworded-open-commit-stays-stale/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-17T08:55:43Z@af22313bbac76e505659ebb1249e22caf37210e8 | PDH（配布元。チケット 261217-064658-reworded-open-commit-stays-stale、GitHub issue 234）: 候補版 fc7ddb4e で閉じてよいですか。（会話の番号は Q1323。Q1321 と Q1322 は取り下げた）
    Q4=1（会話の Q1323=1。候補版 fc7ddb4e で閉じてよい。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。根拠: 依頼者の「バグチケは全部進めて」「全部進めて」。監督は tickets の外の差分が3ファイル、merge-tree clean、合意の版から scope.md と Brief が同じ、suite-pass の版から tickets の外の差分無し、手元の写しで shared gate rc=0 を確かめた）

