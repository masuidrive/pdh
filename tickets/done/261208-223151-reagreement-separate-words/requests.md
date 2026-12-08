## Q1 open | human | 2026-12-08T22:37:50Z#human-agreement | PDH の GitHub issue 169（再合意の依頼の案内）: 完了条件（AC）に合意してください。
    PDH の GitHub issue 169（再合意の依頼の案内）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    合意のあとに AC を変えるとき、PM は依頼者に再合意を求めます。初回合意を聞く番では、GitHub issue 156 の直し（97f038f）から、`pdh.py status` と `pdh.py next` が「依頼者がすでに決めた向きの写しと PM の解釈を見出しで分け、依頼者の言葉に出典を添える」と案内します。再合意を求める番では、この案内が出ません（main a002de1 の使い捨ての製品で、合意のあとに scope を変えた番、Brief を変えた番、`など` を含む AC で再合意を記録した番の3つで確かめました）。依頼者は、再合意の依頼のどこが自分の決めたことで、どこが PM の解釈かを自分で見分けることになります。見分けられないまま答えると、選んでいない範囲の変更を受け入れることがあります（Brief の許せない失敗「合意のあとで、頼んだ人が選んでいないのに範囲を変えられる」）。
    
    ## 依頼者がすでに決めたこと（出典つき）
    - 「GitHub issue 169 は GitHub issue 170 が閉じたあと直す」（12/09、会話の Q469=1）。直し方は決めていません。
    - GitHub issue 156 の向き（12/08、会話の Q370=1）:「人が答える形は変えない。そのうえで答えやすくする。合意の依頼では、依頼者がすでに言葉で決めた向き（issue の本文に書いた直し方、前の問いの答え）と、PM が解釈して足した部分を分けて示す」。
    - 依頼者の決まり:「coding botは触らなくていい」（`github-bot/` は変えません）。
    
    ## issue の本文（監督か PM が書いたもの。依頼者の言葉ではありません）
    - 「再合意でも、どこが依頼者の決めたことで、どこが PM の解釈なのかが分かるよう、同じ案内が出るはず」。
    
    ## PM の解釈と案（ここから下は PM が足したもの）
    誰が何をできるようになるか: PDH で動く PM は、再合意を求める番でも初回合意と同じ案内を受け取ります。依頼者は、再合意の問いのどこが自分の言葉の写しかを見分けやすくなります。PM が実際に分けて書くかは LLM が書く所で、保証できません。AC が保証するのは案内が出ることまでです（初回合意の GitHub issue 156 の直しと同じです）。
    
    AC の全文:
    - AC1: このチケットの版の PDH を入れた製品で、`pdh.py status` と `pdh.py next` が、1行目に `step=PDH-agree-scope` と `waiting=agent` を含み、`合意した版の Brief・scope・ac-check（` で始まる `missing:` の行を返す番（初回合意のあとに再合意を求める番）では、どちらも、初回合意を聞く番に出る `needs: 合意の依頼では、依頼者がすでに言葉で決めた向き（依頼の原文、issue の本文に書いた直し方、前の問いの答え）を写した部分と、PM が解釈して足した部分を見出しを分けて示す。依頼者の言葉には出典（どの文書か、どの問いの答えか）を添える` の行の `合意の依頼では、` を `再合意の依頼では、` に替えた `needs:` の行を出す。
    - AC2: このチケットの版の配布元の `USAGE.md`（製品には `pdh/USAGE.md` として入る）の「実装中にACを見直すとき」の手順2（再合意を聞く問いの書き方）に、再合意の問いでは、依頼者がすでに言葉で決めた向き（依頼の原文、issue の本文に書いた直し方、前の問いの答え）を写した部分と、PM が解釈して足した部分を見出しを分けて示し、依頼者の言葉には出典（どの文書か、どの問いの答えか）を添える、という文がある。
    
    AC2 を足した理由: AC2 は issue の本文にはなく、PM が足しました。`USAGE.md` と `skills/pdh/SKILL.md` は「依頼者が変更を選んでから scope を改訂する」順を書いています。この順では、再合意を聞く時点で scope はまだ変わっておらず、`status` と `next` は再合意を求める番を返しません（実装やレビューの番のままです）。AC1 だけだと、案内は scope を先に書き換えたときにしか PM に届きません。
    
    PM が決まりで選んだこと:
    - AC の読み手の指摘のうち、「何が出れば案内したと言えるかが文字列で決まっていない」と「どの `USAGE.md` か」は AC の文を直しました。
    - `USAGE.md` の同じ節の Q3 の例は書き直しません。その例で写す依頼者の言葉は元の AC の文だけで、例はすでにそれを引いています。
    - 読み手が挙げた「再合意の番には、依頼を `pdh.py request open` で開く案内が無い」は、直す前の版から同じで、issue 169 とは別のことです。AC には入れず、起票の候補として監督に報告します（この repo では PM は GitHub に書き込みません）。
    
    今回やらないこと: 人が答える形や `re-agreement` の行の欄を変えること。ステップ・記録の種類・読み手を足すこと。依頼の本文を `request open` が機械で分けること。`skills/pdh/SKILL.md`、`scripts/report-prompt.txt`、`github-bot/` を変えること。
    
    確かめられなかった前提: ありません（AC1 と AC2 の前提は、コードと使い捨ての製品の出力、`USAGE.md` の文で確かめました）。
    
    **依頼と返し方**
    - `Q1=1`（推奨）: AC1 と AC2 で進める。`USAGE.md` の順（選んでもらってから改訂する）で進める PM にも案内が届き、Brief の許せない失敗「選んでいないのに範囲を変えられる」を防ぐ範囲が、問いを書く両方の順に広がります。足すのは `USAGE.md` の1文だけです。
    - `Q1=2`: AC1 だけで進める（`USAGE.md` は変えない）。issue の本文の範囲だけを直します。scope を書き換えてから聞く順の PM にしか案内が届きません。
    - そのほかの直し方があれば、自由に書いてください。
    
    返事を受けたら、合意を記録して `./ticket.sh start` し、実装に進みます。

