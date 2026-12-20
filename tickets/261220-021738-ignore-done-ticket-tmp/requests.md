## Q1 open | human | 2026-12-20T02:24:31Z#human-agreement@7e8ac3f673af5e658eed0c369ebbff170d2e3707 | pdh（GitHub issue 263）: PDH を入れた製品でチケットを閉じると残る tickets/done/<チケット>/tmp/ を、どの広さで直すか決めてください（会話の問いの番号は Q1510。AC を聞いた版 07be3ac1b7a85facc4714af07eea08ea7938db27）
    pdh（GitHub issue 263）: PDH を入れた製品でチケットを閉じると残る tickets/done/<チケット>/tmp/ を、どの広さで直すか決めてください（会話の問いの番号は Q1510。AC を聞いた版 07be3ac1b7a85facc4714af07eea08ea7938db27）
    
    ## 何が起きているか
    
    PDH を `install.py` で入れた製品でチケットを閉じると、ベースのブランチの作業ツリーに、git が追っていない `tickets/done/<チケット>/tmp/` が残ります。12/20 に手元の macOS の使い捨ての製品で再現しました（main c01eb7e7 の `install.py`）。
    
    - 1枚目の close のあと `?? tickets/done/<1枚目>/tmp/` が残り、2枚目の close が「Main repo has uncommitted changes」で止まった（issue で「見込み」と書いた所を確かめた）。`worktree_mode: false` の製品でも同じく残った。
    - 同じ原因で、cancel は読み手の出力（`tmp/workers/` の下）を cancel の commit に入れてしまう（issue に書いていなかった場面）。
    
    根本の原因: `install.py` が製品の `.gitignore` に足すのは `/tickets/*/tmp/` だけで、`tickets/done/<名前>/tmp/` に当たりません。PDH は合意の前（start の前）に読み手をベースのブランチの作業ツリーで起こし、出力を `tickets/<名前>/tmp/workers/` に置きます。close と cancel はディレクトリごと `tickets/done/` へ動かすので、`tmp/` も一緒に移り、そこでは無視されません。`ticket.sh init` が作る `tickets/.gitignore` は `done/*/tmp/` を持ちますが、PDH の導入は `init` を呼びません。同じ原因の開いている issue と known-limits の行はありません。
    
    ## 依頼者がすでに決めた向き（出典つき）
    
    - 「バグチケは全部進めて」（監督が中継）。
    - 同じ原因の場面は合意の問いの広い案に並べ、広さは依頼者が選ぶ（会話の Q1464=1）。
    - `ticket.sh` は上流の写しで改変しない（AGENTS.md）。
    
    ## 案（PM の推奨は 1）
    
    Q1510=1 (推奨) `install.py` が `tickets/done/<名前>/tmp/` も `.gitignore` で無視させる（下の AC 1〜6 で作る）。
    - 起きること: 新しく入れた製品では close も cancel も `tmp/` を残さず、commit にも入れません。すでに入れた製品も、pdh-update で1行足され、残っていた `tmp/` は消さずに無視されて、次の close が止まらなくなります。
    - 推す理由: Brief の「製品の開発手順を保ったまま PDH を入れ、入れ替えられる」を、close が止まる場面と cancel が読み手の出力を commit する場面の両方で取り戻します。過去の cancel で commit された `tmp/` は close を止めず、製品の repo の中に残るだけです。
    - 変更コスト: `install.py` の `.gitignore` に足す行と調べるパスを1組増やすだけ。製品の `.gitignore` に1行増えます（戻すときはその行を消す）。
    
    Q1510=2 1 に加えて、更新のとき、過去の cancel で commit された `tickets/done/*/tmp/` の下のファイルがあれば、`install.py` が `note` の行で知らせる（消さない。git から外す手順を示す）。
    - 起きること: 過去に PDH のチケットを cancel した製品の利用者が、読み手の出力が履歴に入っていることに更新のときに気づけます。
    - 変更コスト: 更新のたびに追跡中のファイルを調べるコードと試験を、これからも保守します。履歴に入ったものは、外しても過去の commit には残ります。
    
    Q1510=3 2 の代わりに、更新が過去に commit された `tmp/` の下のファイルを git から外す（作業ツリーのファイルは残す）。
    - 起きること: 更新の差分に、製品の追跡しているファイルを外す変更が入ります。利用者が選んでいない製品のファイルの変更なので、PM は推しません。
    - 変更コスト: 2 と同じ保守に加え、外したあとに戻すには利用者がもう一度 add する必要があります。
    
    ## AC（Q1510=1 のとき。tickets/261220-021738-ignore-done-ticket-tmp/scope.md の全文）
    
    1. 直した版の `install.py` で新しく入れた macOS の使い捨ての製品で、`git check-ignore --no-index` が `tickets/<名前>/tmp/<ファイル>` と `tickets/done/<名前>/tmp/<ファイル>` の両方を無視すると答える。直す前の main c01eb7e75568e41ea50c168018b35de02a8304c6 で入れた製品は後者を無視しない
    2. 同じく直した版で入れた使い捨ての製品で（`.ticket-config.yaml` の `pre_close_command` だけを `true` に替える。PDH の検査は close で動かす前に走り、`tmp/` の移る先を変えないため）、start の前に元の checkout の `tickets/<名前>/tmp/workers/` に読み手の出力の代わりのファイルを置いた1枚目のチケットを worktree から `./ticket.sh close` すると、元の checkout の `git status --porcelain` が空になり、同じ形の2枚目のチケット（1枚目の close のあとに起票し、そのチケットのディレクトリだけを名前を挙げて commit する。`git add -A` は使わない）の close も「Main repo has uncommitted changes」で止まらずに閉じる。`worktree_mode: false` に替えた製品でも、1枚目の close のあとの `git status --porcelain` が空になる。直す前の main c01eb7e75568e41ea50c168018b35de02a8304c6 では、1枚目のあとに `?? tickets/done/<名前>/tmp/` が残り、2枚目の close が止まる
    3. 同じく直した版で入れた使い捨ての製品で、元の checkout の `tickets/<名前>/tmp/workers/` にファイルを置いたチケットを worktree から `./ticket.sh cancel` すると（`worktree_mode: false` に替えた製品で、そのチケットのブランチから cancel したときも同じ）、cancel の commit に `tickets/done/<...>-CANCELED-<...>/tmp/` の下のファイルが入らず、元の checkout の `git status --porcelain` が空になる。直す前の main c01eb7e75568e41ea50c168018b35de02a8304c6 では、そのファイルが cancel の commit に入る
    4. 直す前の main c01eb7e75568e41ea50c168018b35de02a8304c6 の `install.py` で入れ、`pre_close_command` を `true` に替えて1枚目のチケットを閉じ、`pre_close_command` を元に戻して commit した使い捨ての製品（`?? tickets/done/<名前>/tmp/` が残っている）を、直した版の `install.py` で更新すると、`.gitignore` に `tickets/done/<名前>/tmp/` を無視する行が足され、製品がもともと持っていた `.gitignore` の行は残り、更新を commit したあと `git status --porcelain` が空になる（残っていたディレクトリは消さず、無視される）。続けて同じ版で `install.py --check` を打つと `PDH already up to date` を返す。そのあと、`pre_close_command` を `true` に替えて2枚目のチケットを AC 2 と同じ形で閉じると、「Main repo has uncommitted changes」で止まらずに閉じる
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`install.py`、`tests/` の下のファイル、`docs/known-limits.md`（このチケットで受け入れる制約の行を足すときだけ）に収まる。`integration/ticket.sh`・この repo に入れた写しの `pdh/`・`scripts/`・`checks/`・`skills/` は変わらない
    6. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    Q1510=2 なら、AC に「過去の cancel で `tmp/` の下のファイルを commit した製品を直した版で更新すると、`install.py` がそのパスと git から外す手順を `note` の行に出し、ファイルは変えない」を足します。Q1510=3 なら、その AC を「更新の差分がそのファイルを git から外し、作業ツリーには残す」に替えます。
    
    ## PM が解釈して決めたこと
    
    - 誰が何をできるようになるか: PDH を自分の製品に入れた人（新しく入れる人と更新する人）が、チケットを閉じたあと手で片付けずに次のチケットを閉じられ、cancel で読み手の出力が製品の履歴に入らなくなる（AC の読み手の答えと同じ）。
    - AC 2〜4 は PDH の検査（`pre_close_command`）を `true` に替えて試します。検査は `tmp/` を動かす前に走り、移る先を変えないためです。検査を通す close で `git status --porcelain` が空になることは、配布元の既存の試験が見ています（その試験の製品の `.gitignore` は `install.py` が書いたものではありません）。
    - Linux は AC に入れません。`.gitignore` の照合は git の振る舞いで OS によらず、12/20 の issue 103 の run で Linux でも同じ形で起きました。Linux の全体試験は CI が回します。
    - GitHub の bot と `close --no-merge` は AC に入れません。同じ `.gitignore` の行で覆われ、別の道が無いためです。
    - AC の読み手の指摘（2枚目の commit の仕方、`worktree_mode: false` の cancel、更新の前に `pre_close_command` を戻すこと、更新のあとに2枚目を閉じる場面）は AC 2〜4 に書き足しました。
    
    ## 今回やらないこと
    
    - `ticket.sh`（上流の写し）は変えません。cancel が `tickets/done/` の下の無視されないファイルをまとめて commit する上流の振る舞いは、このチケットでは直しません（監督に報告します）。
    - PDH の配布元自身は `tickets/.gitignore` に `done/*/tmp/` があり、当たりません。
    
    ## 確かめられなかった前提
    
    - AC 4 の「更新のあとに2枚目を閉じる」場面は、直した版が無いのでまだ試していません（AC の読み手が、仮に1行足した `install.py` で、更新の行の追加・元の行の保持・空の status・`PDH already up to date` までを確かめました）。
    
    ## 返し方
    
    `Q1510=1`、`Q1510=2`、`Q1510=3` のどれかで返してください。AC の文面を直したいときは自由に書いてください。返事を受けたら合意を記録し、`./ticket.sh start` で実装を始めます。

## Q1 closed | human | 2026-12-20T02:26:39Z@8f0c79645c39035f19a3711c16e0fd00d077fad0 | pdh（GitHub issue 263）: PDH を入れた製品でチケットを閉じると残る tickets/done/<チケット>/tmp/ を、どの広さで直すか決めてください（会話の問いの番号は Q1510。AC を聞いた版 07be3ac1b7a85facc4714af07eea08ea7938db27）
    Q1510=1（依頼者本人の答え。12/20、監督が中継）。推奨の案: install.py が tickets/done/*/tmp/ も無視させる。AC 1〜6 で進める

