## Q1 open | human | 2026-12-08T01:08:26Z#human-agreement | Q1. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit b0c5e6b（チケット `tickets/261208-005850-reader-bugs-filed-at-step/`、ブランチは main。手元だけで push していません）。記録にあるのは、AC ごとの前提を今のコードと使い捨ての製品で確かめた `ac-check` 5行と、AC の読み手（ac-read-1、claude）の答え・指摘・処置を書いた `ac-read` の行です。
    
    今の main（scripts は b3af4e0）で起きていること（使い捨ての製品で `status` と `next` を回して確かめました。チケットの `tests/filing_lines.py`）:
    
    - AC の読み手の番と差分の読み手の番の案内は「known-limits に書くか起票の候補にする」と言います。初回合意を聞く番は「known-limits と起票の候補のどちらにしたか」を見せるとだけ言います。
    - 完了承認の番の案内は、起票にも issue の番号にも触れません。`.pdh-config.json` の `prompts.report` で報告のプロンプトを置き換えた製品でも同じです。
    - 起票すると言うのは反例の読み手の番だけで（「1件ずつ起票し、close の依頼文に並べる」）、番号を残す場所は言いません。
    - そのため、候補を起票する番がどこにもありません。監督のいない run では、見つかったバグが起票されずに残ります（Brief の費用の行「見つかったバグは、いつ見つかったものでも、放っておかずに起票する」）。実際に起票されずに残った run の例は探していません。
    
    12/08 に依頼者が決めた直す形（issue の本文。会話の Q303=1）: (1) AC の読み手の番と差分の読み手の番の「起票の候補にする」を、その番で `pdh/skills/pdh-file-issue/SKILL.md` に従って起票する文にそろえる。(2) 起票するのは、今の版でもおかしく動くバグだけ。バグでない場面は今までどおり known-limits に書く。(3) 起票した issue の番号を、合意の依頼と完了承認の依頼に並べる。(4) ステップは足さない。
    
    誰が何をできるようになるか（AC の読み手の答え。意図と同じ）: PDH で coding agent に製品を作らせている依頼者は、AC の読み手・差分の読み手・反例の読み手が見つけたバグのうち今回直さないものが、その番で issue（またはチケット）に起票され、番号が `progress.md` に残るので、初回合意と完了承認のときに番号の一覧を見て、直す順番を決められます。
    
    AC（`scope.md` の全文）:
    
    - このチケットの版の PDH を入れた製品で、合意の前に `ac-read` の行の形を返す `pdh.py status` と `pdh.py next`（読み手を起こした回と、走っている読み手を待つ回を除く）の `needs:` の行が、Brief にあって AC が扱っていないと読み手が挙げた場面のうち AC に入れない場面は、今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、バグでなければ known-limits に書くと言い、どちらにしたかと決めた決まりと、起票した issue の番号を `ac-read` の行の処置の欄に書くと言う。起票した issue の番号は、同じバグの issue に発生を足したならその issue の番号を、チケットに起票したならチケットの名前を指す（以下の AC でも同じ）。この行は「起票の候補」と言わない。
    - このチケットの版の PDH を入れた製品で、`diff-review` の行を書く番の `pdh.py status` と `pdh.py next`（読み手を起こした回と、走っている読み手を待つ回を除く）の `needs:` のうち、読み手の指摘の (1)〜(5) の扱いを言う行が、直さない指摘（手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘）のうち、今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票して、起票した issue の番号を `progress.md` に書き、ほかは known-limits に書くと言う。この行は「起票の候補」と言わない。読み直しの上限で人の番になったときの `pdh.py status` と `pdh.py next` の `needs:` のうち人に聞くことを言う行も、範囲外として起票したら起票した issue の番号を `progress.md` に書くと言う。
    - このチケットの版の PDH を入れた製品で、`counterexample` の行を書く番の `pdh.py status` と `pdh.py next`（読み手を起こした回と、走っている読み手を待つ回を除く）の `needs:` のうち、範囲外の欠陥を `pdh/skills/pdh-file-issue/SKILL.md` に従って起票すると言う行が、起票した issue の番号を `progress.md` に書くと言う。
    - このチケットの版の PDH を入れた製品で、初回合意の記録が無いか、人の明示回答の欄が無いか空のときに `pdh.py status` と `pdh.py next` が人間（依頼者）に見せるものとして挙げる文と、合意した版の first-agreement の行が無い、複数ある、人の明示回答が無い、のどれかで `pdh.py ready` が止まるとき（全体試験を起こす前の `pdh.py next` の検査が同じ理由で止まるときも同じ）の「次にすること」の文が、AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を見せると言う。これらの文は「起票の候補」と言わない。
    - このチケットの版の PDH を入れた製品で、完了承認を聞く番（`PDH-close-ticket` の `waiting=human`）の `pdh.py status` と `pdh.py next` の `needs:` が、このチケットで起票した issue の番号（`progress.md` に書いたもの。`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べるよう PM に言う。`.pdh-config.json` の `prompts.report` で報告のプロンプトを置き換えた製品でも言う。
    
    新しい案内の文の案（言い回しは実装で変わることがあります。試験で見る語は、合意のあとの試験計画で決めます）:
    
    - AC の読み手の番: 「Brief にあって AC が扱っていないと読み手が挙げた場面のうち、依頼を果たすのに要る場面だけを AC に入れる。ほかの場面は AC に入れず、今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、バグでなければ known-limits に書く。どちらにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットならその名前）を `ac-read` の行の処置の欄に書き、依頼者への問いにはしない。」
    - 差分の読み手の番: 「手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。そのうち今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、起票した issue の番号を progress.md に書く。ほかは known-limits に書く」
    - 読み直しの上限の番と反例の読み手の番: 今の文に「起票した issue の番号を progress.md に書く」を足します。
    - 初回合意を聞く番: 「AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む」
    - 完了承認の番: 必ず出る「報告を書く前に読む記録」の行に、「このチケットで起票した issue の番号（progress.md に書いたもの。`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べる」を足します。
    
    PM が決まりで選んだこと（理由にした決まりは `progress.md` にあります）:
    
    - 完了承認の番の文は、報告のプロンプト（`scripts/report-prompt.txt`）ではなく、必ず出る「報告を書く前に読む記録」の行に足します。`prompts.report` はプロンプトの行を全部置き換えるので、プロンプトに足すと、置き換えた製品に届かないためです。直す形の (3) は製品によりません。
    - 差分の読み手の番と反例の読み手の番で起票した番号は `progress.md` に書きます。`evidence.md` の節は1行だけで、前の判定の行を残さないので、完了承認の番まで番号が残りません。
    - 起票したかどうかや、依頼に番号を並べたかを `pdh.py` が数える形（記録の新しいラベルと検査）にはしません。読み手が挙げた場面がバグかどうかは PM の判断で、プログラムは数えられません。直す形も、案内の文をそろえることと「ステップは足さない」です。
    - AC の読み手の指摘で直したこと: AC4 にあった `pdh.py test` は今は無いコマンドなので、`pdh.py ready` と、全体試験を起こす前の `next` の検査に書き直しました。AC5 は、`pdh.py` が番号を拾って見せるのではなく、PM に並べるよう言う形だとはっきり書きました。AC1 には、同じバグの issue に発生を足したときの番号を書きました。読み直しの上限で人が「範囲外として起票する」を選んだときに番号を残す文を AC2 に足しました（AC5 で並べるのに要るため）。
    - AC の読み手の指摘で、AC は変えなかったこと: 「言う」の判定が言い換えに頼るという指摘には、上の文の案を示し、試験で見る語は試験計画で決めます。`gh` で issue を作れなかったときは、`pdh-file-issue` が「作れなかったことと本文を依頼者に渡す」と決めているので、そのままにします。起票のあと commit の前に会話が切れたときの二重の起票は、`pdh-file-issue` の「同じバグを探す」が扱います。
    - AC に入れず、起票の候補として監督に渡すもの（この repo では PM は起票しません。どれも直す前の版でも同じ動き）: (a) 直す形の (2) のとおり「バグでなければ known-limits に書く」とすると、読み手が挙げた場面が今すでに正しく動いているときも known-limits に行が増える（今の「known-limits に書くか起票の候補にする」も同じ）。(b) 合意のあとに差分の読み手の番や反例の読み手の番で足した known-limits の行を、完了承認の依頼で見せる文が無い（依頼者が受け入れていない制約が残りうる）。
    - `scripts/README.md` の「今のステップを進める」の表の `ac-read` の行は、`next` の新しい文に合わせて直します。`next` の `goal:` の行（「別のチケットの候補に回す」）は、ステップでした作業のうち Brief と AC に向かわないものの扱いで、バグの起票の文ではないので変えません。
    - 別の進め方（`next --alternatives`）は回していません。DB を持たず、`pdh.py` の出力の1行目の形と終了コード、コマンドの使い方を変えないためです。
    
    確かめられなかった前提: 監督のいない run で候補が起票されずに残った例は探していません（issue の本文と同じ）。PM が案内のとおりに起票するかは、このチケットでは確かめません（AC は案内の文までです）。
    
    今回やらないこと: ステップ、記録の行の種類、`ready` と `checks/` の検査を足すこと。起票した番号を `pdh.py` が拾って出すこと。`skills/pdh/SKILL.md` と `skills/pdh-file-issue/SKILL.md` を変えること（SKILL.md には「起票の候補」の文が無く、変えずに済みます）。読み直しの上限で人が選ぶ選択肢を変えること。`github-bot/` を変えること（bot の文書に食い違う文は見つかりませんでした。bot の workflow には `issues: write` の権限があります）。push、PR、GitHub への書き込み。
    
    閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。チケットの中で入れ替えない理由は、これまでのチケットと同じです（`./ticket.sh close` は squash merge なので、チケットのブランチの commit は main の履歴に残りません。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求めます）。
    
    **依頼と返し方**
    
    - `Q1=1` (推奨)この AC と閉じたあとにすることで合意する。依頼者が決めた4つの直す形をそのまま案内の文にし、`prompts.report` を置き換えた製品でも完了承認の依頼に番号が並ぶので、見つかったバグが直す順番を決める材料から抜けにくくなります（Brief の費用の行）。返事を受けたら合意を記録し、`./ticket.sh start` で実装に進みます。
    - `Q1=2` AC を直してほしい。直してほしい所を書いてください。直した AC をもう一度見せて合意を聞きます。
    
    返事は `Q1=1` か `Q1=2`（と直してほしい所）で返してください。

