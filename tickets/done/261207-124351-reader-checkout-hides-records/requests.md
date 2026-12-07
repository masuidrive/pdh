## Q1 open | human | 2026-12-07T12:50:27Z#human-agreement | Q1. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 完了条件（AC）に合意してください。
    Q1. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    - 起きていること: pdh は、会話を引き継がない読み手（合意の前に AC を読む読み手、差分の読み手、反例の読み手など）を、専用の checkout で起こします。その checkout に、作業中のチケットのファイルが全部入っています。読み手への資料には「AC の前提を確かめた記録は入れていません」「実装者の説明は入れていません」と書いてあります。それでも読み手は、checkout の中の `progress.md`（`ac-check` の行）、`evidence.md`、`checklist.md`、`ticket.md` を開けます。
    - 原因（main dd29014 で確かめ、使い捨ての製品で再現しました）: `scripts/pdh_worker.py` の `reader_tree` が、対象の commit をそのまま `git worktree add --detach` で写しています。読み手に渡す資料は `scripts/pdh_next.py` の `material` が記録から作り、checkout は読みません。そのため、checkout からファイルを除いても、渡す資料は変わりません。
    - 手元の記録では、AC の読み手 11 件のうち 3 件が `progress.md` を、7 件が `ticket.md` を開いていました。このチケットの AC の読み手（ac-read-1）も、`ticket.md` に書いた作り方の案を読んだと書いています。
    - 読み手が PM や実装者の見立てに引っぱられると、AC の漏れや差分の問題を見逃しやすくなります。
    
    **PM が決まりで選んだこと**（違っていれば Q1=2 で直せます）
    
    1. 作業中のチケットのディレクトリから、資料が名指す `scope.md`（AC）と `tests/`（反例の読み手が試験を読む所）を残し、ほかは全部除きます。`ticket.md` も除きます。
       - 決めた根拠: `skills/pdh/SKILL.md` は、AC の読み手には「Brief と AC の全文だけを読ませる」と書いています。別の進め方の読み手への依頼も「依頼の原文、Product Brief、今回の完了条件（AC）だけを読み」です。
       - `ticket.md` を除く理由: PM が確かめたことと作り方の案がよく入るためです。
       - 読み手の仕事に要るものは減りません: `ticket.md` の中身を前提にした AC の例（manifesto のチケット）は「合意した commit の ticket.md」と書いており、git の履歴で確かめられます。
    2. 除くのは checkout の作業ツリーからだけで、git の履歴は残します。読み手は `git log`・`git show` で初回合意の版と比べたり、大きな差分を `git diff` で読んだりするためです（監督の決まり「読み手が仕事をするのに要るものを減らさない」）。
    3. git の履歴から読む道と、checkout の外（PM の作業ツリー）から読む道は塞がず、known-limits に書きます（AC4）。
       - 読み手は sandbox を外して動くので、checkout の外を読むことは仕組みでは止められません。
       - この issue の「checkout の中を探して読める」を直すのに要るのは、checkout の中だけです。
    4. 別の進め方の読み手（`--alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    **このチケットで誰が何をできるようになるか**
    
    - PDH で製品を作らせる人が、読み手の結果を、PM や実装者の見立てに引っぱられていない判断として受け取れます。
    - 読み手は今までどおり Brief・AC・差分を受け取り、git も使えます。ただし、checkout のファイルを探しても、作業中のチケットの記録は出ません。
    - 記録を読める道が残ることは、known-limits に書かれます。
    
    **AC（全文。commit 5abfd0e の scope.md）**
    
    - `pdh.py next` が起こす読み手（AC の読み手、別の進め方の読み手、差分の全体と修正の差分の読み手、反例の読み手。Claude と Codex のどちらでも、前の会話を続ける修正の差分の読み手も）と、作業中のチケットで `pdh.py worker start` から起こす読み手の役割（`review`・`ac-read`・`alternatives`）の checkout の作業ツリーでは、作業中のチケットのディレクトリに `scope.md` と `tests/` の下のファイルだけがあり、ほかのファイル（`ticket.md`・`progress.md`・`evidence.md`・`checklist.md`・`requests.md`・`workers.json`・`suite-pass` など）は無い。読み手がその checkout で `ls`・`cat`・`grep -r` を使っても、その中身は出ない。
    - 同じ checkout で、作業中のチケットの `scope.md`・`tests/` と、チケットのディレクトリの外のファイルは、対象の commit と同じ中身である。読み手に渡す資料（worker の出力のディレクトリの `prompt.md`）は、同じ記録と差分から、変更の前の版と同じ中身で作られる。checkout の中で `git log`・`git show <commit>:<path>`・`git diff <base> <head>` は今までどおり使える。
    - 読み手が checkout を変えなかったときの `pdh.py worker wait` は「読み手は、読むために作った checkout（…）を変えた」を出さない（チケットのファイルを除いたことを変更と数えない）。読み手が checkout のファイルを変えたり足したりしたときは、除いたファイルの場所に書いたときも含めて、今までどおりそのファイルの名前を出す。
    - `docs/known-limits.md` に、このチケットで残る次の3つの制約の行がある。(1) 読み手は checkout の中から、Git が持つもの（`git show <commit>:<path>`、`git log -p`、`git grep`、`git ls-files`、commit message）で、除いたファイルを読める。この行の見張りは、除いたファイルを checkout の中の `git show` で読めることを確かめる試験を指す。(2) 読み手は sandbox を外して動き、checkout は PM の作業ツリーの中（チケットの `tmp/workers/` か `.git/pdh-workers/` の下）にあり、`git worktree list` で PM の作業ツリーの場所が分かるので、checkout の外の PM の作業ツリーとほかの worker の出力を開ける。(3) 読み手が checkout で、除いたファイルを作業ツリーから読む試験や `pdh.py status` を回すと、それらのファイルが無い状態の結果が返る。
    
    **今回やらないこと**
    
    - git の履歴（`git show <commit>:<path>` など）と checkout の外から読む道を塞ぐこと。AC4 で known-limits に書きます。
    - `ticket.md` に書く中身の決まり（前提の確かめや作り方の案を書かない、など）を足すこと。checkout から除くので要りません。
    - start の前に、PM が `pdh.py worker start` で手で起こした読み手。どのチケットのものかが決まらないためです。`next` が起こす読み手は、start の前でも除きます。
    
    **確かめられなかった前提**
    
    - 本物の Codex の読み手と、GitHub の bot の環境での動き。checkout は engine によらず同じ関数で作ります。除けなかったときは、今のコードが読み手を起こさずに止まります。
    - オプションなしの `git grep` で除いたファイルが出ないことは、git 2.50.1 でだけ確かめました。ほかの版は確かめていないので、AC1 には入れず、AC4 の (1) の道に入れました。
    
    **選んでください**
    
    - Q1=1（推奨）この AC で合意する。
      - 理由: 会話を引き継がない読み手は、Brief の許せない失敗（「確かめていない AC や、満たしていない AC があるのに完了と言われる」「合意していない AC で作られる」）を見つける役です。資料から外した PM と実装者の見立てを読まずに、AC と差分を判断できるようになります。
      - 読み手に渡す資料と git は今までどおりで、読み手の仕事に要るものは減りません。
    - Q1=2 直してほしい点がある。直す点を書いてください。上の「PM が決まりで選んだこと」を変えるときも、こちらです。
    
    返事のあと: 1 なら、返事を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を直して、もう一度見せます。

## Q1 closed | human | 2026-12-07T13:12:26Z@907458b16b94b040dd68c33704f2d29b79490b03 | Q1. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 完了条件（AC）に合意してください。
    Q1（会話の Q250）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: 読み手に渡す資料（prompt.md）と git は前と同じで、読み手の仕事に要るものは減らない。git から読める道は残るが、それを塞ぐには読み手が使う差分の取り方まで変えることになるので、known-limits に書いて受け入れる（依頼者の決め方『何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める』。保証するのは作業ツリーに記録が無いことまで）

## Q2 open | human | 2026-12-07T13:59:40Z#approval | Q2. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 候補版 7814935acd015046dbcff3c7ee16a80b0d9c943b を閉じてよいか、承認してください。
    Q2. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 候補版 7814935acd015046dbcff3c7ee16a80b0d9c943b を閉じてよいか、承認してください。
    
    **このチケットで達成したこと**
    
    - 対象: PDH を入れた製品で、`pdh.py next` か `pdh.py worker start` から、会話を引き継がない読み手（AC の読み手、別の進め方の読み手、差分の全体と修正の差分の読み手、反例の読み手）を起こす PM と、その結果を受け取る人。
    - できるようになったこと: 読み手の checkout では、作業中のチケットのディレクトリに `scope.md` と `tests/` の下のファイルだけが残ります。`ticket.md`・`progress.md`・`evidence.md`・`checklist.md`・`requests.md`・`workers.json`・`suite-pass` は作業ツリーに無く、`ls`・`cat`・`grep -r` で中身が出ません。読み手は、資料から外した PM と実装者の見立てを checkout の中で探して読むことができなくなりました。
    - 変わらないこと: 読み手に渡す資料（`prompt.md`）は前と同じ中身です。checkout の中で `git log`・`git show`・`git diff` も前と同じく使えます。PM の作業ツリーの index と共有の Git の設定は変えません。
    - 読み手が checkout を変えたときの知らせ: 何も変えなければ「checkout を変えた」は出ません。除いた場所に書いたときや、git で記録を戻したときは、そのファイルの名前が出ます。
    - 結果を左右した開始条件: どのチケットかが決まっていること（`next` が渡す、または `current-ticket` のリンクがある）。start の前に PM が `worker start` を手で打った場合は、チケットが決まらないので何も除きません（合意した範囲のとおり）。
    
    **変えたもの**（`git diff ff6fd39..7814935`）
    
    - `scripts/pdh_worker.py`: `reader_tree` が、checkout の index で除くパスに `git update-index --skip-worktree` を付けてファイルを消します。消したパスの一覧は出力のディレクトリの `hidden.json` に残します。`retire_tree` は、その一覧の場所にファイルがあれば「変えた」ファイルに入れます。`launch` は `worker start` でも `current-ticket` からチケットを決めます。`git()` には、checkout で動かすための引数を2つ足しました。
    - `docs/known-limits.md`: 残る制約を3行足しました（下の AC4）。
    - `scripts/README.md`: 読み手の checkout と資料の説明に1文ずつ足しました。
    - 試験: `tests/gate/test_pdh_worker.py` と `tests/gate/test_pdh_status.py`。チケットの試験として `tests/e2e_reader_checkout.py` と `tests/gate-junit.sh` を置きました。
    
    **AC ごとの確かめ**（どれも `evidence.md` のその AC の行。版は bf51b14。製品のコードは cc0c14e から同じ）
    
    - AC1（checkout に scope.md と tests/ だけ）: gate の試験で、`worker start` の3役割 × claude・codex の6通り、`next` の AC の読み手・別の進め方・反例・差分の全体・前の会話を続ける修正の差分（claude の resume）を確かめました。`install.py` で入れた製品でも、`next` の2つと start 後の `worker start` の3つの checkout で確かめました（チケットの試験 `e2e_reader_checkout.py`、37 項目で失敗 0）。直す前の ff6fd39 では、同じ試験が記録の印を見つけて落ちました。
    - AC2（中身・資料・git は前と同じ）: 残したファイルが対象の commit と同じバイトであること、checkout の中で git の3つのコマンドが 0 で終わること、PM の index と設定が変わらないことを、gate と製品の両方で見ました。`prompt.md` は、ac-read について、`pdh_worker.py` だけを直す前の版に替えた複製と比べ、バイト単位で同じでした。差分・反例の読み手の資料は回して比べていません。資料を作るコードが変わっていないこと、`prompt.md` を checkout より先に書くことをコードで確かめました。
    - AC3（「checkout を変えた」の知らせ）: 何も変えない読み手には出ず、普通のファイルを変えた読み手、除いた場所に書いた読み手、git で記録を戻した読み手には名前が出ました。確かめの4行を外した写しでは、試験が落ちました。
    - AC4（known-limits の3行）: 29〜31行目にあります。(1) の見張りは `test_reader_checkout_keeps_scope_tests_and_git_history` で、checkout の中の `git show` で除いた記録を読めることを確かめて通りました。checkout を git の checkout でなくす写しでは、見張りが6通りとも落ちました。ただし落ちた所は HEAD の確かめで、`git show` の確かめではありません。checkout が PM の作業ツリーの中にあるので、`git show` は外側の repo で通るためです（(2) の道）。
    
    **レビューの指摘と処置**
    
    - 反例の読み手（review-1）: 読み手が skip-worktree の印を外して `git checkout -- <チケット>` で記録を戻すと、`worker wait` が何も知らせないことを見つけました。AC3 の後半に反するので、PM が同じ手順で再現してから直しました（cc0c14e: 消したパスの一覧を `hidden.json` に残し、index の印を見ずにその一覧で確かめる）。直したあと、同じ場面を `worker start` から試し直し、戻った4つの名前が出ました。gate の試験にもこの場面を足し、直す前の版で落ちることを見ました。
    - 差分の読み手（review-2、diff-full、claude）: 指摘はありませんでした（コードレビューの5つの観点のどれにも当たらない）。
    
    **全体試験**
    
    - 候補の dfa1676 で `pdh.py next` が回した `scripts/test-all.sh` は exit 0 で、「test-all: all checks passed」と出ました（PASS 132、SKIP 1）。SKIP は、この機械の `ps` が `-o sid=` を受け付けないための旧版比較で、このチケットとは関係ありません。`suite-pass` に記録しました（7814935）。
    
    **利用者が確かめる方法**
    
    - 準備: PDH の配布元の候補版 7814935 の worktree（codex を PATH から外し、`OPENAI_API_KEY` を外したシェル）。
    - 操作: `python3 tickets/261207-124351-reader-checkout-hides-records/tests/e2e_reader_checkout.py "$PWD" <空の作業ディレクトリ> --before ff6fd39`
    - 成功の表示: 最後の行が `0 failure(s)` で、各行が `OK`。直す前の版で checkout に `progress.md` があったことも、`OK 直す前の版では checkout に記録がある（再現）` として出ます。
    - gate の試験だけを回すとき: `bash tickets/261207-124351-reader-checkout-hides-records/tests/gate-junit.sh <JUnit の出力先> test_pdh_worker.WorkerTest.test_reader_checkout_keeps_scope_tests_and_git_history test_pdh_worker.WorkerTest.test_reader_that_writes_into_its_checkout_or_the_users_settings_is_told`。`GATE_SCRIPTS_REVISION=ff6fd39` を付けると直す前の scripts で回り、落ちます。
    
    **確かめていないことと懸念**（承認の前に読んでください）
    
    - 本物の Claude CLI と Codex CLI では動かしていません。読み手はどれも偽の CLI です。checkout は engine によらず同じ関数で作ります。
    - Codex で前の会話を続ける修正の差分の読み手は、試験がありません（試験は claude の resume だけ）。コードの道筋は engine によらず同じです。影響: 動かないなら、その読み手だけ記録が見えたままになります。再調査の条件: Codex の resume の読み手の checkout に記録が見えたという報告が出たとき。
    - git 2.36 より前では、作業ツリーを探す普通の `git grep` が、skip-worktree のファイルを index の中身で探すかもしれない、と差分の読み手が書いています（未確認）。known-limits (1) は「`git grep`（コミットや index が対象の場合）」と書いているので、その版では書き方が狭すぎることになります。AC4 の (1) は `git grep` で読めることを受け入れているので、製品は変えていません。確かめたのは git 2.50.1 と 2.43.0 です。
    - チケットの下に `tests/` 以外の入れ子のディレクトリがあると、中のファイルを消したあとに空のディレクトリの名前が `ls` で見えます。中身は出ません。
    - GitHub の bot の環境では動かしていません。
    
    **起票の候補**（起票はしていません）
    
    1. 前からある問題: `reader_tree` で `git worktree add` のあとに失敗すると、`launch` は出力のディレクトリを消しますが、worktree の登録（`.git/worktrees/` の下）は残ります。次の `git worktree prune` まで、消えた場所の登録が残ります。
    2. 前からある問題: `pdh/checks/verify-checklist.sh` を引数なしで打つと、使い方を出さずに「`$1: unbound variable`」で終わります。
    3. このチケットで残すもの: known-limits (1) の `git grep` の書き方が、古い git では狭すぎるかもしれない（上の懸念の3つ目）。
    
    **選んでください**
    
    - Q2=1（推奨）候補版 7814935acd015046dbcff3c7ee16a80b0d9c943b で閉じてよい。
      - 理由: 4つの AC を、gate の試験と、`install.py` で入れた製品の利用者と同じ入口の両方で確かめました。反例の読み手が見つけた AC3 の穴は直して試し直し、差分の読み手の指摘はありません。全体試験も通りました。
      - 気をつける点: 上の「確かめていないこと」は、残したまま閉じることになります。
    - Q2=2 直してほしい点がある（直す点を書いてください）。
      - 例: 「known-limits (1) の `git grep` の書き方を、古い git も含む形に直す」「Codex の resume の読み手の試験を足す」。直したあと、検証からやり直して、もう一度聞きます。
    
    返事のあと: 1 なら、返事を記録して commit し、監督から close の番と手順を受けてから `./ticket.sh close` します。2 なら直してから、もう一度聞きます。

## Q2 closed | human | 2026-12-07T14:05:33Z@a9927f26e5bddc4ee4f13e58cce493c69f7e7ee3 | Q2. PDH #135（読み手の checkout にチケットの記録が入っていて、資料から外した記録を読み手が読める）: 候補版 7814935acd015046dbcff3c7ee16a80b0d9c943b を閉じてよいか、承認してください。
    Q2（会話の Q251）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。監督が確かめたこと: 製品のコードの変更は pdh_worker.py の reader_tree（checkout を作ったあと、チケットのディレクトリの scope.md と tests/ のほかを skip-worktree にして作業ツリーから外し、外した名前を hidden.json に残す）と retire_tree（外した名前のファイルが作業ツリーに戻っていれば、変えたと数える）と、launch で reader_tree にチケットを渡すことだけ。launch の `ticket = ticket or active_ticket()` は places() が中でしていたのと同じで、記録の場所は変わらない

