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

