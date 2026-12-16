## Q1 open | human | 2026-12-13T15:57:57Z#human-agreement | pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内に、依頼を pdh.py request open で開く手順を足すチケットの完了条件（AC）を決めてください
    pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内に、依頼を pdh.py request open で開く手順を足すチケットの完了条件（AC）を決めてください
    
    **背景と理由**
    
    - 起きること: 反例の読み手か差分の読み手が `rescope`（AC の文を変える必要がある）と判定したとき、`pdh.py status`・`pdh.py next` は「`rescope` は PDH-agree-scope に戻る」とだけ言います。AC を保つか変えるかを人に選んでもらう依頼を `pdh.py request open` で開くようには言いません。USAGE.md の順では、AC を変える前に人に聞くので、問いを開くのはこの番です。案内のとおりに動く PM が問いを会話に直接書くと、問いと返事が `requests.md` に残らず、会話が切れたあとに何を聞いて何と答えたかを記録からたどれません（Brief の困り事「会話が切れると、何を合意したかが分からなくなる」）。
    - 今の main（330c4abf）でも起きることを確かめました。この文は `scripts/pdh_status.py` に2か所、`scripts/pdh_next.py` に2か所あり、どれも `request open` を言いません。evidence.md に `rescope` の行を commit したチケットで `status`・`next` を打っても、出力に `request open` はありません。記録が実際に抜けた例はまだありません（12/11 の GitHub issue 202 のチケットでは、PM が自分で `request open` を使っていました）。
    - GitHub issue 187（再合意を求める番に同じ案内が無い。12/13 に閉じた）と同じ形の直しです。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 12/12 に起票を決め、「GitHub issue 187 のチケットが閉じたときに見直す」とした（監督が伝えた依頼者の答え）。直し方は決めていません。
    - 「pdhをsimpleにすることです。性能をおとさずに。」（依頼者の目標）
    - 「coding botは触らなくていい」（依頼者の決まり。`github-bot/` は変えません）
    
    issue の本文（監督が書いたもの。依頼者の言葉ではありません）: 「本来は、初回合意の番と同じく `request open` を案内するはず」。
    
    **PM が解釈して足したこと**
    
    終わると、PM は `rescope` の判定を受けた番で、`status`・`next` の案内だけから、AC を保つか変えるかを選んでもらう問いを `request open` で開けばよいと分かります。依頼者は、その問いと返事が `requests.md` に残るので、あとから記録でたどれます。
    
    AC（1つ）:
    
    - `pdh.py status` と `pdh.py next` の出力で、反例の読み手か差分の読み手の判定が `rescope` のときの進め方を言う文（今の main で「`rescope` は PDH-agree-scope」と書いている文）は、どれも、元の AC を保つ案と変える案を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開いて返された `<request>` を会話に出すよう言い、その依頼をすでに開いたか返事を `pdh.py request close` で残してあるなら開かないよう言い、変更を選ぶ返事なら PDH-agree-scope に戻るよう言う
    
    PM が決まりで選んだこと:
    
    - 直し方は、今ある4つの文の言葉を変えるだけにします。判定が `rescope` かをコードで見分けて行を足す形にはしません。今の文は、読み手の結果を受け取った番にも `rescope` の行を書いたあとの番にも出るので、PM が `rescope` を選ぶ所ではいつも読めます。同じ文が2つのファイルに2組ずつあるので、`pdh_status.py` に1つずつ置いて `pdh_next.py` から使い、写しを減らします（依頼者の目標と、Brief の「AC に要る以上のコードを書かれる」による）。
    - 依頼を開いているあいだと返事を残したあとも同じ文が出るので、二重に開かないよう文の中で「すでに開いたか返事を残してあるなら開かない」と言います。見分けるコードは足しません（issue 187 の行も文で言っています）。
    - AC の読み手（ac-read-1）の指摘で、「AC の変え方を選ぶ」を「保つ案と変える案を選ぶ」に、「開いてから戻る」を「変更を選ぶ返事なら戻る」に直しました（USAGE.md の「実装中にACを見直すとき」に合わせました）。
    
    今回やらないこと:
    
    - `rescope` の行を commit した番の step を PDH-agree-scope に移すこと（保つ返事のあとと、再合意のあとに残った行を見分けるコードが要るため）。
    - `request open` を使わずに問いを会話へ直接書いたことを数える仕組み（issue の場面は案内の欠けだけで、記録が抜けた例はまだ無いため）。
    - `github-bot/`（「`<request>` を会話に出す」は bot の決まりと言い方が合いませんが、issue 187 の行と人の番の今の行も同じ言い方で、bot では bot の決まりが先に効きます）。
    - 上の3つと、読み手が挙げた「保つと答えたあと」「会話が切れたあと」の場面は、どれも今の版で正しく動くか、直した文が扱うので、起票も known-limits への記入もしません。
    
    確かめられなかった前提: ありません。
    
    **依頼と返し方**
    
    - Q1=1 (推奨) この AC で進める。Brief の困り事「何を合意したかが分からなくなる」を、コードを増やさず、今ある文の言葉を直すだけで防げるためです。
    - Q1=2 AC を変える（変え方を書いてください）。
    
    Q1=1 なら、合意を記録してチケットを始め、実装・試験・読み手・全体試験を進めて、完了の承認を聞く所で止まります。

