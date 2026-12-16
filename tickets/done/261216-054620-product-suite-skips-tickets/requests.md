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

## Q2 open | human | 2026-12-16T06:22:52Z#question | pdh（GitHub issue 226）: INSTALL.md の git diff の例に --no-relative を足すか（AC 1 の変更）、今の AC のまま受け入れるかを選んでください（会話の Q1091）
    pdh（GitHub issue 226）: INSTALL.md に載せる `git diff` の例に `--no-relative` を足すか（AC 1 の変更）、今の AC のまま受け入れるかを選んでください（会話の Q1091）
    
    ## 何が起きたか
    
    候補 A（INSTALL.md に書く）の実装は済みました。差分の読み手は指摘なし、全体試験は通り、チケットの試験も通りました。ところが反例の読み手が、合意した AC 1 (3) の `git diff` の例が崩れる場面を1つ見つけました。PM も同じことを確かめました（git 2.50.1）。
    
    - Git の設定 `diff.relative=true` が効いている repo で、`scripts/test-all.sh` がサブディレクトリ（`scripts/` など）に `cd` してから例の `git diff --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'` を流す。この場合、`tickets/` の外への commit（例: `README.md`）を見落として何も出さない。`':/'` を付けても戻らない。
    - `--no-relative` を足した `git diff --no-relative --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'` なら、この設定でも `README.md` が出る。
    - `git status` の例は、この設定でも正しく動く。
    - `diff.relative=true` を使う人は少ない。製品の比較が見落としても、PDH の1行を付けた通常の回は PDH 自身の比較が同じ変更を拾う。製品の比較しか効かないのは、起動時に `tickets/` の外に commit していない変更がある回だけ。
    
    AC 1 (3) は例を文字どおりに合意しているので、PM は例を変えずに聞きます。
    
    ## 依頼者の言葉で決まっていること
    
    - Q1=1: 候補 A（INSTALL.md に書く）。AC 1〜5 と known-limits の1行で進める（12/16、依頼者の答え）。
    
    ## PM が足した選択肢
    
    - `Q2=1`（推奨）: AC 1 (3) の `git diff` の例を `git diff --no-relative --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'` に変え、INSTALL.md も同じにする。ほかの AC はそのまま。
      - 得: 製品の人が例を写したとき、Git の設定によらず「どのディレクトリで実行しても repo 全体から `tickets/` を除く」という INSTALL.md の文どおりに動く（Brief の、確かめていないのにできたと言わない）。変わるのは1語。
      - 失: `--no-relative` は git 2.28（2020 年）からの option。それより古い Git では例がエラーで止まる（黙って通りはしない）。変えた版で修正の差分の読み手と全体試験をもう1回ずつ回す（人の待ちは増えない）。
    - `Q2=2`: 今の AC のまま進める。反例は `accepted` とし、影響（`diff.relative=true` の repo で、サブディレクトリから流した製品の比較が `tickets/` の外の commit を見落とす）、回避（repo のルートで流すか `--no-relative` を足す）、再判断の条件（この設定の製品から報告が出たら例を直す）を記録する。
      - 得: すぐ完了承認に進める。
      - 失: INSTALL.md の「どのディレクトリで実行しても」は、この設定では成り立たないまま残る。
    
    ## 返し方
    
    `Q2=1` か `Q2=2` で返してください。1 なら AC 1 を書き直して再合意を記録し、例を直して読み手と全体試験を回してから完了承認を依頼します。2 なら反例の行を `accepted` にして完了承認を依頼します。

## Q2 closed | human | 2026-12-16T06:23:23Z@79bea3276ba5a6baf8662414e526c63109f214f6 | pdh（GitHub issue 226）: INSTALL.md の git diff の例に --no-relative を足すか（AC 1 の変更）、今の AC のまま受け入れるかを選んでください（会話の Q1091）
    Q2=1（会話の Q1091=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1 (3) と INSTALL.md の git diff の例に --no-relative を足す。監督の理由: INSTALL.md に「どのディレクトリで実行しても repo 全体から tickets/ を除く」と書く以上、その文が成り立たない設定を残さない。変わるのは1語で範囲は同じ。古い Git では黙って通らずエラーで止まるので、誤って通す方向ではない）

