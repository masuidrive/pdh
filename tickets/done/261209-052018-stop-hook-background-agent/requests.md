## Q1 open | human | 2026-12-09T05:27:57Z#human-agreement | Q1. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件について、直し方を選び、完了条件（AC）に合意してください。
    Q1. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件について、直し方を選び、完了条件（AC）に合意してください。
    
    ## 何が起きているか
    
    - PM が PDH の worker ではない手段（Claude Code の Agent）で作業を任せ、終わりを待つために返答を終えると、Stop hook は agent の番として3回止めます。PM は止められるたびに「担当が作業中」と返すだけで、作業は進みません。利用者の画面には同じ報告が並びます。
    - 再現しました: main（ac99058）の使い捨ての製品と Claude Code 2.1.340 の `claude -p` で、PM に Agent で60秒かかる subagent を起こさせて返答を終えさせると、hook は 1/3・2/3・3/3 回目で止め、4回目に通しました。
    - 調べて分かったこと: Claude Code 2.1.340 は、Stop hook の入力の `background_tasks` に、そのとき動いている background の作業を渡します。subagent は `"type": "subagent", "status": "running"`、background の Bash は `"type": "shell"` です。subagent が終わると、Claude Code は終わりの知らせで PM に次の返答をさせます（`claude -p` で確かめました）。今の hook はこの欄を読んでいません。
    - Codex CLI 0.166.0 の Stop の入力には、この欄はありません。
    
    ## 依頼者がすでに決めた向き（出典つき）
    
    - 「pdh を simple にする。性能を落とさずに」（依頼者の目標。監督から受け取ったもの）
    - 「coding botは触らなくていい」（依頼者の決まり）。`github-bot/` は変えません。bot の run では Stop hook が働かない（`PDH_STOP_HOOK=off`）ので、どの案でも bot に影響はありません。
    - 直し方は、依頼者はまだ決めていません。
    
    issue の本文（監督か PM が書いたもので、依頼者の言葉ではありません）は「直し方は PDH の側で決めてください」とし、参考として「PDH-verify-behavior の確認を `next` が起こす worker の種類にする」と「PM が PDH の外の作業を待っていることを記録する手段を設け、hook がそれを読む」の2つの案を挙げています。
    
    ## 直し方の案（ここを選んでください）
    
    1. (推奨) hook が Claude Code の入力の `background_tasks` を読み、subagent が動いているあいだは止めない
       - 得るもの: PM の手順も記録もコマンドも増えません。Claude Code が自分で「動いている subagent がある」と hook に伝え、終われば PM を起こすので、PM が書き忘れることがありません。PDH-verify-behavior に限らず、どのステップで Agent を待っていても同じに直ります。変えるのは `scripts/pdh-stop-hook.py` の数行と、INSTALL.md・known-limits の文だけです。
       - 失うもの: Claude Code だけで効きます。Codex CLI で subagent を待つあいだは、今までどおり3回まで止めます（Codex でその間に Stop hook が走るかも未確認です）。background の Bash を待つあいだも、今までどおり止めます（dev server のような終わらないコマンドを background で動かすと、そのあいだ hook が止めなくなり、Brief の許せない失敗「確かめていない AC があるのに完了と言われる」を防ぐ止め方が弱まるため、数えません）。この2つは known-limits に1行書きます。Claude Code がこの欄の形を変えると、また止まるようになります（悪くても今と同じ）。
    2. PDH-verify-behavior の確認を、`next` が起こす worker の種類にする
       - 得るもの: Claude Code と Codex CLI のどちらでも同じに動きます。確認の作業が worker の記録として残り、hook は «worker の終了待ち» として扱います。
       - 失うもの: worker の種類が1つ増え、`next` の分かれ道、worker への頼み文、依頼ファイル、SKILL.md の PDH-verify-behavior の手順（今は PM の作業）が変わります。保守する仕組みが増え、「simple にする」に逆らいます。PM が PDH-verify-behavior 以外のステップ（反例を試すなど）で Agent を使えば、今までどおり3回止められます。
    3. PM が «PDH の外の作業を待っている» ことを記録する `pdh.py` のコマンドを足し、hook がそれを読む
       - 得るもの: engine によらず、どのステップでも使えます。
       - 失うもの: コマンドと記録が1つずつ増え、PM が待つ前に打ち、終わったら消す手順が増えます。LLM の PM が打ち忘れると今と同じく止められ、消し忘れると待っていないのに hook が止めなくなります（時間の上限が要ります）。「simple にする」に逆らいます。
    
    推奨の理由: Brief の「答えたあとは見張らずに待てる」を、PM の手順を増やさずに満たせるからです。止めるべき場面（agent の番で何も動いていない）では、今までどおり止めます。
    
    ## AC の全文（案1を選んだときの AC。2か3を選んだら書き直して合意を聞き直します）
    
    - Claude Code が Stop hook の入力の `background_tasks` に、`type` が `subagent` で `status` が `running` の項目を1つ以上渡したとき、Stop hook は何も出力しない（止めない）。`pdh.py status` の答えと、返答の `<request>` によらない。この終了では、hook が一時ディレクトリに置く記録（止めた回数、1回だけ止めた印、worker の終了待ちを始めた時刻）を書き換えも消しもしない
    - GitHub issue 191 の «再現»: PDH を入れた使い捨ての製品で、`status` が agent の番を返すチケットがあり、Claude Code（`claude -p`）の PM が `pdh.py status` を実行したあと Agent で subagent を起こして返答を終えると、subagent が動いているあいだに返答を何回終えても、Stop hook は1回も止めない。subagent が終わり、Claude Code がその知らせで PM を続けさせたあと、agent の番のまま返答を終えると、hook は直す前と同じく3回まで止める
    - 入力に `background_tasks` が無いとき（Codex CLI の入力と、それを渡さない版の Claude Code）と、`background_tasks` が `type` が `subagent` で `status` が `running` の項目を含む配列でないとき（空の配列、Claude Code が background の Bash に付ける `type` が `shell` の項目だけ、`status` が `running` でない項目だけ、配列でない値）は、Stop hook は直す前と同じに判断する
    - `INSTALL.md` の «Stop hook» の節の「次のどれかなら何もしない」に、1つ目の AC の場合と、subagent が終わると Claude Code がその知らせで agent を続けさせることを書く。`docs/known-limits.md` に、PM が、`type` が `subagent` でない Claude Code の background の作業（background の Bash に付ける `shell` を含む）か、Codex CLI の subagent の終わりを待つあいだは、直す前と同じく agent の番で3回まで止める制約の行を1つ足す
    
    ## 今回やらないこと
    
    - Codex CLI で subagent を待つ場面と、background の Bash を待つ場面は直しません（4つ目の AC の known-limits の行にします）。
    - worker の種類、`pdh.py` のコマンド、記録の形、SKILL.md の手順は変えません。`github-bot/` も変えません。
    
    ## 確かめられなかった前提
    
    - 会話の画面（対話の Claude Code）で同じ入力が来ること。`claude -p` では確かめました。対話の画面で試すには、使い捨てのフォルダを信頼する設定を利用者の Claude Code の設定に書く必要があるので、していません。
    - Claude Code が `status` に `running` 以外のどんな値を使うか（終わった subagent が一覧から消えることだけを見ました）。`running` 以外の値で動いている subagent があっても、今までどおり止めるだけで、新しい誤りは足しません。
    - Codex CLI で PM が subagent を待つあいだに Stop hook が走るか（Codex の信頼の設定を書き換えずには動かせないため）。
    
    ## PM が決まりで選んだこと
    
    - background の subagent だけを数え、background の Bash は AC に入れない（issue の起きることを直すのに要るものだけを AC に入れる、という PM の決まり）。
    - 止めずに通すとき、hook の記録に触れない。読み手（ac-read-1）が、記録を消すと worker の終了待ちの2時間の上限と1回だけの差し戻しが、subagent を挟むたびに数え直しになると指摘したため（今のチケットで直すのは要るものだけ、という Brief の費用の行）。
    - 終わらない subagent を待つあいだ hook が止めないことは、今の版でも3回止めたあとは通すので同じ動きです。起票も known-limits への記入もしません。
    - `next --alternatives` は回しません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    ## 返し方
    
    - `Q1=1`: 案1と上の AC で合意する。実装を始めます。
    - `Q1=2`: 案2にする。AC を書き直して、もう一度合意を聞きます。
    - `Q1=3`: 案3にする。同じく書き直して聞き直します。
    - AC の文を直したいときや、Bash を待つ場面も今回直したいときは、自由に書いてください。

