## Q1 open | human | 2026-12-17T08:03:35Z#human-agreement | # 合意の依頼: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    # 合意の依頼: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    
    ## 依頼者が決めた向き
    - 「先に上流の installer を直す」を選んだ（依頼者の答え: 選択肢 B。linkdeck の会話、2026-12-17）。直す対象は issue 256 の起きること（stage 版の製品が、手を加えていない pdh-update の skill のディレクトリで止まる）。
    
    ## 誰が何をできるようになるか（PM の解釈）
    stage 版の PDH を入れた製品の持ち主が、Claude Code 向けでも Codex 向けでも、`install.py` で新しい方式へ入れ替えられるようになる。`pdh-update` の skill のディレクトリに commit していないファイルがあるときは、製品を変えずに止まり、どうすればよいかを1行で示す。
    
    ## AC の全文（scope.md）
    1. `.pdh-install.lock` を持たない製品（stage 版の PDH を入れた製品）で、`pdh-update` の skill が次の2つの配置のどちらかで commit され、そのパスに commit していないファイルも Git が無視するファイルも無いとき、`install.py --check` は `pdh-update` のパスで止まらない。配置は (a) `.claude/skills/pdh-update/` がディレクトリで `.agents/skills/pdh-update` がそこへの link、(b) `.agents/skills/pdh-update/` がディレクトリ。中身が stage 版と違っても同じに扱う。入れ替えると、2つとも `pdh/skills/pdh-update` への link になる。結果を commit してからの `--check` は「PDH already up to date」を返す
    2. 同じ製品で、そのディレクトリに commit していない変更・Git が追っていないファイル・Git が無視するファイルのどれかがあると、`--check` も入れ替えも止まり、パスの名前と「commit or remove its uncommitted files before the installer deletes this former PDH path」を含む1行を出す。製品のファイルは変わらない
    3. `.pdh-install.lock` を持つ新しい方式の製品で、lock の記録と違う中身のディレクトリは、今と同じ「cannot replace the skill directory with a link while it contains project changes」で止まる
    4. 直す前の版は main の 1a1aabb7。AC 1 の試験はこの版で落ち、閉じる版で通る。AC 2・3 の試験は閉じる版で通る（claude・codex・OPENAI_API_KEY を外して確かめる）
    5. `git diff main...HEAD` で `tickets/` の外で変わるのは `install.py` と `tests/` の下の試験だけ
    6. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0
    
    ## 今回やらないこと
    - stage 版の製品で `.ticket-config.yaml` の `note_content` を独自に書き換えていると、installer が「cannot safely replace note_content」で止まる。これは製品の変更を守る今の動きなので直さない（製品の側で戻すかを決める）。
    - `/pdh-update` の skill を通した確かめ（同じ install.py を呼ぶので AC 1 で足りる）、Linux での全体試験。
    
    ## 確かめられなかった前提
    - なし（AC 1 の (a)(b)、AC 2 の今の動きは使い捨ての repo で再現した）。
    
    ## PM が決まりで選んだこと
    - AC の読み手が挙げた Codex 向けの配置は、issue 256 の起きることそのものなので AC 1 の (b) に入れた。/pdh-update の skill と Linux は依頼を果たすのに要らないので AC に入れず、どちらも今の版の新しいバグではないので起票も known-limits への記入もしない（SKILL.md PDH-agree-scope、ac-read の行）。
    - 中身が違う stage 版のディレクトリも消すのは、ほかの stage 版のパスと同じ扱い（Git で取り戻せる）に合わせた。
    
    この AC で進めてよいですか？ Q1=1 で進める、Q1=2 で直したい所を書く。

## Q1 closed | human | 2026-12-17T08:29:09Z@7e33cd427aa1700e32925396e5aa318524241902 | # 合意の依頼: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    依頼者が 2026-12-17 に会話で「1」と答えた（Q1=1、この AC で進める）

## Q2 open | human | 2026-12-18T15:08:37Z#approval@fab97debbd3a590c5ca525c2f9d73f1fd1aec6b7 | # 完了の承認: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    # 完了の承認: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    
    ## このチケットで達成したこと
    stage 版の PDH を入れた製品の持ち主が、Claude Code 向けでも Codex 向けでも、`install.py` で新しい方式へ入れ替えられるようになった。`pdh-update` の skill のディレクトリに commit していないファイルがあれば、製品を変えずに止まり、commit するか消すよう1行で示す。
    
    利用者が確かめる方法: stage 版の製品を clone し、`python3 install.py --target <clone> --check` を打つ。`pdh-update` のパスで止まらず、変更の一覧が出て終了値0になる。
    
    ## AC ごとの確かめ（版は evidence.md の行のとおり。install.py と試験は候補版と同じ）
    1. 配置 (a)・(b) の試験が通った。実際の stage 版の製品1件の使い捨ての写し（note_content を基準の版に戻したもの）でも、--check、入れ替え、commit 後の「PDH already up to date」まで通った
    2. commit していない変更・追っていないファイル・無視するファイルを置いた製品が、指定の1行で止まり、ファイルが変わらない試験が通った
    3. lock のある製品で、lock と違うディレクトリが今までと同じ行で止まる試験が通った
    4. 直す前の版 1a1aabb7 では AC 1 の試験が落ち、候補版では通った
    5. tickets/ の外で変わったのは install.py と tests/test_install_minimal.py だけ
    6. 手元の macOS の全体試験が終了値0。SKIP が1件（macOS の ps の違いによる、ほかの試験の旧版比較）
    
    ## 知っておくこと
    - 反例のレビューで、Git の設定が status.showUntrackedFiles=no の製品では commit していないファイルが消える違反が1件見つかり、直した。同じ検査を使う、ほかの stage 版のパスも、この設定の製品では止まるようになった（前は黙って消していた）。
    - note_content を独自に書き換えた製品は、今までどおり「cannot safely replace note_content」で止まる（合意のとおり直していない）。
    - 途中で main を取り込み、試験と証拠を取り直した。衝突は無かった。
    - DB の変更は無い。このチケットで新しく起票した issue は無い。
    
    候補版 fab97debbd3a590c5ca525c2f9d73f1fd1aec6b7 を閉じてよいですか？ Q2=1 で閉じる、Q2=2 で直したい所を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fab97debbd3a590c5ca525c2f9d73f1fd1aec6b7`。初回合意の版 `800e66c5d0fc925063ae2b47839bed410daa725c`。
    - 全体試験を通した版（`suite-pass`）`be09e5d2cdaf67ec6b44111cf5d6f905b70074d6`。その版から候補版までに変わったファイルは `tickets/261217-080010-stage-pdh-update-skill-retires/checklist.md`、`tickets/261217-080010-stage-pdh-update-skill-retires/coverage-results.json`、`tickets/261217-080010-stage-pdh-update-skill-retires/evidence.md`、`tickets/261217-080010-stage-pdh-update-skill-retires/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-18T15:14:56Z@fdadff35c7a0df6d73c539273ec9546781357b69 | # 完了の承認: stage 版から pdh-update の skill で止まらずに入れ替える（GitHub issue 256）
    依頼者が 2026-12-19 に会話で「1」と答えた（Q2=1、候補版 fab97deb を閉じて main に push してよい）

