## Q1 open | human | 2026-12-20T01:18:45Z#human-agreement@6aee8f70ab034529a0fc923448f43ba0fc1f94af | # 合意の依頼: PDH を Linux で実際の CLI に通す（GitHub issue 103）
    # 合意の依頼: PDH を Linux で実際の CLI に通す（GitHub issue 103）
    
    ## 背景と理由
    
    PDH を実際の Claude Code と Codex CLI に通して確かめたのは macOS だけで、Linux では全体試験が通ることしか確かめていません（`docs/known-limits.md` の「確かめていないこと」）。Linux のコンテナに使い捨ての製品を作り、チケットを1件通して、確かめた分をこの行から消します。
    
    ここまでに確かめたこと:
    - Docker の Ubuntu 24.04（arm64、root でない利用者）の image を作り、Claude Code 2.1.353 と codex-cli 0.179.0 を入れました。どちらもまだログインしていません。
    - 今の main の PDH を、そのコンテナの使い捨ての製品（Python の小さなメモの CLI）に `install.py` で入れました。導入は通り、`pdh.py status` も動きます。
    - 同じコンテナで、PDH の全体試験（`scripts/test-all.sh`）が終了値0で通りました（190 秒）。
    
    実際の CLI を動かすには、コンテナの中のログインが要ります。ログインの手順は別の依頼で送ります。
    
    ## 依頼者がすでに決めたこと（写し）
    
    - 12/20 の答え（監督が中継）:「今チケットにして進める」
    - GitHub issue 103 の本文の「やること」: Linux の環境で使い捨ての製品にチケットを1件通す（worker の起動、Stop hook、`worker wait` の状態の判定）。確かめたものは `docs/known-limits.md` の「確かめていないこと」から消す
    - GitHub issue 103 のコメント（12/15）: coding-bot は GitHub issue 216 で消したので、残るのは Linux の分だけ
    
    ## PM が解釈して足したこと
    
    - 使う環境: Docker の Ubuntu 24.04（arm64）、PM は Claude Code、既定の割り当て（実装は Codex、読み手は Claude）
    - 使い捨ての製品の依頼者の役（製品の AC の合意と完了の承認）は、このチケットの PM が務めます。製品の依頼者が本人として判断した run ではないことは記録に残します
    - 会話をまたいで worker を受け取る場面（AC 2 の (c)）を足しました。Linux だけ worker を `setsid` で切り離すので、macOS との違いが出やすい所です
    - Stop hook が止める場面は自然には起きないことがあるので、試し方と、起きなかったときの扱いを決めました
    
    ## AC（全文）
    
    1. Linux の環境（Docker の Ubuntu 24.04、arm64、root でない利用者）に Claude Code と Codex CLI を入れ、依頼者がコンテナの中で両方にログインした状態で、使い捨ての製品（Python の小さな CLI）に、このチケットを start した時点の main の PDH を `install.py` で入れる。Claude Code を PM にした対話の会話で、小さな機能のチケットを1件、起票から製品の `./ticket.sh close` まで通す。製品の `.pdh-config.json` は置かず、既定の割り当て（実装は Codex、読み手は Claude）で動かす。製品の依頼者の役（AC の合意と完了の承認）は、このチケットの PM が会話に打って務める（製品の依頼者が本人として判断した run ではないことを `evidence.md` に書く）
    2. AC 1 の run で、次の4つを観察し、結果を `evidence.md` に書く。(a) worker の起動: 実装の worker が Codex で、合意の前の AC の読み手・反例の読み手・差分の読み手が Claude で起動し、それぞれの `worker wait` が `DONE` を返す。(b) `worker wait` の状態の判定: 動いている worker に打った `worker wait` が `RUNNING`（終了コード 75）を返し、同じ worker が終わったあとの `worker wait` が `DONE`（終了コード 0）を返す。(c) 会話をまたぐ worker: 実装の worker が動いているあいだに PM の会話を終え、新しい会話で再開すると、PM は `status` から同じ worker を受け取り（`worker wait` が `RUNNING` か `DONE` を返す）、続きを進める。(d) Stop hook: PM の番のときに「いまの状況を教えて」とだけ打つやり取りを、hook が止めるまで3回まで試し、PDH の Stop hook が返答の終わりを止めて PM が同じ会話で作業を続けた回が、そのやり取りか run のほかの所で1回以上あるかを、PM の会話の記録（Claude Code の transcript か、画面を写した記録）で確かめる。人への依頼が開いている（`asked: open`）人の番で、ベースのブランチに止める理由が無いときは、Stop hook が返答の終わりを止めず、会話が止まる
    3. AC 1 の run で PDH が期待と違う動きをした場面は、すべて、その場面・版・出力を `evidence.md` に書き、macOS でも起きるかを確かめたか未確認かを添え、このチケットでは直さずに報告に起票の候補として挙げる。無ければ無いと書く。そうした場面で AC 1 の run が先へ進めなくなったら、そこで止めて人に戻す
    4. `docs/known-limits.md` の「確かめていないこと」の「実際の CLI にチケットを通したのは macOS だけ。Linux では `scripts/test-all.sh` が通ることだけを確かめた。」の行を、AC 2 で確かめた範囲に合わせて書き換える。(a)〜(d) がそろったときは「Linux で実際の CLI にチケットを通したのは、Docker の Ubuntu 24.04（arm64）で、Claude Code を PM にした既定の割り当て（実装は Codex、読み手は Claude）の1件だけ。Codex CLI を PM にした run、x86_64、ほかの distribution、コンテナでない Linux では通していない（GitHub issue 103）。」にする。(d) で Stop hook が止めた回が無かったときは、Linux の Stop hook が止める場面を確かめていないことをこの行に足して閉じる
    5. main との分かれ目から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `docs/known-limits.md` だけ
    6. `tickets/` の下を除いて閉じる版と同じ内容の版で、手元の macOS の `bash scripts/test-all.sh` と、AC 1 のコンテナに写した同じ版の `bash scripts/test-all.sh` が、どちらも終了値0で終わる
    
    ## 今回やらないこと
    
    - Linux で見つけた不具合の直し（起票の候補として報告します）
    - Codex CLI を PM にした run（known-limits に確かめていないこととして残します）
    - x86_64、ほかの distribution、コンテナでない Linux
    - PDH の更新（入れ替え）や既存の製品への導入を Linux の実際の CLI で通すこと（Linux の全体試験に任せます）
    
    ## 確かめられなかった前提
    
    - コンテナの中のログインが通ること（依頼者の操作が要ります）
    - 対話の `claude` が最初の画面（フォルダの信頼など）を越えて動くこと、root でない利用者で Claude の worker が動くこと
    - Claude Code の transcript に、Stop hook が止めた回がどう残るか（残らなければ画面の記録で確かめます）
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘のうち、承認の報告の中身・更新・既存の製品への導入・許せない失敗の側の検査は、Linux で変わるコードではないので AC に入れず、Linux の全体試験（AC 6）に任せました。bot は GitHub issue 216 で消したので範囲の外です。どれも今の版で正しく動かない場面と分かったものではないので、起票も known-limits への記入もしていません
    
    ## 費用の見込み（Claude と Codex の subscription の上限を使います）
    
    - PM: Claude Code の対話の会話を2つ（AC 2 の (c) で1回入り直す）。合わせて30〜90分の見込み
    - worker: Claude の読み手が3〜5回（AC の読み手1回、反例1回、差分1〜3回）、Codex の実装が1〜3回
    - 参考: macOS で同じ大きさの題材を通したときは、1件 1,385〜3,491 秒、読み手の費用は API の料金に直して 2.67〜6.84 ドルでした（GitHub の PR 98）
    
    ## 返し方
    
    - `Q1=1`（推奨）: この AC で進める。issue 103 の3つの場面と、Linux だけ違う切り離しの場面を1件の run で確かめられ、確かめた範囲だけを known-limits から消せます
    - `Q1=2`: AC 2 の (c)（会話をまたぐ worker）を外して進める。PM の会話が1つで済み、費用が少し減ります。Linux の worker の切り離しは全体試験の偽の CLI でしか確かめないまま残ります
    - `Q1=3`: Codex CLI を PM にした run も Linux で1件足す。known-limits の行を丸ごと消せますが、費用と所要がおよそ倍になります
    
    ほかの指示があれば自由に書いてください。返事のあと、ログインが済んでいれば `./ticket.sh start` から run を始めます。