## Q1 closed | human | 2026-12-08T22:38:51Z@ad1e95edb4efef6730538edc9327544aa0f924c0 | PDH の GitHub issue 169（再合意の依頼の案内）: 完了条件（AC）に合意してください。
    Q620=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) AC1 は issue 169 の『起きること』（再合意を求める番で、status と next が依頼者の言葉と PM の解釈を分けるよう案内しない）を、初回合意の番の案内（#156）と同じ文で直すもの。issue の本文が『再合意でも同じ案内が出るはず』と書いている。(2) AC2 は、読み手 ac-read-1 の指摘 (a)(g)（USAGE.md の順では、PM が再合意の問いを書く時点で status が再合意の番を返さず、AC1 の案内が届かない）から足したもの。問いを書く手順の USAGE.md に1文足すだけで、issue の『1回の損失』（依頼者が自分で見分ける手間、決めていない範囲を受け入れること）を避けるのに要る。読み手の指摘で AC を直すのは PM 共通の決まりの読み手の扱いのとおり。(3) 依頼者は Q469=1 で『#169 は #170 が閉じたあと直す』と決めている。(4) Brief と PRINCIPLES の差分は無い。(5) 監督が確かめた: scope.md の2つの AC が依頼の文と同じ、ac-check 2行と ac-read 1行がある、scope.md に『など』は無い。

