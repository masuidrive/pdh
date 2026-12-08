## Q1 open | human | 2026-12-07T23:16:33Z#human-agreement | Q1. PDH の GitHub issue 143（AC の開いた書き方が合意を通る。Brief の書き方の決まりに具体例が残る）: 完了条件（AC）に合意してください。
    Q1. PDH の GitHub issue 143（AC の開いた書き方が合意を通る。Brief の書き方の決まりに具体例が残る）: 完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    GitHub issue 138・139 のチケットでは、合意した AC が範囲を開いたままでした。そのため、完了の承認を2回差し戻し、閉じるまでに約1時間15分かかりました。
    - 1回目: 「bash か sh を指す（… など）」の「など」に、反例の読み手が挙げた形が入ると読めた。
    - 2回目: オプションの一覧に、コードが調べないものが入っていた。
    
    今の PDH は、AC の文の中身を見ません。使い捨ての製品で、「など」を含む AC と ac-check・ac-read の行を置くと、`status` と `next` はそのまま合意を聞く番を返しました（再現した）。
    あわせて、Brief の書き方の決まり（`skills/pdh/references/brief.md` の9行）には「製品の判断が変わる具体例も書く」が残っています。pdh 自身の Brief には、具体例にあたる文がありません。
    
    ## このチケットが終わると、誰が何をできるようになるか
    
    - 依頼者: 「など」で範囲を開いた AC に合意を求められなくなります。PM が AC を書いた時点で、`status` と `next` が直す行を PM に返すので、人に聞く前に直ります。
    - 依頼者: このチケットの版で合意したチケットは、合意した版の AC に「など」があると `ready` で止まり、閉じられません。前の版で合意した作業中のチケットは、今までどおり進みます。
    - PM: 読み手の指摘で AC を書き直す番に、`next` が「依頼を果たすのに要るものだけを AC に挙げる」と示します。
    - 製品の PM: Brief を作るときに、手本の pdh 自身の Brief に無い「具体例」を書くよう求められなくなります。
    
    ## AC の全文
    
    1. このチケットの版の PDH を入れた製品で、初回合意（`first-agreement` の行）を記録する前のチケットの `scope.md` に、`など` を含む AC の行（`- ` で始まる行。行の中のバッククォートを前から2つずつ組にし、その組の間は調べない）が1行でもあると、`ac-check` と `ac-read` の行の有無によらず、`pdh.py status` と `pdh.py next` は1行目に `step=PDH-agree-scope waiting=agent` を返し、人に合意を聞く番（`waiting=human`）にならない。`status` と `next` の `missing:` の行には、`など` を含む AC の行がすべて入る。`status` の `next:` の行と `next` の `needs:` の行は、`など` を消して AC に入る形を全部書くか入る形を決める条件を書くこと、ファイルや画面の文をそのまま引く部分はバッククォートで囲むこと、直したら commit することを言う。その間、`next` は AC の読み手（`ac-read`）を起こさない。`など` を含む AC の行が無ければ、`status` と `next` の1行目は前の版（main 6375771 の scripts）と同じ。
    2. このチケットの版の PDH で初回合意を記録したチケット（`first-agreement` の行が指す commit の `pdh/scripts/pdh.py` が、このチケットで足す検査を持つもの）では、合意した版（`re-agreement` の行があれば最後の再合意の版）の `scope.md` に、1つ目の AC の形で `など` を含む AC の行があると、`pdh.py ready` は 0 以外で終わってその AC の行を出し、`pdh.py status` は1行目に `step=PDH-agree-scope waiting=agent` を返して、`missing:` の行にその AC の行を出す。`first-agreement` の行が指す commit の PDH がこの検査を持たないチケット（前の版の PDH で初回合意したもの）では、AC の行に `など` があっても、`status`・`next`・`ready` の結果は前の版（main 6375771 の scripts）と同じ。
    3. このチケットの版の PDH を入れた製品で、初回合意の前に、`など` を含む AC の行が無く `ac-read` の行が無いとき、`pdh.py status` と、worker を起こさずに返す `pdh.py next`（`ac-check` の行が欠けているときと、AC の読み手の結果を受け取ったあと）が出す `needs:` の行のうち `ac-read` の行の形を示す行は、「読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる」を含む。その行が今言うこと（読み手が挙げた場面のうち依頼を果たすのに要る場面だけを AC に入れ、ほかは known-limits に書くか起票の候補にし、どちらにしたかを処置の欄に書いて、依頼者への問いにはしない）は変わらない。
    4. 配布元のルートの `skills/pdh/references/brief.md` の9行「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。」が「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約も書く。」に変わっている。brief.md のほかの行と、ルートの `product-brief.md`（pdh 自身の Brief）と `skills/pdh/SKILL.md` は変わらない（この repo に導入済みの写し `pdh/` は、このチケットでは変えず、閉じたあとに入れ替える）。
    5. このチケットの版の PDH を `install.py` で新しく入れた製品と、前の版（main 6375771）の PDH を入れてからこのチケットの版に入れ替えた製品の両方で、`pdh/skills/pdh/references/brief.md` と、Claude Code と Codex のスキルのリンク（`.claude/skills/pdh`、`.agents/skills/pdh`）から読む `references/brief.md` が、4つ目の AC の新しい文を持ち、古い文を持たない。入れ替えのあと、もう一度 `install.py --check` を実行すると「PDH already up to date」を返す。
    
    ## 今回やらないこと
    
    - 数えるのは AC の行の「など」だけです。「等」「たとえば」「といった」「ほか」で開いた AC、字下げした行は数えません。再合意の版の「など」は、再合意を記録したあとに `status` と `ready` が見つけます（人に聞く前ではありません）。この範囲は `docs/known-limits.md` に1行書きます。
    - AC が依頼に要る以上のものを挙げているか（2回目の差し戻しの形）は、数えられません。合意の前にはコードが無く、AC の読み手は PM が書き直す前の文を読むためです。3つ目の AC の文で PM に示すだけです。
    - ステップと読み手は足しません。AC の読み手に頼む文も変えません。
    - pdh 自身の `product-brief.md`、`skills/pdh/SKILL.md`、`github-bot/` は変えません。
    - この repo に入れた写し `pdh/` は、閉じたあとに入れ替えます。それまで、この repo のチケットにはこの検査が当たりません。
    
    ## 確かめられなかった前提
    
    - ありません。AC ごとの前提は、コードと使い捨ての製品で確かめました（`progress.md` の ac-check の行）。
    
    ## PM が決まりで選んだこと（聞かずに選びました）
    
    - 読み手に指摘させる形ではなく、`status`・`next`・`ready` が数える形にしました（AGENTS.md「人が従う文より、`checks/` や `ready` が数える形を先に検討する」）。issue 138・139 では、AC の読み手は「など」のある AC を読んでも指摘しませんでした。さらに、PM が読み手のあとに書き直した文にも「など」が入り、それはどの読み手も読んでいません。合意した版を数えれば、両方とも見つかります。
    - 数えるのは「など」だけにしました（AGENTS.md「規則を足す前に、その規則が無いと失敗する場面を1つ再現できるか確かめる」）。再現できたのは「など」だけです。
    - バッククォートで囲んだ部分は数えません。画面の文言やコマンドをそのまま約束する AC を書けるようにするためです。直し方の案内にもそう書きます。
    - Brief の書き方の決まりは、pdh 自身の Brief に合わせる側にしました（あなたが GitHub issue 136 で選んだ Q260=1 と同じ向き）。`product-brief.md` は変えません。
    - 前の版で合意したチケットは結果を変えません（Brief の外部制約「PDH を新しいバージョンに入れ替えたりできる」）。
    - AC の読み手の指摘のうち、AC の文の誤り（`next` の出力に無い行を書いていた、引用の行で原文を変えさせる案内、文言の判断が割れる書き方、`next` が案内を出す状態）は直しました。読み手が挙げたほかの場面（再合意を聞く前の検査、「など」以外の言い方、字下げした行）は、AC に入れず known-limits に書きます。issue 138・139 の2回の差し戻しは、どちらも初回合意の文だったからです。
    
    ## 依頼と返し方
    
    - Q1=1（推奨）: この AC で合意して進める。理由: Brief の許せない失敗「満たしていない AC があるのに完了と言われる」「AC に要る以上の時間をかけられる」の元になった、範囲の開いた AC が、人に合意を聞く前に PM に戻ります。前の版で合意した作業中のチケットは止めません。
    - Q1=2: AC を直してから合意する。直したい所を書いてください。
    
    1 なら、合意を記録して実装に進みます。2 なら、AC を直してもう一度聞きます。

