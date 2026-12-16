## Q1 open | human | 2026-12-16T04:37:19Z#human-agreement | pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    
    ## 背景と理由
    
    初回合意を済ませたチケットで main を取り込むと、そのあいだにほかのチケットが Brief を変えて main に入っていた場合、`pdh.py status`・`next` は「Brief が合意した版と違う」として再合意の番を返します。依頼者がその Brief の変更をほかのチケットで選んでいても同じで、同じ答えをもう一度求められます（12/09 に1回起きた）。今の main（5b7f16c2）でも、gate の試験と同じ並べ方の一時ディレクトリで再現しました（`status`・`next` が `step=PDH-agree-scope`、`ready` が `product-brief.md differs from the agreement` で止まる）。
    
    原因は、`scripts/pdh.py` の `check_tree` が HEAD の Brief を合意した版の Brief とそのまま比べることです。製品の差分・読み手・完了承認の `git diff` は、すでに「比べる木」（合意した版に、ベースのブランチから取り込んだ変更を合わせた木）を使っています。Brief もこの木と比べるようにします。
    
    ### 依頼者の言葉（写したもの）
    
    - 「バグチケは全部進めて」（監督が渡した依頼の原文）。
    - 大きな目標「pdhをsimpleにすることです。性能をおとさずに。」。足すコードは AC に要る最小にします。
    - issue 186 の本文は監督が書いたもので、直し方は書いていません。
    
    ### PM が解釈して足したこと
    
    - ベースのブランチに入った Brief の変更は、どのチケットで合意したか（チケットを通したか）を問わず数えません。PDH はベースの履歴から合意の有無を確かめられず、確かめる仕組みを足すのは AC に要る以上になるためです。
    - 手元にベースのブランチや `.ticket-config.yaml` が無いときは、今と同じく合意した版と比べます。
    
    ## 誰が何をできるようになるか
    
    頼んだ人と PM の agent は、合意のあとにベースのブランチを取り込んでも、ほかのチケットがベースで入れた Brief の変更のために再合意を聞かれません。チケットの枝で合意のあとに Brief を書き換えたときは、今と同じく再合意を求められます。
    
    ## AC の全文
    
    1. 初回合意（再合意を記録したあとはその再合意の版）のあとに、チケットの枝で手元のベースのブランチ（PDH が close のベースとして読むもの。`ticket.md` の `base_branch` か `merge_to`、どちらも無いか `default` なら `.ticket-config.yaml` の `default_branch`）を `git merge` で取り込み、ベースのブランチで入った Brief（`product-brief.md`）の変更が HEAD に入ったとき、HEAD の Brief が、合意した版の比べる木（`scripts/README.md` の「比べる木」と同じもの。合意した版と、HEAD と手元のベースのブランチの merge-base を合わせた木）の Brief と同じなら、`pdh.py status`・`pdh.py next` は Brief の違いを理由に `PDH-agree-scope` の番（`missing: 合意した版の Brief・scope・ac-check（…）`）を返さず、`pdh.py ready` もその理由で止まらない。AC ごとの証拠と `counterexample` の行と `suite-pass` を取り込んだ版で取り直してあれば（ほかの記録は取り込む前のまま）、`status`・`next` は完了承認の番（`step=PDH-close-ticket`）を返し、`ready` は通る。チケットが合意で Brief を変えていて、ベースの変更とぶつからずに合わさる場合も同じ
    2. 同じ取り込みのあとでも、HEAD の Brief が合意した版の比べる木の Brief と違うとき（チケットの枝で合意のあとに Brief を書き換えたとき、取り込みでぶつかった Brief を手で直したとき）と、手元にベースのブランチが無いときと、`.ticket-config.yaml` が無いときは、今と同じく `status`・`next` は再合意の番（`step=PDH-agree-scope`、`missing: 合意した版の Brief・scope・ac-check（…）`）を返し、`ready` は Brief が合意した版と違うことを理由に止まる
    3. AC 1・2 の場面は `tests/gate/` の試験で見張る。足した試験は閉じる版の `scripts/` ではすべて通り、直す前の版（main との共通の祖先）の `scripts/` では AC 1 の場面（チケットが Brief を変えていない場合と、ぶつからずに合わさる場合のそれぞれで `status`・`next`・`ready`、再合意のあとに取り込んだ場合で `status`）で失敗する。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`pdh/`（この repo に入れた写し）は変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 完了承認の依頼に、ベースから入った Brief の変化を載せること（下の Q の 2 を選べば入れます）。
    - 手元にベースのブランチが無い checkout（GitHub の bot など）や、古い手元のベースで `origin/<ベース>` を取り込んだ場合の直し。
    - `github-bot/` の変更（依頼者の決まり「coding botは触らなくていい」）。
    
    ## 確かめられなかった前提
    
    - GitHub の bot の checkout に手元のベースのブランチがあるか（未確認。無ければ今と同じく再合意を求めます）。
    - Git 2.38 未満での振る舞い（コードの読みでは、合意の版がベースの祖先でないと今と同じく再合意を求めます）。
    
    ## AC の読み手の指摘と処置
    
    読み手（ac-read-1）の指摘で、AC 1 を既存の「比べる木」で書き直し、ベースの読み方（`merge_to` を含む）と `.ticket-config.yaml` が無いときを足し、取り直す記録を書き、AC 4 に `docs/known-limits.md` を足し、再合意のあとに取り込む場面を AC 3 の試験に足しました。AC に入れなかった場面は、起票せず、合意のあとに次の2行を `docs/known-limits.md` に書きます。
    
    - 行 A（この直しで生まれる制約）: `- ベースのブランチから取り込んだ Brief の変更は、合意した版との違いに数えず、完了承認の \`git diff\`（比べる木から候補版まで）にも出ない。チケットを通さずにベースへ commit した変更も同じ（GitHub issue 186） / ベースの変更がこのチケットの AC の意味を変えても、依頼者がそれを見ないまま完了承認に進むことがある / 完了を承認する前に \`git diff <合意の版> HEAD -- product-brief.md\` で、合意したあとに変わった Brief を見る / ベースで変わった Brief を見ないまま承認し、AC と食い違った例が1件出たら、完了承認の依頼に Brief の変化を載せる / \`scripts/pdh.py\` の \`check_tree\` / 見張り: AC 1 の試験`
    - 行 B（今と同じく再合意を求める場面）: `- 手元のベースのブランチか \`.ticket-config.yaml\` が無いとき、手元のベースのブランチが古いまま \`origin/<ベース>\` を取り込んだとき、Git 2.38 未満で合意の版がベースとの merge-base の祖先でないときは、Brief を今までどおり合意した版と比べる（GitHub issue 186） / ベースで入った Brief の変更でも再合意を求められる / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で再合意を求められた例が報告されたら見直す / \`scripts/pdh.py\` の \`check_tree\`・\`BaseComparison\` / 見張り: AC 2 の試験`
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) AC 1〜5 で進め、合意のあとに行 A・行 B を known-limits に書く。理由: ベースから入る Brief の変更は依頼者がほかのチケットで選んで合意したもので（issue の前提）、Brief の費用の行「人が答えるのは…記録や Brief で答えが決まらない問いだけ」にそって、同じ変更をもう一度見せずに済みます。比べる木は製品の差分と完了承認の差分で既に使っている決まりで、Brief だけ違う扱いにする理由がありません。
    - Q1=2 AC 1〜5 に加えて、完了承認の依頼の「機械で確かめたこと」に、合意した版からベースの取り込みで変わった Brief の差分の行を載せる AC を足す（行 A は書かない）。得: ベースの変更が AC の意味を変える場合も、承認のときに依頼者が見られる。失: 承認の依頼を作るコードと試験が増え、ほかのチケットで選んだ変更を承認のたびに読むことになる。
    - Q1=3 直さない。issue 186 の場面を known-limits に書いて閉じる。得: コードが変わらない。失: 並行するチケットが増えるほど、同じ再合意を聞かれ続ける。
    
    番号で返してください（AC の文の直しなど、自由な返事も受けます）。返事を受けたら first-agreement を記録して、実装に進みます。