## Q2 open | human | 2026-12-08T23:14:15Z#approval | PDH の GitHub issue 169（再合意の依頼の案内）: 候補版 45a90ea を閉じてよいか決めてください。
    PDH の GitHub issue 169（再合意の依頼の案内）: 候補版 45a90ea を閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で動く PM（Claude Code と Codex CLI。会話でも GitHub の bot でも、同じ `pdh.py status`・`pdh.py next` の出力に従う）。
    
    - 合意のあとに Brief か `scope.md` を変えて再合意を求める番で、`pdh.py status` と `pdh.py next` の `needs:` に、初回合意の番と同じ案内が出るようになりました。案内の書き出しだけが「再合意の依頼では、」に替わっています。中身は、依頼者がすでに決めた向きの写しと PM の解釈を見出しで分け、依頼者の言葉に出典を添える、です。これまでは、この番の `status` に `needs:` の行は1つも出ていませんでした。
    - 配布元の `USAGE.md` の「実装中にACを見直すとき」の手順2（再合意を聞く問いの書き方）に、同じ案内の文を足しました。`USAGE.md` の順（依頼者が選んでから scope を改訂する）で進めると、問いを書く時点では `status` がまだ再合意の番を返しません。その順の PM にも案内が届くようにするためです。
    - PM が実際に分けて書くかは保証できません（LLM が書く所です）。保証されるのは案内が出ることまでで、初回合意の直し（GitHub issue 156）と同じです。
    
    変えたファイル（製品）: `scripts/pdh_status.py`（`forms` の分岐1つと、2つの文を1つの変数から作る所）、`USAGE.md`（1文）、`tests/gate/test_pdh_status.py`（試験）。`github-bot/`、`skills/pdh/SKILL.md`、`scripts/report-prompt.txt` は変えていません。
    
    ## AC ごとの確かめ
    
    - AC1（`status` と `next` の `needs:` の案内）: 確かめた版は 8e2a8af と 43d2317（製品は同じ）。使い捨ての製品で3つの番を確かめました。合意のあとに scope を変えた番、Brief を変えた番、`など` を含む AC で再合意を記録した番です。どの番でも、`status` と `next` の両方に、初回合意の行の書き出しを替えた文と一字も違わない行がちょうど1つ出ました。初回合意の番の文は変わらず、合意の前の番に再合意の行は出ません。試験は7件で、`evidence.md` の AC1 の行と `coverage.tsv` の C1 にあります。初回合意の版の scripts で回すと、再合意の行を照らす4件が落ちます。
    - AC2（`USAGE.md` の手順2の文）: 確かめた版は 8e2a8af。手順2（`2. ` から `3. ` の手前まで）に文がそのまま入っていることを、チケットの試験 `tests/usage_169.py` で照らしました。初回合意の版では落ちます。見出しのアンカーは変わらず、SKILL.md と brief.md からのリンクの試験と `check-links.py` も通りました（`evidence.md` の AC2 の行、`coverage.tsv` の C2）。
    
    利用者が確かめる方法: worktree で `bash tickets/261208-223151-reagreement-separate-words/tests/gate-junit.sh "$PWD/r.xml" test_pdh_status.StatusTest.test_scope_changed_after_the_agreement test_pdh_status.StatusTest.test_brief_changed_after_the_agreement tickets/261208-223151-reagreement-separate-words/tests/usage_169.py` を打ち、`OK` が出れば成功です。`GATE_SCRIPTS_REVISION=8cb8675` を前に付けて同じものを打つと、直す前の版で落ちることが見えます。3つの番の実際の出力は `python3 -B tickets/261208-223151-reagreement-separate-words/tests/repro_169.py <shared gate の配置>` で出ます。
    
    ## レビューと全体試験
    
    - 反例の読み手（review-1）: AC を満たさない場面はありませんでした。試した場面は、何もしていないとき、`next --alternatives`、`next --request`、依頼を閉じたあとの4つです（判定 ok）。
    - 差分の読み手（review-2）: 指摘なし（判定 ok）。
    - 読み手が AC の外で挙げたことは2つで、どちらも直していません。
      - `USAGE.md` の Q3 の例が分けていないこと: 例で写す依頼者の言葉は元の AC だけで、すでに引いています。AC の読み手の指摘のときと同じ扱いです。
      - チケットの試験の道具 `gate-junit.sh` に相対パスを渡すと最後に落ちること: 製品には入らないものです。
    - 全体試験: 43d2317 で `test-all: all checks passed`（exit 0）。そこから候補版までに変わったのはチケットの記録だけです。
    
    ## 未確認のことと引き継ぎ
    
    - `install.py` で実際に入れた製品では試していません。試したのは、shared gate と同じ配置の使い捨ての製品だけです。
    - 起票の候補が1件あります。再合意の番には、依頼を `pdh.py request open` で開く `needs:` の行がありません（初回合意の番にはあります）。直す前の版から同じで、issue 169 とは別のことです。頻度は、合意のあとに AC を変えるたびです。1回の損失は、PM が `request open` を使わずに会話へ直接書くと、依頼と返事が `requests.md` に残らないことです。見直すのは、再合意の依頼が `requests.md` に無いチケットが見つかったときか、返事の記録のチケット（GitHub issue 174・176）が閉じたときです。監督が、閉じるときに行き先を決めます。
    - checklist で変えたことはありません（Q473 の記録は `progress.md` にあります）。
    
    ## 閉じてよいか
    
    候補版 `45a90ea26e7698373d2ba0c3153bd02e64eddbaa` を閉じてよいかを決めてください。
    
    - `Q2=1`: この版で閉じてよい。
    - `Q2=2`: 差し戻す（理由を添えてください。実装か証拠の番に戻ります）。
    
    返事を受けたら、承認を `progress.md` に記録します。`./ticket.sh close` は、監督から close の番が渡されてから打ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `45a90ea26e7698373d2ba0c3153bd02e64eddbaa`。初回合意の版 `8cb8675128aebdc2ab5b2928bfda66d5e32d1227`。
    - 全体試験を通した版（`suite-pass`）`43d231706e6151a09f668d56521a02f44dbda586`。その版から候補版までに変わったファイルは `tickets/261208-223151-reagreement-separate-words/evidence.md`、`tickets/261208-223151-reagreement-separate-words/progress.md`、`tickets/261208-223151-reagreement-separate-words/suite-pass`、`tickets/261208-223151-reagreement-separate-words/ticket.md`、`tickets/261208-223151-reagreement-separate-words/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-08T23:15:46Z@8133e5176365f84cae97a6dc51579c31cc03814c | PDH の GitHub issue 169（再合意の依頼の案内）: 候補版 45a90ea を閉じてよいか決めてください。
    Q621=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は USAGE.md の1文・scripts/pdh_status.py・tests/gate/test_pdh_status.py で、AC1・AC2 と合う。Brief・PRINCIPLES・known-limits・github-bot/・pdh/ の差分は無い。(2) git merge-tree で main とも、並行している #172・#178・#180 の branch ともぶつからない。(3) チケットの gate-junit.sh で再合意の番の5件を回すと、GATE_SCRIPTS_REVISION=45a90ea では通り、8cb8675（初回合意の版）では落ちる（failures=10）。USAGE.md の手順2の文は候補版にあり、8cb8675 には無い。(4) 全体試験 suite-1 は 43d2317 で rc 0（test-all: all checks passed）、43d2317 と候補版は tickets の外で同じ。(5) scope.md に『など』は無い。依頼者は Q469=1 で #169 を #170 のあとに直すと決めている。

