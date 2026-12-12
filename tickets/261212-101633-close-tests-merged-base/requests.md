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

