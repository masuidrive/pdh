## Q1 open | human | 2026-12-16T05:52:10Z#human-agreement | pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件の直し方（INSTALL.md に書く／workers.json を外へ移す）を選び、AC に合意してください（会話の Q1090）
    pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件を、INSTALL.md に書いて直すか、workers.json を作業ツリーの外へ移して直すかを選び、AC に合意してください（会話の Q1090）
    
    ## 何が起きているか
    
    PDH を入れた製品で、製品の `scripts/test-all.sh` が試験の前後で作業ツリー全体（`tickets/` を含む）を比べていると、全体試験の最中に PDH がチケットのディレクトリを書き換えるので、試験が全部通っても全体試験は「作業ツリーが変わった」で失敗します。1回の損失は全体試験1回分（その製品では 25〜50 分）と、原因を調べる手間です。データは失いません。
    
    今の main（be2a1be1）でも起きることを、使い捨ての repo で確かめました。チケットの worktree で、前後を比べる `scripts/test-all.sh` の本体の途中に次を打ちました。
    
    - `pdh.py request close` を打つと、`requests.md`・`progress.md` の commit で失敗した。
    - `pdh.py worker wait` を打つと、`workers.json` の変更で失敗した。
    - 比べる範囲から `tickets/` を除いた `scripts/test-all.sh` は、同じ2つを打っても通った。
    
    PDH 自身の比較（PDH の1行を付けた全体試験）は、もとから `tickets/` を除いているので失敗しません。
    
    ## 依頼者の言葉で決まっていること
    
    - 「バグチケは全部進めて」（依頼者の言葉。監督が渡した）。
    - issue の直し方の候補は2つで、どちらにするかは決まっていない（issue 本文。監督が書いたもので依頼者の言葉ではない）: `workers.json` を作業ツリーの外に置く／`INSTALL.md` に「製品の検査では `tickets/` を比べない」と書く。
    
    ## PM が調べて足したこと: 候補ごとの得失
    
    **候補 A: `INSTALL.md` に書く（推奨）**
    
    - 得: issue の2つの場面（`request close` と `worker wait`）と、PM が読み手の結果を commit する場面を、まとめて避けられる（上の3つ目の確認）。
    - 得: PDH の記録と検査は何も変わらない。変えるのは文書2つだけで、元に戻すのもやさしい。
    - 得: AGENTS.md の「PDH の記録と検査に要る確かめは PDH のコードで持ち、製品のファイルに頼らない」に合う。PDH の比較は PDH のコードがもう持っている。製品自身の比較は製品の試験の中身で、製品にしか直せない。
    - 失: 製品の人が読んで直すまで直らない。すでに PDH を入れた製品には、更新しても案内（note）は出ない。1回落ちてから気づくことがある。これは known-limits の行（下の AC 3）に書き、同じ報告がもう1件出たら導入・更新の note で知らせる形などを検討する。
    
    **候補 B: `workers.json` を作業ツリーの外へ移す**
    
    - 得: PDH のコードで直すので、製品の人は何もしなくてよい。`worker wait` の場面は消える。
    - 失: issue を直しきらない。`request close` の commit と PM の記録の commit は残るので、issue の製品は全体試験のたびにまだ落ちうる。
    - 失: `workers.json` は今、チケットの記録として commit されている（`scripts/pdh.py` の記録の一覧）。`ready` と `status` は「今の版を読んだ差分の読み手を `next` で起こした記録」をこのファイルで数える。作業ツリーの外（`.git/worktrees/<名前>/`）は commit されないので、別の clone、作り直した worktree、GitHub bot の runner では記録が消える。そのとき `ready` を止めるか検査を弱めるかを決め直すことになり、Brief の「agent や bot が替わっても同じ意図で続く」に反する。閉じたチケットの記録の読み方も変わる。
    - 規則の変更は要らない（AGENTS.md が数える読み手の記録は `progress.md` と `evidence.md` の行）。ただし直すのは `scripts/pdh_worker.py`・`scripts/pdh_status.py`・`scripts/pdh.py`・`scripts/README.md` と試験で、保守するコードが増える。
    
    参考に検討して勧めない案（候補 C）: 全体試験を専用の checkout で回せば、製品に頼らずに全部の場面を避けられます。ただし、その checkout には Git が無視するファイル（依存物、生成物、`.env`）が無いので、多くの製品で全体試験が回らなくなります。issue の範囲も超えます。
    
    ## AC（候補 A のとき。`scope.md` の全文）
    
    1. `INSTALL.md` の全体試験の段落（PDH の1行を付けたときに PDH が試験の前と後の作業ツリーを比べることを説明する段落）に、次の3つが書いてある。(1) 全体試験のあいだも、PDH は同じ作業ツリーのチケットのディレクトリ（`tickets/<名前>/`）を書き換える。worker を起こすときと、終わった worker の状態を `worker wait` が受け取るときに `workers.json` を書き換え、`pdh.py request` が `requests.md` と `progress.md` を commit し、PM が読み手の結果を `evidence.md`・`progress.md` に書いて commit する。(2) 製品の `scripts/test-all.sh` が PDH の比較とは別に自分で試験の前後を比べるときは、作業ツリーの変更と試験のあいだの commit のどちらでも `tickets/` を比べない。(3) 比べ方の例として、どのディレクトリで実行しても repo 全体から `tickets/` を除く `git status --porcelain --untracked-files=all -- ':/' ':(top,exclude)tickets'` と、試験を始めたときの HEAD からの `git diff --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'`。PDH の1行を付ければ製品に比較を書く必要が無いという今の文は残す
    2. 使い捨ての製品の repo（閉じる版の配布元を `install.py` で入れ、チケットを `./ticket.sh start` した worktree）で、PDH の1行のあとに本体の前後を自分で比べる `scripts/test-all.sh` を置き、試験の前に `pdh.py request open` で依頼を1つ開き、偽の `claude` で読み手を `pdh.py worker start` で起こしてその偽の CLI が終わるまで待ってから、本体の途中で `pdh.py request close` と `pdh.py worker wait` を実行する。AC 1 の例のコマンドで `tickets/` を除いて比べる `scripts/test-all.sh` は終了値0で終わる。`tickets/` を含めて比べる `scripts/test-all.sh` は、変わったファイル（`workers.json`、`requests.md`・`progress.md`）を挙げて0以外で終わる。これをチケットの試験で、本物の `claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    3. `docs/known-limits.md` の「受け入れた制約」に、全体試験のあいだに PDH が同じ作業ツリーの `tickets/` を書き換えるので、`tickets/` を含めて前後を比べる製品の全体試験は試験が通っても失敗する、という行を既存の行と同じ形（何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り）で1行足す。文面は合意の依頼に載せたものにする
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `INSTALL.md` と `docs/known-limits.md` の中に収まる。`scripts/`・`install.py`・`pdh/`（この repo に入れた写し）は変わらず、`workers.json` の置き場所と commit のしかたも変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    AC 3 で足す known-limits の行（受け入れてもらう制約）:
    
    `- 全体試験のあいだも、PDH は同じ作業ツリーのチケットのディレクトリ（tickets/<名前>/）を書き換える。worker を起こすときと worker wait が workers.json を書き換え、pdh.py request と PM が記録を commit する。全体試験と読み手は同時に動く（12/16、GitHub issue 226） / 製品の scripts/test-all.sh が tickets/ を含めて試験の前後を比べると、試験が全部通っても全体試験は失敗し、next はふつうの試験の失敗として返す。全体試験1回分の待ちと原因を調べる手間がかかる / 製品の比較から tickets/ を除く（INSTALL.md の全体試験の段落の例）。PDH の1行を付けていれば製品に比較を書く必要は無い / tickets/ を除けない製品か、INSTALL.md を読まずに同じ失敗をした製品の報告がもう1件出たら、導入・更新の note で知らせるか、全体試験を別の checkout で回すかを検討する / scripts/pdh_worker.py の launch と wait、scripts/pdh_request.py、INSTALL.md の全体試験の段落 / 見張り: 試験なし`
    
    ## 今回やらないこと
    
    - PDH の記録の置き場所と、全体試験の動かし方は変えない（候補 A のとき）。
    - 全体試験が `tickets/` の比較で落ちたときに `next` が原因を示す仕組みと、導入・更新の note は足さない。どちらも上の known-limits の行の再判断条件で扱う。
    - issue が報告している製品の repo は読まず、触らない。
    
    ## 確かめられなかった前提
    
    - 無し。例の2つのコマンドは、使い捨ての repo のサブディレクトリから流して、repo 全体から `tickets/` の下だけを除くことを確かめた。
    - 補足: 偽の `claude` だけで確かめる。`workers.json` と `requests.md` を書くコードは engine によらない。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘の処置（`progress.md` の `ac-read` の行）: 更新しても案内が出ないこと、落ちても `next` がふつうの失敗として返すことは、今の版で思いどおりに動かない制約なので、AC 3 の known-limits の行に入れた。起票はしていない。Codex の読み手と bot は扱わない（書くコードが engine によらないため）。
    - `next --alternatives` は回さない。DB のスキーマも外部が使う API・CLI の契約も変えないため。
    
    ## 返し方
    
    - `Q1=1`（推奨）: 候補 A。AC 1〜5 で進め、AC 3 の known-limits の行を受け入れる。理由: issue の場面を全部避けられ、PDH の記録と検査を保ったまま、bot や別の clone でも同じ記録で続けられる（Brief の完成時の結果）。
    - `Q1=2`: 候補 B。`workers.json` を作業ツリーの外へ移す AC に書き直して、もう一度合意を求める。`request close` と PM の記録の commit で落ちる場面は残る。
    - `Q1=3`: AC か known-limits の行の文面を直す（直す所を書いて返す）。
    - 自由な返答も受け付けます。返事を受けたら合意を記録し、`./ticket.sh start` から実装に進みます。

## Q1 closed | human | 2026-12-16T06:11:21Z@adfccba4d277f31e0acfb55c4f864316be2e87eb | pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件の直し方（INSTALL.md に書く／workers.json を外へ移す）を選び、AC に合意してください（会話の Q1090）
    Q1=1（会話の Q1090=1。12/16、依頼者の答え。監督が候補 A・B と両方やる案を得失とともに依頼者に聞き、依頼者が A を選んだ。監督の Claude を通して受け取った。候補 A: INSTALL.md に書く。AC 1〜5 と AC 3 の known-limits の行で進める）

