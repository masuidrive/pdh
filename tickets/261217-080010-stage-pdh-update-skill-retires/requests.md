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