## Q1 cancelled | human | 2026-12-16T04:37:45Z | pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    本文の known-limits の行の文面に余計な逆斜線が入ったため、同じ内容で開き直す（依頼者は未読）

## Q2 open | human | 2026-12-16T04:37:47Z#human-agreement | pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    
    ## 背景と理由
    
    初回合意を済ませたチケットで main を取り込むと、そのあいだにほかのチケットが Brief を変えて main に入っていた場合、`pdh.py status`・`next` は「Brief が合意した版と違う」として再合意の番を返します。依頼者がその Brief の変更をほかのチケットで選んでいても同じで、同じ答えをもう一度求められます（12/09 に1回起きた）。今の main（5b7f16c2）でも、gate の試験と同じ並べ方の一時ディレクトリで再現しました（`status`・`next` が `step=PDH-agree-scope`、`ready` が `product-brief.md differs from the agreement` で止まる）。
    
    原因は、`scripts/pdh.py` の `check_tree` が HEAD の Brief を合意した版の Brief とそのまま比べることです。製品の差分・読み手・完了承認の `git diff` は、すでに「比べる木」（合意した版に、ベースのブランチから取り込んだ変更を合わせた木）を使っています。Brief もこの木と比べるようにします。
    
    ### 依頼者の言葉（写したもの）
    
    - 「バグチケは全部進めて」（監督が渡した依頼の原文）。
    - 大きな目標「pdhをsimpleにすることです。性能をおとさずに。」。足すコードは AC に要る最小にします。
    - issue 186 の本文は監督が書いたもので、直し方は書いていません。
    
    ### PM が解釈して足したこと
    
    - ベースのブランチに入った Brief の変更は、どのチケットで合意したか（チケットを通したか）を問わず数えません。PDH はベースの履歴から合意の有無を確かめられず、確かめる仕組みを足すのは AC に要る以上になるためです。
    - 手元にベースのブランチや `.ticket-config.yaml` が無いときは、今と同じく合意した版と比べます。
    
    ## 誰が何をできるようになるか
    
    頼んだ人と PM の agent は、合意のあとにベースのブランチを取り込んでも、ほかのチケットがベースで入れた Brief の変更のために再合意を聞かれません。チケットの枝で合意のあとに Brief を書き換えたときは、今と同じく再合意を求められます。
    
    ## AC の全文
    
    1. 初回合意（再合意を記録したあとはその再合意の版）のあとに、チケットの枝で手元のベースのブランチ（PDH が close のベースとして読むもの。`ticket.md` の `base_branch` か `merge_to`、どちらも無いか `default` なら `.ticket-config.yaml` の `default_branch`）を `git merge` で取り込み、ベースのブランチで入った Brief（`product-brief.md`）の変更が HEAD に入ったとき、HEAD の Brief が、合意した版の比べる木（`scripts/README.md` の「比べる木」と同じもの。合意した版と、HEAD と手元のベースのブランチの merge-base を合わせた木）の Brief と同じなら、`pdh.py status`・`pdh.py next` は Brief の違いを理由に `PDH-agree-scope` の番（`missing: 合意した版の Brief・scope・ac-check（…）`）を返さず、`pdh.py ready` もその理由で止まらない。AC ごとの証拠と `counterexample` の行と `suite-pass` を取り込んだ版で取り直してあれば（ほかの記録は取り込む前のまま）、`status`・`next` は完了承認の番（`step=PDH-close-ticket`）を返し、`ready` は通る。チケットが合意で Brief を変えていて、ベースの変更とぶつからずに合わさる場合も同じ
    2. 同じ取り込みのあとでも、HEAD の Brief が合意した版の比べる木の Brief と違うとき（チケットの枝で合意のあとに Brief を書き換えたとき、取り込みでぶつかった Brief を手で直したとき）と、手元にベースのブランチが無いときと、`.ticket-config.yaml` が無いときは、今と同じく `status`・`next` は再合意の番（`step=PDH-agree-scope`、`missing: 合意した版の Brief・scope・ac-check（…）`）を返し、`ready` は Brief が合意した版と違うことを理由に止まる
    3. AC 1・2 の場面は `tests/gate/` の試験で見張る。足した試験は閉じる版の `scripts/` ではすべて通り、直す前の版（main との共通の祖先）の `scripts/` では AC 1 の場面（チケットが Brief を変えていない場合と、ぶつからずに合わさる場合のそれぞれで `status`・`next`・`ready`、再合意のあとに取り込んだ場合で `status`）で失敗する。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh.py`・`scripts/pdh_status.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`pdh/`（この repo に入れた写し）は変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - 完了承認の依頼に、ベースから入った Brief の変化を載せること（下の Q の 2 を選べば入れます）。
    - 手元にベースのブランチが無い checkout（GitHub の bot など）や、古い手元のベースで `origin/<ベース>` を取り込んだ場合の直し。
    - `github-bot/` の変更（依頼者の決まり「coding botは触らなくていい」）。
    
    ## 確かめられなかった前提
    
    - GitHub の bot の checkout に手元のベースのブランチがあるか（未確認。無ければ今と同じく再合意を求めます）。
    - Git 2.38 未満での振る舞い（コードの読みでは、合意の版がベースの祖先でないと今と同じく再合意を求めます）。
    
    ## AC の読み手の指摘と処置
    
    読み手（ac-read-1）の指摘で、AC 1 を既存の「比べる木」で書き直し、ベースの読み方（`merge_to` を含む）と `.ticket-config.yaml` が無いときを足し、取り直す記録を書き、AC 4 に `docs/known-limits.md` を足し、再合意のあとに取り込む場面を AC 3 の試験に足しました。AC に入れなかった場面は、起票せず、合意のあとに次の2行を `docs/known-limits.md` に書きます。
    
    - 行 A（この直しで生まれる制約）:
      > - ベースのブランチから取り込んだ Brief の変更は、合意した版との違いに数えず、完了承認の `git diff`（比べる木から候補版まで）にも出ない。チケットを通さずにベースへ commit した変更も同じ（GitHub issue 186） / ベースの変更がこのチケットの AC の意味を変えても、依頼者がそれを見ないまま完了承認に進むことがある / 完了を承認する前に `git diff <合意の版> HEAD -- product-brief.md` で、合意したあとに変わった Brief を見る / ベースで変わった Brief を見ないまま承認し、AC と食い違った例が1件出たら、完了承認の依頼に Brief の変化を載せる / `scripts/pdh.py` の `check_tree` / 見張り: AC 1 の試験
    - 行 B（今と同じく再合意を求める場面）:
      > - 手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満で合意の版がベースとの merge-base の祖先でないときは、Brief を今までどおり合意した版と比べる（GitHub issue 186） / ベースで入った Brief の変更でも再合意を求められる / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で再合意を求められた例が報告されたら見直す / `scripts/pdh.py` の `check_tree`・`BaseComparison` / 見張り: AC 2 の試験
    
    ## 依頼と返し方
    
    - Q2=1 (推奨) AC 1〜5 で進め、合意のあとに行 A・行 B を known-limits に書く。理由: ベースから入る Brief の変更は依頼者がほかのチケットで選んで合意したもので（issue の前提）、Brief の費用の行「人が答えるのは…記録や Brief で答えが決まらない問いだけ」にそって、同じ変更をもう一度見せずに済みます。比べる木は製品の差分と完了承認の差分で既に使っている決まりで、Brief だけ違う扱いにする理由がありません。
    - Q2=2 AC 1〜5 に加えて、完了承認の依頼の「機械で確かめたこと」に、合意した版からベースの取り込みで変わった Brief の差分の行を載せる AC を足す（行 A は書かない）。得: ベースの変更が AC の意味を変える場合も、承認のときに依頼者が見られる。失: 承認の依頼を作るコードと試験が増え、ほかのチケットで選んだ変更を承認のたびに読むことになる。
    - Q2=3 直さない。issue 186 の場面を known-limits に書いて閉じる。得: コードが変わらない。失: 並行するチケットが増えるほど、同じ再合意を聞かれ続ける。
    
    番号で返してください（AC の文の直しなど、自由な返事も受けます）。返事を受けたら first-agreement を記録して、実装に進みます。

