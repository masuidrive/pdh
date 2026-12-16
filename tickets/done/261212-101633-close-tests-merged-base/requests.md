## Q1 open | human | 2026-12-12T10:21:57Z#human-agreement | Q1. PDH の close の前の検査（GitHub issue 199）: ベースのブランチに全体試験を通していない変更があるとき、close を止める AC で進めてよいか決めてください
    Q1. PDH の close の前の検査（GitHub issue 199）: ベースのブランチに全体試験を通していない変更があるとき、close を止める AC で進めてよいか決めてください
    
    ## 何が起きているか
    
    `./ticket.sh close` の前に動く `pdh.py ready` は、全体試験を通した版（`suite-pass`）とチケットの枝の HEAD を照らします。ベースのブランチ（main）については、ファイルがぶつかるかしか見ません。全体試験のあとに別のチケットの close で main が進んでいても、ファイルがぶつからなければ close は止まらず、枝と main を合わせた版が、全体試験を通さないまま squash で main に入ります。
    
    - 12/10 に、続けて close した2つのチケット（GitHub issue 194 と 195）で起きました。2つ目の squash の版では、gate の試験 310 件のうち 45 件が落ちました。
    - 使い捨ての repo で再現しました。チケットの枝で `suite-pass` を commit したあと、main に別のファイルを足す commit を置くと、`./ticket.sh close` は成功し、全体試験を通した版に無いファイルが main に入りました。
    
    ## 依頼者がすでに決めたこと（出典つき）
    
    - 12/12 の Q800=1: GitHub issue 199・203・185・187 を並行して進め、199 を最初に閉じる。
    - 依頼者の大きな目標（原文）:「pdhをsimpleにすることです。性能をおとさずに。」
    - 依頼者の決まり（原文）:「coding botは触らなくていい」
    - issue の本文（監督か PM が書いたもので、依頼者の言葉ではありません）: 確かめていない版が完了として main に入らないようにする（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。
    
    ## PM が解釈して足したこと
    
    直し方: `ready` が、main の先端と HEAD を合わせた版を作り（今のぶつかりの検査と同じ `git merge-tree`）、HEAD と比べます。全体試験に効くファイルが1つでも違えば止まり、「worktree で `git merge main` して commit し、`status` に従って取り直す」と案内します。足すコードは、今のぶつかりの検査の隣に数行です。
    
    PM が決まりで選んだこと:
    
    1. 比べるのは、`tickets/` の外で、`pdh/scripts/pdh-prose.txt` に挙げていないファイル（この repo では `docs/known-limits.md` 以外のすべて）だけにしました。PDH は今も、この2つだけが違う版では全体試験を取り直させないためです（全体試験の記録の鍵と `suite-pass` の照合が同じ範囲）。12/10 からの main の commit は 94 件で、そのうち 79 件が `tickets/` の中だけを変えています（起票と合意の記録）。これらでも止めると、ほかの PM が記録を commit するたびに merge と全体試験の取り直しが要ります。
    2. main を取り込んだあとに取り直す記録は、今の決まりのまま（AC の証拠・反例・coverage・全体試験・完了の承認）にしました。squash する版で AC と承認を確かめるためです（Brief の許せない失敗「承認していない版で閉じられる」）。取り直しを省く仕組みは足しません。
    3. 別の進め方（`next --alternatives`）は回しませんでした。`ready` の引数・出力の形・終了コードは変えないためです。
    
    この直しで変わる手間: 並行したチケットを続けて close すると、2つ目からのチケットは、main を取り込んで証拠と全体試験（この repo では約5分）を取り直します。完了の承認のあとに main が進んだ場合は、承認ももう一度お願いすることになります。
    
    ## AC（全文）
    
    1. 手元に close 先のベースのブランチがあり、Git が `git merge-tree --write-tree` を使えるとき、チケットの枝で動く `pdh.py ready`（`./ticket.sh close` の `pre_close_command` が呼ぶものと、`pdh.py status`・`next`・`request open` が呼ぶもの）は、ベースのブランチの先端とチケットの枝の HEAD を合わせた版（`git merge-tree --write-tree <ベースの先端> HEAD` が返す木）が、HEAD と、`tickets/` の外で `pdh/scripts/pdh-prose.txt` に挙げていないファイル（`suite-pass` の照合が比べるファイル）で1つでも異なれば、ファイルがぶつからなくても止まる。止まったときの理由の行には、異なるファイルの名前と、worktree で `git merge <ベースのブランチ>` を実行して commit し、`pdh.py status` に従って証拠と全体試験を取り直すことが書かれる。`pdh.py status` と `next` は、`ready` を呼ぶ番（PDH-check-readiness で `suite-pass` が今の版を覆い、`deferred:` の証拠が無いとき）に、`missing:` にこの理由を出す。`./ticket.sh close` はベースのブランチに squash せずに止まる
    2. 合わせた版と HEAD の違いが、`tickets/` の中のファイルと `pdh/scripts/pdh-prose.txt` に挙げたファイルだけのとき（ベースのブランチの進みが、起票や記録や known-limits の行だけを変える commit のとき）、`ready` は1つ目の AC の理由では止まらない
    3. 1つ目の AC で止まったあと、worktree で `git merge <ベースのブランチ>` を commit し、`pdh.py status` の案内に従って記録（AC の証拠・反例・coverage・完了の承認）と全体試験を取り直すと、そのあいだにベースのブランチが進んでいなければ、`ready` は通り、`./ticket.sh close` はベースのブランチに squash し、squash した版は1つ目の AC で比べるファイルが `suite-pass` に書いた版と同じになる
    
    ## 今回やらないこと
    
    - `ready` が通ってから `ticket.sh` が squash するまでの数秒のあいだに main が進む場面は扱いません。直す前の版でも同じで（ぶつかりの検査にも同じ間があります）、上流の `ticket.sh` を変えずには閉じられません。実装のあいだに `docs/known-limits.md` に1行書き、受け入れは完了の承認のときに聞きます。
    - GitHub bot が PR の merge で閉じる運用では、`ready` のあとに main が進んでも PDH は止められません。直す前の版でも同じで、`github-bot/` は変えません（依頼者の決まり）。起票の候補として、完了の報告に並べます。
    - Git 2.38 より前のときと、手元にベースのブランチが無いときは、今の known-limits（ぶつかりも確かめない）のとおり確かめません。
    
    ## 確かめられなかった前提
    
    - なし。3つの AC の前提は、コードと使い捨ての repo での再現で確かめました。3つ目の AC の「取り直したあとの close」は、直したあとの版で確かめます。
    
    ## 返し方
    
    - Q1=1（推奨）: この AC で進める。理由: 全体試験を通していない版が完了として main に入るのを、PDH のコードで止められます（Brief の許せない失敗「確かめていない AC … があるのに完了と言われる」）。比べる範囲を今の全体試験の照合と同じにしたので、記録の commit だけで止まることはありません。
    - Q1=2: 比べる範囲を `tickets/` の中も含めた全部にする。起票や合意の記録の commit で main が進んでも止まり、そのたびに merge と全体試験の取り直しが要ります。並行して進めると、close がなかなか通らなくなります。
    - 自由記述: AC の文を直したいときは、直したい所を書いてください。
    
    1 と返事をもらえたら、合意を記録して `./ticket.sh start` し、実装に進みます。

