## Q1 open | human | 2026-12-08T04:22:17Z#human-agreement | Q1. PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1. PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit 327ac34（チケット `tickets/261208-040318-parallel-base-conflict-own-diff/`、ブランチは main。手元だけで push していません）。記録にあるのは、AC ごとの前提を今のコードと使い捨ての製品で確かめた `ac-check` 5行と、AC の読み手（ac-read-1、claude）の答え・指摘・処置を書いた `ac-read` の行です。依頼者は 12/08 に、2つの issue を1つのチケットで始めること（会話の Q372=1）と、機械で分かる確かめを `ready` に入れる向き（会話の Q370=1）を選んでいます。
    
    今の main（scripts は b53de3b）で起きていること（使い捨ての製品で `status`・`next`・`ready`・`./ticket.sh close` を回して確かめました。チケットの `tests/parallel_repro.py`）:
    
    - GitHub issue 152: 別のチケットの squash が同じ行を変えたあとでも、`ready` は通り、`status` と `next` は完了承認を聞く番（`PDH-close-ticket` の `waiting=human`）を返します。承認を記録して `./ticket.sh close` すると squash merge で止まり、ベースのブランチ（main）の checkout に、ぶつかったファイル（`UU`）とこのチケットの記録の変更が残ります。並行して進めるほかの PM の start と close も、そこで止まります。
    - GitHub issue 153: 初回合意を記録してから start するまでに別のチケットの squash が main に入ると、このチケットの製品の変更がまだ無い worktree で、`status` は実装の番を飛ばして `PDH-verify-behavior`（AC ごとの証拠）を返します。差分の読み手と反例の読み手に渡す差分、完了承認の番に読む差分にも、別のチケットの変更が入ります。
    - コードを読んで分かったこと: issue 152 のとおりに main を取り込むと、そのあとの修正の差分の読み手にも、取り込んだ別のチケットの変更が全部渡ります。読み手が読んだ版を指す `## diff-review` の行も照合が通らなくなります。
    
    誰が何をできるようになるか（AC の読み手の答え。意図と同じ）: 複数のチケットを並べて進め、別のチケットが先にベースのブランチへ閉じられる人は、(1) ぶつかる版のまま完了承認を求められず、ぶつかるファイルの名前と、worktree で `git merge <ベースのブランチ>` してぶつかりを直し commit する操作を示されます。(2) `./ticket.sh close` がベースのブランチの checkout をぶつかったまま残しません。(3) 実装の番の判定や、読み手と完了承認の依頼に渡る差分に、別のチケットの変更が入りません。ベースのブランチを取り込んだあとも、読み手が読み直すのは、このチケットの変更とぶつかりを直した所だけです。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の PDH を入れた製品で、候補版（HEAD）を `./ticket.sh close` が squash merge するとぶつかる版、つまりベースのブランチ（close と同じ決め方: チケットの `ticket.md` の `base_branch`、それが空か `default` なら `merge_to`、それも空か `default` なら ticket.sh の設定ファイル（`.ticket-config.yaml`、無ければ `.ticket-config.yml`）の `default_branch`、その行も無ければ `main`）の手元の branch（`refs/heads/<名前>`）と HEAD を `git merge-tree --write-tree` で合わせると exit 1 でぶつかるファイルが挙がる版では、`pdh.py ready` が 0 以外で止まり、最後の1行で、ぶつかるファイルの名前と、worktree で `git merge <ベースのブランチ>` を実行してぶつかりを直して commit し、そのあと `pdh.py status` に従って証拠と全体試験を取り直すことを言う。設定ファイルが無いとき、ベースのブランチの手元の branch が無いとき、`git merge-tree --write-tree` がぶつかるファイルを挙げずに終わったとき（ぶつからないときと、Git が 2.38 より前で `--write-tree` を使えないときを含む）は、この確かめでは止めない。
    - このチケットの版の PDH を入れた製品で、1つ目の AC の確かめのほかに `pdh.py ready` が止まる理由が無く、`suite-pass` が今の版を指し、動いている worker と人宛ての開いている依頼が無い版では、`pdh.py status` と `pdh.py next` は `step=PDH-check-readiness waiting=agent` を返し、`missing:` に、ぶつかるファイルの名前と取り込む操作を出す。完了承認を聞く番（`step=PDH-close-ticket waiting=human`）は返さない。`approval` の行が記録されていても同じ。`./ticket.sh close` は `pre_close_command` で止まり、ベースのブランチ（branch の commit と、それを checkout した作業ツリー）を変えない。
    - このチケットの版の PDH を入れた製品で、`pdh.py status` と `pdh.py next` は、PDH-implement-change を済んだとみなす製品の差分を、初回合意の版の比べる木から HEAD までで数える。ある版の比べる木は、その版と、HEAD とベースのブランチ（1つ目の AC と同じ決め方）の手元の branch の merge-base を `git merge-tree --write-tree` で合わせた木とする（その版が merge-base の祖先なら merge-base の木、merge-base がその版の祖先ならその版の木になる）。HEAD の branch がベースのブランチそのものか、ベースのブランチが決まらないか手元に無いときは、その版そのものとする。`git merge-tree --write-tree` を使えない Git では、その版が merge-base の祖先なら merge-base、そうでなければその版とする。初回合意と start のあいだに別のチケットの変更がベースのブランチに入り、このチケットの製品の変更がまだ無い worktree では、`checklist.md` に試す操作の行があれば `step=PDH-implement-change` を返す。
    - このチケットの版の PDH を入れた製品で、`pdh.py next` が差分の全体の読み手（`diff-full`）と反例の読み手（`counterexample`）に渡す差分は、初回合意の版の比べる木（3つ目の AC）から HEAD までとし、その読み手の `workers.json` の `base` に差分の起点（merge-base か初回合意の版の commit、どちらの木でもなければ合わせた木）を記録する。完了承認を聞く番の `needs:` が読むよう言う `git diff` も、同じ起点から HEAD までにする。ベースのブランチからぶつからずに merge できた別のチケットの変更は、これらの差分に入らない。
    - このチケットの版の PDH を入れた製品で、`pdh.py status`・`pdh.py next`・`pdh.py ready` は、差分の読み手が読んだ版と今の版を比べる所（今の製品を読んだ読み手の記録があるか、修正の差分の読み手を起こすか、`## diff-review` の行が今の版を覆うか）で、今までと同じファイルの範囲を、読み手が読んだ版の代わりにその版の比べる木（3つ目の AC）と HEAD で比べ、修正の差分の読み手（`diff-fix`）には、その比べる木から HEAD までの差分を渡す。そのため、読み手が読んだあとにベースのブランチを取り込んだだけなら、修正の差分の読み手を起こさず、読み手が読んだ版を指す `## diff-review` の行が今の版を覆う。ぶつかりを直したときは、修正の差分の読み手に、ぶつかったファイルの、ぶつかりの印の入った内容から直した内容までの差分が渡り、ぶつからずに merge できた別のチケットの変更は渡らない。AC ごとの証拠の行、`## counterexample` の行、`suite-pass`、`approval` の行は、今までどおり取り込んだあとの版で取り直す。
    
    AC を短く言うと: 1・2 が issue 152（ぶつかる版で `ready` を止め、完了承認を聞かず、close がベースのブランチを汚さない）、3・4 が issue 153（初回合意のあとにベースのブランチから入った別のチケットの変更を、実装の番の判定と、読み手と完了承認の差分に数えない）、5 が、1 の案内どおりに取り込んだあとにも issue 153 と同じことが起きないためのものです。
    
    PM が決まりで選んだこと（理由にした決まりは `progress.md` にあります）:
    
    - 5つ目の AC を入れました。1つ目の AC が取り込みを案内するので、5つ目が無いと、案内どおりに進めた run で差分の読み手が別のチケットの変更を指摘し、`## diff-review` の行の照合で止まります（issue 153 の1回の損失）。外して合意する選択肢も下に置きました。
    - 別の進め方（`next --alternatives`）は回していません。`ready` が止まる理由と差分の起点が変わるだけで、引数、出力の1行目の形、終了コードは変えないためです。
    - AC の読み手の指摘で直したこと: 1つ目の AC を結果から書き、ticket.sh と同じく設定に `default_branch` の行が無ければ `main` とし、止めるのは exit 1 でぶつかるファイルが挙がったときだけにしました。2つ目の AC に、ほかの記録がそろった版で、動いている worker と開いている依頼が無いとき、という前提を足し、`missing:` にファイル名と操作が出ることを書きました（`status` が読むのは `ready` の最後の1行だけのため）。3つ目の AC の基点を「比べる木」に改めました。bot のように branch の上で合意を記録した流れで main を取り込むと、merge-base だけでは基点が初回合意の版に戻り、別のチケットの変更が数えられるためです（使い捨ての repo で、合わせた木からの差分がこのチケットの変更だけになることを確かめました）。5つ目の AC に、`## diff-review` の行の照合と、取り直す記録を足しました。
    - AC の読み手の指摘で、AC は変えなかったこと: 確かめる相手は手元の branch に限ります（worktree の close は本体の checkout がそのブランチにあることを求め、squash merge はその branch に入るため）。`merge-tree --write-tree` は repo に object を書くので、実装では `status` から呼ぶ経路（`status` が呼ぶ `ready` を含む）を一時の object ディレクトリに書かせ、「status は読むだけ」を保ちます。
    - AC に入れず、`docs/known-limits.md` に書くもの（合意のあとに足し、全文を完了承認の依頼に並べます）: Git が 2.38 より前のときは確かめない。ベースのブランチの手元の branch が無いときは確かめず、差分は今までどおり初回合意の版から数える。GitHub の bot の run で手元のベースのブランチがあるか、古いかは確かめていない。取り込みの途中（ぶつかりを直して commit する前）で会話が切れると、`status` は取り込みの途中だとは言わず、`ready` が commit していないファイルで止まったと言う。rename や `.gitattributes` の merge driver があるときに、`merge-tree` と close の squash merge のぶつかりの判定が一致するかは確かめていない。
    - AC に入れず、起票の候補として監督に渡すもの（この repo では PM は起票しません。直す前の版でも同じ動き）: 人宛ての依頼が開いているあいだに `status` の番が agent の作業に移ると、`missing:` が開いている依頼の文に置き換わり、`needs:` の「上の理由を担当するステップに戻って直す」の「上の理由」がどこにも出ない。完了承認の依頼を開いたあとにベースのブランチが動いてぶつかると、PM は `ready` が止まった理由を見られません。
    
    確かめられなかった前提: GitHub の bot の run で手元にベースのブランチがあるか。rename や merge driver があるときの判定の一致。Git 2.38 より前の Git での振る舞い（手元に無く、走らせていません。`--write-tree` が 2.38 からなのは git-scm.com の文書で確かめました）。
    
    今回やらないこと: `github-bot/` を変えること（依頼者の決まり「coding botは触らなくていい」）。全体試験を起こす前の `next` の検査にも同じ確かめを入れること（今回は `ready` だけ。ぶつかる版で全体試験を1回走らせることはあります）。完了承認の依頼に確かめの結果を置く場所を作ること（並行している GitHub issue 159 のチケットが作ります）。ほかのチケットがベースのブランチで Brief を変えたときに、このチケットの再合意を求める今の動きを変えること。ステップと記録の種類を足すこと。push、PR、GitHub への書き込み。
    
    閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。チケットの中で入れ替えない理由は、これまでのチケットと同じです（`./ticket.sh close` は squash merge なので、チケットのブランチの commit は main の履歴に残りません。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求めます）。
    
    **依頼と返し方**
    
    - `Q1=1` (推奨) この AC と閉じたあとにすることで合意する。ぶつかる版で完了承認を聞かなくなり、依頼者が同じ承認に2回答えずに済みます（Brief の費用の行「人が答えるのは、AC の合意と完了の承認と…だけ」）。close がベースのブランチを汚さず、実装の番の判定と読み手の差分がこのチケットの変更だけになるので、別のチケットの変更への指摘を1件ずつ処置する時間がかかりません（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。1つ目の AC の案内どおりに取り込んだあとも同じです。返事を受けたら合意を記録し、`./ticket.sh start` で実装に進みます。
    - `Q1=2` 5つ目の AC を外し、1〜4つ目で合意する。直すコードは少なくなります（`unread_product`・`reread_limit`・修正の差分の読み手・`## diff-review` の行の照合を変えない）。代わりに、1つ目の AC の案内どおりに取り込んだ run では、修正の差分の読み手に別のチケットの変更が渡り、読み手が読んだ版を指す `## diff-review` の行が通らないので読み直しになります（読み直しは上限2回まで数えられ、超えると人に聞きます）。その場面は起票の候補にします。
    - `Q1=3` AC を直してほしい。直してほしい所を書いてください。直した AC をもう一度見せて合意を聞きます。
    
    返事は `Q1=1`、`Q1=2`、`Q1=3`（と直してほしい所）のどれかで返してください。