## Q1 closed | human | 2026-12-09T06:53:17Z@f9413d5f5821e8bddf5c475b3141790b63afb431 | Q1. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件について、直し方を選び、完了条件（AC）に合意してください。
    Q680=1（原文: Q680=1）。依頼者の答え。案1（hook が background_tasks を読み、type が subagent で status が running の項目があるあいだは止めない）で、この AC に合意する。

## Q2 open | human | 2026-12-09T07:45:21Z#approval | Q2. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件の直しについて、候補版を閉じてよいかを決めてください。
    Q2. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件の直しについて、候補版を閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    - 対象: Claude Code を PM にして PDH のチケットを進める人。
    - できるようになったこと: PM が Agent で background の subagent を起こし、終わりを待つために返答を終えても、Stop hook は止めなくなりました。subagent が終わると Claude Code が終わりの知らせで PM を続けさせ、そのあと PM が agent の番のまま返答を終えると、hook は今までどおり3回まで止めます。
    - 仕組み: Claude Code が Stop hook の入力の `background_tasks` に `type` が `subagent`、`status` が `running` の項目を渡したときは、hook は `status` も返答の `<request>` も見ずに通します。止めた回数などの記録には触れません。
    - 変えたもの: `scripts/pdh-stop-hook.py`（7行）、`tests/test_stop_hook.py`（試験3つ）、`INSTALL.md` の Stop hook の節（1項目）、`docs/known-limits.md`（下の2行）。worker の種類、`pdh.py` のコマンド、記録の形、SKILL.md、`github-bot/` は変えていません。
    - 結果を左右した条件: Claude Code 2.1.340 の `claude -p`（claude-haiku-5-5）で確かめました。会話の画面（対話の Claude Code）では動かしていません。
    
    ## 利用者が確かめる方法
    
    - 本物の Claude Code で: 候補版のチケットの worktree で、`sh tickets/261209-052018-stop-hook-background-agent/tests/real-claude-background-agent.sh <commit> <空のディレクトリ>` を実行します（Claude Code にログイン済みで `claude` が PATH にあること。haiku で約2分かかります）。使い捨ての clone の製品で PM に Agent を起こさせ、最後に `summary:` の行を出します。候補版では `stops_while_subagent_running=1 blocked=0 stops_after=4 blocked=3`（動いているあいだは止めず、終わったあと3回止める）、直す前の `ac99058` では `stops_while_subagent_running=4 blocked=3 stops_after=4 blocked=3` でした。PM の返答の回数は LLM の動きで変わります。見るのは「動いているあいだの blocked が 0」かどうかです。
    - 試験で: `PYTHONPATH=. python3 -m unittest tests.test_stop_hook` が通ります（46件）。
    
    ## AC ごとの証拠
    
    - AC1（動いている subagent があれば止めない。status と `<request>` によらず、記録に触れない）: `test_running_background_subagent_allows_stop_on_any_turn` と `test_running_background_subagent_leaves_stop_records_untouched` が通りました（版 e3d1a1b。製品のコードと試験はそのあと変わっていません）。直す前の hook では2つとも落ちました。
    - AC2（issue の «再現» を本物の `claude -p` で）: 上の「本物の Claude Code で」の結果です（候補版 14dd7f0 の hook と、直す前の ac99058）。14dd7f0 から今の候補版までに hook と試験は変わっていません。
    - AC3（それ以外の入力は直す前と同じ）: `test_constraint_background_tasks_without_running_subagent_keep_stop_decisions`（欄が無い・空の配列・shell だけ・completed だけ・文字列・配列でない値・dict でない項目の7形と、agent の番・worker の終了待ち・人の番）が通りました。実装の worker は、21通りの入力で止める理由の全文が直す前と同じことを確かめました。Codex CLI 0.166.0 の Stop の入力に `background_tasks` が無いことは、本体の schema で確かめました。
    - AC4（INSTALL.md と known-limits）: 2つの文書をコードと照らして読み、同じでした。`python3 tools/check-links.py` は通りました。
    
    ## レビューの指摘と扱い
    
    - 差分レビュー（review-2、a7c5325）: 指摘なし（ok）。弱い所として「制約の試験は各形で最初の1回の終了だけを見ている」を挙げましたが、どの AC の違反でもないので直していません。
    - 反例（review-1、a7c5325）: 「subagent を起こす前に止められていた PM は、subagent が終わったあと3回止められない」を挙げ、PM が再現しました。subagent を起こす前に止められた回数が 0・1・2 回なら、終わったあと止める回数は 3・2・1 回です。合意した AC1（記録に触れない）を守ると起きる動きで、AC2 の場面（前に止められていない）では3回止めます。判定は accepted にし、直さずに known-limits に1行書きました。直す前の版でも、終わったあとに止める回数は、subagent が動いているあいだに何回返答を終えたかで変わります。
    - 反例の読み手は、Claude Code の本体の説明に `pending` の subagent もあると挙げました。AC3 のとおり、今までどおり止めます。同じ known-limits の行に書き足しました。
    
    ## 全体試験
    
    - `bash scripts/test-all.sh` は a7c5325 で通りました（test-all: all checks passed）。そのあと変わったのは `docs/known-limits.md` とチケットの記録だけです。
    
    ## 未確認のことと懸念
    
    - 会話の画面（対話の Claude Code）で同じ入力が来るか: 確かめていません。試すには、使い捨てのフォルダを信頼する設定を利用者の Claude Code の設定に書く必要があるためです。来なければ、今までどおり3回止めるだけです。見直すのは、対話の画面で Agent を待つあいだに止められたという報告が出たときです。
    - Codex CLI で PM が subagent を待つあいだに Stop hook が走るか: 確かめていません（Codex の信頼の設定を書き換えずには動かせないため）。走るなら、今までどおり3回止めます（known-limits の行）。
    - Claude Code がこの欄の形を変えた場合は、今までどおり止めるようになります（悪くても直す前と同じ）。
    
    ## 起票の候補
    
    なし。前からあるバグは見つけていません。利用者の入口の試験を作るときに2回やり直しましたが、どちらも試験の作り方の誤りで、製品の不具合ではありません（`progress.md` に書きました）。
    
    ## 閉じてよいか
    
    候補版は `6457ed4`（このチケットの worktree の HEAD）です。
    
    - `Q2=1`: この版で閉じてよい。下の known-limits の2行も受け入れる。
    - `Q2=2`: 差し戻す。直してほしいことを書いてください。known-limits の行のどちらかを受け入れない場合もこちらにし、どの行かを書いてください。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - PM が、`type` が `subagent` でない Claude Code の background の作業（background の Bash の `shell` を含む）か、`status` が `running` でない subagent（Claude Code 2.1.340 の本体の説明には `pending` もある。どの時点でそうなるかは未確認）か、Codex CLI の subagent の終わりを待つあいだ、Stop hook は従来どおり agent の番で3回まで止める。Codex CLI の Stop 入力には `background_tasks` が無い。background の Bash を数えると、dev server のように終わらないコマンドが動いているあいだ hook が止めなくなるため、対象から外している / PM が待つために返答を終えると、hook に続行を求められる / 無し / この形で止まって進まなかった会話が報告されたら、待っている作業の見分け方を見直す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_constraint_background_tasks_without_running_subagent_keep_stop_decisions`
    - Stop hook は、動いている subagent があって通した終了では、止めた回数の記録に触れない。そのため、subagent を起こす前の 10 分以内に止めた回数を、subagent が終わったあとの終了でも引き継ぐ（12/09 の GitHub issue 191 のチケットで、反例の読み手が見つけた） / subagent を起こす前に1回か2回止められていた PM が、subagent が終わったあと agent の番のまま返答を終えると、3回ではなく残りの回数だけ止められて通される / 無し / subagent が終わったあとに3回止められずに進まなかった会話が報告されたら、動いている subagent で通した終了で止めた回数だけを消す形を検討する / `scripts/pdh-stop-hook.py` の `decide`・`chain` / 見張り: `tests/test_stop_hook.py` の `test_running_background_subagent_leaves_stop_records_untouched`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6457ed4a3a86c9c7aface7a949c0cdb2fe19ea7b`。初回合意の版 `f491586b2a4080316fc42dd4969a15a27d656673`。
    - 全体試験を通した版（`suite-pass`）`a7c5325befabde5500c8a8f64c41d63ede86b980`。その版から候補版までに変わったファイルは `docs/known-limits.md`、`tickets/261209-052018-stop-hook-background-agent/evidence.md`、`tickets/261209-052018-stop-hook-background-agent/progress.md`、`tickets/261209-052018-stop-hook-background-agent/suite-pass`、`tickets/261209-052018-stop-hook-background-agent/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-09T09:38:19Z@74628afb0700965faa0487255b2c8dd88800716e | Q2. PDH（GitHub issue 191）: PM が Claude Code の Agent に作業を任せて待っているあいだも Stop hook が «まだ止まれません» を3回ずつ返す件の直しについて、候補版を閉じてよいかを決めてください。
    Q681=1（記録の Q2。依頼者の原文:「推奨」。会話の推奨は Q681=1）。依頼者の答え。承認する。known-limits に足した2行（running でない subagent・subagent でない background の作業・Codex CLI の subagent は従来どおり3回止める行と、subagent を起こす前の止めた回数を引き継ぐ行）も受け入れる。

