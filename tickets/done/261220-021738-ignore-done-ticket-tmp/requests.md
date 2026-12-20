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

## Q2 open | human | 2026-12-20T03:05:34Z#approval@c00b567e278061c24c0b4b28f80f03004a5e5ead | pdh（GitHub issue 263）: PDH を入れた製品で閉じたチケットの tmp/ が残る件の直しを、候補版 c00b567e278061c24c0b4b28f80f03004a5e5ead で閉じてよいか決めてください（会話の問いの番号は Q1511）
    pdh（GitHub issue 263）: PDH を入れた製品で閉じたチケットの tmp/ が残る件の直しを、候補版 c00b567e278061c24c0b4b28f80f03004a5e5ead で閉じてよいか決めてください（会話の問いの番号は Q1511）
    
    ## このチケットで達成したこと
    
    PDH を `install.py` で入れた製品（新しく入れる製品と、pdh-update で更新する製品）で、チケットを close・cancel したあと、ベースのブランチの作業ツリーに `tickets/done/<チケット>/tmp/` が git の追わないまま残らなくなりました。次のチケットの close も「Main repo has uncommitted changes」で止まりません。cancel の commit に読み手の出力（`tmp/workers/` の下）が入ることもなくなりました。
    
    - 直した所: `install.py` が製品の `.gitignore` に `/tickets/done/*/tmp/` も足します（足すのは、まだ無視されていないときだけ）。
    - すでに入れた製品は、pdh-update で1行が足されます。残っていた `tmp/` は消さずに無視されるので、更新を commit すれば次の close は止まりません。
    - 反例の読み手が見つけた場面も直しました。製品がもともと拡張子の無いファイルを無視する `.gitignore`（`*`、`!*/`、`!*.*`）を持つと、直す前は `/tickets/*/tmp/` も足されませんでした（直す前からの作り）。今は、拡張子の無い名前と `.md` の名前の両方が無視されるときだけ「もう無視されている」と見ます。
    - 差分の読み手が指摘した、AC に要らない分岐（既存の見出しの下に続けて書く処理）は外しました。更新で足す行は、前の版と同じく見出しを付けて末尾に足します。
    - `ticket.sh`（上流の写し）は変えていません。変わったファイルは `install.py` と `tests/test_install_minimal.py`（試験3件）とチケットの記録だけです。
    
    試験の開始条件: 手元の macOS で、`tmp/` の下に作った使い捨ての製品（git の user は架空の値）を使いました。AC のとおり `pre_close_command` を `true` に替えています（PDH の検査は `tmp/` を動かす前に走り、移る先を変えないため）。claude・codex の CLI は起こしていません。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. done の tmp も無視される: 版 9d8f70cc。チケットの試験で、候補は `tickets/x/tmp/f` と `tickets/done/x/tmp/f` の check-ignore が [0, 0]、直す前（c01eb7e7）は [0, 1]。反例の `.gitignore` の製品でも候補は [0, 0]、直す前は [1, 1]。通常の試験2件は候補で通り、直す前の `install.py` で落ちる。
    2. close のあと status が空で2枚目も閉じる: 版 9d8f70cc。候補は1枚目のあと status が空で、2枚目も Ticket completed。`worktree_mode: false` でも空。直す前は `?? tickets/done/<名前>/tmp/` が残り、2枚目は Main repo has uncommitted changes で止まった。
    3. cancel が tmp を commit しない: 版 9d8f70cc。候補は worktree からもブランチからも、cancel の commit に tmp の下が無く status が空。直す前は commit に `tmp/workers/ac-read-1/output.txt` が入った。
    4. 更新で1行足され、2枚目が閉じる: 版 9d8f70cc。直す前の版で入れて1枚目を閉じた製品に候補を当てると、元の `.gitignore` が先頭に残り、足された無視の行は `/tickets/done/*/tmp/` だけ。commit 後の status は空で、出力のファイルは残った。`--check` は PDH already up to date、2枚目の close も閉じた。
    5. 変わるファイルの範囲: 版 9d8f70cc。`git diff main...HEAD` の `tickets/` の外は `install.py` と `tests/test_install_minimal.py` だけ。
    6. 全体試験: 版 f6ff0ee7。`bash scripts/test-all.sh` が終了値 0（shared gate 409 件）。
    
    証拠を取った 9d8f70cc・f6ff0ee7 から候補版 c00b567e までに、`tickets/` の外の差分はありません（記録だけ）。
    
    ## 利用者が確かめる方法
    
    配布元の候補版の worktree のルートで `./pdh/scripts/test-ticket-local.sh` を打つと、直す前と候補を並べて AC 1〜4 を回し、候補の行がすべて `ok`、最後の行が `ok comparison` で終了値 0 になります（約40秒）。手で見るなら、新しい空の git repo に候補の `install.py --target <repo>` を当て、`.gitignore` の `# PDH-generated paths` の下に `/tickets/done/*/tmp/` があることを見ます。
    
    ## 未確認のことと懸念
    
    - 過去の cancel で commit された `tickets/done/*/tmp/` の下のファイルは、追跡されたまま残ります（Q1510=1 で範囲の外にした）。close は止めません。
    - Linux では回していません。`.gitignore` の照合は git の振る舞いで OS によらず、Linux の全体試験は CI が回します。
    - 拡張子の無いファイルを無視する製品で確かめたのは、無視の判定と `--check` までです（close と cancel は、無視の判定が同じなので通していない）。
    - 製品の `.gitignore` が `*.md` と拡張子の無いファイルの両方を無視する場面などでは、探りの2つの名前がどちらも無視され、行が足されないことがあります（試していない。まれと見ています）。
    - ticket.sh の cancel が `tickets/done/` の下の無視されないファイルをまとめて commit する件は、監督が上流に起票します（会話の Q1520=1）。
    - このチケットで新しく起票した issue はありません。
    
    ## 返し方
    
    `Q1511=1`（候補版 c00b567e278061c24c0b4b28f80f03004a5e5ead で閉じてよい）か、`Q1511=2`（差し戻す。理由を添える）で返してください。1 なら承認を記録して `./ticket.sh close` で閉じます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `c00b567e278061c24c0b4b28f80f03004a5e5ead`。初回合意の版 `07be3ac1b7a85facc4714af07eea08ea7938db27`。
    - 全体試験を通した版（`suite-pass`）`f6ff0ee71f450c6a7a34cb8c3b88affef575df8d`。その版から候補版までに変わったファイルは `tickets/261220-021738-ignore-done-ticket-tmp/checklist.md`、`tickets/261220-021738-ignore-done-ticket-tmp/coverage-results.json`、`tickets/261220-021738-ignore-done-ticket-tmp/evidence.md`、`tickets/261220-021738-ignore-done-ticket-tmp/progress.md`、`tickets/261220-021738-ignore-done-ticket-tmp/suite-pass`、`tickets/261220-021738-ignore-done-ticket-tmp/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-20T03:34:08Z@1d4809e48c65f416584be2dead064aab9ca1721b | pdh（GitHub issue 263）: PDH を入れた製品で閉じたチケットの tmp/ が残る件の直しを、候補版 c00b567e278061c24c0b4b28f80f03004a5e5ead で閉じてよいか決めてください（会話の問いの番号は Q1511）
    Q1511=1（依頼者本人の答え。12/20、監督が中継）。候補版 c00b567e278061c24c0b4b28f80f03004a5e5ead で閉じてよい