## Q1 closed | human | 2026-12-08T01:29:06Z@3bcb5f81137117849114f08667caeb6f03a39746 | Q1. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q1=1（合意する）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: AC1〜AC5 は、依頼者が 12/08 に会話の Q303=1 で決めた4つの直す形（読み手の番で起票する文にそろえる、起票するのは今の版でもおかしく動くバグだけ、番号を合意と完了承認の依頼に並べる、ステップを足さない）をそのまま案内の文にしたもので、ステップ・記録の種類・検査を足さず、AC の文は閉じている。AC の読み手の指摘の処置は PM 共通の決まりのとおり

## Q2 open | human | 2026-12-08T02:25:33Z#approval | QQ2. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    QQ2. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/pdh_status.py`・`scripts/pdh.py` と、`scripts/README.md` の1行です。この repo に入っている `pdh/` の写しは入れ替えていません（閉じたあとに入れ替えます）。
    
    PDH を入れた製品の PM（coding agent）は、読み手が挙げた今回直さないバグについて、`pdh.py status` と `pdh.py next` から次の案内を受けるようになります。ステップ、記録の行の種類、検査、出力の1行目の形、終了コードは変えていません。
    
    1. AC の読み手の番（合意の前に `ac-read` の行を書く番）は、次のように言います。「Brief にあって AC が扱っていないと読み手が挙げた場面のうち、依頼を果たすのに要る場面だけを AC に入れる。ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、バグでなければ known-limits に書く。どちらにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）を `ac-read` の行の処置の欄に書き、依頼者への問いにはしない。」
       - 前の版（初回合意の 6975227。main の b3af4e0 と scripts は同じ）は「ほかは AC に入れずに known-limits に書くか起票の候補にする」でした。
    2. 差分の読み手の番（`diff-review` の行を書く番）では、(1)〜(5) の扱いを言う行の最後が次の文になりました。「手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。そのうち今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、起票した issue の番号（…）を `progress.md` に書く。ほかは known-limits に書く」。
       - 前の版は「直さず、known-limits に書くか起票の候補にする」でした。
       - 読み直しの上限で人の番になったときの、人に聞く行には「範囲外として起票したら、起票した issue の番号（…）を `progress.md` に書く」を足しました。人が選ぶ選択肢は変えていません。
    3. 反例の読み手の番（`counterexample` の行を書く番）は「範囲外の欠陥は … 1件ずつ起票し、起票した issue の番号（…）を `progress.md` に書き、close の依頼文に並べる」と言います。前の版は、番号を残す場所を言いませんでした。
    4. 初回合意を聞く番では、次の2つの文が「AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む」と言います。前の版は「known-limits と起票の候補のどちらにしたかを含む」でした。
       - `status` と `next` が、人間（依頼者）に見せるものとして挙げる文。
       - `pdh.py ready`（と、全体試験を起こす前の `next` の検査）が first-agreement の行の誤りで止まるときの「次にすること」。
    5. 完了承認を聞く番では、必ず出る「報告を書く前に読む記録」の行の最後に「このチケットで起票した issue の番号（`progress.md` に書いたもの。`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べる」が付きます。報告のプロンプト（`scripts/report-prompt.txt`）には足していないので、`.pdh-config.json` の `prompts.report` で置き換えた製品にも出ます。
    
    `skills/pdh/SKILL.md`、`skills/pdh-file-issue/SKILL.md`、`github-bot/`、`scripts/report-prompt.txt`、INSTALL.md、この repo の `pdh/` には、初回合意からの差分がありません。
    
    ## 確かめたことと、確かめる方法
    
    試験は、候補の scripts・checks・skills を使い捨ての root の `pdh/` に置いて回しました（`tools/test-shared-gate.sh` と同じ置き方）。この repo の `pdh/` は直す前の写しで、読み手と全体試験はそれが起こしました。
    
    - AC ごとの確かめ（`evidence.md` の AC ごとの行）。確かめた版は 1a89919 です。そこから候補版まで、製品のファイルは同じで、変わったのはチケットの記録だけです。
      - AC1（AC の読み手の番）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write`（status）と `test_agreement_gets_one_reader_and_then_waits_for_the_human`（next）が通った。
      - AC2（差分の読み手の番と、読み直しの上限）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write`、`test_whole_diff_is_read_once_and_then_only_the_fix`、`test_fix_is_read_twice_and_the_third_time_is_the_humans_to_decide` が通った。
      - AC3（反例の読み手の番）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write` と `test_counterexample_is_looked_for_once` が通った。
      - AC4（初回合意を聞く番と `ready`）: `test_agreement_gets_one_reader_and_then_waits_for_the_human` と `test_first_agreement_requires_the_humans_answer`（行が無い・回答が無い・行が複数、を `ready` と全体試験の前の検査で）が通った。
      - AC5（完了承認を聞く番）: `test_approval_needs_initial_agreement_and_head_with_the_default_prompt`、`test_approval_reads_the_prompt_from_the_product_on_each_run`、`test_approval_uses_only_the_configured_report_prompt`（`prompts.report` で置き換えた製品）が、status と next の両方で通った。
      - どの試験も、新しい語（「この番で起票」「起票した issue の番号」、`progress.md` か `ac-read` の行の処置の欄、「完了承認の依頼に並べる」）があることと、「起票の候補」が無いことを見ます。
    - 直す前の版で落ちること: 同じ9件を初回合意 6975227 の scripts で回すと、9件とも落ちます（失敗 67 件）。
      - 実装の worker（implement-1、Codex）は、新しい文を1か所ずつ前の文に戻した7通りで、対応する試験が落ち、新しい文に戻すと通ることを確かめました。
      - 差分の読み手 review-2 も、自分で9件を両方の版で回して同じ結果でした。
    - 確かめる方法: チケットの worktree で `bash tickets/261208-005850-reader-bugs-filed-at-step/tests/gate-junit.sh <JUnit の出力先の絶対パス> <試験の名前>...` を打ちます。
      - 試験の名前は `tests/coverage.tsv` の test の欄にあります（`::` を `.` に替えて渡す）。
      - `GATE_SCRIPTS_REVISION=6975227d926fba9d92022a1a0f94b7f4f42878f2` を付けると、`scripts/` だけが直す前の版になり、9件が落ちます。
      - 各番の案内の文は `python3 tickets/261208-005850-reader-bugs-filed-at-step/tests/filing_lines.py .` で、起票と issue の番号に触れる行を番ごとに出せます。直す前の出力は `progress.md` の「再現」の行にあります。
    - 全体試験: この repo の `next` が fb1ac3a で回し、通りました（「test-all: all checks passed」）。fb1ac3a から候補版までに変わったのは、チケットの `progress.md` と `suite-pass` だけです。
    - main との合わせ: `git merge-tree --write-tree main HEAD` はぶつかりません。
      - 初回合意のあと、main には GitHub issue 142 のチケット（75923a7）と `pdh/` の入れ替え（db28708）が入り、`scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_next.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` が変わっています。
      - 合わせた木で `tests/gate/test_pdh_status.py`（135件）と `tests/gate/test_pdh.py`（39件）を回し、通りました。合わせた木の全体試験は回していません。
    - 読み手と、その指摘への処置:
      - AC の読み手（ac-read-1、合意の前）の指摘は6件でした。AC4 にあった、今は無いコマンド `pdh.py test` を、`pdh.py ready` と全体試験の前の `next` の検査に直しました。AC5 と AC1 の言い方をはっきりさせ、読み直しの上限の番を AC2 に足しました。残りは AC を変えずに扱いました（`progress.md` の `ac-read` の行）。
      - 反例の読み手（review-1）は、差分の読み手の番と反例の読み手の番で、PM が人宛ての依頼を開いたまま `status` を打つ場面を挙げました。このとき `needs:` は「返事を待つあいだに進められる作業」の1行に置き換わり、起票の行が出ません。
        - PM が候補と 6975227 の両方の scripts で再現し、直す前の版から同じ動きだと確かめました（`human_turn` が置き換える所で、今回の差分は触っていません）。
        - PM 共通の決まり（直す前の版でも同じ動きなら直さない）で、判定を accepted にし、起票の候補 (d) にしました。
        - 依頼を開く前と閉じたあとの `status`、読み手の結果を受け取ったときの `next` には、起票の行が出ます。
      - 差分の読み手（review-2、差分の全体）は、指摘なし（ok）でした。
      - 実装の worker は1回（implement-1、Codex）起こしました。起こしたあとに、Codex の設定が変わっていないことを確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（会話の Q360、記録の Q1）は監督が選んだもので、依頼者が自分で答えたのではありません。
      - 合意と start のあいだに、ほかのチケットの squash（3bcb5f8）が main に入りました。合意を聞いた版 b0c5e6b を基点にすると、その変更がこのチケットの製品の変更に数えられました。
      - そこで監督が、Brief・scope・ac-check・ac-read が同じ 6975227 にも同じ答えを選び、first-agreement を 6975227 にしました。
    - AC が言うのは案内の文までです。PM が案内のとおりに起票し、番号を並べるかは、このチケットでは確かめていません。
    - 反例 (d) について: AC2 と AC3 の文は、人宛ての依頼が開いている回を除いていません。依頼が開いている回は起票の行そのものが出ず、出る回はどれも新しい文です。PM は、行が出ない回を「行の中身が違う」とは読まず、直す前の版から同じ動きとして直していません。
    - known-limits に足した行はありません。
    - 結果のまとめは `progress.md` の最後に置きました。`ticket.md` に書くと、`ticket.md` は検査する記録なので、証拠と全体試験の版が候補版を覆わなくなるためです。
    - 閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    - このチケットで起票した issue はありません（この repo では、PM は GitHub に書き込みません）。
    - 起票の候補（GitHub には書いていません。どれも直す前の版から同じ動き）:
      1. (a) 「バグでなければ known-limits に書く」とすると、読み手が挙げた場面が今すでに正しく動いているときも、known-limits に行が増えます。
      2. (b) 合意のあとに、差分の読み手の番や反例の読み手の番で足した known-limits の行を、完了承認の依頼で見せる文がありません。依頼者が受け入れていない制約が残りえます。
      3. (c) 同じ default branch で並行して進めると、合意と start のあいだに入ったほかのチケットの close を、`status` と `next` が今のチケットの製品の変更として数えます。
      4. (d) 人宛ての依頼を開いているあいだの `status` は、`diff-review` と `counterexample` の番の起票の行を見せません。
    
    ## 依頼と返し方
    
    1. (推奨) **候補版 07de2d0 で閉じてよい**。得るもの: 読み手が挙げた今回直さないバグを、その番で起票して番号を残す案内が、`prompts.report` を置き換えた製品も含めて届きます。見つかったバグが、直す順番を決める材料から抜けにくくなります（Brief の費用の行「見つかったバグは、いつ見つかったものでも、放っておかずに起票する」）。返事を受けたら `approval` の行を記録して commit し、監督から close の番が来てから `./ticket.sh close` で閉じ、`pdh/` を入れ替えます。
    2. **閉じない**。直してほしい所か、確かめてほしい所をそのまま書いてください。
    
    `QQ2=1` のように番号で返してください。

