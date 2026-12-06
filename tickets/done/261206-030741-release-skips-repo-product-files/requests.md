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

## Q2 open | human | 2026-12-06T04:26:06Z#approval | PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 版 4c02a30 でチケットを閉じてよいか決めてください。
    PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 版 4c02a30 でチケットを閉じてよいか決めてください。
    
    **このチケットで達成したこと**
    
    - PDH を入れる人と入れ替える人（INSTALL.md の手順で `install.py` を実行する人）は、pdh の repo の commit を配布元にしても、製品の `pdh/` に配布するファイルだけを受け取る。pdh の repo が製品として持つ10種類（`pdh/`、`tickets/`、`.pdh-install.lock`、`.ticket-config.yaml`、`ticket.sh`、`current_ticket`、`.claude/`、`.agents/`、`.codex/`、`scripts/test-all.sh`）は製品の `pdh/` に置かれない。ルートの `CLAUDE.md`・`AGENTS.md`・`product-brief.md` は、今までどおり `pdh/CLAUDE.md`・`pdh/AGENTS.md`・`pdh/product-brief.md` に置かれる。
      - 新しく入れたとき（README だけの使い捨ての製品）も、公開の main（19cce4c）で入れた製品を入れ替えたときも、製品の `pdh/` は、候補版が追跡するファイルから10種類を除いた120パスと、パス・中身・実行権限まで同じだった。二度目の `install.py --check` は変更の予定を出さなかった。19cce4c で入れた製品の入れ替えでは、消したファイル（delete）も残したファイル（retain）も無かった。
      - 合意の前に確かめたとおり、変更の前の手元の main（1b37156）から入れると製品の `pdh/` は 269 ファイルで、`pdh/pdh/`・`pdh/tickets/` などが入っていた。
    - pdh を pdh で作る人は、写しを作らずに、候補版の clone を配布元にしてこの repo の `pdh/` を入れ替えられる。候補版の clone を製品にして入れ替えると、`pdh/pdh/`・`pdh/tickets/` はできず、`.pdh-install.lock` の `release` は配布元にした commit を指し、`pdh/` と lock のほかに変わったファイルは無かった。二度目の `--check` は変更の予定を出さなかった。
    - INSTALL.md の「導入後の配置」に、製品の `pdh/` に置くのは配布元の commit が追跡するファイルから10種類を除いたものだと書いた。
    - 試験の開始条件: どの場面も、codex を PATH から外して `install.py` を実行した（codex があると、インストーラーが `~/.codex/config.toml` に信頼を書くため）。確かめたのは macOS だけ。
    - 変えたファイル: `install.py`（除く一覧と、配布元の commit を読むときに外す処理。5行）、`INSTALL.md`（「導入後の配置」の1文）、`tests/test_install_minimal.py`（既存の試験を直し、受け入れた制約の見張りの試験を1つ足した）、`docs/known-limits.md`（受け入れた制約の1行）。
    
    **背景と理由**
    
    AC に合意したのは commit 64eb69f（Q1=1）。記録にあるもの: AC ごとの証拠2行、差分の読み手の判定（ok）、反例の判定（accepted）、全体試験が通った版 suite-pass、DONE で受け取った worker の implement-1・implement-2（実装、codex）と review-1・review-3（差分の読み手、claude）・review-2（反例の読み手、claude）、閉じた依頼 Q1。修正の差分を読み手に読ませたのは1回（review-3）。閉じるには、対象の版への承認が要る。
    
    **利用者が確かめる方法**
    
    1. チケットの worktree（ブランチ `features/261206-030741-release-skips-repo-product-files`）で `bash tickets/261206-030741-release-skips-repo-product-files/tests/test-ticket-local.sh` を実行する。準備は要らず、5秒ほどで終わる（手元の repo から clone するので通信も要らない）。成功すると「AC1 fresh install: 120 paths, second --check has no changes」「AC1 upgrade from 19cce4c, delete/retain: none」「AC2 self-upgrade, changes outside pdh/ and the lock: none」「チケットの試験に合格（AC1・AC2）」の4行が出る。引数に commit を渡すと、その版を配布元にして回る。変更の前の 393ce53 を渡すと、新しく入れた製品の `pdh/` に `pdh/`・`.claude/settings.json`・`.pdh-install.lock` などが余分にあるとして落ちる（PM が確かめた）。
    2. 通常の試験だけを見るなら、同じ worktree で `python3 -B -m unittest tests.test_install_minimal` を実行する（46件、50秒ほど）。
    3. 全体試験は、80593ce で `pdh.py test` が1回回して通った（unittest の 143件・93件・26件と、シェルの検査がすべて通過）。80593ce と 4c02a30 の違いは suite-pass の記録だけで、`ready` は 4c02a30 で通った。出力はチケットの `tmp/next-test.log`（git 管理外）にある。
    
    **閉じる前に読んでほしいこと**
    
    - 受け入れた制約（docs/known-limits.md に1行足した）: 除くのは決め打ちの10種類だけなので、pdh の repo がほかの製品側のファイル（`.pdh-config.json`、bot を自分に入れたときの `.github/coding-bot/` の下など）を追跡すると、そのファイルも製品の `pdh/` に入る。製品の `pdh/.pdh-config.json` は効かず（worker の設定は製品のルートのものを読む）、製品がそれを書き換えて commit すると、次の入れ替えが止まる。今の pdh の repo はこうしたファイルを追跡していないので、今の配布物では起きない。
      - 反例の読み手が選び、PM が使い捨ての製品で起きることを確かめた。変更の前の版（393ce53）でも同じで、今回の変更で壊したものではない。
      - 回避: pdh の repo で製品側のファイルを新しく追跡するときは、同じ変更で `install.py` の一覧と INSTALL.md に足す。見張りの試験 `test_constraint_a_product_file_outside_the_fixed_list_is_shipped` が今の振る舞いを確かめていて、一覧を変えると落ちる。
      - 受け入れないなら 2 を選んでください。AC の「除くのは…だけ」を変えることになるので、AC の合意からやり直します。
    - 起票の候補（今回は直さない）: インストーラーは製品のファイルを消すとき、空になったディレクトリを作業ツリーに残す。変更の前の手元の main（ff485df）で入れた製品を候補版で入れ替えると、空の `pdh/pdh/`・`pdh/tickets/` など37個が残った（反例の読み手の観察で、PM は再現していない）。Git は空のディレクトリを数えないので、`git status` には出ない。変更の前からの動きで、手元の main は公開していないので、そうした製品は無い。
    - 差分の読み手の軽い指摘2つ（直さない。どちらも AC を満たしたままで、利用者への影響が無い）: 通常の試験は、インストーラーが製品のルートの `tickets/` に新しいファイルを作る誤りを見落とす（今のインストーラーにそうした処理は無く、ticket test は見ている）。チケットの `tests/junit.py` は、期待どおりの失敗の試験があっても終了コードが 0 になる（記録は XML の failure で数える）。
    - 確かめていないこと: Linux での導入と入れ替え。codex を PATH に置いたままの導入（codex の扱いは今回変えていない）。
    - 閉じたあとにすること（合意済みで、まだしていない）: 閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。それまで、この repo の `pdh/` と lock は #125 の写し（27d3efc）のまま。
    - DB の変更: なし。
    
    **依頼と返し方**
    
    対象の版は commit 4c02a30（4c02a303307c71ee43f65a4795ae4c525b2a30e1。ブランチ `features/261206-030741-release-skips-repo-product-files`、手元だけで push していない）。
    
    1. (推奨) **版 4c02a30 でチケットを閉じる**。上の受け入れた制約も受け入れる。Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を入れたり、新しいバージョンに入れ替えたりできる」を、main から PDH を入れる製品と、pdh を pdh で作るこの repo の両方で満たすことを、AC ごとに確かめた記録と全体試験の結果でそろえたので推します。閉じると、worktree で `./ticket.sh close` を実行して main に squash merge します。閉じたあとにすることは、そのあとに別に行います。
    
    2. **差し戻す**。直す所か、受け入れない点を書いてください。理由に対応するステップへ戻ります。
    
    **返し方**　`Q145=1` か、差し戻す理由を書いてください。1 なら、返事と対象の版を承認の記録に残し、worktree で `./ticket.sh close` を実行します。
    
    （記録の番号は Q2。依頼者との会話では Q145 と呼ぶ）

## Q2 closed | human | 2026-12-06T04:39:37Z@bbeb01f0a76cae10b01ba2abf879bd576c8529b4 | PDH #126（pdh の repo の commit から入れると、製品に pdh/pdh/ ができる件）: 版 4c02a30 でチケットを閉じてよいか決めてください。
    Q2（会話の Q145）=1: 「閉じる」。版 4c02a30 でチケットを閉じる。除くのは決め打ちの10種類だけという制約（docs/known-limits.md の1行）も受け入れる。./ticket.sh close で手元の main に入れ（push しない）、そのあと閉じたあとにすることを行う。

