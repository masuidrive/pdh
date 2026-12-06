## Q1 open | human | 2026-12-06T03:20:24Z#human-agreement | PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit 64eb69f（チケット `tickets/261206-030741-release-skips-repo-product-files/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を確かめた `ac-check` 2行、AC の読み手の `ac-read` の行、DONE で受け取った読み手 ac-read-1（claude）。
    
    起きていること（使い捨ての製品で確かめた）:
    
    - 手元の main（1b37156）を clone して配布元にし、製品に PDH を入れると、製品の `pdh/` は 269 ファイルになり、`pdh/pdh/`（120 ファイル）、`pdh/tickets/`（18 ファイル）、`pdh/.pdh-install.lock` などが入る。公開の main（19cce4c）からなら 119 ファイルで、これらは入らない。19cce4c で入れた製品を 1b37156 から入れ替えても同じ 269 ファイルになる。インストーラーは配布元の commit が追跡するファイルを全部製品の `pdh/` に置き、pdh の repo は 3aa5eae から、製品として持つファイルも追跡しているため。入れたあとの `install.py --check` は「PDH already up to date」だけで、誤りに気づけない。
    - pdh の repo 自身の `pdh/` を repo の commit から入れ替えても `pdh/pdh/` ができ、もう一度入れ替えると `pdh/pdh/pdh/` ができる。#125 はこれを避けて、製品側のファイルを外した写しから入れた。そのため repo の `.pdh-install.lock` が指す配布元（27d3efc）は、どのブランチの履歴にも無い。
    
    誰が何をできるようになるか: PDH を入れる人は、手元の main を push したあとも、main から PDH を入れたり入れ替えたりして、今までと同じ配布のファイルだけを製品の `pdh/` に受け取る。pdh を pdh で作る人と agent は、写しを作らずに、INSTALL.md の手順でこの repo の `pdh/` を入れ替えられる。
    
    AC（`scope.md` の全文）:
    
    - pdh の repo の候補版の commit を clone して配布元にし、製品に PDH を入れると、製品の `pdh/` には、その commit が追跡するファイルから次のパスを除いたファイルが、同じ相対パス・内容・実行権限で置かれ、ほかのファイルは置かれない。除くのは、pdh の repo が製品として持つ `pdh/`、`tickets/`、`.pdh-install.lock`、`.ticket-config.yaml`、`ticket.sh`、`current_ticket`、`.claude/`、`.agents/`、`.codex/`、`scripts/test-all.sh` だけで、repo のルートの `CLAUDE.md`・`AGENTS.md`・`product-brief.md` は今までどおり製品の `pdh/CLAUDE.md`・`pdh/AGENTS.md`・`pdh/product-brief.md` に置かれる。PDH を入れていない製品に新しく入れたときも、公開の main（19cce4c）で入れた製品を入れ替えたときも同じで、どちらも二度目の `install.py --check` は変更の予定（create・update・delete の行）を出さない。INSTALL.md の「導入後の配置」は、製品の `pdh/` に置くのが、配布元の commit が追跡するファイルからこれらのパスを除いたものだと書いている。
    - pdh の repo の候補版の clone を製品とし、候補版の commit を clone した配布元から `install.py` を実行して `pdh/` を入れ替えると、`pdh/` には1つ目の AC と同じファイルだけが置かれ、`pdh/pdh/`・`pdh/tickets/` など1つ目の AC で除くパスは `pdh/` の下にできない。`.pdh-install.lock` の `release` は配布元にした commit を指し、二度目の `install.py --check` は変更の予定（create・update・delete の行）を出さない。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。lock が main の履歴にある commit を指すようにするためです。`./ticket.sh close` は squash merge なので、チケットのブランチで入れ替えると、lock はまた main に無い commit を指します。製品が PDH を入れ替えるのと同じ作業で、チケットの外で行います。
    
    今回やらないこと: push。配布元の `.gitignore` に T0 と #125 が足した行（製品の `pdh/.gitignore` に入っても、効くのは製品の `pdh/` の中だけ）。`pdh/pdh/` のできた commit から入れてしまった製品の後始末（手元の main は公開していないので、そうした製品は無い）。#125 の起票の候補の、手で書き足した AGENTS.md に出る note の件（別に起票する）。
    
    確かめたことと、確かめていないこと:
    
    - AC ごとに、前提にしているコード・文書と、使い捨ての製品で入れた結果を確かめた記録がある（`progress.md` の `ac-check` 2行）。確かめられなかった前提は無い。
    - 公開の main で入れた製品に、除くパスは1つも無い。入れ替えで製品から消えるファイルは無い。
    - 会話を引き継がない AC の読み手は、誰が何をできるようになるかを上と同じに答えた。指摘の3つで AC の文言を直した: `CLAUDE.md`・`AGENTS.md`・`product-brief.md` の置き場所を書いた。二度目の `--check` は変更が無くても `note` の行を出すことがあるので、「変更の予定を出さない」にした。INSTALL.md は、置かないファイルを書き足すだけでなく、置くファイルの説明を直す形にした。直したあとの AC には読み手を起こしていない（AC の読み手は合意の前に1回、と `pdh.py` が決めている）。
    - どう外すか（インストーラーに書くか、配布元に一覧のファイルを置くか）は実装で決めます。AC は、製品の `pdh/` に置かれるファイルだけを決めています。
    
    1. (推奨) **この AC と、閉じたあとにすることで合意する**。実装を始めます。Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を入れたり、新しいバージョンに入れ替えたりできる」を、main から PDH を入れる製品と、pdh を pdh で作るこの repo の両方で満たし、この repo の `pdh/` がどの版かを lock からたどれるようになる（Brief の「あとから人や agent がたどれる」）ので推します。
    
    2. **直してほしい所がある**。直す所を書いてください。直して、もう一度合意をお願いします。
    
    **返し方**　`Q144=1` か、直す所を書いてください。1 なら、返事と対象の版（commit 64eb69f）を合意の記録に残し、チケットを start して、試験の計画に進みます。
    
    （記録の番号と会話の番号は違う。依頼者との会話では Q144 と呼ぶ）

## Q1 closed | human | 2026-12-06T03:41:19Z@c43c5afb6cb8f329e92f720e757a41507110bf58 | PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1（会話の Q144）=1: 「144=1」。この AC と、閉じたあとにすることで合意する。実装を始める。