## Q2 closed | human | 2026-12-16T04:38:36Z@298c4bd2b3171d3c2febeeaf11ec4c2ffce679d2 | pdh（GitHub issue 186）: 合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにする AC で進めてよいか決めてください（会話の Q1060）
    Q2=1（会話の Q1060=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜5 で進め、合意のあとに known-limits へ行 A・行 B を書く。監督の理由: issue は依頼者がすでに選んだ Brief の変更について同じ答えをもう一度求めないこと（Brief の費用の行）を求めていて、1 がそのまま当たる。製品の差分・読み手・完了承認の差分はすでに比べる木を使い、ベースから入った製品の変更も承認の依頼に出ない。Brief だけを承認の依頼に載せる 2 はその決まりから外れてコードと試験を足す。行 A はその決まりを Brief にも当てたことの記録として受け入れる）

## Q3 open | human | 2026-12-16T05:15:34Z#question | pdh（GitHub issue 186）: AC 1 の「取り直す記録」に coverage の結果が抜けていた。AC 1 の文を直すか、coverage の照合を直すかを決めてください（会話の Q1061）
    pdh（GitHub issue 186）: AC 1 の「取り直す記録」に coverage の結果が抜けていた。AC 1 の文を直すか、coverage の照合を直すかを決めてください（会話の Q1061）
    
    ## 背景と理由
    
    このチケットは、合意のあとにベースのブランチを取り込んで入った Brief の変更で、再合意を求めないようにするものです（初回合意: 会話の Q1060=1）。実装は済み、差分の読み手は指摘なし、全体試験は通りました。
    
    反例の読み手が、AC 1 の後半の約束が守られない場面を挙げ、PM が再現しました。AC 1 の後半は「AC ごとの証拠と `counterexample` の行と `suite-pass` を取り込んだ版で取り直してあれば（ほかの記録は取り込む前のまま）、`status`・`next` は完了承認の番を返し、`ready` は通る」です。
    - 再現: coverage の検査（`pdh/checks/verify-coverage.sh`。PDH の配布物に入っている）がある製品で、coverage の結果（`coverage-results.json`）を取り込む前の版で記録したままにすると、`status`・`next` は `step=PDH-verify-behavior`（`missing: verify-coverage.sh が通る記録（coverage: validated files differ since …: 'product-brief.md'）`）を返し、`ready` も同じ理由で止まります。
    - 今回の直し（Brief の違いで再合意を求めない所）は効いています。止めているのは coverage の検査です。
    - 直す前の版（5b7f16c2）でも、Brief でない製品のファイルをベースで変えて取り込むと、同じく coverage で止まります。coverage の照合は比べる木を使わないので、ベースを取り込むたびに coverage の結果を取り直す、前からの振る舞いです。PM が書いた AC 1 の「取り直す記録」の一覧に、coverage の結果が抜けていました。
    - どちらを選んでも、依頼者に聞く問いは増えません（coverage の取り直しは agent の作業です）。
    
    ## 依頼と返し方
    
    - Q3=1 (推奨) AC 1 の後半を次のように直す（コードは今のまま。ほかの AC も今のまま）。「AC ごとの証拠と `counterexample` の行と `suite-pass` と coverage の結果（`coverage-results.json`。製品に `verify-coverage.sh` があるとき）を取り込んだ版で取り直してあれば（ほかの記録は取り込む前のまま）、`status`・`next` は完了承認の番（`step=PDH-close-ticket`）を返し、`ready` は通る」。あわせて、coverage の検査を置いた場面の試験を AC 1 の試験に足す。理由: issue が求めるのは、依頼者がすでに選んだ Brief の変更について同じ答えをもう一度求めないこと（Brief の費用の行）で、それは今の実装で満たせています。coverage の取り直しは、ベースを取り込むたびに今も agent がしている作業で、変えると issue の範囲の外まで振る舞いが変わります。
    - Q3=2 coverage の照合にも比べる木を使うように直す（`scripts/pdh_coverage.py` を変え、AC 4 の範囲に足す）。AC 1 の文は今のまま。得: ベースを取り込んだあとに coverage を取り直さずに済む（Brief でない製品の変更の取り込みでも同じ）。失: issue 186 の外の振る舞い（すべてのベースの取り込みでの coverage の扱い）を変え、コードと試験が増える。
    
    番号で返してください（`Q3=1` のように。自由な返事も受けます）。1 なら AC 1 を直して再合意を記録し、試験を足して証拠を取り直します。2 なら AC を直して再合意を記録し、実装に戻ります。