## Q1 closed | human | 2026-12-12T10:44:06Z@304072f93863dd7cfa9b5d926a0bf08d69f1291b | Q1. PDH の close の前の検査（GitHub issue 199）: ベースのブランチに全体試験を通していない変更があるとき、close を止める AC で進めてよいか決めてください
    Q1=1（会話の Q810=1。12/12、依頼者の原文「推奨」。この AC で進める。監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-12T11:10:15Z#question | Q2. PDH の close の前の検査（GitHub issue 199）: 3つ目の AC に「ベースが Brief を変えていたときは再合意も取り直す」と書き足してよいか決めてください
    Q2. PDH の close の前の検査（GitHub issue 199）: 3つ目の AC に「ベースが Brief を変えていたときは再合意も取り直す」と書き足してよいか決めてください
    
    ## 何が起きたか
    
    この AC（Q810=1 で合意）で実装し、AC ごとの試験と全体試験は通りました。反例を探す読み手が、3つ目の AC の文どおりに進まない場面を1つ見つけ、PM も再現しました。
    
    - 別のチケットが `product-brief.md` を変えて main に squash したあと、このチケットで close しようとすると、1つ目の AC どおり止まります（`product-brief.md` が異なると表示）。
    - 案内どおり main を取り込むと、Brief が合意を聞いた版と違うので、PDH は前からの決まりで再合意を求めます。3つ目の AC が並べた記録（AC の証拠・反例・coverage・完了の承認）だけを取り直しても、close は通りません。
    - 再合意を記録してから記録と承認を取り直すと、close が通り、main に入る版は全体試験を通した版と同じになりました。
    - 直す前の版でも、main を取り込めば同じく再合意が要ります。直す前は取り込みを求めなかったので、この場面に入りませんでした。12/01 からの main で Brief を変えた commit は 3 件です。
    
    ## 依頼者がすでに決めたこと（出典つき）
    
    - 12/12 の Q810=1: この AC で進める（3つ目の AC は「status の案内に従って記録（AC の証拠・反例・coverage・完了の承認）と全体試験を取り直すと、ready は通り、close は squash する」）。
    - 依頼者の大きな目標（原文）:「pdhをsimpleにすることです。性能をおとさずに。」
    
    ## PM が解釈して足したこと
    
    3つ目の AC を次の文に改訂する案です（変えるのは括弧の中だけ。コードは変えません）。
    
    - 1つ目の AC で止まったあと、worktree で `git merge <ベースのブランチ>` を commit し、`pdh.py status` の案内に従って記録（AC の証拠・反例・coverage・完了の承認。取り込んだ変更が `product-brief.md` を変えていたときは再合意も）と全体試験を取り直すと、そのあいだにベースのブランチが進んでいなければ、`ready` は通り、`./ticket.sh close` はベースのブランチに squash し、squash した版は1つ目の AC で比べるファイルが `suite-pass` に書いた版と同じになる
    
    1つ目と2つ目の AC は変えません。
    
    ## 返し方
    
    - Q2=1（推奨）: 3つ目の AC を上の文に改訂する。得るもの: Brief が変わった版で、このチケットの AC を依頼者が見直せます（Brief の許せない失敗「合意していない AC で作られる」を避ける、今の決まりのまま）。コードを足しません。失うもの: 並行しているチケットのどれかが Brief を変えると、ほかのチケットの close の前に、それぞれ再合意の問いが1回ずつ増えます。
    - Q2=2: 3つ目の AC を今のまま守る。main から取り込んだ Brief の変更では再合意を求めないよう、Brief の照合に枝の分かれ目からの比べ方を足します。得るもの: 再合意の問いが増えません。失うもの: このチケットの AC が新しい Brief に照らして見直されないまま閉じられます。今の決まり（Brief が変われば AC を見直す）を弱め、保守するコードが増えます。
    - 自由記述: 別の文面にしたいときは書いてください。
    
    1 と返事をもらえたら、scope.md を改訂して再合意を記録し、反例の判定を取り直して完了の承認の依頼に進みます。

