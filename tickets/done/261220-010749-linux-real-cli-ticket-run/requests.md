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

## Q3 open | human | 2026-12-20T02:13:34Z#approval@f54ea24eac888495aad771bd94e971cd603a10c2 | # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    
    ## このチケットで達成したこと
    
    PDH を Linux で使う人が、`docs/known-limits.md` を読んで、Linux で実際の CLI にチケットを通した実績の範囲を知れるようになりました。対象は Docker の Ubuntu 24.04（arm64、root でない利用者）で、Claude Code 2.1.353 を PM にし、既定の割り当て（実装は codex-cli 0.179.0、読み手は Claude）で動かしました。製品の依頼者の役は、このチケットの PM（私）が会話に打って務めました。本人が判断した run ではありません。
    
    変わったファイルは `docs/known-limits.md` の1行だけです。「確かめていないこと」の1行目を次の文にしました。
    
    - 前: 実際の CLI にチケットを通したのは macOS だけ。Linux では `scripts/test-all.sh` が通ることだけを確かめた。
    - 後: Linux で実際の CLI にチケットを通したのは、Docker の Ubuntu 24.04（arm64）で、Claude Code を PM にした既定の割り当て（実装は Codex、読み手は Claude）の1件だけ。Codex CLI を PM にした run、x86_64、ほかの distribution、コンテナでない Linux では通していない（GitHub issue 103）。
    
    ## AC ごとの確かめ（記録はどれも `evidence.md` の行と `tests/linux-run/`）
    
    1. 起票から close まで通る: 使い捨ての製品（メモの CLI）に、このチケットの start 時点の main（c4c6f0a0）の PDH を入れました。対話の claude に「count サブコマンドを足して」と頼み、合意・差し戻し・承認に答えると、製品の `./ticket.sh close` が製品の main に squash の commit を作りました（01:31〜01:39、約8分）。
    2. 4つの観察:
       - (a) worker の起動: AC の読み手・反例・差分の読み手は claude、実装は codex で起き、6つとも DONE を返しました。
       - (b) wait の状態の判定: 実装の worker（implement-2）の実行中に打った `worker wait` が RUNNING（終了値75）を返しました。終わったあとの wait は DONE（終了値0）を返しました。
       - (c) 会話をまたぐ worker: implement-2 の実行中に PM の会話を /exit で終えても、worker は別の session で動き続けました。新しい会話で「続きをお願い」と打つと、PM は status から同じ worker を受け取り、新しい worker を起こさずに先へ進みました。
       - (d) Stop hook: 人の番（依頼が開いている）の4回は止めず、会話は入力待ちで止まりました。PM の番に「いまの状況を教えて」と打つと、1回目で返答の終わりを止め、PM は同じ会話で作業を続けました。
    3. 期待と違う動き: 2つありました。下の「承認の前に知っておいてほしいこと」に書きます。どちらも run を止めず、このチケットでは直していません。
    4. known-limits の1行: 上の文に置き換えました。AC 4 の「(a)〜(d) がそろったとき」の文と1字も違いません。
    5. 差分の範囲: `git diff main...HEAD` の `tickets/` の外は `docs/known-limits.md` だけです。
    6. 全体試験: 手元の macOS（全体試験の版 b9e6e8f9）と、コンテナに写した同じ内容の版（692078e1）の両方で、`bash scripts/test-all.sh` が終了値0で終わりました。
    
    確かめた版: AC 1〜3 は製品の run（PDH c4c6f0a0。この候補版とは `docs/known-limits.md` と `tickets/` の下だけが違う）、AC 4〜6 は候補版と `tickets/` の外が同じ版です。
    
    ## 承認の前に知っておいてほしいこと
    
    - **Stop hook が止めた1回は、1件目のチケットの中ではありません。** 1件目（count）では、PM は返事のたびに止まらずに次の人の番まで進みました。PM の番で入力を待つ時点が無く、「いまの状況を教えて」を打てませんでした。読み手の指摘を受け、1件目を閉じた約18分あとに、同じコンテナ・同じ製品・同じ PM の会話で2件目のチケットを進めてもらい、途中で割り込んで PM の番を作って試しました。PM が1件目の作業中に起票した list のバグのチケットです。2件目は合意の依頼で止めたままで、close まで通していません。known-limits の「1件だけ」は1件目だけを数えています。
    - **期待と違う動き（起票の候補。起票はしていません）**
      1. Ubuntu 24.04 の標準の Python 3.12.3 では、`pdh.py request close <番号> --ticket-dir <DIR> <本文>` が「unrecognized arguments」で終わります（終了値2）。同じ形は、手元の macOS の Python 3.14.2 と、Docker の python:3.12.12・3.13.18 では通ります。OS ではなく Python の版による違いです。PDH は Python 3.11 以降を求めています。
         - この run では、PM が同じコマンドの続きで初回合意を書いて start し、そのあと worktree で close を打ち直しました。そのため、依頼を閉じる前に初回合意の commit ができました。
         - macOS で古い Python を使った場合は確かめていません。
      2. PDH を入れた製品で最初のチケットを閉じると、製品の main に `?? tickets/done/<名前>/tmp/` が残ります。`install.py` が `.gitignore` に足すのは `/tickets/*/tmp/` だけだからです。
         - `ticket.sh` は、worktree からの close で元の checkout に変更があると「Main repo has uncommitted changes」で止まります。そのため、次のチケットの close は止まる見込みです。実際に止まるかは打っていないので未確認です。
         - macOS の git でも同じ扱いになることは確かめました（OS によらない）。
    - コンテナの PID 1 が終わった子を回収しないので、defunct の process が溜まりました。PDH は `/proc` の stat で見分けていて、worker の状態の判定は正しく出ました。
    - Docker の資源（消していません。後始末は依頼者が決めます）:
      - image: `pdh103-ubuntu:local`
      - 動いているコンテナ: `pdh103-run`（ログインの情報が中に残っています）
      - 止まったコンテナ: `pdh103-argparse-py3.12` と `pdh103-argparse-py3.13`
    
    ## 利用者が確かめる方法
    
    - known-limits: 候補版の `docs/known-limits.md` の「## 確かめていないこと」の1行目を読みます。上の「後」の文なら成功です。
    - run の記録: チケットの `tests/linux-run/` を読みます。
      - `pm-transcript-hooks.txt`: Stop hook の5回と、利用者の入力
      - `workers.json`: 6つの worker
      - `exit-check.txt` と `watch-impl2.txt`: 会話を終えたあとの worker と RUNNING
      - `test-all-linux-692078e1.txt`: Linux の全体試験
    - コンテナで見る場合は、`docker exec -it pdh103-run bash -l` を打って `cd ~/memo-103 && git log --oneline | head` を見ます。先頭近くに count の squash の commit があれば成功です。
    
    ## 返し方（候補版は下の「機械で確かめたこと」にある版）
    
    - `Q3=1`（推奨）: この版を閉じてよい。issue 103 の3つの場面（worker の起動、Stop hook、`worker wait` の状態の判定）を Linux の実際の CLI で確かめ、確かめた範囲だけを known-limits に書いたからです。下の known-limits の行も受け入れたことになります。main に取り込みますが、push はしません。
    - `Q3=2`: 差し戻す。直したい点を添えてください。例: Stop hook の試しを1件目の中でやり直す、known-limits の文を変える。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - Linux で実際の CLI にチケットを通したのは、Docker の Ubuntu 24.04（arm64）で、Claude Code を PM にした既定の割り当て（実装は Codex、読み手は Claude）の1件だけ。Codex CLI を PM にした run、x86_64、ほかの distribution、コンテナでない Linux では通していない（GitHub issue 103）。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `f54ea24eac888495aad771bd94e971cd603a10c2`。初回合意の版 `6aee8f70ab034529a0fc923448f43ba0fc1f94af`。
    - 全体試験を通した版（`suite-pass`）`b9e6e8f9f61cf95d572253dc9fc664d232c177a9`。その版から候補版までに変わったファイルは `tickets/261220-010749-linux-real-cli-ticket-run/evidence.md`、`tickets/261220-010749-linux-real-cli-ticket-run/progress.md`、`tickets/261220-010749-linux-real-cli-ticket-run/suite-pass`、`tickets/261220-010749-linux-real-cli-ticket-run/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査と完了承認の照合を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 cancelled | human | 2026-12-20T02:14:30Z | # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    会話の問いの番号の決まり（12/20 依頼者の指示）に合わせ、本文に会話の番号 Q1472 を書いて記録 Q4 で聞き直す。会話の Q1472 は記録 Q4 に当たる。中身は変えない

## Q4 open | human | 2026-12-20T02:14:36Z#approval@c5505305dc595f64909ad14e901a667531a8c906 | # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    
    ## このチケットで達成したこと
    
    PDH を Linux で使う人が、`docs/known-limits.md` を読んで、Linux で実際の CLI にチケットを通した実績の範囲を知れるようになりました。対象は Docker の Ubuntu 24.04（arm64、root でない利用者）で、Claude Code 2.1.353 を PM にし、既定の割り当て（実装は codex-cli 0.179.0、読み手は Claude）で動かしました。製品の依頼者の役は、このチケットの PM（私）が会話に打って務めました。本人が判断した run ではありません。
    
    変わったファイルは `docs/known-limits.md` の1行だけです。「確かめていないこと」の1行目を次の文にしました。
    
    - 前: 実際の CLI にチケットを通したのは macOS だけ。Linux では `scripts/test-all.sh` が通ることだけを確かめた。
    - 後: Linux で実際の CLI にチケットを通したのは、Docker の Ubuntu 24.04（arm64）で、Claude Code を PM にした既定の割り当て（実装は Codex、読み手は Claude）の1件だけ。Codex CLI を PM にした run、x86_64、ほかの distribution、コンテナでない Linux では通していない（GitHub issue 103）。
    
    ## AC ごとの確かめ（記録はどれも `evidence.md` の行と `tests/linux-run/`）
    
    1. 起票から close まで通る: 使い捨ての製品（メモの CLI）に、このチケットの start 時点の main（c4c6f0a0）の PDH を入れました。対話の claude に「count サブコマンドを足して」と頼み、合意・差し戻し・承認に答えると、製品の `./ticket.sh close` が製品の main に squash の commit を作りました（01:31〜01:39、約8分）。
    2. 4つの観察:
       - (a) worker の起動: AC の読み手・反例・差分の読み手は claude、実装は codex で起き、6つとも DONE を返しました。
       - (b) wait の状態の判定: 実装の worker（implement-2）の実行中に打った `worker wait` が RUNNING（終了値75）を返しました。終わったあとの wait は DONE（終了値0）を返しました。
       - (c) 会話をまたぐ worker: implement-2 の実行中に PM の会話を /exit で終えても、worker は別の session で動き続けました。新しい会話で「続きをお願い」と打つと、PM は status から同じ worker を受け取り、新しい worker を起こさずに先へ進みました。
       - (d) Stop hook: 人の番（依頼が開いている）の4回は止めず、会話は入力待ちで止まりました。PM の番に「いまの状況を教えて」と打つと、1回目で返答の終わりを止め、PM は同じ会話で作業を続けました。
    3. 期待と違う動き: 2つありました。下の「承認の前に知っておいてほしいこと」に書きます。どちらも run を止めず、このチケットでは直していません。
    4. known-limits の1行: 上の文に置き換えました。AC 4 の「(a)〜(d) がそろったとき」の文と1字も違いません。
    5. 差分の範囲: `git diff main...HEAD` の `tickets/` の外は `docs/known-limits.md` だけです。
    6. 全体試験: 手元の macOS（全体試験の版 b9e6e8f9）と、コンテナに写した同じ内容の版（692078e1）の両方で、`bash scripts/test-all.sh` が終了値0で終わりました。
    
    確かめた版: AC 1〜3 は製品の run（PDH c4c6f0a0。この候補版とは `docs/known-limits.md` と `tickets/` の下だけが違う）、AC 4〜6 は候補版と `tickets/` の外が同じ版です。
    
    ## 承認の前に知っておいてほしいこと
    
    - **Stop hook が止めた1回は、1件目のチケットの中ではありません。** 1件目（count）では、PM は返事のたびに止まらずに次の人の番まで進みました。PM の番で入力を待つ時点が無く、「いまの状況を教えて」を打てませんでした。読み手の指摘を受け、1件目を閉じた約18分あとに、同じコンテナ・同じ製品・同じ PM の会話で2件目のチケットを進めてもらい、途中で割り込んで PM の番を作って試しました。PM が1件目の作業中に起票した list のバグのチケットです。2件目は合意の依頼で止めたままで、close まで通していません。known-limits の「1件だけ」は1件目だけを数えています。
    - **期待と違う動き（起票の候補。起票はしていません）**
      1. Ubuntu 24.04 の標準の Python 3.12.3 では、`pdh.py request close <番号> --ticket-dir <DIR> <本文>` が「unrecognized arguments」で終わります（終了値2）。同じ形は、手元の macOS の Python 3.14.2 と、Docker の python:3.12.12・3.13.18 では通ります。OS ではなく Python の版による違いです。PDH は Python 3.11 以降を求めています。
         - この run では、PM が同じコマンドの続きで初回合意を書いて start し、そのあと worktree で close を打ち直しました。そのため、依頼を閉じる前に初回合意の commit ができました。
         - macOS で古い Python を使った場合は確かめていません。
      2. PDH を入れた製品で最初のチケットを閉じると、製品の main に `?? tickets/done/<名前>/tmp/` が残ります。`install.py` が `.gitignore` に足すのは `/tickets/*/tmp/` だけだからです。
         - `ticket.sh` は、worktree からの close で元の checkout に変更があると「Main repo has uncommitted changes」で止まります。そのため、次のチケットの close は止まる見込みです。実際に止まるかは打っていないので未確認です。
         - macOS の git でも同じ扱いになることは確かめました（OS によらない）。
    - コンテナの PID 1 が終わった子を回収しないので、defunct の process が溜まりました。PDH は `/proc` の stat で見分けていて、worker の状態の判定は正しく出ました。
    - Docker の資源（消していません。後始末は依頼者が決めます）:
      - image: `pdh103-ubuntu:local`
      - 動いているコンテナ: `pdh103-run`（ログインの情報が中に残っています）
      - 止まったコンテナ: `pdh103-argparse-py3.12` と `pdh103-argparse-py3.13`
    
    ## 利用者が確かめる方法
    
    - known-limits: 候補版の `docs/known-limits.md` の「## 確かめていないこと」の1行目を読みます。上の「後」の文なら成功です。
    - run の記録: チケットの `tests/linux-run/` を読みます。
      - `pm-transcript-hooks.txt`: Stop hook の5回と、利用者の入力
      - `workers.json`: 6つの worker
      - `exit-check.txt` と `watch-impl2.txt`: 会話を終えたあとの worker と RUNNING
      - `test-all-linux-692078e1.txt`: Linux の全体試験
    - コンテナで見る場合は、`docker exec -it pdh103-run bash -l` を打って `cd ~/memo-103 && git log --oneline | head` を見ます。先頭近くに count の squash の commit があれば成功です。
    
    ## 返し方（候補版は下の「機械で確かめたこと」にある版）
    
    - `Q1472=1`（推奨）: この版を閉じてよい。issue 103 の3つの場面（worker の起動、Stop hook、`worker wait` の状態の判定）を Linux の実際の CLI で確かめ、確かめた範囲だけを known-limits に書いたからです。下の known-limits の行も受け入れたことになります。main に取り込みますが、push はしません。
    - `Q1472=2`: 差し戻す。直したい点を添えてください。例: Stop hook の試しを1件目の中でやり直す、known-limits の文を変える。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - Linux で実際の CLI にチケットを通したのは、Docker の Ubuntu 24.04（arm64）で、Claude Code を PM にした既定の割り当て（実装は Codex、読み手は Claude）の1件だけ。Codex CLI を PM にした run、x86_64、ほかの distribution、コンテナでない Linux では通していない（GitHub issue 103）。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `c5505305dc595f64909ad14e901a667531a8c906`。初回合意の版 `6aee8f70ab034529a0fc923448f43ba0fc1f94af`。
    - 全体試験を通した版（`suite-pass`）`b9e6e8f9f61cf95d572253dc9fc664d232c177a9`。その版から候補版までに変わったファイルは `tickets/261220-010749-linux-real-cli-ticket-run/evidence.md`、`tickets/261220-010749-linux-real-cli-ticket-run/progress.md`、`tickets/261220-010749-linux-real-cli-ticket-run/requests.md`、`tickets/261220-010749-linux-real-cli-ticket-run/suite-pass`、`tickets/261220-010749-linux-real-cli-ticket-run/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査と完了承認の照合を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-20T02:26:41Z@5f518969b0590e0438a04cf459045201a513b690 | # 完了の承認: PDH を Linux で実際の CLI に通した結果を known-limits に反映した版を閉じてよいか（GitHub issue 103）
    依頼者が 2026-12-20 に会話で Q1472（記録 Q4）に「1」と答えた（候補版 c5505305 を閉じてよい。監督が中継した依頼者本人の答え）

