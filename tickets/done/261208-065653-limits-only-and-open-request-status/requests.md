## Q1 open | human | 2026-12-08T07:05:38Z#human-agreement | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    ## 何が起きているか（背景）
    
    どちらも、読み手の番に PM へ返す案内の文の問題です。
    
    - GitHub issue 158: AC の読み手の番（合意の前）と差分の読み手の番の `pdh.py status`・`next` は、読み手が挙げた場面のうち今回直さないものを「バグなら起票し、バグでなければ known-limits に書く」（差分の読み手の番は「ほかは known-limits に書く」）と案内します。このため、今の版ですでに正しく動いている場面も known-limits に1行増えます。あとから読む人と agent が、その場面を動かないものと読み違えるおそれがあります。
    - GitHub issue 160: 人宛ての依頼を開いたまま `pdh.py status` を打つと、記録からは agent の番であっても、`needs:` が「返事を待つあいだに進められる作業」の1行に置き換わります。差分の読み手と反例の読み手の番では、読み手が挙げたバグを起票する行が消えます。issue のコメントにある場面も同じ所から起きます。`ready` が止まったあとに依頼を開くと、`missing:` から止まった理由が消え、`needs:` の「上の理由を担当するステップに戻って直す」の「上の理由」がどこにも出ません。依頼の返事を待つあいだに会話が切れると、次の PM は `status` だけを見て起票や止まった理由を見落とします。
    
    使い捨ての製品（今の main の scripts）で、どちらも issue の文のとおりに再現しました（このチケットの `tests/reader_turn_lines.py`）。正しく動く場面が実際に known-limits に書かれた例は探していません。
    
    ## 依頼者がすでに決めたこと（出典つき）
    
    - 12/08、監督の問い Q373 への答え:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。監督の説明ページでは、GitHub issue 158・160 を「ある条件のときだけ起きるもの」に入れていました。
    - GitHub issue 158 の本文の「本来は」: known-limits に書くのは、受け入れた制約（思いどおりに動かない場面）だけのはず。
    - GitHub issue 160 の本文の「本来は」: 依頼の返事を待つあいだも、返事によらない起票の案内は出るはず。issue 160 のコメント: `ready` が止まった理由も、同じ所（`scripts/pdh_status.py` の人の番の扱い）から消える。
    - 「coding bot は触らなくていい」。`github-bot/` は変えません。
    
    ## PM が解釈して決めたこと
    
    - 今回直さない場面を、バグ（起票）、バグではないが思いどおりに動かない場面（制約。known-limits）、今の版で正しく動く場面（起票も known-limits への記入もしない）の3つに分けて案内します。
    - 依頼が開いているあいだの `status` は、依頼が無いときに返す `missing:` の文と `needs:` の行をそのまま残し、開いている依頼の番号と件名、「返事を待つあいだに進められる作業」の1行と並べて返します。読み手の番と `ready` の番だけでなく、依頼が無ければ agent の番になるすべての番に当てます。2つの issue は、どちらも同じ2行のコードから起きます。番ごとに分けると、そのぶんコードが増えます。
    - 1行目、`next:`、`asked:`、終了コード（Stop hook が読むもの）は変えません。ステップ、記録の種類、検査も足しません。
    
    ## このチケットが終わると、誰が何をできるようになるか
    
    PDH を入れた製品でチケットを進める PM が、読み手が挙げた場面のうち今回直さないものについて、バグなら起票し、制約なら known-limits に書き、今の版で正しく動く場面なら何もしない、という3つの扱いを `status` と `next` から受け取ります。正しく動く場面が known-limits に溜まらなくなります。人宛ての依頼を開いているあいだも、`status` から、欠けている記録と止まった理由、書き方の案内（起票の行を含む）が読めます。依頼の返事を待つあいだに会話が切れても、次の PM が起票や `ready` の直しを見落としません。
    
    ## 完了条件（AC）の全文
    
    1. このチケットの版の PDH を入れた製品で、合意の前に `ac-read` の行の形を返す `pdh.py status` と `pdh.py next`（`pdh.py next` が読み手を起こした回と、`worker wait` で結果を受け取っていない worker がある回を除く）の `needs:` に `ac-read` の行の形を言う行があり、その行が、Brief にあって AC が扱っていないと読み手が挙げた場面のうち AC に入れない場面について、今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書き、今の版で正しく動く場面なら起票も known-limits への記入もしない、と言い、この3つのどれにしたかと決めた決まりと、起票した issue の番号を `ac-read` の行の処置の欄に書くと言う。起票した issue の番号は、同じバグの issue に発生を足したならその issue の番号を、チケットに起票したならチケットの名前を指す（以下の AC でも同じ）。この行は「バグでなければ known-limits に書く」と言わない。
    2. このチケットの版の PDH を入れた製品で、`diff-review` の行を書く番の `pdh.py status` と `pdh.py next`（`pdh.py next` が読み手を起こした回と、`worker wait` で結果を受け取っていない worker がある回を除く）の `needs:` に、読み手の指摘の (1)〜(5) の扱いを言う行があり、その行が、直さない指摘（手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘）について、今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票して、起票した issue の番号を `progress.md` に書き、バグではないが今の版で思いどおりに動かない場面（制約）は known-limits に書き、今の版で正しく動く場面は起票も known-limits への記入もしない、と言う。この行は「ほかは known-limits に書く」と言わない。
    3. このチケットの版の PDH を入れた製品で、人間宛ての依頼が開いているために `pdh.py status` が `waiting=human` を返し、その依頼が無ければ `waiting=agent` を返す記録のとき、`pdh.py status` の `needs:` は、「返事を待つあいだに進められる作業」の1行に続けて、依頼が無いときに `pdh.py status` が返す `needs:` の行をすべて同じ順で返す。`diff-review` と `counterexample` の行を書く番では、`pdh/skills/pdh-file-issue/SKILL.md` に従って起票し、起票した issue の番号を `progress.md` に書くと言う行がこれに含まれる。
    4. このチケットの版の PDH を入れた製品で、人間宛ての依頼が開いているために `pdh.py status` が `waiting=human` を返し、その依頼が無ければ `waiting=agent` を返す記録のとき、`pdh.py status` の `missing:` の行は、開いている依頼の番号と件名に続けて、依頼が無いときに `pdh.py status` が返す `missing:` の文を含む。`PDH-check-readiness` の番で `ready` が止まったときは、`ready` が止まった理由がこれに含まれる。このとき、1行目、`next:` の行、`asked:` の行と終了コードは、このチケットの初回合意の版の PDH を入れた製品と同じにする。
    
    ## 新しい案内の文の案（試験で見る語は、合意のあとに試験の計画で決めます）
    
    - AC の読み手の番:「ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票する。バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。今の版で正しく動く場面なら、起票も known-limits への記入もしない。この3つのどれにしたかと決めた決まりと、起票した issue の番号（…）を `ac-read` の行の処置の欄に書き、依頼者への問いにはしない。」
    - 差分の読み手の番:「手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。そのうち今の版でもおかしく動くバグは … この番で起票し、起票した issue の番号（…）を `progress.md` に書く。バグではないが今の版で思いどおりに動かない場面（制約）は known-limits に書く。今の版で正しく動く場面は、起票も known-limits への記入もしない」
    - `ready` が止まったあとに依頼 Q1 を開いたときの `status`（例）:
      - `missing: 人間（依頼者）の返事（開いている依頼: Q1 …）。ready が通る記録（止まった理由）`
      - `needs: 返事を待つあいだに進められる作業: 上の理由を担当するステップに戻って直す`
    
    ## 今回やらないこと
    
    - `github-bot/` の変更。
    - 依頼が開いているときの `pdh.py next` の出力。2つの issue の起きることは `next` には無く、今も欠けている記録と案内を出します（AC1・AC2 の文は `status` と `next` が同じ所から返すので、`next` にも出ます）。
    - 初回合意を聞く番と `ready` の「AC に入れなかった読み手の場面を known-limits に書いたか起票したか」を見せる文。known-limits に行を足す案内ではなく、`ac-read` の行の処置の欄を見せる文です。処置の欄に3つ目の扱いも書くので、見える情報は欠けません。
    
    ## 確かめられなかった前提
    
    ありません。AC ごとの前提は、今の main の scripts のコードと、使い捨ての製品での再現で確かめました（`progress.md` の `ac-check` の行）。
    
    ## AC の読み手の指摘と、PM が決まりで選んだこと
    
    - AC の読み手（ac-read-1）の指摘で直した所: 「起票した issue の番号」の指す範囲（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）を書いた。除外する回を「`next` が読み手を起こした回と、`worker wait` で結果を受け取っていない worker がある回」にした。AC1・AC2 を「その行があり、その行が…と言う」にした（行を消しても満たす読み方を防ぐため）。AC4 の比べる相手を「このチケットの初回合意の版の PDH を入れた製品」にした。
    - 読み手が挙げた「AC が扱っていない場面」は、どれも依頼を果たすのに要らないので AC に入れませんでした（このチケットの新しい3つの扱いで分けました）。
      - 依頼が開いているときの `next` の1行目が `next=write-record` などで、`status` の `next=ask-human` と違う: 今の版で正しく動く場面なので、起票も known-limits への記入もしません。`next` の `next=` は返事を待つあいだに進める作業のコマンドを示す作りで、試験（`test_open_request_to_the_human_is_the_humans_turn_until_it_is_closed`）が確かめています。
      - 合意のあとに known-limits へ書いた行を、完了承認で人に見せる場面が無い: 起票済みの GitHub issue 159 と同じバグです。別のチケット（261208-040609-approval-request-facts-and-marks）が直しています。この repo では PM は GitHub に書き込まないので、発生は足しません。
      - 合意の依頼の案内文に3つ目の扱いが無い: 今の版で正しく動く場面なので、起票も known-limits への記入もしません（上の「今回やらないこと」の3つ目）。
    - 別の進め方を聞く読み手（`next --alternatives`）は回していません。DB のスキーマや外部が使う API・CLI の契約を変えるときに回す決まりで、今回は Stop hook が読む1行目・`asked:`・終了コードを変えないためです。
    
    ## 閉じたあとにすること
    
    閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    
    ## 選んでください
    
    - Q1=1（推奨）この AC と閉じたあとにすることで合意する。理由: AC1・AC2 は GitHub issue 158 の「本来は」（known-limits に書くのは受け入れた制約だけ）をそのまま案内の文にしたもので、正しく動く場面が known-limits に混ざり、依頼者が受け入れた制約と見分けられなくなる失敗を防ぎます（Brief の許せる失敗「頼んだ人が受け入れて known-limits に書いた制約の範囲で、思いどおりに動かない場面がある」）。AC3・AC4 は GitHub issue 160 の本文とコメントの「本来は」で、「途中で会話が切れても、どこまで進んだかと次に何をするかが分かる」（Brief の完成時の操作と結果）を、依頼を開いているあいだにも成り立たせます。ステップ・記録の種類・検査は足しません。
    - Q1=2 AC を直してから合意する（直してほしい所を書いてください）。
    - Q1=3 このチケットでは進めない（理由を書いてください）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、worktree で試験の計画と実装に進みます。2 なら AC を直してもう一度聞きます。