## Q1 closed | human | 2026-12-13T15:58:48Z@771e78f6e2fe3ad4c5b95ea509d8c47ee4c31a69 | pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内に、依頼を pdh.py request open で開く手順を足すチケットの完了条件（AC）を決めてください
    Q1=1（会話の Q890=1。12/14、この AC で進める）。監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督が挙げた決まり: (1) GitHub issue 207 の本文が「本来は、初回合意の番と同じく request open を案内するはず」と起きるべきことを書いている。(2) 同じ形の GitHub issue 187 のチケット（261212-101500-reagreement-turn-asks-request-open）は依頼者が AC に合意して閉じ、その結果の節で rescope の番を残りとして挙げている。(3) 今ある4つの文の言葉を直すだけでコードを増やさない形は、依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」に合う。(4) Brief・PRINCIPLES・AGENTS・SKILL の決まりを変えない。読み手の指摘の扱いも監督の手順の「読み手の指摘の扱い」どおりで、直す必要はない。

## Q2 open | human | 2026-12-13T16:09:52Z#approval | pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内を直したチケットを、候補版 4c870969 で閉じてよいか決めてください
    pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内を直したチケットを、候補版 4c870969 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    - 対象: PDH を入れた製品で PM（agent）に作業させる依頼者と、その PM。Claude Code・Codex CLI のどちらの PM にも同じ文が出ます。
    - 場面: 反例の読み手か差分の読み手が `rescope`（AC の文を変える必要がある）と判定したとき。
    - できるようになったこと: `pdh.py status`・`pdh.py next` が `rescope` の進め方を言う文は、4か所とも次のことを言うようになりました。
      - 元の AC を保つ案と変える案を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開き、返された `<request>` を会話に出す。
      - その依頼をすでに開いたか、返事を `pdh.py request close` で残してあるなら、開かない。
      - 変更を選ぶ返事なら PDH-agree-scope に戻る。
    - 直す前は「`rescope` は PDH-agree-scope に戻る」とだけ言っていました。PM が問いを会話に直接書くと、問いと返事が `requests.md` に残らないおそれがありました（Brief の困り事「会話が切れると、何を合意したかが分からなくなる」）。
    - step と waiting は今と同じです。判定が `rescope` かを見分けるコードは足していません。`scripts/pdh_status.py` に文を定数で置き、`scripts/pdh_next.py` もそれを使うので、同じ文の写しは2組から1組に減りました（依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」）。
    
    利用者が確かめる方法: この repo の候補版で、gate と同じ形の一時ディレクトリを作って試験を回します。`bash tickets/261213-155347-rescope-turn-asks-request-open/tests/gate-junit.sh <JUnit の出力先> test_pdh_status.StatusTest.test_rescope_guidance_before_and_during_an_open_request` が通れば、evidence.md に `rescope` の行を commit したチケットの `status` が新しい文を出しています。`GATE_SCRIPTS_REVISION=caa7116b` を付けて回すと、直す前の scripts では落ちます。
    
    ## AC ごとの確かめ
    
    - AC（1つ）: `pdh.py status` と `pdh.py next` の出力で、反例の読み手か差分の読み手の判定が `rescope` のときの進め方を言う文（今の main で「`rescope` は PDH-agree-scope」と書いている文）は、どれも、元の AC を保つ案と変える案を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開いて返された `<request>` を会話に出すよう言い、その依頼をすでに開いたか返事を `pdh.py request close` で残してあるなら開かないよう言い、変更を選ぶ返事なら PDH-agree-scope に戻るよう言う
      - 確かめた版: 40a56622（evidence.md の AC の行）。そのあと候補版までに変えたのはチケットの記録だけです。
      - 確かめ方: 3つの gate の試験が通りました。
        - `StatusTest.test_rescope_guidance_before_and_during_an_open_request`: 反例と差分の `rescope` の行を commit した番の `next:`、依頼を開いたあとの「返事を待つあいだに進められる作業」。
        - `NextTest.test_counterexample_is_looked_for_once`: 反例の読み手の結果を受け取った番。
        - `NextTest.test_reader_that_failed_or_returned_nothing_is_not_counted`: 差分全体の読み手の結果を受け取った番。
      - 直す前の版の scripts（caa7116b）では、同じ試験の5か所がすべて落ちました。`scripts/` と `checks/` に古い文は残っていません。PM も一時ディレクトリで `status` を打ち、新しい文が出るのを見ました。
    
    ## レビューと全体試験
    
    - 反例の読み手 review-1: 反例は選ばれませんでした。読み手がいちばん近いとした場面は、反例の読み手の結果を受け取ったあとに製品を直して `next` を打つと、修正の差分の読み手を起こし、反例の案内を出力から落とすというものです。直す前の版でも同じ動きで、`status` は同じ文を出すので、直さず、起票も known-limits への記入もしていません。
    - 差分の読み手 review-2: 指摘はありませんでした。
    - 全体試験: 40a56622 で通りました（test-all: all checks passed）。
    - main とのぶつかり: `git merge-tree` で、main（7ce89268）とぶつからないことを確かめました。
    
    ## 承認の前に知っておくこと
    
    - 合意（Q890=1、記録の Q1）は、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではありません。
    - 今回やらなかったこと: `rescope` の行を commit した番の step を PDH-agree-scope に移すこと、`request open` を使わずに会話へ直接書いたことを数える仕組み、`github-bot/`。
    - 起票の候補はありません。
    
    ## 依頼と返し方
    
    - Q2=1 (推奨) 候補版 4c870969af268db49eefeb010b4f2d2132f9e29f で閉じてよい。AC を試験と手で確かめ、全体試験も通っているためです。
    - Q2=2 差し戻す（理由を書いてください）。
    
    Q2=1 なら、承認を記録して、監督から close の番を受けたあとに `./ticket.sh close` を打ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `4c870969af268db49eefeb010b4f2d2132f9e29f`。初回合意の版 `caa7116b6834043e582d0fd065697f7454be1030`。
    - 全体試験を通した版（`suite-pass`）`40a566223924362bfd757d39793170e4e42fe51c`。その版から候補版までに変わったファイルは `tickets/261213-155347-rescope-turn-asks-request-open/evidence.md`、`tickets/261213-155347-rescope-turn-asks-request-open/progress.md`、`tickets/261213-155347-rescope-turn-asks-request-open/suite-pass`、`tickets/261213-155347-rescope-turn-asks-request-open/ticket.md`、`tickets/261213-155347-rescope-turn-asks-request-open/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-13T16:10:57Z@e214f04879b23d86308b9d29c0658527a6ca1661 | pdh（GitHub issue 207）: 読み手が rescope と判定したときの status・next の案内を直したチケットを、候補版 4c870969 で閉じてよいか決めてください
    Q2=1（会話の Q891=1。12/14、候補版 4c870969af268db49eefeb010b4f2d2132f9e29f で閉じてよい）。監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。監督が挙げた決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...4c870969 の tickets の外は scripts/pdh_next.py・pdh_status.py・tests/gate/test_pdh_status.py だけ、merge-tree でぶつからない、初回合意から github-bot/ と docs/ の差分なし、監督の clone で gate-junit.sh の3試験が候補版で OK・GATE_SCRIPTS_REVISION=caa7116b では5件 FAIL、suite-pass 40a56622 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）。