## Q1 closed | human | 2026-12-07T23:17:53Z@bf876e744e403600fa36edfa583705989ee56dfb | Q1. PDH の GitHub issue 143（AC の開いた書き方が合意を通る。Brief の書き方の決まりに具体例が残る）: 完了条件（AC）に合意してください。
    Q1（会話の Q330）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言い、#143 を進めると決めた。選んだ理由: AC は5つとも閉じた言い方で、数えるのは AC の行のバッククォートの外の「など」だけ（再現できたもの、AGENTS.md の決まり）。人が従う文より数える形を選び、ステップと読み手を足さない。前の版で合意したチケットの結果を変えない。brief.md は依頼者の Q260=1 と同じ向き。known-limits に足す1行（「など」以外の言い方と字下げした行を数えない、再合意の版は記録のあとに見つける）は、前の版より悪くなる場面を作らないので監督が受け入れた（依頼者には完了の承認のときに見せる）

## Q2 open | human | 2026-12-08T00:24:20Z#approval | PDH の GitHub issue 143（AC の範囲を「など」で開いたまま合意を聞かない。Brief の書き方の決まりから具体例を外す）: 候補版 64bc39f を閉じてよいか、完了を承認してください。
    PDH の GitHub issue 143（AC の範囲を「など」で開いたまま合意を聞かない。Brief の書き方の決まりから具体例を外す）: 候補版 64bc39f を閉じてよいか、完了を承認してください。
    
    記録の番号 Q2 は、会話の Q331 にあたります。
    
    **このチケットで達成したこと**
    
    対象は、このチケットの版の PDH を入れた製品で AC を書く PM と、合意と完了の承認に答える依頼者です。
    
    - 合意の前: AC（`scope.md` の `- ` で始まる行）のバッククォートの外に「など」があると、`pdh.py status` と `pdh.py next` は1行目に `step=PDH-agree-scope waiting=agent` を返します。`missing:` にはその行がすべて入り、直し方も出ます。直し方は次の3つです。
      - 「など」を消して、AC に入る形を全部書くか、入る形を決める条件を書く。
      - ファイルや画面の文をそのまま引く部分はバッククォートで囲む。
      - 直したら commit する。
    - このとき `next` は AC の読み手を起こさず、人に合意を聞く番にもなりません。PM が人宛ての依頼を先に開いていても、読み手が走っている途中や結果を受け取る前でも同じです。
    - この版で合意したチケット: 合意した版（再合意の版）の AC に「など」があれば、`pdh.py ready` が 0 以外で止まり、その行を出します。`status` も同じ1行目でその行を返します。人宛ての依頼や worker の待ちがあっても同じです。
    - 前の版で合意した作業中のチケット: 「など」があっても、`status`・`next`・`ready` の結果は前の版（main 6375771）と同じです。
    - PM が AC の読み手の指摘で AC を書き直す番に、`ac-read` の行の形を示す `needs:` の行が「読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる」と示します。今までの案内は残しています。
    - Brief の書き方の決まり（`skills/pdh/references/brief.md` の9行）を、pdh 自身の Brief に合わせました（GitHub issue 136 の Q260=1 と同じ向き）。
      - 前: 「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約と、製品の判断が変わる具体例も書く。」
      - 後: 「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約も書く。」
    
    製品の変更は次のとおりです（cf012e5、0a20d53、33625f6）。
    
    - `scripts/pdh.py`: 検査を足した。`status` と `ready` が同じ関数を通る。
    - `scripts/pdh_status.py`・`scripts/pdh_next.py`: 上の状態で返す番と案内を変えた。
    - `skills/pdh/references/brief.md`: 9行の1行。
    - `scripts/README.md`: 検査の表に1行。
    - `docs/known-limits.md`: 1行（下に全文）。
    - `tests/gate/test_pdh_status.py`: 試験を7件足し、brief.md の文と `ac-read` の案内を確かめる2か所を新しい文に合わせた。
    
    ルートの `product-brief.md`、`skills/pdh/SKILL.md`、`github-bot/`、この repo の写し `pdh/` は変えていません。DB の変更と、コマンドの引数の変更はありません。
    
    **AC ごとの確かめ方と版**
    
    確かめた版は、AC1〜AC5 とも 509ed4b（製品は 33625f6 と同じ）です。gate の試験は、全体試験と同じ写し方で、候補の `scripts/` を使い捨ての製品の `pdh/scripts/` に置いて回しました。
    
    - AC1（合意の前の「など」で PM の番を返す）: 次の試験が通りました。
      - `test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked`: `ac-check` の行なし、`ac-check` あり `ac-read` なし、両方あり、の3つの記録とも、`status` と `next` が終了コード 0・`waiting=agent` を返した。`missing:` に「など」の2行、直し方の3つが入り、読み手は起きなかった。バッククォートの中だけの「など」は数えなかった。
      - `test_open_ac_range_takes_priority_over_an_open_human_request` と `test_open_ac_range_takes_priority_over_a_running_or_unreceived_reader`: 人宛ての依頼を開いた状態、読み手が走っている途中と結果を受け取る前でも、同じ答えだった。
      - `test_closed_ac_keeps_the_first_lines_from_the_former_version`: 「など」の無い AC の1行目と終了コードは、6375771 の scripts と同じだった。
      - 6375771 の scripts では、同じ場面で `waiting=human` を返して落ちた（`test_former_version_reproduces_the_open_ac_failure`）。
      - PM の手での確かめ: 利用者と同じ入口（`install.py`）で、0a20d53 と 3d4e9f3（製品は 33625f6 と同じ）を入れた使い捨ての製品を作った。「- 一覧に名前などを表示する」と、その ac-check の行を書き、人宛ての依頼を開いてから `status` と `next` を打った。どちらも終了コード 0・`waiting=agent` で、`missing:` にその行が出た。
    - AC2（この版で合意したチケットは `ready` で止まり、前の版の合意は変えない）: 次の試験が通りました。
      - `test_open_ac_range_stops_status_and_ready_at_the_agreed_scope`: 合意した版に「など」がある場合と、再合意の版にだけある場合の両方で、`ready` は 0 以外でその行を出し、`status` は `waiting=agent` で `missing:` にその行を出した。
      - `test_reagreed_open_ac_range_takes_priority_over_an_open_human_request` と `..._over_a_running_or_unreceived_worker`: 人宛ての依頼、worker の実行中と結果を受け取る前でも同じだった。
      - `test_agreement_made_with_the_former_version_keeps_status_next_and_ready`: 6375771 で合意して候補に入れ替えたチケットでは、`status`・`next`・`ready` の1行目と終了コードが 6375771 と同じで、`ready` は 0 だった。
    - AC3（読み手の指摘で書き直すときの案内）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write`（`ac-check` の行が欠けているとき）と `test_agreement_gets_one_reader_and_then_waits_for_the_human`（読み手の結果を受け取ったあと）が通りました。足した句と今までの5つの句がありました。
    - AC4（brief.md の1行だけ）: `test_brief_changes_only_the_agreed_line` が通りました。brief.md は初回合意 c4e28fd の9行だけを替えたものと同じで、`product-brief.md`・`SKILL.md`・写しの `pdh/` には差分がありませんでした。SkillTest も通りました。
    - AC5（新しく入れた製品と入れ替えた製品に届く）: `test_install_and_update_deliver_the_new_brief_guide` が通りました。候補を新しく入れた製品と、6375771 から入れ替えた製品の両方で、`pdh/`・`.claude/skills/pdh`・`.agents/skills/pdh` の brief.md が新しい文だけを持ち、2回目の `install.py --check` は「PDH already up to date」でした。codex を PATH から外し、`OPENAI_API_KEY` を外して動かしました。`~/.codex/config.toml` は変わっていません。
    - 通常の試験: 全体試験（`bash scripts/test-all.sh`）が 1231e03（製品は 33625f6 と同じ）で通りました（`suite-pass`）。SKIP は前からある「AC5 旧版比較 16 件」だけで、この環境の `ps` が `-o sid=` を受け付けないためです。
    - チケット試験を候補版 64bc39f で回し、5件とも通りました。
    
    **利用者が確かめる方法**
    
    - まとめて確かめる: 配布元の repo で `bash tickets/261207-231030-ac-range-closed-before-agreement/tests/test-ticket-local.sh 64bc39f` を実行します（使い捨ての製品をチケットの `tmp/` の下に作ります。手元で約35秒）。`Ran 5 tests` のあとに `OK` が出れば成功です。
    - 手で確かめる:
      1. `product-brief.md` だけを commit した空の repo に、`python3 <候補版の clone>/install.py --target <その repo>` で入れて commit する。
      2. `./ticket.sh new try-range` で起票し、チケットの `scope.md` に `- 一覧に名前などを表示する` と書いて commit する。
      3. `python3 pdh/scripts/pdh.py status --ticket-dir tickets/<起票したチケット>` を打つ。1行目が `step=PDH-agree-scope waiting=agent`、`missing:` に「`など` で範囲が開いている AC: - 一覧に名前などを表示する」と出れば成功です。
      4. その行を `- 一覧に名前と日付を表示する` に直して commit すると、`missing:` は ac-check の行の欠けに変わります。
    - 決まりの文: 候補版の `skills/pdh/references/brief.md` の9行を開き、上の「後」の文があれば成功です。
    
    **読み手の指摘と扱い**
    
    - 合意の前の AC の読み手（ac-read-1）: AC の文の誤りの指摘4つは、合意の前に直しました。
      - `next` の出力に無い行を書いていた。
      - 引用の行で、原文を変えさせる案内になっていた。
      - 文言の判断が割れる書き方だった。
      - `next` が案内を出す状態を書いていなかった。
      
      読み手が挙げたほかの場面（再合意を聞く前の検査、「など」以外の言い方、字下げした行）は、合意の依頼（Q330）に書いたとおり AC に入れず、known-limits に書きました。
    - 反例の読み手（review-1）は、1つ目の AC を満たさない場面を見つけました。合意の前に人宛ての依頼を開くと、`status` と `next` が `waiting=human` を返し、`missing:` から「など」の行が消えました。
      - 扱い: 前の版でも人の番を返しますが、受け入れず 0a20d53 で直しました。AC の文は「1行でもあると waiting=agent」と条件を付けていないためです。
      - コードを読むと、読み手が走っている途中と結果を受け取る前も同じ形だったので、同じ commit で直しました。
      - 合意のあと（2つ目の AC）にも同じ形があり、PM がコードを読んで見つけました。これは 33625f6 で直しました。
      - どの直しにも試験を足し、直す前の版で落ちることを確かめています。
    - 差分の読み手: review-2（差分の全体）にも review-3（直しの差分）にも、指摘はありませんでした。
      - review-3 は、AC に無い使い方として1つ挙げました。合意のあとの範囲が開いた状態で `next --request` か `--alternatives` を渡すと、記録の値が `out-of-order` から `needs-pm` に変わります。どちらでも worker は起こしません。AC を満たさない場面ではないので、直していません。
    
    **known-limits に足した1行（監督の Claude が依頼者に代わって受け入れました。ここで見せます）**
    
    - 数えるのは、`- ` で始まる AC の行の、バッククォートの外の「など」だけです。「等」「たとえば」「といった」「ほか」と、字下げした行は数えません。
    - 再合意の版の「など」は、再合意を記録したあとに `status` と `ready` が見つけます。再合意を聞く前には検査が入りません。
    - 回避: PM が合意を聞く前に AC の範囲を確かめる。
    - 再判断条件: ほかの言い方で範囲が開いた AC のために、直しが続いた例が報告されたら。
    - 12/08 に監督の Claude が受け入れました（GitHub issue 143）。
    
    **未確認の条件と引き継ぎ**
    
    - 試したのは macOS の手元だけです。次は試していません。
      - Linux と Docker での全体試験。
      - GitHub の bot と、Codex CLI を PM にしたときの動き。
    - 合意のあとに PM が範囲を直し、再合意を聞く依頼を開いたときは、人の番になります（再合意を聞く今の流れ）。review-3 がコードを読んで判断しただけで、試験は回していません。
    - 並行するチケット（GitHub issue 142）が、同じ `scripts/pdh.py`・`scripts/pdh_status.py`・`tests/gate/test_pdh_status.py` を変えています。閉じる前に監督が両方を合わせて確かめます。
    - 閉じたあとに、この repo に入れた写し `pdh/` を閉じた版に入れ替えます。それまで、この repo のチケットにはこの検査が当たりません。
    - 起票の候補: ありません。
    
    **依頼と返し方**
    
    1. (推奨) **候補版 64bc39f で閉じてよい**。承認を記録し、監督の指示する順で `./ticket.sh close` を行い、この repo の `pdh/` を入れ替えます。推す理由は2つです。
       - AC ごとに証拠と確かめた版がそろっています（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」に当たらない）。
       - 反例の読み手が見つけた AC を満たさない場面を、known-limits に回さずに直しました。
    2. **差し戻す**。直してほしい所を書いてください。内容に合わせて、実装か合意のステップに戻ります。
    
    `Q2=1` か `Q2=2`（理由を添えて）で返してください。ほかの形もそのまま書いてください。

## Q2 closed | human | 2026-12-08T00:26:15Z@a6812bf0933dc31aefd5a0d181d81daa8f9499ba | PDH の GitHub issue 143（AC の範囲を「など」で開いたまま合意を聞かない。Brief の書き方の決まりから具体例を外す）: 候補版 64bc39f を閉じてよいか、完了を承認してください。
    Q2（会話の Q331）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/08 に『並行できるなら並行で進めて。mergeまで進めていいよ』と言った。監督が確かめたこと: 64bc39f を install.py で入れた使い捨ての製品で、scope.md に『- 一覧に名前などを表示する』と『- 画面に `名前など` と出す』を書くと、status は waiting=agent で missing: に前の行だけを出した（バッククォートの中は数えない）。前の行を『名前と日付』に直すと、など の行は消えた。brief.md の9行は新しい文。初回合意からの製品の差分は scripts の3つ・README・known-limits・brief.md・試験だけ。1231e03 のあとは記録だけで、ready が通る