## Q1 closed | human | 2026-12-08T07:07:07Z@377584150fad67912094c987981d856f02e527ea | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1=1（この AC と、閉じたあとにすることで合意する）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 依頼者が 12/08 に会話で、GitHub issue 158・160 を直すと決めた（Q373 への答え）。AC は2つの issue の起きることと issue 160 のコメントの場面だけを扱い、閉じた言い方で、known-limits と Brief の差分は無い。AC3・AC4 を依頼が開いているすべての番に当てるのは、2つの issue が同じ2行から起き、AC の範囲をコードが見分ける範囲とそろえる決まり（PM 共通の決まり）による。1行目・next:・asked:・終了コードを初回合意の版と同じにするので、Stop hook の読む所は変わらない。

## Q2 open | human | 2026-12-08T08:28:04Z#question | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f でこのチケットを閉じてよいかを選んでください。
    PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品でチケットを進める PM（Claude Code・Codex CLI のどちらでも同じ。`status` と `next` の出力は engine によらない）です。
    
    1. 読み手の番の案内が、今回直さない場面を3つに分けるようになりました（GitHub issue 158）。AC の読み手の番（合意の前）と差分の読み手の番の `pdh.py status`・`next` の `needs:` は、次のように言います。
       - 今の版でもおかしく動くバグなら起票する。
       - バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。
       - 今の版で正しく動く場面なら、起票も known-limits への記入もしない。
       AC の読み手の番は、3つのどれにしたかを `ac-read` の行の処置の欄に書かせます。「バグでなければ known-limits に書く」「ほかは known-limits に書く」は消えました。
    2. 人宛ての依頼を開いているあいだも、`status` が欠けている記録と案内を出すようになりました（GitHub issue 160 の本文とコメント）。依頼が無ければ agent の番になる記録で依頼を開くと、`status` の `missing:` は、開いている依頼の番号と件名に続けて、依頼が無いときの文を出します。`ready` が止まった理由も、ここに出ます。`needs:` は「返事を待つあいだに進められる作業」の1行に続けて、依頼が無いときの行を全部出します。差分の読み手と反例の読み手の番では、起票の行も出ます。1行目（`waiting=human next=ask-human`）、`next:`、`asked:`、終了コード 10 は前と同じなので、Stop hook の動きは変わりません。
    3. 反例の読み手が挙げた場面も、2 と同じに直しました。初回合意か完了承認の番で、返事を記録した Q1 のあと、合意や承認の行を書く前に別の依頼 Q2 を開く場面です。Q2 を開いても、`status` は「人の返事（Q1: …）を記録に反映していない」と、その手順を出します。
    
    ### 利用者が確かめる方法
    
    - 試験で確かめる: この repo の候補版で、`bash tickets/261208-065653-limits-only-and-open-request-status/tests/gate-junit.sh <JUnit の出力先> test_pdh_status.RequestTest.test_open_human_request_keeps_the_agents_missing_records_and_needs_visible test_pdh_status.RequestTest.test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible` を打ちます。2件とも `ok` なら成功です。`GATE_SCRIPTS_REVISION=e6f8e693849f197bd9f16f95d7889a6e02543def` を付けて直す前の版で打つと、落ちます。
    - 出力を目で見る: `python3 -B tickets/261208-065653-limits-only-and-open-request-status/tests/reader_turn_lines.py .` を打ちます。使い捨ての製品で、読み手の番の文と、依頼を開く前と後の `status` を並べて出します。依頼を開いたあとの `missing:` に `ready` の止まった理由（`extra.txt`）が出ていれば成功です。
    
    ## AC ごとの確かめ（どれも `evidence.md` の行。確かめた版は 307124e（307124e2a7e44f05cf389532774953f1ca1e8c07）、製品は 80959f6 と同じ）
    
    1. AC1（AC の読み手の番の文）: gate の試験2件（`test_each_missing_record_comes_with_the_form_of_the_line_to_write`、`test_agreement_gets_one_reader_and_then_waits_for_the_human`）が、`status` と `next` の両方で新しい3つの扱いの語があり、古い文が無いことを見て通りました。直す前の版の scripts では落ちました。
    2. AC2（差分の読み手の番の文）: 同じ1件目の試験と `test_whole_diff_is_read_once_and_then_only_the_fix`（読み手の結果を受け取ったあとの `next`）が通りました。直す前の版では落ちました。
    3. AC3（依頼を開いているあいだの `needs:`）: `test_open_human_request_keeps_the_agents_missing_records_and_needs_visible`（diff-review・counterexample・ready が止まる番）と、`test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible`（返事を記録した Q1 のあとに Q2 を開く番）が通りました。直す前の版では needs の判定で落ちました。
    4. AC4（依頼を開いているあいだの `missing:`。1行目・`next:`・`asked:`・終了コードは前と同じ）: 同じ2件が通りました。直す前の版では missing の判定が落ち、1行目・`next:`・`asked:`・終了コードの判定は通りました。この4つが前と同じであることを、この形で確かめています。
    
    全体試験: 98d69e6（製品は候補版と同じ）で `scripts/test-all.sh` が通りました（suite-1、「test-all: all checks passed」）。手元の main（37bf17c。GitHub issue 161 のチケットの close を含む）と合わせても、merge-tree はぶつかりません。合わせた木の scripts でも、AC の試験5件が通りました。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手（review-1）: 返事を記録した Q1 のあとに Q2 を開く場面で、AC3・AC4 を満たしていないと示しました。AC の文がこの場面を含むので直しました（80959f6）。直したあとの版で、PM が同じ場面を試し直しました（判定 ok）。
    - 差分の読み手（review-2）: 指摘は1件だけです。上の 3 の場面で `pdh.py next` を打つと、`status` と同じ案内（「返事を待つあいだに進められる作業: 人の返事（Q1）を記録に反映して進む。…」）が1行増えます。`status` と `next` が同じ関数を使うために出る副作用です。抑えるには `next` のための分岐を足すことになるので、消さずに accepted にしました。案内の中身は正しいので、起票も known-limits への記入もしていません。合意の依頼では「今回やらないこと」に「依頼が開いているときの `pdh.py next` の出力」を挙げましたが、この場面だけ `next` に1行増えます。合意のときの説明と違うので、ここでお伝えします。この1行も消すべきなら、2 を選んでそう書いてください。
    
    ## 合意のあとに known-limits に足した行
    
    ありません（`docs/known-limits.md` は変えていません）。
    
    ## このチケットで起票した issue と、起票の候補
    
    - 起票した issue: ありません（この repo では PM は GitHub に書き込みません）。
    - 起票の候補: ありません。AC の読み手が挙げた「合意のあとに足した known-limits の行を完了承認で見せない」は、GitHub issue 159 と同じで、別のチケット（261208-040609-approval-request-facts-and-marks）が直しています。
    
    ## 未確認の条件・懸念
    
    - 実際の読み手の CLI（claude）は、このチケットの読み手として3回動きました。ただし、新しい案内の文を読んだ PM の動き（正しく動く場面を本当に known-limits に書かないか）は、まだ観察していません。
    - DB の変更: ありません。
    
    ## 閉じたあとにすること
    
    閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    
    ## 選んでください
    
    - Q2=1 候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f でこのチケットを閉じてよい（推奨）。理由: AC1〜AC4 のどれも、候補版の scripts で試験が通り、直す前の版で落ちることを確かめました。全体試験も通りました（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」を避けています）。
    - Q2=2 差し戻す（直してほしい所を書いてください）。
    
    `Q2=1` のように返してください。1 なら承認を記録し、監督から close の番が来たら `./ticket.sh close` します。