## Q2 closed | human | 2026-12-12T14:28:13Z@1e47b4c51210c6e2345f7e67841c1d5a8e37cc58 | Q2. PDH の close の前の検査（GitHub issue 199）: 3つ目の AC に「ベースが Brief を変えていたときは再合意も取り直す」と書き足してよいか決めてください
    Q2=1（会話の Q811=1。12/12、依頼者の答えは推奨。3つ目の AC の括弧に、取り込んだ変更が product-brief.md を変えていたときは再合意も、を足す。コードは変えない。監督が伝えた依頼者の答え）

## Q3 open | human | 2026-12-12T14:30:23Z#approval | Q3. PDH の close の前の検査（GitHub issue 199）: 版 2b6512e2 で閉じてよいか、完了の承認をお願いします
    Q3. PDH の close の前の検査（GitHub issue 199）: 版 2b6512e2 で閉じてよいか、完了の承認をお願いします
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた repo で、複数のチケットを並行して進め、続けて `./ticket.sh close` する人（この repo の監督と PM を含む）。
    
    - 全体試験のあとに、別のチケットの close でベースのブランチ（main）が進んでいると、ファイルがぶつからなくても `./ticket.sh close` が止まるようにしました。全体試験を通していない版が、squash で main に入らなくなります（12/10 に GitHub issue 194 と 195 で起きたこと）。
    - 止まったときは、違うファイルの名前と、「worktree で `git merge main` を実行して commit し、`pdh.py status` に従って証拠と全体試験を取り直す」という案内が出ます。`pdh.py status`・`next` も、close の前の番（PDH-check-readiness）で同じ理由を出します。
    - main の進みが `tickets/` の中（起票や合意の記録）と `docs/known-limits.md` だけなら止まりません。このチケットのあいだにも main は 4 commit 進みましたが、すべて `tickets/` の中だったので、このチケットの `ready` は通っています。
    - 取り込んで記録と全体試験を取り直すと、close が通り、main に入る版は全体試験を通した版と同じになります。取り込んだ変更が `product-brief.md` を変えていたときは、再合意も求めます（Q811=1 で改訂した3つ目の AC）。
    
    変えたコードは `scripts/pdh.py` だけです（今のぶつかりの検査を、合わせた版と HEAD の違いも見る形に広げました。約20行）。
    
    ## AC ごとの証拠（版 8d3f9bb1 で gate の試験を回した。製品のコードは aeef907a から変えていません）
    
    1. 止まる（AC1）: `test_conflicting_base_blocks_readiness_and_close_without_writing_objects_from_status`。main がぶつからない `other.txt` を変えると、`ready` は終了コード 1 で、理由に `other.txt` と取り直しの手順が出ます。`status`・`next` の `missing:` にも同じ理由が出て、`status` は object を残しません。`request open` は承認の依頼として開かず、`./ticket.sh close` は squash せずに止まります。ぶつかるときは、今までの理由が先に出ます。直す前の scripts で同じ試験を回すと落ちます。
    2. 止まらない（AC2）: 同じ試験で、main の進みがほかのチケットのファイルだけのときと、`docs/known-limits.md` だけのときは `ready` が通ります。同じ commit で `other.txt` も変えると止まります。
    3. 取り直して閉じる（AC3）: `test_close_squashes_the_tested_files_after_merging_the_advanced_base_and_refreshing_records` と `tests/test_brief_from_base.py`。main を取り込むと `status` は証拠の取り直しに戻り、承認も聞き直しを求めます。取り直すと close が通り、main に入った版と `suite-pass` の版の差は、`tickets/` と `docs/known-limits.md` のほかにありません。Brief が変わった場面では、再合意を記録したあとに同じく通ります。
    
    ## 利用者が確かめる方法
    
    - 試験を回し直す: worktree で `bash tickets/261212-101633-close-tests-merged-base/tests/gate-junit.sh <JUnit の出力先>` を実行します（約35秒）。4件が OK なら成功です。第2引数に `8831d411` を渡すと直す前の scripts で回り、AC の試験が落ちます。
    - 実際の repo では、次に並行したチケットを続けて close するときに、2つ目の close が `ベースのブランチを合わせた版で HEAD と異なるファイルは …` で止まれば、この直しが効いています。
    
    ## レビューと試験
    
    - 全体試験: aeef907a で exit 0（suite-1）。
    - 差分のレビュー（review-2）: 指摘なし。
    - 反例のレビュー（review-1）: Brief が main で変わった場面で、3つ目の AC の文どおりに進まないと分かり、Q811=1 で AC を改訂しました。改訂後は、同じ場面で AC どおりに close まで進みます。もう1つの候補（ぶつかるファイルとぶつからないファイルが同時にあると、理由はぶつかるファイルだけを挙げる）は、AC1 の文に照らして満たしていないとは言えないので、直していません。案内どおり main を取り込めば結果は同じです。
    
    ## known-limits に足した行（受け入れをお願いします）
    
    `docs/known-limits.md` に足した行（そのまま）:
    
    - `ready` が通ってから `ticket.sh` が squash するまでにベースが進むと、その進みを検査できない（12/12、GitHub issue 199 の変更前から同じ） / 全体試験を通していない木が squash される場合がある / 同じベースへの close を順番に実行する / 上流の `ticket.sh` で検査したベースに対して squash を確定できるようになったら見直す / `scripts/pdh.py` の `ready`、`integration/ticket.sh` の `close` / 見張り: 試験なし
    
    あいだは数秒で、この repo では監督が close の番を1つずつ渡しているので起きません。ぶつかりの検査にも、直す前から同じあいだがあります。上流の `ticket.sh` を変えずには閉じられません。
    
    今ある2行（83・84行。古い Git と、手元にベースが無いとき）には、「ベースを合わせた木と HEAD の違い」も確かめないことを書き足しました。
    
    ## 文書の変更（そのまま）
    
    `skills/pdh/SKILL.md` の PDH-check-readiness の成果物:
    - 前:「`suite-pass` は全体試験に通った版を示す。`ready` は記録と候補版を照合し、close 先とのぶつかりを確かめる。」
    - 後:「`suite-pass` は試験済みの版。`ready` は記録を照合し、ベースとの衝突や統合後の未試験の差分で止まる。」
    
    `scripts/README.md` の `pdh.py` の行:
    - 前:「`ready` は合意した条件、テスト結果、手動で確かめた記録が提出する版に対応しているかを確認します。close 先の手元のブランチとぶつかる場合は、ファイル名と、チケットの worktree で `git merge` して直す手順を表示します。」
    - 後:「`ready` は合意した条件と試験・観察の記録を候補版に照らします。手元の close 先とぶつかるか、合わせた木が全体試験の照合対象のファイルで候補版と異なると、ファイル名と worktree で `git merge` して記録を取り直す手順を表示します。」
    
    ## 承認の前に知っておいてほしいこと
    
    - 直したあとは、並行したチケットを続けて close すると、2つ目からのチケットは main を取り込み、証拠と全体試験（この repo では約5分）を取り直します。完了の承認のあとに main が進んだときは、承認ももう一度お願いすることになります。main で Brief が変わったときは、再合意も1回ずつ増えます。
    - このチケットは close の番を最初にもらう予定なので、閉じる前に main が製品のファイルで進まなければ、取り直しは要りません。
    - 確かめていないこと: Linux での gate の試験（全体試験は macOS で回しました）、Git 2.38 より前の実物。
    
    ## 起票の候補（このチケットでは直していません）
    
    - GitHub bot が PR の merge で閉じる運用では、`ready` のあとに main が進んでも PDH は止められません。GitHub の PR merge が squash するためです。直す前の版でも同じで、`github-bot/` は変えない決まりです。頻度: bot で並行して PR を続けて merge するときだけ（この repo の今の運用では起きていません）。1回の損失: 全体試験を通していない版が main に入ります（12/10 と同じ）。いつ見直すか: bot で並行作業をする運用を始める前。GitHub の branch protection の「Require branches to be up to date before merging」で避けられるかもしれませんが、確かめていません。
    
    ## 返し方
    
    - Q3=1: 版 2b6512e2 で閉じてよい。known-limits の行も受け入れる。
    - Q3=2: 差し戻す（直してほしい所を書いてください）。
    
    1 と返事をもらえたら、承認を記録し、監督から close の番を受け取ってから `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - Git 2.38 より前では `git merge-tree --write-tree` が使えない / `ready` はベースとのぶつかりと、ベースを合わせた木と HEAD の違いを確かめず、比べる木には、元の版が merge-base の祖先なら merge-base、それ以外は元の版を使う / Git 2.38 以降を使う / 古い Git で並行作業を続ける必要が出たら見直す / `scripts/pdh.py` の `BaseComparison` / 見張り: `test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready`
    - 手元のベースのブランチか ticket.sh の設定ファイルが無い / `ready` はベースとのぶつかりと、ベースを合わせた木と HEAD の違いを確かめず、差分は初回合意の版から数える / 設定と手元のベースのブランチをそろえる / 手元にベースを置けない運用で問題が出たら見直す / `scripts/pdh.py` の `BaseComparison` / 見張り: `test_constraint_missing_base_or_old_git_uses_the_available_history_and_does_not_block_ready`、`test_status_writes_nothing_and_ignores_uncommitted_records`（設定ファイル無し）
    - `ready` が通ってから `ticket.sh` が squash するまでにベースが進むと、その進みを検査できない（12/12、GitHub issue 199 の変更前から同じ） / 全体試験を通していない木が squash される場合がある / 同じベースへの close を順番に実行する / 上流の `ticket.sh` で検査したベースに対して squash を確定できるようになったら見直す / `scripts/pdh.py` の `ready`、`integration/ticket.sh` の `close` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `2b6512e2146319171b50964eae6c6f676025e492`。初回合意の版 `8831d411186a841e5565be83ac9356bc6e9af60c`。再合意で改訂した版 `e9e9d1f1d5e99899a9470c109d70aceece9f6b23`。
    - 全体試験を通した版（`suite-pass`）`aeef907a3b3eff5386ef9e032b1aca60e375d531`。その版から候補版までに変わったファイルは `tickets/261212-101633-close-tests-merged-base/checklist.md`、`tickets/261212-101633-close-tests-merged-base/coverage-results.json`、`tickets/261212-101633-close-tests-merged-base/evidence.md`、`tickets/261212-101633-close-tests-merged-base/progress.md`、`tickets/261212-101633-close-tests-merged-base/requests.md`、`tickets/261212-101633-close-tests-merged-base/scope.md`、`tickets/261212-101633-close-tests-merged-base/suite-pass`、`tickets/261212-101633-close-tests-merged-base/tests/coverage.tsv`、`tickets/261212-101633-close-tests-merged-base/tests/gate-junit.sh`、`tickets/261212-101633-close-tests-merged-base/tests/test_brief_from_base.py`、`tickets/261212-101633-close-tests-merged-base/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-12T15:02:40Z@123ae391b234e95bb38a1d8c792474ec6b6f676f | Q3. PDH の close の前の検査（GitHub issue 199）: 版 2b6512e2 で閉じてよいか、完了の承認をお願いします
    Q3=1（会話の Q812=1。12/13、依頼者の原文「812=1」。版 2b6512e2 で閉じてよい。known-limits の行も受け入れる。監督が伝えた依頼者の答え）