## Q3 open | human | 2026-12-16T06:39:28Z#approval | pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件の INSTALL.md の説明と known-limits の行を、候補版 2c4f9bab で閉じてよいか決めてください（会話の Q1092）
    pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件の INSTALL.md の説明と known-limits の行を、候補版 2c4f9bab で閉じてよいか決めてください（会話の Q1092）
    
    ## このチケットで達成したこと
    
    PDH を入れた製品の人（とその PM）が、`INSTALL.md` の全体試験の段落を読むと、全体試験のあいだも PDH が同じ作業ツリーの `tickets/<名前>/` を書き換えることを知ります。自分の `scripts/test-all.sh` で前後を比べている製品は、例のコマンドを写して `tickets/` を除けば、試験が通っても「作業ツリーが変わった」で全体試験が落ちること（1回 25〜50 分の損失）を避けられます。例は Git の `diff.relative` の設定によらず、どのディレクトリで流しても repo 全体から `tickets/` を除きます。PDH のコードは変えていません。
    
    - 確かめる方法: worktree（または閉じたあとの main）で `INSTALL.md` の「## 導入後の配置」の直前（30〜35 行）を開く。例の2つのコマンドが見えれば成功。再現の試験は、チケットの worktree で `claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外して `./pdh/scripts/test-ticket-local.sh` を回すと、`AC 2 PASS (include)` と `AC 2 PASS (exclude)` が出る。
    
    ## AC ごとに確かめたこと
    
    1. `INSTALL.md` の (1)〜(3)（再合意で `git diff` の例に `--no-relative` を足した形）: b94293e2 で 28〜35 行を開いた。今の文は残っている。35 行の例をそのまま使い捨ての repo のサブディレクトリから `diff.relative=true` と `false` で流すと、どちらも `tickets/` の外の commit だけを出した。
    2. 使い捨ての製品での再現: b94293e2 でチケットの試験が終了値0。`tickets/` を含めて比べる台本は終了値1で、`workers.json`・`requests.md`・`progress.md` を挙げた。例のとおり除く台本は終了値0。本体の途中に `request close` と `worker wait` が入ったことも確かめた。
    3. known-limits の行: b94293e2 で開いた。6欄の形で、合意の依頼に載せた文面と一致した（バッククォートを除いて比べた）。
    4. 変わるファイル: `git diff main...HEAD` で `tickets/` の外は `INSTALL.md`（+7）と `docs/known-limits.md`（+1）だけ。`scripts/`・`install.py`・`pdh/`・`skills/` は0件。
    5. 全体試験: `next` が起こした suite-2 が 6e9bc3a7 で exit 0（`test-all: all checks passed`）。そのあとはチケットの記録だけが変わった。
    
    読み手: 差分全体の読み手 review-2（d2c273f5）は指摘なし。修正の差分の読み手 review-3（6e9bc3a7）も指摘なし。反例の読み手 review-1 の場面（`diff.relative=true`）は rescope になった。再合意で直したあと、b94293e2 で試し直して ok。
    
    ## 合意と再合意
    
    - Q1=1: 候補 A（INSTALL.md に書く）。依頼者の答え。
    - Q2=1: `git diff` の例に `--no-relative` を足す。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。
    
    ## 未確認の条件と懸念
    
    - 試したのは macOS の git 2.50.1 だけ。`--no-relative` は git 2.28 からの option で、それより古い Git では例がエラーで止まる（黙って通りはしない）。Linux と Docker では回していない。
    - 機械の検査は、チケットの試験が初回合意の版で落ちるかを見ない。この試験が確かめるのは PDH の今の振る舞いと例のコマンドで、PDH のコードは変えていないので、直す前の版でも同じ結果になる。
    - 起票した issue は無い。
    
    ## 返し方
    
    候補版 `2c4f9bab8b87fe535598e06070a1ca094fd3db72` について:
    
    - `Q3=1`: この版で閉じてよい（下の known-limits の行の制約も受け入れる）。
    - `Q3=2`: 差し戻す（理由を添える）。理由に対応するステップへ戻る。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 全体試験のあいだも、PDH は同じ作業ツリーのチケットのディレクトリ（`tickets/<名前>/`）を書き換える。worker を起こすときと `worker wait` が `workers.json` を書き換え、`pdh.py request` と PM が記録を commit する。全体試験と読み手は同時に動く（12/16、GitHub issue 226） / 製品の `scripts/test-all.sh` が `tickets/` を含めて試験の前後を比べると、試験が全部通っても全体試験は失敗し、`next` はふつうの試験の失敗として返す。全体試験1回分の待ちと原因を調べる手間がかかる / 製品の比較から `tickets/` を除く（`INSTALL.md` の全体試験の段落の例）。PDH の1行を付けていれば製品に比較を書く必要は無い / `tickets/` を除けない製品か、`INSTALL.md` を読まずに同じ失敗をした製品の報告がもう1件出たら、導入・更新の note で知らせるか、全体試験を別の checkout で回すかを検討する / `scripts/pdh_worker.py` の `launch` と `wait`、`scripts/pdh_request.py`、`INSTALL.md` の全体試験の段落 / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `2c4f9bab8b87fe535598e06070a1ca094fd3db72`。初回合意の版 `af45e342b539088659a2c3da9191fc29dd498cb4`。再合意で改訂した版 `a9de41e56e3309a97173a29036374a25feb2bbd3`。
    - 全体試験を通した版（`suite-pass`）`6e9bc3a7dfbe98128ffb188f7a989342c6129ae9`。その版から候補版までに変わったファイルは `tickets/261216-054620-product-suite-skips-tickets/checklist.md`、`tickets/261216-054620-product-suite-skips-tickets/coverage-results.json`、`tickets/261216-054620-product-suite-skips-tickets/evidence.md`、`tickets/261216-054620-product-suite-skips-tickets/suite-pass`、`tickets/261216-054620-product-suite-skips-tickets/ticket.md`、`tickets/261216-054620-product-suite-skips-tickets/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-16T06:40:50Z@e8a610374bfd3b7796d3666d6d9017487ed9d6cd | pdh（GitHub issue 226）: 製品の全体試験が tickets/ を比べて落ちる件の INSTALL.md の説明と known-limits の行を、候補版 2c4f9bab で閉じてよいか決めてください（会話の Q1092）
    Q3=1（会話の Q1092=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 2c4f9bab で閉じる。known-limits の 226 の行も受け入れる。監督の理由: AC 1〜5 とも候補版で確かめられ、読み手の指摘も残っていない。直し方は依頼者が Q1090 で選んだもの）