## Q2 open | human | 2026-12-20T01:18:48Z#human-agreement@a9f537564cb2b8a61b42edfde53a4ac695934259 | # 操作の依頼: PDH を Linux で通す run のために、コンテナの中で Claude Code と Codex にログインする（GitHub issue 103）
    # 操作の依頼: PDH を Linux で通す run のために、コンテナの中で Claude Code と Codex にログインする（GitHub issue 103）
    
    ## 背景と理由
    
    PDH を Linux で実際の CLI に通す run（合意の依頼の AC 1）には、Docker のコンテナ `pdh103-run`（Ubuntu 24.04）の中の Claude Code と Codex CLI のログインが要ります。ログインの情報を Mac から写すことはしないので、コンテナの中で本人にログインしてもらう必要があります。ログインの情報はコンテナの中（利用者 dev のホーム）にだけ残り、repo・記録・issue には書きません。コンテナと image を消すかは、あとで依頼者が決めます。
    
    合意の依頼で別の AC を選んだ場合も、Claude Code と Codex の両方を使うので、この操作は同じです。
    
    ## 手順（Mac のターミナルで）
    
    1. `docker exec -it pdh103-run bash -l` でコンテナに入る。
    2. `claude auth login` を打つ。出た URL をブラウザで開いてサインインし、表示されたコードを端末の「Paste code here」に貼る。
    3. `codex login --device-auth` を打つ。出た URL（auth.openai.com/codex/device）をブラウザで開いてサインインし、端末に出た使い捨てのコードを入れる。
    4. 確かめる: `claude auth status` が `"loggedIn": true` を返し、`codex login status` が `Logged in` で始まる行を返す。
    5. `exit` でコンテナから出る。
    
    ## 返し方
    
    - `Q2=1`: 済んだ（4 の2つが見えた）。PM がコンテナの中で run を始めます（合意の返事のあと）
    - `Q2=2`: できなかった。どこで止まったかと表示を添えてください（トークンやコードは書かないでください）

## Q1 closed | human | 2026-12-20T01:30:06Z@2220fe7b73b93d5c133100ebc5a874a1d302a935 | # 合意の依頼: PDH を Linux で実際の CLI に通す（GitHub issue 103）
    依頼者が 2026-12-20 に会話で Q1470（記録 Q1）に「1」と答えた（この AC で進める。監督が中継した依頼者本人の答え）

## Q2 closed | human | 2026-12-20T01:30:06Z@1a3183053886cfea50009ecb284d9d5f251f987b | # 操作の依頼: PDH を Linux で通す run のために、コンテナの中で Claude Code と Codex にログインする（GitHub issue 103）
    依頼者が 2026-12-20 に会話で Q1471（記録 Q2）に「1」と答えた（コンテナの中でログインした。監督が claude auth status と codex login status で確かめた）

