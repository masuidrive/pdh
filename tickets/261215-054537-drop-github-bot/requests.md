## Q1 open | human | 2026-12-15T06:00:40Z#human-agreement | PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: 完了条件（AC）と、人のいない環境で動かす説明を残すかを決めてください
    PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: 完了条件（AC）と、人のいない環境で動かす説明を残すかを決めてください
    
    ## 何が起きたか、何をしてほしいか
    
    issue 216 のとおり `github-bot/` と bot 用の道具・試験・検査の特例・文書の記述を消すチケットを起票し、AC を書きました。AC への返事と、issue の 4 で «決める» とされた «人のいない環境で PM を動かす一般の説明（`PDH_STOP_HOOK` など）を bot に限らない形で残すか» の選択を、1つの返事でください。返事を受けるまで実装は始めません。
    
    ## 依頼者の言葉（出典つき、そのまま写したもの）
    
    - 依頼の全文は GitHub issue 216 の本文と追記 6〜8（作者は依頼者）。12/15 の指示「#216に書いているので進めて」（監督から受け取った）。
    - 大きな目標「pdhをsimpleにすることです。性能をおとさずに。」
    - issue の «してほしいこと» 1〜5: `github-bot/` を丸ごと消す／bot 用の tools と試験を消す／`pdh_status.py` の `APPROVAL_BY_MERGE` と `scripts/README.md` の `pr-merge` の例外を消す／文書から bot の記述を消す（人のいない環境で動かす一般の説明は残すかを決める）／«agent» が PDH の中の PM agent（と worker・読み手）を指すと明記する。
    - 追記 6〜8: `INSTALL.md` と `pdh-update` に、製品の `.github/coding-bot/` と bot の workflow を消す手順を書く。消してよいものと、製品が使い続けていることがあるものを分ける。消したあとに軽量チェックと workflow の構文検査を回し、参照が残っていないことを確かめる、と書く。
    - «移行の注意»: `.ticket-config.yaml` の `github_bot` の節は触れない。外の bot は `pdh-hooks.sh` の gate と同じ確かめを自分で持つので、PDH 側に残す必要は無い。
    
    ## PM が解釈して足したこと
    
    - 誰が何をできるようになるか: PDH を入れ替える製品の持ち主は、更新で `pdh/` から bot の原本・道具・試験が消え、`.github/` は残ると分かり、`INSTALL.md` の新しい節で、自分の `.github/coding-bot/` から何を消し、何を調べてから移すかが分かる。PDH を使う人は、承認の記録が完全な commit SHA でないと閉じられなくなる（`pr-merge` の例外が無くなる）。PDH を直す人は bot の試験と道具を保守しなくてよくなる。
    - bot 用の試験に混ざっていた bot 以外の試験は残す（性能を落とさないため）。`tests/scripts/spawn_worker_wait_test.sh` は bot の試験と一緒に回っていたので、回す所を残す（AC 10）。別の枝の worktree で `close --no-merge` まで通す試験は `pr-merge` を使っていたので、完全な SHA の承認で残す（AC 11）。
    - `scripts/pdh_relabel.py` の、旧い印 `PR の Merge で受ける` を `pr-merge` に置き換える特例も、`pr-merge` だけのための行なので消す（AC 3）。
    - bot を使い続ける製品が PDH を更新すると、bot の `pr-merge` の承認で閉じられなくなる。そのため `INSTALL.md` の新しい節に «更新する前に bot を外すか外の bot へ移る» を書く（AC 7 の (1)）。
    - issue の 5 を書く場所: `skills/pdh/SKILL.md` の «PM（親エージェント）の役割は…» の段落（12行目）に1文、`scripts/README.md` の «人の番» の節に1文。`AGENTS.md` と `PRINCIPLES.md` は agent の語を使っていない（ファイル名の `AGENTS.md` だけ）ので足さない（AC 9）。
    - `.github/coding-bot/` を使う製品が残っていないかは、PDH の外の製品の話で PM には調べられないので、AC に入れず、監督が依頼者に確かめます。
    
    ## 決めてほしいこと: 人のいない環境で動かす一般の説明を残すか
    
    今の `scripts/README.md` の «人のいない環境で動かす（CI、coding-bot）» の節は、bot 以外にも当てはまる説明（`claude -p`・`codex exec` で PM を起こすときの engine の印、worker の engine と認証、Codex を PM にするときの sandbox、root で動かさないこと、Stop hook、人の番、worker を待つこと）が大半で、bot に触れる文は9か所です。`PDH_STOP_HOOK=off` は «人への質問を `<request>` で書かない run» が Stop hook を止めるための環境変数で、今は bot の `run-action.sh` が渡しています。Brief の外部制約は «会話でも GitHub の bot でも動く» と書いています。
    
    - Q1=1（推奨）説明と `PDH_STOP_HOOK` を残し、bot の文だけを消す（AC はこの案で書いた）。得るもの: 外の bot や CI で PDH を動かす人が、engine・認証・sandbox・root・待ち方の実測を同じ所で読める。外の bot が今 `PDH_STOP_HOOK=off` を渡していれば、そのまま動き続ける。Brief の «GitHub の bot でも動く» を支える説明が残る。失うもの: 約100行の説明と、環境変数1つの分岐と試験1つの保守が続く。説明の実測は 12/02 のもので、古くなることがある。
    - Q1=2 説明は残し、`PDH_STOP_HOOK` を消す。得るもの: Stop hook の分岐が1つ減る。人のいない run は `claude -p --settings '{"disableAllHooks":true}'` で hook を止める（説明に書いてある方法）。失うもの: その指定は製品のほかの hook と要約のあとの hook も止める。`PDH_STOP_HOOK=off` を渡している外の bot は、人の番で Stop hook に止められ `request open` を求められるようになる（PDH の外の振る舞いが変わる）。AC 4 を «`PDH_STOP_HOOK` を読まない» 形に書き直す。
    - Q1=3 説明の節ごと消し、`PDH_STOP_HOOK` も消す。得るもの: 文書が一番短くなる。失うもの: 2 の失うものに加え、外の bot や CI で PDH を動かす人が、root での拒否・認証・worker を待たずに run を終えると結果が消えること、などを自分で調べ直すことになる。Brief の «GitHub の bot でも動く» を支える説明が PDH から無くなる。AC 4 を消し、AC 5・6 の許す行を書き直す。
    
    推奨の理由: Brief の外部制約 «会話でも GitHub の bot でも動く» を、外の bot が PDH の進め方で動く今も支えるため。消しても PDH の中の動きは単純にならず（分岐1つ）、外の bot の振る舞いだけが変わります。
    
    ## 今回やらないこと
    
    - `.ticket-config.yaml`・`ticket.sh`・`integration/`・この repo の `pdh/`（入れ替えで変わる写し）・`product-brief.md`・`PRINCIPLES.md` は変えない（AC 13）。Brief の bot の3か所（使う人・完成時・外部制約）は、外の bot が PDH の進め方で動く今も成り立つので変えない（PM が選んだ。PDH 原則 7 の «前提が成り立たない» に当たらない）。
    - `skills/pdh-file-issue/SKILL.md` の «issue のタイトルに 🤖 を付けない» は残す（issue の 4 が挙げる文書に入らず、外の bot がまだ動く製品で PM が bot を起こさないための決まり。PM が選んだ）。
    - `tickets/done` の過去の記録は直さない。
    - 外の bot が合意と承認で止まることを確かめる仕組みは PDH に置かない（issue の «移行の注意»。外の bot が自分で持つ）。
    - 製品が bot を外したあとの製品の CI は、PDH からは確かめられないので、手順に書くだけにする。
    - インストーラーが消したファイルの空のディレクトリを残すのは今の版と同じで、変えない（Git は空のディレクトリを追わない）。
    
    ## 確かめたこと、確かめられなかったこと
    
    - 確かめた: 使い捨ての製品に今の main の PDH を入れ、`.github/coding-bot/` を置いたあと、bot のファイルを消した配布元で更新すると、`pdh/` の bot のファイル54件が消え、`.github/` は変わらず、2回目の確認で差分が無い（AC 12 の下見。`progress.md` の `ac-check`）。`pr-merge` の特例を消すと、`status` は «2つ目の欄が完全な commit SHA であること» を求めて止まる（コードで確かめた）。
    - 確かめられなかった: `.github/coding-bot/` を使う製品が残っているか（PDH の外。監督が依頼者に確かめる）。外の bot の実際の動き。
    
    ## AC の読み手（会話を引き継がない読み手）の指摘と扱い
    
    13件の指摘のうち、AC の文の食い違い6件（どこで `status` を打つか、写しの `pdh/` を数えるか、検査の実行場所、全体試験の使い回し、«人の番» の1文の例外、言葉のずれ）は AC を直しました。手順の一覧が配っていたファイルを覆わない点は、`notify-devbot.sh`・`update-tools.sh`・`.devcontainer/`・`CODING_BOT_` の変数と secret を «調べてから移すもの» に足し、bot を使い続ける製品が更新で閉じられなくなる点は AC 7 の (1) に足しました。外の bot が合意と承認で止まるかの確かめ、製品の CI、`github_bot:` を持つ製品の入れ替えは、直す前の版でも PDH が確かめていないか、PDH の外の作業なので、AC に入れず、起票も known-limits もしません（`progress.md` の `ac-read` の行）。起票した issue はありません。
    
    ## AC の全文（`tickets/261215-054537-drop-github-bot/scope.md`）
    
    1. 閉じる版の repo のルートで `git ls-files -- github-bot tools/check-github-bot.sh tools/smoke-github-bot.sh tools/test-bot-attachments.sh tests/scripts/coding_bot_branch_worktree_test.sh tests/scripts/coding_bot_codex_refresh_test.py tests/scripts/coding_bot_codex_refresh_test.sh tests/scripts/pdh_hooks_awaiting_test.sh tests/scripts/pdh_hooks_gate_test.sh tests/scripts/pdh_hooks_ticket_lookup_test.sh` が何も出さない（main 66c5d88e では `github-bot/` の下の45件を含む54件を出す。入れ替えで入る写しの `pdh/` の下は数えない）
    2. 閉じる版の `scripts/` を製品の `pdh/scripts/` に置いた配置（`tools/test-shared-gate.sh` が作る配置）で、作業中のチケットの `progress.md` の最後の `approval` の行の2つ目の欄が `pr-merge` のとき、`python3 pdh/scripts/pdh.py status` は、1行目に `step=PDH-close-ticket waiting=agent` を返し、`missing:` に `の行の2つ目の欄が完全な commit SHA であること（今の値: pr-merge）` を含む行を出し、`next: ./ticket.sh close` の行と、「完了承認は `pr-merge` と記録されている」で始まる `note:` の行を出さない（2つ目の欄が完全な commit SHA でないほかの値と同じ扱い）。直す前の版では同じ記録で `missing:` に記録の不足を出さず、`next: ./ticket.sh close` とその `note:` を出す。これを `bash scripts/test-all.sh` が回す試験で確かめる
    3. 閉じる版の `scripts/pdh_relabel.py` は、`progress.md` の `完了承認` の行の2つ目の欄が `PR の Merge で受ける` のとき、印を `approval` に書き換え、2つ目の欄はそのまま残す（`pr-merge` に変えない）。ほかの印の書き換えは直す前の版と同じ。これを `bash scripts/test-all.sh` が回す `tests/test_relabel.py` で確かめる
    4. 環境変数 `PDH_STOP_HOOK=off` を渡した起動で Stop hook が何もしない振る舞いは直す前の版と同じで、`tests/test_stop_hook.py` の `PDH_STOP_HOOK` の場面（`off` で止めず、空・`on`・`0` では止める）が閉じる版にも残って通る。`INSTALL.md` の «Stop hook» と «要約のあとの hook» の節と、`scripts/README.md` の «人のいない環境で動かす» の節（見出しを変えたときは、その節へのリンクも新しい見出しを指す）は、`PDH_STOP_HOOK` と人のいない環境での起こし方（PM の engine、worker の engine と認証、sandbox、root で動かさないこと、Stop hook、人の番、worker を待つこと）の説明を残し、bot に触れるのは «人の番» の、外の bot の返事を人の側の入力とする1文だけになる
    5. 閉じる版で `git grep -n -i -E 'github-bot|coding-bot|coding_bot|pr-merge|pdh-hooks|ROBOT\.md|_pdh\.md' -- . ':!tickets' ':!pdh' ':!.pdh-install.lock'` が出す行は、`INSTALL.md` の «製品から GitHub coding-bot を外す» 節の行と、`INSTALL.md` の «既知の移行手順» の節の、stage 版の bot を入れた製品にその節を指す1文と、`INSTALL.md` の移行の依頼文の bot を使い続ける製品に限った1文、`skills/pdh-update/SKILL.md` のその節を指す1文、`tests/spawn-worker/fixtures/spawn-worker-before-resume.sh`（前の版の `spawn-worker.sh` の写し）の行だけ
    6. 閉じる版で `git grep -n -i -w bot -- README.md AGENTS.md PRINCIPLES.md USAGE.md INSTALL.md docs scripts tools checks tests skills/pdh ':!tests/spawn-worker/fixtures'` が出す行は、`INSTALL.md` の «製品から GitHub coding-bot を外す» 節の行と、`INSTALL.md` の «既知の移行手順» の節の、stage 版の bot を入れた製品にその節を指す1文と、`INSTALL.md` の移行の依頼文の bot を使い続ける製品に限った1文、`scripts/README.md` の «人の番» の節の、外の bot の返事を人の側の入力とする1文、`skills/pdh/SKILL.md` の PM の役割の段落（«PM（親エージェント）の役割は…» の段落）の、agent が指すものを書いた1文だけ
    7. 閉じる版の `INSTALL.md` は «製品から GitHub coding-bot を外す» 節を持ち、その節に次の4つを書く。(1) PDH の配布物から bot を外したこと。インストーラーは `.github/` を書き換えないので、製品の `.github/coding-bot/` と bot の workflow は PDH の更新では消えないこと。bot の完了承認の `pr-merge` を、この版から `pdh.py status` が承認の記録として通さないので、bot を使い続ける製品は PDH を更新する前に bot を外すか外の bot へ移ること。(2) 消してよいものとして、`coding-bot.yml`・`coding-bot-ci-autofix.yml`・`coding-bot-finalize.yml`・`run-action.sh`・`engines/`・`run-in-container.sh`・`enter-branch-worktree.sh`・`trigger-source.sh`・`pr-instruction-scope.py`・`ci-autofix-*.sh`・`pdh-hooks.sh`・`_issue.md`・`_pr.md`・`_instruction.md`・`_pdh.md`・`_ci-autofix.md`・`system*.md`。(3) 製品が使い続けていることがあるものとして、codex の login の更新（`coding-bot-codex-auth.yml`・`coding-bot-codex-siwc-login.yml`・`codex-*`・`siwc-*`）、`issue-body-check.sh`（`coding-bot-issue-body.yml`）、`smoke-local.sh`（`devcontainer-prebuild.yml`）、`update-tools.sh`、`.devcontainer/`、通知の script（`notify-devbot.sh` と、製品が足したもの）、製品の skill が参照する `_github-issue.md`、repo の変数と secret のうち `CODING_BOT_` で始まるものを挙げ、消す前に `rg '\.github/coding-bot/'`（変数と secret は名前）で参照を調べ、使っていれば製品の置き場所へ移すこと。`.github/ISSUE_TEMPLATE/` と `ci.yml` のコメントが bot の文書を名前で挙げていれば合わせて直すこと。(4) 消したあとに製品の軽量チェックと workflow の構文検査（例として actionlint を挙げる）を回し、消したファイルへの参照が残っていないことを確かめること。(2) と (3) を合わせると、main 66c5d88e の `github-bot/.github/` の下のファイルがどれも名前か `*` の形で当たる。«既知の移行手順» の節の stage 版の bot の文は、`github-bot/INSTALL.md` へのリンクの代わりにこの節を指す。«プロジェクト固有のチェックが旧配置を前提にしているとき» の依頼文の «GitHub coding-bot の入口（`.github/coding-bot/` と workflow）… は維持してください» は、bot を使い続ける製品だけに限る文になる。`INSTALL.md` に `github-bot/` へのリンクは無い
    8. 閉じる版の `skills/pdh-update/SKILL.md` に、GitHub coding-bot を使わなくなった製品（外の bot へ移った製品を含む）は `INSTALL.md` の «製品から GitHub coding-bot を外す» 節の手順で `.github/coding-bot/` と bot の workflow を消す、と書いた1文がある
    9. 閉じる版の `skills/pdh/SKILL.md` の PM の役割の段落に、PDH の文書で agent と書くのは PDH の中で動く PM と、PM が起こす worker・読み手であり、外の bot や、その bot が依頼者の代わりに返す返事は PDH にとって人の側の入力で、PDH の agent ではない、と書いた1文がある。`scripts/README.md` の «人の番» の節に、外の bot が依頼者の代わりに返す返事は人の側の入力として扱う、と書いた1文がある
    10. 閉じる版の `bash tools/test-all.sh`（`bash scripts/test-all.sh` が全体試験の本体として回すもの）が `tests/scripts/spawn_worker_wait_test.sh` を回し、その出力に6つの `ok:` の行が出る。その試験の1つが落ちると `bash tools/test-all.sh` は0以外で終わる
    11. 閉じる版の `tests/gate/test_pdh_ticket.py` に、ベースと別の枝の worktree で起票と `./ticket.sh start` をし、`approval` の行に完全な commit SHA を書いて `./ticket.sh close --no-merge` で閉じ、`tickets/done/<名前>/suite-pass` があり、ベースの HEAD が変わらないことを確かめる場面が残って通る
    12. main 66c5d88e の PDH を入れて commit し、製品のファイルとして `.github/coding-bot/run-action.sh` と `.github/workflows/coding-bot.yml` を置いて commit した使い捨ての製品で、閉じる版の `install.py` を実行すると、製品の `pdh/github-bot/` の下のファイル（空のディレクトリは数えない）、`pdh/tools/check-github-bot.sh`・`pdh/tools/smoke-github-bot.sh`・`pdh/tools/test-bot-attachments.sh`、`pdh/tests/scripts/` の上の6つの bot の試験が1つも残らず（`find` で `-type f` を探して0件）、`.github/` の2つのファイルは中身が変わらず、続けて実行した `install.py --check` は `PDH already up to date` を出す。これをチケットの試験で、`codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    13. 初回合意の版から閉じる版までの差分で、`.ticket-config.yaml`・`ticket.sh`・`integration/`・`pdh/`・`product-brief.md`・`PRINCIPLES.md` は変わらない
    14. 閉じる版で `bash scripts/test-all.sh`、`python3 tools/check-links.py`、`bash pdh/checks/closed-with-acceptance.sh`（repo のルートで実行する。原本の `checks/closed-with-acceptance.sh` は2つ上のディレクトリへ移るので、この repo の記録を見るのは写しの方）がどれも終了値0で終わる
    
    ## 返し方
    
    - Q1=1: この AC で進める（説明と `PDH_STOP_HOOK` を残す）。
    - Q1=2 か Q1=3: 上の案で AC 4〜6 を書き直し、もう一度合意を聞く。
    - AC の直しがあれば、番号と直し方を自由に書いてください。
    
    返事を受けたら合意を記録し、`./ticket.sh start` で実装を始めます。

## Q1 closed | human | 2026-12-15T08:02:51Z@61b119b45bf5fe6dd8c6652a6c4114de4d71ae9d | PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: 完了条件（AC）と、人のいない環境で動かす説明を残すかを決めてください
    Q1=2（会話の Q960）を依頼者から受け取った（監督が伝えた依頼者の答えで、監督が選んだものではない）。依頼者には3つの案それぞれの得るものと失うもの（2 では外の bot は claude -p --settings で disableAllHooks を渡して hook を止めることになり製品のほかの hook も止まる、PDH_STOP_HOOK=off を渡す外の bot は人の番で止められるようになる、AC を書き直して合意し直す）を示したうえで、依頼者が 2 を選んだ。人のいない環境で動かす説明は残し、PDH_STOP_HOOK を消す形で AC 4〜6 を書き直し、合意を聞き直す。あわせて、issue の移行の注意の確かめ（PDH を入れた製品のうち .github/coding-bot/ を使う製品が残っていないか）に、依頼者が「残っていない」と答えた（監督が伝えた依頼者の答え）

## Q2 open | human | 2026-12-15T08:06:31Z#human-agreement | PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: `PDH_STOP_HOOK` を消す形に書き直した完了条件（AC）に合意してください
    PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: `PDH_STOP_HOOK` を消す形に書き直した完了条件（AC）に合意してください
    
    ## 何が起きたか、何をしてほしいか
    
    前の問い（会話の Q960、記録の Q1）の答え 2 を受けて、`PDH_STOP_HOOK` を消し、人のいない環境で動かす説明は残す形に AC を書き直しました。書き直したのは前の AC 4 の1件で、これを3件（今の AC 4〜6）に分けました。ほかの AC は変えていません。この AC で進めてよいかを返してください。返事を受けるまで実装は始めません。
    
    ## 依頼者の言葉と答え（出典つき）
    
    - 依頼の全文は GitHub issue 216 の本文と追記 6〜8（作者は依頼者）。12/15 の指示「#216に書いているので進めて」。大きな目標「pdhをsimpleにすることです。性能をおとさずに。」
    - 会話の Q960（記録の Q1）の答え: 2（人のいない環境で動かす説明は残し、`PDH_STOP_HOOK` を消す）。3つの案それぞれの得るものと失うものを示したうえでの選択。
    - issue の «移行の注意» の «PDH を入れた製品のうち `.github/coding-bot/` を使う製品が残っていないか» への答え: 「残っていない」。
    
    ## `PDH_STOP_HOOK` を消すと変わること（PM が AC に書いたこと）
    
    - Stop hook（`scripts/pdh-stop-hook.py`）は `PDH_STOP_HOOK` を読まなくなる。`PDH_STOP_HOOK=off` を渡した起動でも、渡さない起動と同じく、人の番で人への依頼が記録に無ければ1回止め、agent の番と worker の終了待ちでも止める（AC 4）。今の試験の `PDH_STOP_HOOK` の場面は、この振る舞いを確かめる場面に置き換える。要約のあとの hook はもともと `PDH_STOP_HOOK` を読まないので変わらない。
    - 人のいない run で人の番に止められたくなければ、方法は2つ。人への依頼を `pdh.py request open` で記録してから run を終える（依頼が開いていれば hook は止めない）か、`claude -p` に `--settings '{"disableAllHooks":true}'` を付ける（製品のほかの hook と要約のあとの hook も止まる。要約のあとの hook については出典か実測していないことを添える）。`INSTALL.md` の Stop hook の説明から `PDH_STOP_HOOK` の行を消し、`scripts/README.md` の «人のいない環境で動かす» の Stop hook の説明をこの2つに寄せる（AC 5）。
    - `INSTALL.md` の «製品から GitHub coding-bot を外す» 節に、前の版の `PDH_STOP_HOOK=off` はこの版から効かないことと上の2つの方法を書く。`docs/known-limits.md` には «PDH に Stop hook を止める環境変数が無く、`disableAllHooks` で止めると製品のほかの hook と要約のあとの hook も止まる。回避は依頼を記録してから run を終えること» を1行足す（AC 6。Q960=2 を選ぶときに示した失うものを、受け入れた制約として残す行）。
    
    ## そのほかの PM の解釈（前の問いから変わっていない）
    
    - bot 用の試験に混ざっていた bot 以外の試験は残す（`spawn_worker_wait_test.sh` を回す所、別の枝の worktree で `close --no-merge` まで通す試験）。`pdh_relabel.py` の `pr-merge` の特例も消す。bot を使い続ける製品は PDH を更新する前に bot を外すか移る、と書く。
    - issue 5 は `skills/pdh/SKILL.md` の «PM（親エージェント）の役割は…» の段落と、`scripts/README.md` の «人の番» に1文ずつ書く。
    - Brief と `skills/pdh-file-issue/SKILL.md` の 🤖 の決まりは変えない。
    
    ## 確かめたこと、確かめていないこと
    
    - AC の読み手（会話を引き継がない読み手）は、書き直す前の AC に1回読ませた。書き直したあとの AC は読ませていない。PDH が合意の前の読み直しを1回に限っていて（`next` が «もう一度は起こさない» と断った）、別の方法で起こすのは PDH の流れの回り道になるため。書き直した3件は、前の読み手の指摘の形（どこで確かめるか、写しと原本の取り違え、許す行の例外）に照らして PM が見直した。
    - 読み直しを試したときにしたこと: `ac-read` の行を一度ほかの形に書き換えて `next` を打ち（commit 1de2a52b）、`next` が断ったので行を元に戻した（commit a64a35d5）。今の記録の `ac-read` の行は、書き直す前の AC への読み手の答えのまま。
    - `disableAllHooks` が要約のあとの hook も止めることは、Claude Code の設定の名前から読んだことで、実測していない。文書に書くときは、Claude Code の設定の説明（`disableAllHooks` はすべての hook を止める）を出典に添えるか、実測していないと書く（AC 5・6）。
    - 外の bot の実際の動きは確かめていない。
    
    ## AC の全文（`tickets/261215-054537-drop-github-bot/scope.md`）
    
    1. 閉じる版の repo のルートで `git ls-files -- github-bot tools/check-github-bot.sh tools/smoke-github-bot.sh tools/test-bot-attachments.sh tests/scripts/coding_bot_branch_worktree_test.sh tests/scripts/coding_bot_codex_refresh_test.py tests/scripts/coding_bot_codex_refresh_test.sh tests/scripts/pdh_hooks_awaiting_test.sh tests/scripts/pdh_hooks_gate_test.sh tests/scripts/pdh_hooks_ticket_lookup_test.sh` が何も出さない（main 66c5d88e では `github-bot/` の下の45件を含む54件を出す。入れ替えで入る写しの `pdh/` の下は数えない）
    2. 閉じる版の `scripts/` を製品の `pdh/scripts/` に置いた配置（`tools/test-shared-gate.sh` が作る配置）で、作業中のチケットの `progress.md` の最後の `approval` の行の2つ目の欄が `pr-merge` のとき、`python3 pdh/scripts/pdh.py status` は、1行目に `step=PDH-close-ticket waiting=agent` を返し、`missing:` に `の行の2つ目の欄が完全な commit SHA であること（今の値: pr-merge）` を含む行を出し、`next: ./ticket.sh close` の行と、「完了承認は `pr-merge` と記録されている」で始まる `note:` の行を出さない（2つ目の欄が完全な commit SHA でないほかの値と同じ扱い）。直す前の版では同じ記録で `missing:` に記録の不足を出さず、`next: ./ticket.sh close` とその `note:` を出す。これを `bash scripts/test-all.sh` が回す試験で確かめる
    3. 閉じる版の `scripts/pdh_relabel.py` は、`progress.md` の `完了承認` の行の2つ目の欄が `PR の Merge で受ける` のとき、印を `approval` に書き換え、2つ目の欄はそのまま残す（`pr-merge` に変えない）。ほかの印の書き換えは直す前の版と同じ。これを `bash scripts/test-all.sh` が回す `tests/test_relabel.py` で確かめる
    4. 閉じる版の `scripts/pdh-stop-hook.py` は環境変数 `PDH_STOP_HOOK` を読まない。`PDH_STOP_HOOK=off` を渡した起動でも、渡さない起動と同じに、人の番でチケットの記録に人への依頼が無いとき（`status` の `asked: none`）は1回止めて人に聞くよう求め、agent の番と worker の終了待ちでも止める。直す前の版では同じ3つの場面で止めずに通す。これを `bash scripts/test-all.sh` が回す `tests/test_stop_hook.py` の場面（直す前の版の `PDH_STOP_HOOK` の場面を置き換えたもの）で確かめる。要約のあとの hook の出力は `PDH_STOP_HOOK` の有無で変わらない（直す前の版と同じ）
    5. 閉じる版の `INSTALL.md` の «Stop hook» の節に `PDH_STOP_HOOK` の行が無く、«要約のあとの hook» の節に `PDH_STOP_HOOK` と bot の文が無い。`scripts/README.md` の «人のいない環境で動かす» の節（見出しを変えたときは、その節へのリンクも新しい見出しを指す）は、PM の engine、worker の engine と認証、sandbox、root で動かさないこと、Stop hook、人の番、worker を待つことの説明を残し、Stop hook の表に `PDH_STOP_HOOK=off` の行が無く、人の番で Stop hook に止められたくない run は、人への依頼を `pdh.py request open` で記録してから終える（`asked: open` なら止めない）か、`claude -p` に `--settings '{"disableAllHooks":true}'` を付ける（製品のほかの hook と要約のあとの hook も止まる）と書き、要約のあとの hook も止まることには、Claude Code の設定の説明（`disableAllHooks` はすべての hook を止める）を出典として添えるか、実測していないと書く。この節で bot に触れるのは «人の番» の、外の bot の返事を人の側の入力とする1文だけ
    6. 閉じる版の `INSTALL.md` の «製品から GitHub coding-bot を外す» 節に、前の版の `PDH_STOP_HOOK=off` はこの版から効かないことと、代わりの2つの方法（依頼を `pdh.py request open` で記録してから終える、`claude -p` に `--settings '{"disableAllHooks":true}'` を付ける）を書いた1文がある。`docs/known-limits.md` の «受け入れた制約» に、PDH に Stop hook を止める環境変数が無いこと、人のいない run で止めるには `disableAllHooks` を使うので製品のほかの hook と要約のあとの hook も止まること（要約のあとの hook については AC 5 と同じく出典か実測していないことを添える）、回避（依頼を `pdh.py request open` で記録してから run を終える）を、bot に触れずに書いた行が1行ある。閉じる版で `git grep -n PDH_STOP_HOOK -- . ':!tickets' ':!pdh' ':!.pdh-install.lock'` が出す行は、`INSTALL.md` のその1文と `docs/known-limits.md` のその行だけ
    7. 閉じる版で `git grep -n -i -E 'github-bot|coding-bot|coding_bot|pr-merge|pdh-hooks|ROBOT\.md|_pdh\.md' -- . ':!tickets' ':!pdh' ':!.pdh-install.lock'` が出す行は、`INSTALL.md` の «製品から GitHub coding-bot を外す» 節の行と、`INSTALL.md` の «既知の移行手順» の節の、stage 版の bot を入れた製品にその節を指す1文と、`INSTALL.md` の移行の依頼文の bot を使い続ける製品に限った1文、`skills/pdh-update/SKILL.md` のその節を指す1文、`tests/spawn-worker/fixtures/spawn-worker-before-resume.sh`（前の版の `spawn-worker.sh` の写し）の行だけ
    8. 閉じる版で `git grep -n -i -w bot -- README.md AGENTS.md PRINCIPLES.md USAGE.md INSTALL.md docs scripts tools checks tests skills/pdh ':!tests/spawn-worker/fixtures'` が出す行は、`INSTALL.md` の «製品から GitHub coding-bot を外す» 節の行と、`INSTALL.md` の «既知の移行手順» の節の、stage 版の bot を入れた製品にその節を指す1文と、`INSTALL.md` の移行の依頼文の bot を使い続ける製品に限った1文、`scripts/README.md` の «人の番» の節の、外の bot の返事を人の側の入力とする1文、`skills/pdh/SKILL.md` の PM の役割の段落（«PM（親エージェント）の役割は…» の段落）の、agent が指すものを書いた1文だけ
    9. 閉じる版の `INSTALL.md` は «製品から GitHub coding-bot を外す» 節を持ち、その節に次の4つを書く。(1) PDH の配布物から bot を外したこと。インストーラーは `.github/` を書き換えないので、製品の `.github/coding-bot/` と bot の workflow は PDH の更新では消えないこと。bot の完了承認の `pr-merge` を、この版から `pdh.py status` が承認の記録として通さないので、bot を使い続ける製品は PDH を更新する前に bot を外すか外の bot へ移ること。(2) 消してよいものとして、`coding-bot.yml`・`coding-bot-ci-autofix.yml`・`coding-bot-finalize.yml`・`run-action.sh`・`engines/`・`run-in-container.sh`・`enter-branch-worktree.sh`・`trigger-source.sh`・`pr-instruction-scope.py`・`ci-autofix-*.sh`・`pdh-hooks.sh`・`_issue.md`・`_pr.md`・`_instruction.md`・`_pdh.md`・`_ci-autofix.md`・`system*.md`。(3) 製品が使い続けていることがあるものとして、codex の login の更新（`coding-bot-codex-auth.yml`・`coding-bot-codex-siwc-login.yml`・`codex-*`・`siwc-*`）、`issue-body-check.sh`（`coding-bot-issue-body.yml`）、`smoke-local.sh`（`devcontainer-prebuild.yml`）、`update-tools.sh`、`.devcontainer/`、通知の script（`notify-devbot.sh` と、製品が足したもの）、製品の skill が参照する `_github-issue.md`、repo の変数と secret のうち `CODING_BOT_` で始まるものを挙げ、消す前に `rg '\.github/coding-bot/'`（変数と secret は名前）で参照を調べ、使っていれば製品の置き場所へ移すこと。`.github/ISSUE_TEMPLATE/` と `ci.yml` のコメントが bot の文書を名前で挙げていれば合わせて直すこと。(4) 消したあとに製品の軽量チェックと workflow の構文検査（例として actionlint を挙げる）を回し、消したファイルへの参照が残っていないことを確かめること。(2) と (3) を合わせると、main 66c5d88e の `github-bot/.github/` の下のファイルがどれも名前か `*` の形で当たる。«既知の移行手順» の節の stage 版の bot の文は、`github-bot/INSTALL.md` へのリンクの代わりにこの節を指す。«プロジェクト固有のチェックが旧配置を前提にしているとき» の依頼文の «GitHub coding-bot の入口（`.github/coding-bot/` と workflow）… は維持してください» は、bot を使い続ける製品だけに限る文になる。`INSTALL.md` に `github-bot/` へのリンクは無い
    10. 閉じる版の `skills/pdh-update/SKILL.md` に、GitHub coding-bot を使わなくなった製品（外の bot へ移った製品を含む）は `INSTALL.md` の «製品から GitHub coding-bot を外す» 節の手順で `.github/coding-bot/` と bot の workflow を消す、と書いた1文がある
    11. 閉じる版の `skills/pdh/SKILL.md` の PM の役割の段落に、PDH の文書で agent と書くのは PDH の中で動く PM と、PM が起こす worker・読み手であり、外の bot や、その bot が依頼者の代わりに返す返事は PDH にとって人の側の入力で、PDH の agent ではない、と書いた1文がある。`scripts/README.md` の «人の番» の節に、外の bot が依頼者の代わりに返す返事は人の側の入力として扱う、と書いた1文がある
    12. 閉じる版の `bash tools/test-all.sh`（`bash scripts/test-all.sh` が全体試験の本体として回すもの）が `tests/scripts/spawn_worker_wait_test.sh` を回し、その出力に6つの `ok:` の行が出る。その試験の1つが落ちると `bash tools/test-all.sh` は0以外で終わる
    13. 閉じる版の `tests/gate/test_pdh_ticket.py` に、ベースと別の枝の worktree で起票と `./ticket.sh start` をし、`approval` の行に完全な commit SHA を書いて `./ticket.sh close --no-merge` で閉じ、`tickets/done/<名前>/suite-pass` があり、ベースの HEAD が変わらないことを確かめる場面が残って通る
    14. main 66c5d88e の PDH を入れて commit し、製品のファイルとして `.github/coding-bot/run-action.sh` と `.github/workflows/coding-bot.yml` を置いて commit した使い捨ての製品で、閉じる版の `install.py` を実行すると、製品の `pdh/github-bot/` の下のファイル（空のディレクトリは数えない）、`pdh/tools/check-github-bot.sh`・`pdh/tools/smoke-github-bot.sh`・`pdh/tools/test-bot-attachments.sh`、`pdh/tests/scripts/` の上の6つの bot の試験が1つも残らず（`find` で `-type f` を探して0件）、`.github/` の2つのファイルは中身が変わらず、続けて実行した `install.py --check` は `PDH already up to date` を出す。これをチケットの試験で、`codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    15. 初回合意の版から閉じる版までの差分で、`.ticket-config.yaml`・`ticket.sh`・`integration/`・`pdh/`・`product-brief.md`・`PRINCIPLES.md` は変わらない
    16. 閉じる版で `bash scripts/test-all.sh`、`python3 tools/check-links.py`、`bash pdh/checks/closed-with-acceptance.sh`（repo のルートで実行する。原本の `checks/closed-with-acceptance.sh` は2つ上のディレクトリへ移るので、この repo の記録を見るのは写しの方）がどれも終了値0で終わる
    
    ## 返し方
    
    - Q2=1: この AC で進める。
    - 直しがあれば、AC の番号と直し方を自由に書いてください。
    
    返事を受けたら合意を記録し、`./ticket.sh start` で実装を始めます。

## Q2 closed | human | 2026-12-15T08:07:03Z@d369a897044bae5d136edad40f7fab3f8cdb709f | PDH（GitHub issue 216「PDH から GitHub coding-bot 固有の部分を削る」）: `PDH_STOP_HOOK` を消す形に書き直した完了条件（AC）に合意してください
    Q2=1（会話の Q961。この AC 16件で進める）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: 書き直した AC 4〜6 は依頼者の Q960=2 の答え（説明は残し PDH_STOP_HOOK を消す）をそのまま形にしたもので、消したときに変わること（外の bot が人の番で止められる、disableAllHooks はほかの hook も止める、AC を書き直す）は Q960 の選択肢で依頼者に示してあった。ほかの13件は依頼者の issue 216 の 1〜8 と Q960 のときから変わっていない。新しく決めることが無いので、監督の手順の「誰が決めるか」で答えが1つに決まる（監督が伝えた）