## Q3 closed | human | 2026-12-16T05:16:25Z@2d3dacb20e6f3a2d35be8ba8e3c0069e9d04b6ec | pdh（GitHub issue 186）: AC 1 の「取り直す記録」に coverage の結果が抜けていた。AC 1 の文を直すか、coverage の照合を直すかを決めてください（会話の Q1061）
    Q3=1（会話の Q1061=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1 の取り直す記録に coverage の結果を足し、コードは今のまま、coverage の検査を置いた場面の試験を足す。監督の理由: issue の目的（同じ Brief の変更で人に聞き直さない）はもう満たせていて、coverage の取り直しは前からの振る舞いで人への問いを増やさない。2 は issue の外の振る舞いを変えるので、このチケットでは範囲を広げない。coverage の照合が比べる木を使わない件は監督が起票する）

## Q4 open | human | 2026-12-16T05:32:18Z#approval | pdh（GitHub issue 186）: 合意のあとにベースのブランチから取り込んだ Brief の変更で再合意を求めないようにしたチケットを、候補版 72d14654 で閉じてよいか決めてください（会話の Q1062）
    pdh（GitHub issue 186）: 合意のあとにベースのブランチから取り込んだ Brief の変更で再合意を求めないようにしたチケットを、候補版 72d14654 で閉じてよいか決めてください（会話の Q1062）
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で、初回合意を済ませたチケットを進める PM の agent と、合意・承認に答える依頼者。
    
    - 合意のあとに、チケットの枝で手元のベースのブランチ（`ticket.md` の `base_branch`、無ければ `.ticket-config.yaml` の `default_branch`）を `git merge` で取り込み、ほかのチケットがベースで入れた Brief の変更が一緒に入っても、`pdh.py status`・`next` は再合意の番（`step=PDH-agree-scope`）を返さず、`ready` も止まらない。Brief は、製品の差分や完了承認の `git diff` と同じ「比べる木」（合意した版に、ベースから取り込んだ変更を合わせた木）と比べる。チケットが合意で Brief を変えていて、ベースの変更とぶつからずに合わさる場合と、再合意のあとに取り込む場合も同じ。
    - チケットの枝で合意のあとに Brief を書き換えたとき、取り込みでぶつかった Brief を手で直したとき、手元にベースのブランチか `.ticket-config.yaml` が無いときは、今と同じく再合意を求める。
    - 取り込んだあとに取り直す記録は、AC ごとの証拠・`counterexample`・`suite-pass`・coverage の結果（会話の Q1061=1 の再合意で足した）。
    - 製品の変更: `scripts/pdh.py`（`BaseComparison.brief` を足し、`check_tree` がそれと比べる。`status` は合成した木を一時の object 置き場に作り、object を残さない）、`scripts/pdh_status.py`（呼び出しの1行）、`scripts/README.md`（表の1行）、`docs/known-limits.md`（合意で受け入れた2行）、`tests/gate/test_pdh_status.py`（7つの試験）。`git diff main...HEAD` で tickets/ の外に変わるのはこの5ファイルだけ。
    
    利用者が確かめる方法: 候補版の worktree で `bash tickets/261216-043101-base-brief-keeps-agreement/tests/test-ticket-local.sh` を実行する（`claude`・`codex` と `OPENAI_API_KEY` は試験が自分で外す。約2分）。終了値0と、`after: 7 tests, 0 expected Brief failures`・`before: 7 tests, 13 expected Brief failures` が出れば、足した試験がこの版で通り、直す前の版（main との共通の祖先 544ac1ff）の scripts では AC 1 の場面が Brief の違いで落ちることが分かる。
    
    ## AC ごとに確かめたこと（evidence.md）
    
    1. ベースの Brief を取り込んでも合意を保つ: gate の試験4つ（Brief を変えていない場合、ぶつからずに合わさる場合、再合意のあと、coverage の検査を置いた場合）で、`status`・`next` は `step=PDH-close-ticket`、`ready` は終了値0。版 0272c8d0 と同じ scripts で確かめた。
    2. 比べる木と違うときと、ベースか設定が無いときは今と同じく止まる: gate の試験3つと、既存の PDH の更新の試験で、`step=PDH-agree-scope` と `ready` の終了値1。
    3. 試験が直す前の版で落ちる: チケットの試験（上の「確かめる方法」）。
    4. 変わるファイル: `git diff --name-only main...HEAD` で確かめた。
    5. 全体試験: `next` が起こした suite-2 が 0272c8d0 で exit 0（`test-all: all checks passed`）。そこから候補版までの変更は、チケットの記録だけ。
    
    ## 読み手
    
    - AC の読み手（ac-read-1）の指摘で AC を書き直してから、合意を求めた（会話の Q1060=1）。
    - 反例の読み手（review-1）は、coverage の検査がある製品では、取り込む前の coverage の結果が古くなり、AC 1 の取り直す記録だけでは完了承認に進まない場面を挙げた。PM が再現した。前からの振る舞いで、AC 1 の一覧から coverage の結果が抜けていたので、AC 1 を直して再合意した（会話の Q1061=1）。その場面の試験も足した。
    - 差分の読み手（review-2、修正の差分の review-3）は、2回とも指摘なし。
    
    ## 起票と known-limits
    
    - このチケットでは起票していない。coverage の照合が比べる木を使わない件（ベースを取り込むたびに coverage を取り直す）は、監督が起票すると決めた（Q1061 の返事）。
    - 合意のあとに known-limits に足した2行は、この依頼の最後の節にある（合意で受け入れた文面）。
    
    ## 確かめていないこと
    
    - GitHub の bot の checkout に手元のベースのブランチがあるか。無ければ、今と同じく再合意を求める（known-limits の2行目）。
    - Git 2.38 未満と、merge-base が複数ある履歴での振る舞い。
    - 実際の製品のチケットで main を取り込む場面は、gate の試験の一時の repo でだけ確かめた。
    
    ## 依頼と返し方
    
    - Q4=1 候補版 72d1465457e17dfa03b355a2ce8158fc5d9b8294 で閉じてよい
    - Q4=2 閉じない（理由と、戻すステップを添える）
    
    番号で返してください。1 なら `approval` の行を記録し、監督の指示を待って `./ticket.sh close` を実行します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - ベースのブランチから取り込んだ Brief の変更は、合意した版との違いに数えず、完了承認の `git diff`（比べる木から候補版まで）にも出ない。チケットを通さずにベースへ commit した変更も同じ（GitHub issue 186） / ベースの変更がこのチケットの AC の意味を変えても、依頼者がそれを見ないまま完了承認に進むことがある / 完了を承認する前に `git diff <合意の版> HEAD -- product-brief.md` で、合意したあとに変わった Brief を見る / ベースで変わった Brief を見ないまま承認し、AC と食い違った例が1件出たら、完了承認の依頼に Brief の変化を載せる / `scripts/pdh.py` の `check_tree` / 見張り: `test_base_brief_merge_keeps_agreement`、`test_base_brief_merge_combines_agreed_edits`、`test_base_brief_merge_keeps_reagreement`
    - 手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満で合意の版がベースとの merge-base の祖先でないときは、Brief を今までどおり合意した版と比べる（GitHub issue 186） / ベースで入った Brief の変更でも再合意を求められる / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で再合意を求められた例が報告されたら見直す / `scripts/pdh.py` の `check_tree`・`BaseComparison` / 見張り: `test_constraint_base_brief_without_local_base_or_config_needs_reagreement`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `72d1465457e17dfa03b355a2ce8158fc5d9b8294`。初回合意の版 `3ab42fe79455562e456dc0c8c597fc306233b8b8`。再合意で改訂した版 `ee103c00ac7a30e00ed4fc92e9beff871748729e`。
    - 全体試験を通した版（`suite-pass`）`0272c8d0d8134b9f8a960a7cb50b1484e2dc2a70`。その版から候補版までに変わったファイルは `tickets/261216-043101-base-brief-keeps-agreement/checklist.md`、`tickets/261216-043101-base-brief-keeps-agreement/coverage-results.json`、`tickets/261216-043101-base-brief-keeps-agreement/evidence.md`、`tickets/261216-043101-base-brief-keeps-agreement/progress.md`、`tickets/261216-043101-base-brief-keeps-agreement/suite-pass`、`tickets/261216-043101-base-brief-keeps-agreement/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-16T05:34:30Z@1bcdc08df447d60a8811f22621cf6954d8c7ef3d | pdh（GitHub issue 186）: 合意のあとにベースのブランチから取り込んだ Brief の変更で再合意を求めないようにしたチケットを、候補版 72d14654 で閉じてよいか決めてください（会話の Q1062）
    Q4=1（会話の Q1062=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 72d14654 で閉じる。known-limits の2行も受け入れる。監督の理由: AC 5件とも候補版で確かめられ、読み手の指摘も残っていない。known-limits の2行は合意（Q1060=1）で決めたもの。監督が自分の clone で gate の8試験が候補版で通り、544ac1ff の scripts で13件落ちることを確かめた）