## Q2 closed | human | 2026-12-08T08:31:18Z@4652b38113443309175c1db8a6a515f1d0a44315 | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: 候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f でこのチケットを閉じてよいかを選んでください。
    Q2=1（候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f で閉じてよい）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版の製品の差分は scripts/pdh_status.py・scripts/README.md・試験の3ファイル、main とぶつからない、初回合意の版 e6f8e69 から github-bot/ の差分が無い、coverage の5件は候補版で通り、初回合意の版の scripts（GATE_SCRIPTS_REVISION=e6f8e69）では5件とも落ちる、suite-pass の 98d69e6 と候補版で製品が同じ、known-limits の差分は無い、AC は閉じている。

## Q3 open | human | 2026-12-08T10:16:39Z#approval | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: main を取り込んだ候補版 dc552a409d05c2b959641fc85e0b3119421610ca でこのチケットを閉じてよいかを選び直してください。
    PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: main を取り込んだ候補版 dc552a409d05c2b959641fc85e0b3119421610ca でこのチケットを閉じてよいかを選び直してください。
    
    ## 前の候補版 1bd7f53 から変わったこと（選び直してもらう理由）
    
    前の完了承認（候補版 1bd7f5388b8b63fc4011faac269bc9bb0fac3f7f）は、監督が依頼者に代わって 1 を選びました。そのあと close の前に、今の main と合わせた木で AC の試験を回すと、このチケットで足した試験2件が落ちました。
    
    - 落ちた理由: main に入った GitHub issue 150 の直し（97f038f）で、次の3つが変わりました。このチケットの試験は、変わる前の形を見ていました。製品の動き（`status` の `needs:`・`missing:`）は AC のままです。
      - `request open` の1行目に ` for=<印>` が付く。
      - 試験の Fixture の `asked()` が、既定で `question` の印を見る。
      - 完了承認の `needs:` に、HEAD を候補版として示す行が足された。
    - 変わったのは次の2つだけです。`scripts/` と AC は変えていません。
      1. main（37042b1）の merge（35f5ba5）。ぶつかりはありませんでした。
      2. `tests/gate/test_pdh_status.py` の2件の試験の4か所（8e43360）。1行目の期待に印を足し、`asked(mark)` にし、HEAD の置き換えを候補版の行にも当てるようにしました。
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品でチケットを進める PM です（Claude Code・Codex CLI のどちらでも同じ。`status` と `next` の出力は engine によらない）。
    
    1. 読み手の番の案内が、今回直さない場面を3つに分けるようになりました（GitHub issue 158）。AC の読み手の番（合意の前）と差分の読み手の番の `pdh.py status`・`next` の `needs:` は、次のように言います。
       - 今の版でもおかしく動くバグなら起票する。
       - バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。
       - 今の版で正しく動く場面なら、起票も known-limits への記入もしない。
       AC の読み手の番は、3つのどれにしたかを `ac-read` の行の処置の欄に書かせます。「バグでなければ known-limits に書く」「ほかは known-limits に書く」は消えました。
    2. 人宛ての依頼を開いているあいだも、`status` が欠けている記録と案内を出すようになりました（GitHub issue 160 の本文とコメント）。依頼が無ければ agent の番になる記録で依頼を開いたときの出力は、次のとおりです。
       - `missing:` は、開いている依頼の番号と件名に続けて、依頼が無いときの文を出します。`ready` が止まった理由も、ここに出ます。
       - `needs:` は「返事を待つあいだに進められる作業」の1行に続けて、依頼が無いときの行を全部出します。差分の読み手と反例の読み手の番では、起票の行も出ます。
       - 1行目（`waiting=human next=ask-human`）、`next:`、`asked:`、終了コード 10 は前と同じなので、Stop hook の動きは変わりません。
    3. 反例の読み手が挙げた場面も、2 と同じに直しました。初回合意か完了承認の番で、返事を記録した Q1 のあと、合意や承認の行を書く前に別の依頼 Q2 を開く場面です。Q2 を開いても、`status` は「人の返事（Q1: …）を記録に反映していない」と、その手順を出します。
    
    ### 利用者が確かめる方法
    
    - 試験で確かめる: この repo の候補版で、次のコマンドを打ちます。
      `bash tickets/261208-065653-limits-only-and-open-request-status/tests/gate-junit.sh <JUnit の出力先の絶対パス> test_pdh_status.RequestTest.test_open_human_request_keeps_the_agents_missing_records_and_needs_visible test_pdh_status.RequestTest.test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible`
      2件とも `ok` なら成功です。`GATE_SCRIPTS_REVISION=37042b1` を付けて、このチケットを入れる前の main の scripts で打つと、`needs` と `missing` の判定で落ちます。
    - 出力を目で見る: `python3 -B tickets/261208-065653-limits-only-and-open-request-status/tests/reader_turn_lines.py .` を打ちます。使い捨ての製品で、読み手の番の文と、依頼を開く前と後の `status` を並べて出します。依頼を開いたあとの `missing:` に `ready` の止まった理由（`extra.txt`）が出ていれば成功です。
    
    ## AC ごとの確かめ（どれも `evidence.md` の行。確かめた版は 9620bf4（9620bf4a8f4748eb06ba29198eea7ba038cc313f）。製品は候補版と同じ）
    
    比べる相手は2つです。
    - このチケットを入れる前の main 37042b1 の scripts で、同じ試験を回しました。
    - 初回合意の版 e6f8e69 の scripts との比べは、main を取り込む前の 307124e で取ったものを使います。今の試験は `request open` の ` for=` を見るので、e6f8e69 では1行目の比べで先に落ちるためです。
    
    1. AC1（AC の読み手の番の文）: 2件の試験が通りました（`test_each_missing_record_comes_with_the_form_of_the_line_to_write`、`test_agreement_gets_one_reader_and_then_waits_for_the_human`）。この2件は、`status` と `next` の両方で、新しい3つの扱いの語があり、古い文が無いことを見ます。main と e6f8e69 の scripts では落ちました。
    2. AC2（差分の読み手の番の文）: 同じ1件目の試験と `test_whole_diff_is_read_once_and_then_only_the_fix`（読み手の結果を受け取ったあとの `next`）が通りました。main と e6f8e69 の scripts では落ちました。
    3. AC3（依頼を開いているあいだの `needs:`）: 次の2件が通りました。main の scripts では needs の判定で落ちました。e6f8e69 でも、取り込む前の版で落ちました。
       - `test_open_human_request_keeps_the_agents_missing_records_and_needs_visible`（diff-review・counterexample・ready が止まる番）
       - `test_open_followup_keeps_the_work_of_reflecting_the_previous_answer_visible`（返事を記録した Q1 のあとに Q2 を開く番）
    4. AC4（依頼を開いているあいだの `missing:`。1行目・`next:`・`asked:`・終了コードは前と同じ）: 同じ2件が通りました。main の scripts でも e6f8e69（取り込む前の版で比べた）でも、落ちたのは missing の判定だけで、1行目・`next:`・`asked:`・終了コードの判定は通りました。この4つが前と同じであることを、この形で確かめています。
    
    全体試験: 473f87e（製品は候補版と同じ）で `scripts/test-all.sh` が通りました（suite-2、「test-all: all checks passed」）。main と合わせた木（1be0d52）と直した試験で、test_pdh_status の全156件も通りました。開く前の main（6dc0286。GitHub issue 162 と 163・164 の直しを含む）とも merge-tree はぶつからず、合わせた木の scripts と試験で AC の試験5件が通りました。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手（review-1）は、返事を記録した Q1 のあとに Q2 を開く場面で、AC3・AC4 を満たしていないと示しました。
      - AC の文がこの場面を含むので直しました（80959f6）。
      - main を取り込んだあとの版でも、PM が同じ場面を試し直しました（判定 ok）。
    - 差分の読み手（review-2 が差分の全体、review-3 が取り込んだあとの試験の直し）の指摘は、前と同じ1件だけです。
      - 上の 3 の場面で `pdh.py next` を打つと、`status` と同じ案内（「返事を待つあいだに進められる作業: 人の返事（Q1）を記録に反映して進む。…」）が1行増えます。`status` と `next` が同じ関数を使うために出る副作用です。
      - 抑えるには `next` のための分岐を足すことになるので、消さずに accepted にしました。案内の中身は正しいので、起票も known-limits への記入もしていません。
      - 合意の依頼では「今回やらないこと」に「依頼が開いているときの `pdh.py next` の出力」を挙げましたが、この場面だけ `next` に1行増えます。合意のときの説明と違うので、ここでお伝えします。この1行も消すべきなら、2 を選んでそう書いてください。
      - review-3 は、試験の直しが新しく持ち込んだ問題は無く、AC3・AC4 の判定も弱まっていないと読みました。
    
    ## 合意のあとに known-limits に足した行
    
    ありません（このチケットは `docs/known-limits.md` を変えていません）。
    
    ## このチケットで起票した issue と、起票の候補
    
    - 起票した issue: ありません（この repo では PM は GitHub に書き込みません）。
    - 起票の候補: ありません。AC の読み手が挙げた「合意のあとに足した known-limits の行を完了承認で見せない」は GitHub issue 159 と同じで、main に入った直し（97f038f）で直りました。
    
    ## 未確認の条件・懸念
    
    - 実際の読み手の CLI（claude）は、このチケットの読み手として4回動きました。ただし、新しい案内の文を読んだ PM が、正しく動く場面を本当に known-limits に書かないかは、まだ観察していません。
    - DB の変更: ありません。
    
    ## 閉じたあとにすること
    
    閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    
    ## 選んでください
    
    - Q3=1 候補版 dc552a409d05c2b959641fc85e0b3119421610ca でこのチケットを閉じてよい（推奨）。理由: AC1〜AC4 のどれも、候補版の scripts で試験が通り、このチケットを入れる前の版で落ちることを確かめました。全体試験も通りました（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」を避けています）。
    - Q3=2 差し戻す（直してほしい所を書いてください）。
    
    `Q3=1` のように返してください。1 なら承認を記録し、監督から close の番が来たら `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `dc552a409d05c2b959641fc85e0b3119421610ca`。初回合意の版 `e6f8e693849f197bd9f16f95d7889a6e02543def`。
    - 全体試験を通した版（`suite-pass`）`473f87e1b370bea0f2107597b7a0f954b29df1f2`。その版から候補版までに変わったファイルは `tickets/261208-065653-limits-only-and-open-request-status/progress.md`、`tickets/261208-065653-limits-only-and-open-request-status/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T10:20:43Z@bdb3a8c30b0d6b071ae1a7fa3863184a26a70d04 | PDH の GitHub issue 158・160（読み手が挙げた正しく動く場面も known-limits に書くよう案内される／人宛ての依頼を開いているあいだ、status が欠けている記録と案内を出さない）: main を取り込んだ候補版 dc552a409d05c2b959641fc85e0b3119421610ca でこのチケットを閉じてよいかを選び直してください。
    Q3=1（候補版 dc552a409d05c2b959641fc85e0b3119421610ca で閉じてよい）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。前の候補版 1bd7f53 から製品が変わったのは main 37042b1 の取り込み 35f5ba5（ぶつかり無し）と、tests/gate/test_pdh_status.py の試験の直し 8e43360（+7/-6）だけで、scripts と AC は変えていない。取り込んだ main からのこのチケットの差分は scripts/README.md・scripts/pdh_status.py・tests/gate/test_pdh_status.py の3ファイル。初回合意の版 e6f8e69 から github-bot/ の差分は無い。AC の試験5件は候補版で通り、このチケットを入れる前の main 37042b1 の scripts では5件とも落ちる。suite-pass の 473f87e と候補版で製品が同じ。今の main 6dc0286 とぶつからない。known-limits の差分は無い。AC は閉じている。