## Q2 cancelled | human | 2026-12-08T02:26:00Z | QQ2. PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    件名の先頭が「QQ2.」になった（本文の1行目に番号を書いたため。open が番号を付ける）。会話には出していない。同じ中身を新しい番号で開き直す

## Q3 open | human | 2026-12-08T02:26:04Z#approval | PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/pdh_status.py`・`scripts/pdh.py` と、`scripts/README.md` の1行です。この repo に入っている `pdh/` の写しは入れ替えていません（閉じたあとに入れ替えます）。
    
    PDH を入れた製品の PM（coding agent）は、読み手が挙げた今回直さないバグについて、`pdh.py status` と `pdh.py next` から次の案内を受けるようになります。ステップ、記録の行の種類、検査、出力の1行目の形、終了コードは変えていません。
    
    1. AC の読み手の番（合意の前に `ac-read` の行を書く番）は、次のように言います。「Brief にあって AC が扱っていないと読み手が挙げた場面のうち、依頼を果たすのに要る場面だけを AC に入れる。ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、バグでなければ known-limits に書く。どちらにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）を `ac-read` の行の処置の欄に書き、依頼者への問いにはしない。」
       - 前の版（初回合意の 6975227。main の b3af4e0 と scripts は同じ）は「ほかは AC に入れずに known-limits に書くか起票の候補にする」でした。
    2. 差分の読み手の番（`diff-review` の行を書く番）では、(1)〜(5) の扱いを言う行の最後が次の文になりました。「手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さない。そのうち今の版でもおかしく動くバグは `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票し、起票した issue の番号（…）を `progress.md` に書く。ほかは known-limits に書く」。
       - 前の版は「直さず、known-limits に書くか起票の候補にする」でした。
       - 読み直しの上限で人の番になったときの、人に聞く行には「範囲外として起票したら、起票した issue の番号（…）を `progress.md` に書く」を足しました。人が選ぶ選択肢は変えていません。
    3. 反例の読み手の番（`counterexample` の行を書く番）は「範囲外の欠陥は … 1件ずつ起票し、起票した issue の番号（…）を `progress.md` に書き、close の依頼文に並べる」と言います。前の版は、番号を残す場所を言いませんでした。
    4. 初回合意を聞く番では、次の2つの文が「AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む」と言います。前の版は「known-limits と起票の候補のどちらにしたかを含む」でした。
       - `status` と `next` が、人間（依頼者）に見せるものとして挙げる文。
       - `pdh.py ready`（と、全体試験を起こす前の `next` の検査）が first-agreement の行の誤りで止まるときの「次にすること」。
    5. 完了承認を聞く番では、必ず出る「報告を書く前に読む記録」の行の最後に「このチケットで起票した issue の番号（`progress.md` に書いたもの。`ac-read` の行の処置の欄を含む）を完了承認の依頼に並べる」が付きます。報告のプロンプト（`scripts/report-prompt.txt`）には足していないので、`.pdh-config.json` の `prompts.report` で置き換えた製品にも出ます。
    
    `skills/pdh/SKILL.md`、`skills/pdh-file-issue/SKILL.md`、`github-bot/`、`scripts/report-prompt.txt`、INSTALL.md、この repo の `pdh/` には、初回合意からの差分がありません。
    
    ## 確かめたことと、確かめる方法
    
    試験は、候補の scripts・checks・skills を使い捨ての root の `pdh/` に置いて回しました（`tools/test-shared-gate.sh` と同じ置き方）。この repo の `pdh/` は直す前の写しで、読み手と全体試験はそれが起こしました。
    
    - AC ごとの確かめ（`evidence.md` の AC ごとの行）。確かめた版は 1a89919 です。そこから候補版まで、製品のファイルは同じで、変わったのはチケットの記録だけです。
      - AC1（AC の読み手の番）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write`（status）と `test_agreement_gets_one_reader_and_then_waits_for_the_human`（next）が通った。
      - AC2（差分の読み手の番と、読み直しの上限）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write`、`test_whole_diff_is_read_once_and_then_only_the_fix`、`test_fix_is_read_twice_and_the_third_time_is_the_humans_to_decide` が通った。
      - AC3（反例の読み手の番）: `test_each_missing_record_comes_with_the_form_of_the_line_to_write` と `test_counterexample_is_looked_for_once` が通った。
      - AC4（初回合意を聞く番と `ready`）: `test_agreement_gets_one_reader_and_then_waits_for_the_human` と `test_first_agreement_requires_the_humans_answer`（行が無い・回答が無い・行が複数、を `ready` と全体試験の前の検査で）が通った。
      - AC5（完了承認を聞く番）: `test_approval_needs_initial_agreement_and_head_with_the_default_prompt`、`test_approval_reads_the_prompt_from_the_product_on_each_run`、`test_approval_uses_only_the_configured_report_prompt`（`prompts.report` で置き換えた製品）が、status と next の両方で通った。
      - どの試験も、新しい語（「この番で起票」「起票した issue の番号」、`progress.md` か `ac-read` の行の処置の欄、「完了承認の依頼に並べる」）があることと、「起票の候補」が無いことを見ます。
    - 直す前の版で落ちること: 同じ9件を初回合意 6975227 の scripts で回すと、9件とも落ちます（失敗 67 件）。
      - 実装の worker（implement-1、Codex）は、新しい文を1か所ずつ前の文に戻した7通りで、対応する試験が落ち、新しい文に戻すと通ることを確かめました。
      - 差分の読み手 review-2 も、自分で9件を両方の版で回して同じ結果でした。
    - 確かめる方法: チケットの worktree で `bash tickets/261208-005850-reader-bugs-filed-at-step/tests/gate-junit.sh <JUnit の出力先の絶対パス> <試験の名前>...` を打ちます。
      - 試験の名前は `tests/coverage.tsv` の test の欄にあります（`::` を `.` に替えて渡す）。
      - `GATE_SCRIPTS_REVISION=6975227d926fba9d92022a1a0f94b7f4f42878f2` を付けると、`scripts/` だけが直す前の版になり、9件が落ちます。
      - 各番の案内の文は `python3 tickets/261208-005850-reader-bugs-filed-at-step/tests/filing_lines.py .` で、起票と issue の番号に触れる行を番ごとに出せます。直す前の出力は `progress.md` の「再現」の行にあります。
    - 全体試験: この repo の `next` が fb1ac3a で回し、通りました（「test-all: all checks passed」）。fb1ac3a から候補版までに変わったのは、チケットの `progress.md` と `suite-pass` だけです。
    - main との合わせ: `git merge-tree --write-tree main HEAD` はぶつかりません。
      - 初回合意のあと、main には GitHub issue 142 のチケット（75923a7）と `pdh/` の入れ替え（db28708）が入り、`scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/pdh_next.py`・`scripts/README.md`・`tests/gate/test_pdh_status.py` が変わっています。
      - 合わせた木で `tests/gate/test_pdh_status.py`（135件）と `tests/gate/test_pdh.py`（39件）を回し、通りました。合わせた木の全体試験は回していません。
    - 読み手と、その指摘への処置:
      - AC の読み手（ac-read-1、合意の前）の指摘は6件でした。AC4 にあった、今は無いコマンド `pdh.py test` を、`pdh.py ready` と全体試験の前の `next` の検査に直しました。AC5 と AC1 の言い方をはっきりさせ、読み直しの上限の番を AC2 に足しました。残りは AC を変えずに扱いました（`progress.md` の `ac-read` の行）。
      - 反例の読み手（review-1）は、差分の読み手の番と反例の読み手の番で、PM が人宛ての依頼を開いたまま `status` を打つ場面を挙げました。このとき `needs:` は「返事を待つあいだに進められる作業」の1行に置き換わり、起票の行が出ません。
        - PM が候補と 6975227 の両方の scripts で再現し、直す前の版から同じ動きだと確かめました（`human_turn` が置き換える所で、今回の差分は触っていません）。
        - PM 共通の決まり（直す前の版でも同じ動きなら直さない）で、判定を accepted にし、起票の候補 (d) にしました。
        - 依頼を開く前と閉じたあとの `status`、読み手の結果を受け取ったときの `next` には、起票の行が出ます。
      - 差分の読み手（review-2、差分の全体）は、指摘なし（ok）でした。
      - 実装の worker は1回（implement-1、Codex）起こしました。起こしたあとに、Codex の設定が変わっていないことを確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（会話の Q360、記録の Q1）は監督が選んだもので、依頼者が自分で答えたのではありません。
      - 合意と start のあいだに、ほかのチケットの squash（3bcb5f8）が main に入りました。合意を聞いた版 b0c5e6b を基点にすると、その変更がこのチケットの製品の変更に数えられました。
      - そこで監督が、Brief・scope・ac-check・ac-read が同じ 6975227 にも同じ答えを選び、first-agreement を 6975227 にしました。
    - AC が言うのは案内の文までです。PM が案内のとおりに起票し、番号を並べるかは、このチケットでは確かめていません。
    - 反例 (d) について: AC2 と AC3 の文は、人宛ての依頼が開いている回を除いていません。依頼が開いている回は起票の行そのものが出ず、出る回はどれも新しい文です。PM は、行が出ない回を「行の中身が違う」とは読まず、直す前の版から同じ動きとして直していません。
    - known-limits に足した行はありません。
    - 結果のまとめは `progress.md` の最後に置きました。`ticket.md` に書くと、`ticket.md` は検査する記録なので、証拠と全体試験の版が候補版を覆わなくなるためです。
    - 閉じたあとにすること: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしません）。
    - このチケットで起票した issue はありません（この repo では、PM は GitHub に書き込みません）。
    - 起票の候補（GitHub には書いていません。どれも直す前の版から同じ動き）:
      1. (a) 「バグでなければ known-limits に書く」とすると、読み手が挙げた場面が今すでに正しく動いているときも、known-limits に行が増えます。
      2. (b) 合意のあとに、差分の読み手の番や反例の読み手の番で足した known-limits の行を、完了承認の依頼で見せる文がありません。依頼者が受け入れていない制約が残りえます。
      3. (c) 同じ default branch で並行して進めると、合意と start のあいだに入ったほかのチケットの close を、`status` と `next` が今のチケットの製品の変更として数えます。
      4. (d) 人宛ての依頼を開いているあいだの `status` は、`diff-review` と `counterexample` の番の起票の行を見せません。
    
    ## 依頼と返し方
    
    1. (推奨) **候補版 07de2d0 で閉じてよい**。得るもの: 読み手が挙げた今回直さないバグを、その番で起票して番号を残す案内が、`prompts.report` を置き換えた製品も含めて届きます。見つかったバグが、直す順番を決める材料から抜けにくくなります（Brief の費用の行「見つかったバグは、いつ見つかったものでも、放っておかずに起票する」）。返事を受けたら `approval` の行を記録して commit し、監督から close の番が来てから `./ticket.sh close` で閉じ、`pdh/` を入れ替えます。
    2. **閉じない**。直してほしい所か、確かめてほしい所をそのまま書いてください。
    
    `Q3=1` のように番号で返してください。

## Q3 closed | human | 2026-12-08T02:33:19Z@e58148066d2ede1295e327fabf2bb71c29cc81b7 | PDH の GitHub issue 145（AC の読み手と差分の読み手が挙げた範囲の外のバグが、起票の候補のまま起票されずに残る）: 候補版 07de2d0b92de509c068662df82207ade87fc1c19 でこのチケットを閉じてよいかを選んでください。
    Q3=1（閉じてよい）: 監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まりで決まった: AC1〜AC5 の証拠と全体試験（fb1ac3a）がそろい、差分の読み手の指摘は無く、反例の読み手の場面 (d) は直す前の版から同じ動きなので起票で扱う。監督は 07de2d0 の差分、merge-tree、AC の試験9件（候補版と main と合わせた木で通り、6975227 の scripts で落ちる）を自分の clone で確かめた