## Q1 closed | human | 2026-12-08T04:23:58Z@0aa6db424440cd8050fdeb0484ae7b56e282da41 | Q1. PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1=1（この AC と閉じたあとにすることで合意する）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: AC1・2 は GitHub issue 152 の「本来は」で、機械で分かる確かめを ready に入れる向きは依頼者が Q370=1 で選んだ。AC3・4 は issue 153 の「本来は」。AC5 は、AC1 の案内どおりに取り込んだあとも issue 153 と同じことが起きないために要る。外すと、このチケットの変更が案内する操作で読み直しが起きるので、Brief の費用の行「今のチケットの変更で壊したもの」と許せない失敗「AC に要る以上の時間をかけられる」から、2 ではなく 1 に決まる。AC は「など」で開いておらず、github-bot/ を変えず、ステップと記録の種類も足さない。合意のあとに known-limits に足す5行は、全文を完了承認の依頼に並べる

## Q2 open | human | 2026-12-08T05:56:59Z#approval | PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 候補版 081bbfccb5824f486e8b44d55e5e4d1856dd2341 を閉じてよいか答えてください。
    PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 候補版 081bbfccb5824f486e8b44d55e5e4d1856dd2341 を閉じてよいか答えてください。
    
    ## このチケットで達成したこと
    
    対象は、同じ repo で複数のチケットを並行して進める PDH の利用者です。会話で PM に頼む人と、ticket.sh の worktree でチケットを進める人が当たります。結果を左右する条件は3つです。ticket.sh の設定ファイル（`.ticket-config.yaml` か `.ticket-config.yml`）があること、ベースのブランチ（close が squash merge する先）が手元の branch としてあること、Git が 2.38 以降であること。
    
    - GitHub issue 152: 候補版がベースのブランチとぶつかるとき、`pdh.py ready` はほかの検査より先にそれを見つけて止まります。最後の1行で、ぶつかるファイルの名前と、worktree で `git merge <ベースのブランチ>` を実行してぶつかりを直して commit し、`pdh.py status` に従って証拠と全体試験を取り直すことを言います。`status` と `next` は完了承認を聞く番を返さず、`step=PDH-check-readiness waiting=agent` と、その1行を `missing:` に返します。`./ticket.sh close` は `pre_close_command` で止まり、ベースのブランチの branch も作業ツリーも変えません。直す前は close が squash merge の途中で止まり、main の作業ツリーに `UU app.txt` が残りました。
    - GitHub issue 153: 初回合意のあとにベースのブランチから入った別のチケットの変更を、このチケットの変更として数えなくなりました。対象は、PDH-implement-change の判定、差分の全体の読み手と反例の読み手に渡す差分、完了承認の番に読む `git diff` です。差分は「初回合意の版の比べる木」から数えます。比べる木は、初回合意の版と、HEAD とベースのブランチの merge-base を合わせた木です。
    - 取り込んだあと: 上の案内どおりにベースのブランチを取り込んだだけなら、修正の差分の読み手は起きず、読み手の版を指す `## diff-review` の行がそのまま今の版を覆います。ぶつかりを直したときは、修正の差分の読み手に、ぶつかった印の入った内容から直した内容までの差分だけが渡ります。AC ごとの証拠、`## counterexample`、`suite-pass`、`approval` は、今までどおり取り込んだあとの版で取り直します。
    
    変えたファイル: `scripts/pdh.py`、`scripts/pdh_status.py`、`scripts/pdh_next.py`（読み手への依頼文の「初回合意から候補版までの差分の全体」を「このチケットの差分の全体」にした）、`skills/pdh/SKILL.md`、`scripts/README.md`、`docs/known-limits.md`、`tests/gate/test_pdh_status.py`、`tests/gate/test_pdh_ticket.py`。`github-bot/`、`pdh/`、`integration/ticket.sh` は変えていません。
    
    `skills/pdh/SKILL.md` の PDH-review-change の作業の文は、文字数の上限（試験が 8,556 文字に抑える）に収めるため、短く書き直しました。前は「`next` が、実装時の会話を引き継がない読み手に、初回合意から候補版までの差分全体を読ませる。PM は指摘ごとに、直すか、直さない理由を決める。」で、今は「`next` が、会話を引き継がない読み手に、このチケットの差分全体を読ませる。ベースからの変更は除く。PM は指摘の処置を決める。」です。
    
    ## 利用者が確かめる方法
    
    - 再現の道具: チケットの worktree のルートで `python3 -B tickets/261208-040318-parallel-base-conflict-own-diff/tests/parallel_repro.py` を打ちます。準備は要りません（`tmp/` に使い捨ての製品を作り、終わると消す）。成功すると、153 の場面で `step=PDH-implement-change`、152 の場面で ready が終了コード 1 になり、ぶつかりの1行が出ます。close も終了コード 1 で、ベースのブランチの checkout の `git status --porcelain` は空です。`--source <初回合意の版 327ac34 を展開した git の checkout>` を付けると、直す前の答え（153 は PDH-verify-behavior、152 は ready が通り close のあと `UU app.txt`）と比べられます。
    - 例外の道具: `python3 -B tickets/261208-040318-parallel-base-conflict-own-diff/tests/base_exceptions.py` を打ちます。設定ファイルの無い製品は、ぶつかる main があっても ready が通ります。ベースのブランチの上で進めたチケットは、初回合意から数えます。
    - gate の試験: `bash tickets/261208-040318-parallel-base-conflict-own-diff/tests/gate-junit.sh <JUnit の出力先の絶対パス> <試験の名前>…` で回します（名前は `tests/coverage.tsv` の test の列）。`GATE_SCRIPTS_REVISION=327ac34` を付けると直す前の scripts で回り、6件とも落ちます。
    
    ## AC ごとの確かめ（`evidence.md` の行。確かめた版は e3bd8b7d6350b3c7a5c08191964e3d44f1697265。候補版まで製品は変わっていない）
    
    1. ぶつかる版で ready が止まり、最後の1行で言うこと、止めない場面、ベースのブランチの決め方: gate の試験3件（ticket.sh で start した worktree、記録がそろった版と記録が古くなった版の両方。base_branch、merge_to、`.yml`、default_branch の行が無い設定。merge-tree を断る git の包み、手元に main が無い repo）と、2つの道具（設定ファイルの無い製品）で確かめました。直す前の scripts では試験が落ちました。
    2. ぶつかる版の `status`・`next`・close: gate の試験1件で確かめました。approval の行の前と後の両方で PDH-check-readiness を返し、close は pre_close_command で止まりました。main の HEAD と `git status --porcelain` は close の前と同じで、`status` の前後で repo の object は増えませんでした。再現の道具でも直す前と比べました。
    3. PDH-implement-change の判定: gate の試験4件で確かめました。場面は、main の上で合意し start の前に squash が入った branch、ticket.sh で start した worktree、agent/issue-N の上で合意し main を merge した branch、古い Git と手元に main が無い repo です。ベースのブランチの上で進めたチケットは例外の道具で確かめました。
    4. 読み手に渡す差分と `workers.json` の `base`、完了承認の `git diff`: gate の試験2件で確かめました。prompt に app.txt の差分があり、other.txt は無く、base は merge-base でした。branch の上で合意した場合は base が合わせた木になり、完了承認の `git diff` のコマンドを打つと other.txt はありませんでした。
    5. 取り込んだあとの修正の差分の読み手と `## diff-review` の照合: gate の試験1件で確かめました。merge しただけなら読み手を起こさずに PDH-close-ticket に進み、ready も通りました。ぶつかりを直すと diff-fix が起き、prompt には印の行から直した行までがあり、other.txt はありませんでした。
    
    ## レビューの指摘と扱い
    
    - AC の読み手（合意の前）: 指摘を受けて AC を書き直してから合意しました（`progress.md` の ac-read の行）。
    - 反例の読み手 review-1: ぶつかる版でも、証拠・coverage・`suite-pass` が古いと、ready の最後の1行がぶつかりを言いませんでした（`verify-coverage.sh` の失敗を言った）。1つ目の AC には「ほかの記録がそろっている」前提が無いので、満たしていないと判断して直しました。ready はぶつかりをほかの検査より先に確かめます。直したあとの版で同じ手順を試し、最後の1行がぶつかりを言うことを見ました。
    - 差分の読み手 review-2: 指摘はありませんでした。読み手が指摘にしなかった2点も直していません。1つ目は、古い Git で版と merge-base が分かれる枝に試験が無いことで、known-limits の Git 2.38 の行が受け入れています。2つ目は、close が base_branch を見つけられないと default_branch に戻る動きを pdh.py が持たないことで、AC の外です。
    
    ## 全体試験
    
    commit e41f82ef99ad7ad557dd9e98bedea8c5a6769b67 で `bash scripts/test-all.sh` が通りました（suite-1。`suite-pass` に記録）。そのあとの commit はチケットの記録だけです。
    
    ## 合意のあとに known-limits に足した行（`docs/known-limits.md`、全文）
    
    閉じてよいと答えると、この5行の制約を受け入れたことになります。4行目は、反例の直しに合わせて、合意の依頼で見せた内容から変えました。前は「ready が commit していないファイルで止まったと言う」で、今は「ready は取り込み前の HEAD とベースのブランチのぶつかりを言う」です。
    
    - Git 2.38 より前では `git merge-tree --write-tree` が使えない / `ready` はベースとのぶつかりを確かめず、比べる木には、元の版が merge-base の祖先なら merge-base、それ以外は元の版を使う / Git 2.38 以降を使う / 古い Git で並行作業を続ける必要が出たら見直す / `scripts/pdh.py` の `BaseComparison` / 見張り: `test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready`
    - 手元のベースのブランチか ticket.sh の設定ファイルが無い / `ready` はベースとのぶつかりを確かめず、差分は初回合意の版から数える / 設定と手元のベースのブランチをそろえる / 手元にベースを置けない運用で問題が出たら見直す / `scripts/pdh.py` の `BaseComparison` / 見張り: `test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready`、`test_status_writes_nothing_and_ignores_uncommitted_records`（設定ファイル無し）
    - GitHub bot の run で手元のベースのブランチが存在するか、古いかは確かめていない。bot は `origin/<ベースのブランチ>` を取り込む / 手元のベースが無いとぶつかりを検査できず、古いと最新のベースとの結果を見られない / 手元のベースのブランチを確認する / bot の run で並行作業時の問題が報告されたら調べる / `github-bot/.github/coding-bot/run-action.sh` / 見張り: 試験なし
    - ベースを取り込んでいる途中で会話が切れると、`status` は取り込み中と表示しない / `ready` は取り込み前の HEAD とベースのブランチのぶつかりを表示する。取り込みが始まっていることは表示しない / worktree でぶつかりを直し、merge を commit してから `status` を実行する / 表示から作業を再開できない例が報告されたら見直す / `scripts/pdh_status.py`、`scripts/pdh.py` / 見張り: `test_base_merge_keeps_the_review_but_conflict_resolution_goes_to_the_fix_reader`
    - rename や `.gitattributes` の merge driver がある場合に、`merge-tree` と close の squash merge の判定が一致するかは確かめていない / `ready` と close でぶつかりの判定が異なる可能性がある / 該当する変更は使い捨ての worktree でも squash merge を確かめる / 判定が異なる例が報告されたら調べる / `scripts/pdh.py`、`integration/ticket.sh` / 見張り: 試験なし
    
    ## 承認の前に知っておいてほしいこと
    
    - 本物の Git 2.38 より前、Linux、GitHub の bot の run では試していません。古い Git は、`merge-tree --write-tree` を断る git の包みで確かめました。
    - 比べる木が「合わせた木」になる場合（branch の上で合意し、そのあとベースのブランチを取り込んだとき）、完了承認の番の `needs:` が言う `git diff` は、`"$(git merge-tree --write-tree --no-messages <初回合意> <merge-base> | sed -n '1p')"` で木を作り直すコマンドになります。`status` が repo に object を書かないためです。打つと repo に木の object ができます。
    - この repo の `pdh/`（入れてある PDH の写し）は直す前の版なので、このチケットの読み手と全体試験は、直す前の数え方（初回合意から）で動きました。閉じたあとに `pdh/` を入れ替えると、新しい数え方になります。
    - GitHub issue 159 のチケット（完了承認の依頼に「機械で確かめたこと」の節を足す）も `scripts/pdh_status.py` の `approval_needs` を変えます。あとで閉じる方が `git merge main` で合わせます。その節には、ぶつかりの確かめを別の行として足しません。このチケットはぶつかりの確かめを ready の中に置くので、「ready の検査が候補版で通ったこと」の行に含まれます。
    - 起票した issue: ありません。起票の候補（閉じたあとに監督が扱う）は1件です。人宛ての依頼が開いているあいだ、`status` の人の番の案内が agent の番の理由（「上の理由」）を隠します。
    
    ## 閉じてよいか
    
    候補版 081bbfccb5824f486e8b44d55e5e4d1856dd2341 を閉じてよいか、番号で答えてください。
    
    - Q2=1 閉じてよい（推奨）。5つの AC を確かめ、全体試験も通っています。known-limits の5行の制約を受け入れることになります。
    - Q2=2 閉じない。直すことか、確かめ直すことを添えてください。

## Q2 closed | human | 2026-12-08T05:59:47Z@08e618ff0d6ddeb760949dc4489a1b7c8421646f | PDH の GitHub issue 152・153（チケットを並行して進めると、ベースのブランチとぶつかる版で完了承認を聞き、別のチケットの変更をこのチケットの変更に数える）: 候補版 081bbfccb5824f486e8b44d55e5e4d1856dd2341 を閉じてよいか答えてください。
    Q2=1（閉じてよい）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: 5つの AC は coverage.tsv の auto の試験6件（候補版で通り、327ac34 の scripts で6件とも落ちる）と2つの道具でそろい、全体試験は製品が同じ e41f82e で通った。反例の読み手の指摘は AC1 を満たしていないので直し、差分の読み手の指摘は無い。合意のあとに known-limits に足した5行は、どれも確かめられないときに今までの動きに戻るもので、通っていない試験を通ったとはしないので、監督が受け入れる。監督は 081bbfc の差分と merge-tree、AC の試験6件を自分の clone で確かめた

