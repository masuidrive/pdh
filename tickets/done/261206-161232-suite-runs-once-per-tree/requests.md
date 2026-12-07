## Q1 open | human | 2026-12-06T16:28:24Z#human-agreement | PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: AC の読み手が挙げた、AC が扱っていない3つの場面を、AC に入れるか known-limits に書くかを選んでください。
    PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: AC の読み手が挙げた、AC が扱っていない3つの場面を、AC に入れるか known-limits に書くかを選んでください。
    
    **背景と理由**　合意の前に、会話を引き継がない読み手（ac-read-1、claude）に Brief と AC の全文だけを読ませました。読み手は、Brief の場面のうち AC が扱っていないものを4つ挙げました。そのうち「作業中のチケットを持ったまま PDH を更新すると、今のチケットごとの記録が使い回されない」は、今の known-limits の行（合意のあとに `pdh/` を更新すると全体試験も取り直しになる。チケットの途中で PDH を更新しない）が同じ場面を書いているので、足しません。残りの3つは次のとおりです。
    
    - S1 GitHub の bot に任せる場面: bot の run では、runner が run ごとに消えるので、Git のディレクトリに置いた全体試験の記録も run の外には残りません。run の中では使い回せますが、run をまたぐと回し直します。run の中で全体試験を回して `suite-pass` を commit するので、承認のあとの close の run が全体試験を回し直すことはありません（`ready` は commit された `suite-pass` を数える）。
    - S2 製品のスクリプトや CI が `pdh.py test` を呼んでいる場面: このチケットで `pdh.py test` を消すので、更新のあと、その呼び出しは使い方の誤りで落ちます（黙って通ることはありません）。pdh の bot と Stop hook は呼んでいません。製品が呼んでいるかは分かりません。
    - S4 すでに `scripts/test-all.sh` を持つ製品が更新する場面: 導入と更新は製品の `scripts/test-all.sh` を書き換えないので、製品が先頭にヘルパーの1行を足さない限り、PM が打った全体試験と close のあとの打ち直しは使い回されず、「同じ版の全体試験を二度回す」がその製品では残ります。INSTALL.md に1行を書くだけでは、利用者がそれを知る機会がありません。今 PDH を入れている製品は、どれも `scripts/test-all.sh` を持っています（INSTALL.md が用意するよう求めているため）。
    
    **依頼と返し方**
    
    1. (推奨) **S4 は AC に入れ、S1 と S2 は known-limits に書く（今の scope.md の形）**。S4 は、製品の `scripts/test-all.sh` がヘルパーを呼んでいないとき、導入と更新が `note` の行で、先頭に足す1行を示します（3つ目の AC。今ある post_start_command の note と同じ仕組み）。S1 と S2 は、1つ目の AC の known-limits の行 (b)・(c) にします。S4 は PDH を入れている製品のほとんどに当たり、知らせないと、このチケットで無くす「1時間かかる全体試験を二度待つ」（Brief の許せない失敗「AC に要る以上の時間をかけられる」）がその製品で残るので推します。S1 は run の中では使い回せ、S2 は呼んでいれば更新のあとに落ちて気づけるので、Brief の許せる失敗（頼んだ人が受け入れて known-limits に書いた制約）に収まります。
    
    2. **3つとも known-limits に書く**。3つ目の AC から note の文を外し、1つ目の AC の known-limits に (d)「既存の `scripts/test-all.sh` にヘルパーの1行を足していない製品では、記録も使い回しもしない」を足します。既存の製品の利用者は、INSTALL.md を読んで自分で1行を足します。
    
    ほかの扱い（たとえば S2 も導入の検査で止める）にするときは、そのまま書いてください。`Q1=1` のように番号で返してください。2 かほかの扱いなら、scope.md を直して commit し、その版で AC への合意を記録します（AC への合意は次の依頼で聞きます）。

## Q2 open | human | 2026-12-06T16:28:56Z#human-agreement | PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    
    **背景と理由**　実装は、AC に明示の返事をもらってから始めます。対象の版は commit 7830449（チケット `tickets/261206-161232-suite-runs-once-per-tree/`、ブランチは main。手元だけで push していない）。記録にあるもの: AC ごとの前提を今のコードで確かめた `ac-check` 9行、AC の読み手の `ac-read` の行、DONE で受け取った読み手 ac-read-1（claude）。AC の外の場面の扱いは、前の依頼（Q1）で聞いています。この AC は Q1=1（推奨）の形で書いてあります。
    
    今のコードで起きていること（main 9ef2672 のコードを読み、全体試験に関わる今の試験10件が通ることを確かめた）:
    
    - 全体試験は `pdh.py test` が回し、結果をチケットごとに残す。チケットの worktree では `.git/worktrees/<名前>` の下に残り、元の checkout と共有しない。PM が自分で打った `scripts/test-all.sh`（pdh の repo では `tools/test-all.sh`）は記録されないので、`next` が同じ版をもう一度回す。close のあとの main での打ち直しも、前の結果を使えない。
    - `next` は全体試験をその場で回し、終わるまで待つ。Claude Code は timeout を付けずに打ったコマンドを120秒で裏に移し、10分で止めるので、それより長い全体試験は `suite-pass` まで届かない（#109 のコメントの実測）。
    - pdh の repo では、`AGENTS.md` の2か所と CI が `tools/test-all.sh` を打つよう書いている。
    
    誰が何をできるようになるか: PDH で coding agent に製品を作らせる依頼者は、全体試験に1時間かかる製品でも、同じ版の全体試験を二度待たない（PM が先に回した版も、close のあとの base branch での打ち直しも、前の結果を使い回す）。長い全体試験も、会話のコマンドの時間制限で止められずに `suite-pass` まで届くので、AC に答えたあとは見張らずに待てる。
    
    AC（`scope.md` の全文）:
    
    - `skills/pdh/SKILL.md`・`INSTALL.md`・`USAGE.md`・`scripts/README.md` は、製品の全体試験のコマンドを `scripts/test-all.sh` の1つとして書き、`pdh.py test` も `--at` も書いていない。前の版の全体試験は、その版の worktree を作って `scripts/test-all.sh` を打つと書いている。`skills/pdh/SKILL.md` の文字数（UTF-8 の文字の数）は、直す前（9ef2672 の 8,562 文字）より多くない。pdh の repo で全体試験を打つよう書いている所（`AGENTS.md` の2か所、CI の `.github/workflows/test-all.yml`、`tools/update-ticket-sh.sh` の出力と、それが書く `integration/ticket.sh.upstream` の注記）は、`scripts/test-all.sh` を打つ。`docs/known-limits.md` に、今の行と同じ形で次の3行がある。(a) 試験の実行器（vitest、pytest など）や `scripts/test-all.sh` 以外のコマンドで回した全体試験は、記録も使い回しもしない。(b) GitHub の bot の run では、記録はその run の runner の中にしか残らず、run をまたいでは使い回さない。(c) 製品のスクリプトや CI が `pdh.py test` を呼んでいると、更新のあと、その呼び出しは使い方の誤りで落ちる。
    - 導入と更新（`install.py`。`--check` も）は、製品の `AGENTS.md`・`CLAUDE.md`・`README.md` と `.github/workflows/` の workflow（`*.yml`・`*.yaml`）に `scripts/test-all.sh` 以外の全体試験のコマンドが書かれていたら、ファイルと行を示し、何も変えずに 0 以外で終わる。全体試験のコマンドと見なすのは、名前がちょうど `test-all.sh` のファイルへのパス（`test-all.sh` の直前が英数字・`-`・`_`・`.` でないもの）のうち、`test-all.sh` の直前が `scripts/` でないもの（例 `bash tools/test-all.sh`、`pdh/tools/test-all.sh`。`e2e-test-all.sh` は見なさない）。pdh の repo の全体試験は、同じ検査を pdh の repo の同じファイルに当て、通る。
    - 製品に `scripts/test-all.sh` が無いとき、導入と更新は `scripts/test-all.sh` の雛形を置く。雛形は、先頭（shebang の次の1行）で pdh の記録と使い回しのヘルパー（`pdh/scripts/pdh.py`）を呼び、本体は、製品の全体試験をここに書くことを1行出して 0 以外で終わる（全体試験を書く前に `suite-pass` が書かれない）。製品に `scripts/test-all.sh` があるときは、導入も更新も書き換えない。そのファイルがヘルパーを呼んでいなければ、導入と更新は `note` の行で、結果を使い回すには先頭に足す1行を示す。`INSTALL.md` にも、その1行が書いてある。pdh の repo の `scripts/test-all.sh` は、同じヘルパーを repo の `scripts/pdh.py` から先頭で呼ぶ（pdh の repo の `pdh/` は、閉じたあとに入れ替えるまで直す前の写しのため）。
    - 先頭でヘルパーを呼ぶ `scripts/test-all.sh`（雛形、1行を足した製品のもの、pdh の repo のもの）は、鍵が同じで終了コード 0 で終わった記録があれば、全体試験を回さず、通った commit と記録の場所を1行出して終了コード 0 で終わる。鍵は、HEAD の tree から `tickets/` を除いたものと、今の `pdh.py test` が鍵に入れている環境（OS と CPU の種類、製品の `scripts/test-env.sh` が出す `NAME=VALUE` の行、値が絶対パスのファイルならその中身）。`scripts/test-env.sh` の出す値が変わると、同じ tree でも回す。tree からは、今の `pdh.py test` と違って、チケットの `tests/` も除く（チケットの試験は全体試験に入れないため）。環境変数 `PDH_SUITE_RERUN=1` を付けると、記録があっても回す。
    - 記録が無いとき、同じ `scripts/test-all.sh` は全体試験を回し、全体試験が終了コード 0 で終わったときだけ記録する。0 以外で終わった回は記録せず、`scripts/test-all.sh` の終了コードは全体試験の終了コードのまま変わらない（`set -e` で途中で止まる全体試験と、失敗しても最後まで進んで 0 以外で終わる全体試験の両方）。回し始めるときに `tickets/` の外に commit していない変更（Git が未追跡として挙げるファイルを含む）があれば、記録があっても使い回さずに回し、終わっても記録しない。
    - 記録は Git の共通のディレクトリ（`git rev-parse --git-common-dir` が指す所）の中に置き、元の checkout とチケットの worktree のどちらで残した記録も、同じ鍵ならもう一方で使い回す（`scripts/test-env.sh` が checkout ごとに違う値を出す製品では鍵が変わるので、使い回さない）。このチケットの版の PDH を入れた製品で、`./ticket.sh close` のあと base branch の checkout で `scripts/test-all.sh` を回すと、全体試験は回らず、出力（標準出力と標準エラーを合わせたもの）の最後の行に、チケットの worktree で全体試験が通った commit と記録の場所が出る（base branch がチケットの start のあとに進んでいないとき）。
    - このチケットの版の PDH を入れた製品で、`suite-pass` を書く番（PDH-check-readiness）の `pdh.py next` は、全体試験の前の検査（d5e6fc1 の `scripts/pdh.py` の `run` が `test` でしている検査: Brief と `scope.md` が合意か再合意の版のままか、AC ごとの `ac-check`・`ac-read` と初回合意の記録があるか、チケットの記録のほかに commit していない変更が無いか、`pdh/checks/*.sh` を `PDH_PHASE=test` で呼んで通るか）を同じにして、通らなければ全体試験を起こさずに理由を返す。通れば、今の HEAD と同じ鍵で通った記録があるときは、全体試験を起こさずに `suite-pass` に今の HEAD を書き、commit するコマンドを返す。記録が無いときは、`scripts/test-all.sh` を worker として会話から切り離して起こし、その場では待たずに `waiting=worker`（終了コード 11）と、次に打つ `python3 pdh/scripts/pdh.py worker wait <名前>` を返す。
    - このチケットの版の PDH を入れた製品で、全体試験の worker が走っているあいだ、`pdh.py worker wait <名前>` は既定の 150 秒で `RUNNING`（終了コード 75）を返し、`pdh.py status` と `pdh.py next` は `waiting=worker` を返して2つ目の全体試験を起こさない。`next` を実行した側の process group を殺しても、全体試験は最後まで走る。worker が終わったあとの `next` は、全体試験が終了コード 0 で終わり、HEAD が worker を起こしたときの commit のままなら、`suite-pass` に HEAD を書いて commit するコマンドを返す。0 以外で終わったときは `suite-pass` を書かず、終了コードと出力の場所を返す。HEAD が変わっていたときは `suite-pass` を書かず、HEAD が変わったことを返す（そのあとの `next` は、今の HEAD について7つ目の AC のとおりに進む）。`pdh.py ready` と `./ticket.sh close` は今までどおり、commit された `suite-pass` が今の版を覆うかを数える。
    - `python3 pdh/scripts/pdh.py test …`（`--at` を含む）はコマンドとして無くなり、打つと使い方の誤りで終わる。`pdh.py status`・`pdh.py next` の出力と、worker への依頼（出力のディレクトリの `prompt.md`）に `pdh.py test` が出てこない。実装の worker への依頼は、全体試験を自分で回さず、変更に関わる試験に絞って回すよう頼む（全体試験は `pdh.py next` が回す）。
    
    #113 の本文から変えた所と足した所:
    
    - 雛形の本体は、製品の全体試験をここに書くことを1行出して 0 以外で終わる（3つ目）。本文は雛形の中身を書いていません。0 で終わる雛形だと、全体試験を書く前の製品に `suite-pass` が付くためです（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。
    - pdh の repo の `scripts/test-all.sh` も先頭でヘルパーを呼ぶ（3つ目）。pdh を製品にした実走（run102c）の二度回しを直すためです。今の pdh の repo の `scripts/test-all.sh` は最後に exec するので、先頭で trap を置く形のままでは記録されません（試した）。exec をやめるか、ヘルパーが全体試験を子のプロセスとして回すかは、実装で決めます。
    - 全体試験のコマンドと見なすものを「名前がちょうど `test-all.sh` で、直前が `scripts/` でないパス」と決めた（2つ目）。
    - `next` が全体試験の worker の結果を受け取るとき、HEAD が変わっていたら `suite-pass` を書かない（8つ目）。本文の「回している間に HEAD が変わらないこと」を worker の形にしたものです。ヘルパーの1行がある製品では、チケットの記録だけが変わった HEAD は同じ鍵になるので、回し直さずに `suite-pass` を書けます（7つ目）。
    - ベンチ（本文の「確かめ方」）はしません。AC はどれも `pdh.py`・`install.py`・文書の決まった動きなので、試験で確かめます。
    
    変わること:
    
    - `pdh.py test` と `--at` が無くなる。前の版の全体試験は、その版の worktree で `scripts/test-all.sh` を打つ。
    - 導入と更新は、製品の `AGENTS.md`・`CLAUDE.md`・`README.md`・workflow に `tools/test-all.sh` などが書いてあると止まる（2つ目）。製品は、その行を `scripts/test-all.sh` に書き換えてから入れ直す。製品の試験そのものは変わらない（`scripts/test-all.sh` から `tools/test-all.sh` を呼べばよい）。AC の読み手は、止めることが Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を入れたり、新しいバージョンに入れ替えたりできる」とぶつかると指摘しました。止めない形は下の 2 です。
    - 全体試験の記録の場所が、チケットの `tmp/suite/` から Git の共通のディレクトリに移る。作業中のチケットの今の記録は、更新のあと使い回されない（今の known-limits の行のとおり、チケットの途中で PDH を更新しない）。
    
    閉じたあとにすること（AC ではない。閉じたあとの main でしかできない）: 手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit します（push はしない）。入れ替えるまで、この repo の `pdh/` は `pdh.py test` を持ち、`next` は全体試験をその場で回します。このチケット自身の全体試験も、直す前の `pdh.py test` が回します。チケットの中で入れ替えない理由は #120 と同じです（close は squash merge で、ブランチの commit は main に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。
    
    今回やらないこと: PM が全体試験を直接打つのを止める hook。全体試験の起動し直し。鍵に shell や shell のオプションを入れること。製品の既存の `scripts/test-all.sh` の書き換え。試験の実行器（vitest、pytest など）を直接呼んだ実行の記録と使い回し（known-limits に書く）。ベンチ。push。
    
    確かめたことと、確かめていないこと:
    
    - AC ごとに、前提にしているコードと今の試験を確かめた（`ac-check` 9行）。試したこと: bash の EXIT の trap は、`set -e` で途中で止まる全体試験でも、最後まで進んで `exit 3` で終わる全体試験でも終了コードを見られ、終了コードを変えない。exec のあとでは動かない。`git rev-parse --git-common-dir` は元の checkout と worktree で同じ `.git` を返す。#120 の close の squash commit は、`tickets/` を除くとチケットの HEAD と同じ tree だった。
    - AC の読み手の指摘12件のうち7件で AC を直した（`ac-read` の行）。直さなかったのは、鍵の書き方が作り方寄りという1件（鍵は、いつ使い回してよいかを決める保証そのもので、#113 の本文が今の鍵のまま環境を含めると書いている）と、依頼者に選んでもらう4件（Q1 の3場面と、下の 2）。直したあとの AC には読み手を起こしていない（AC の読み手は合意の前に1回と `pdh.py` が決めている）。
    - 別の進め方（alternatives の読み手）は起こしていない。#109 と #113 の経過で依頼者が案を比べてきたため（PM が全体試験を直接打つのを hook で止める案は #109 でやめた。`pdh.py test` を残して切り離す案では、PM が打った全体試験と close のあとの打ち直しを使い回せない）。alternatives の読み手は既定で codex で動き、`~/.codex/config.toml` に信頼の行を書き足すので、この run では起こしていない。
    - 未確認: このチケットの版の `next` と close は、この repo では直す前の `pdh/` が動かすので、使い捨ての製品（`tools/test-shared-gate.sh` と同じ形）で確かめる。Codex の PM で全体試験の worker を待つ形は、今の worker と同じ `worker wait`（150秒ずつ）で、全体試験の worker では動かしていない。
    
    **依頼と返し方**
    
    1. (推奨) **この AC（Q1 の答えに合わせた版）と、閉じたあとにすることで合意する**。導入と更新は、別の全体試験のコマンドが書いてあると止まる（2つ目の AC のまま）。止めると、PM が製品の文書に従って別のコマンドで全体試験を回し、`next` がもう一度回す場面（run102c で起きた）が、導入の時点で無くなるので推します（Brief の許せない失敗「AC に要る以上の時間をかけられる」）。製品が直すのは文書の中のコマンドの名前だけで、製品の試験そのものは保たれます（外部制約の「通常の試験を保ったまま」）。
    
    2. **2つ目の AC を「止めずに、`note` の行でファイルと行を示して続ける」に替えて合意する**。製品の文書を書き換えなくても、導入と更新ができます（外部制約の「製品の開発手順…を保ったまま」）。文書を直さない製品では、PM が文書に従って別のコマンドで回した全体試験を、`next` がもう一度回すことがあります。
    
    3. **合意の前に、別の進め方（alternatives の読み手）を受け取る**。読み手を codex で起こすなら `~/.codex/config.toml` への信頼の行の書き込みを許すこと、claude で起こすなら製品の `.pdh-config.json` に `{"workers": {"alternatives": {"engine": "claude"}}}` を書いて commit することが要ります。どちらにするかも書いてください。
    
    `Q2=1` のように番号で返してください。1 か 2 なら、Q1 の答えに合わせて scope.md を直した版（直す所が無ければ今の版）で合意を記録し、`./ticket.sh start` して、試験の計画と実装に進みます。AC の文を直したいときは、直したい所をそのまま書いてください。直して、もう一度聞きます。

## Q1 closed | human | 2026-12-06T16:32:24Z@d3193334cd0caab0af512f69ad3f4b2ca4d47c5f | PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: AC の読み手が挙げた、AC が扱っていない3つの場面を、AC に入れるか known-limits に書くかを選んでください。
    Q1（会話の Q166）=1（推奨）: S4 は AC に入れ、S1 と S2 は known-limits に書く（今の scope.md の形）。監督の Claude が推奨の 1 を選んだ。依頼者が自分で答えたのではない。依頼者の言葉: 「これから寝ます。その間にpmになるべく推奨で進めておいて、朝判断して必要なら手戻りしたい。」依頼者は朝に確かめ、必要なら戻す

## Q2 closed | human | 2026-12-06T16:32:25Z@ea393e0c36fcd422da63dc2b5f28fd64c30c429f | PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 完了条件（AC）と、閉じたあとにすることに合意してください。
    Q2（会話の Q167）=1（推奨）: この AC（7830449 の版）と、閉じたあとにすることで合意する。導入と更新は、別の全体試験のコマンドが書いてあると止まる。監督の Claude が推奨の 1 を選んだ。依頼者が自分で答えたのではない。依頼者の言葉: 「これから寝ます。その間にpmになるべく推奨で進めておいて、朝判断して必要なら手戻りしたい。」依頼者は朝に確かめ、必要なら戻す

## Q3 open | human | 2026-12-07T00:49:21Z#approval | Q3. PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 候補版 9351f7a8f58d3266099a9c347a97f1b3eba64c70 でこのチケットを閉じてよいかを選んでください。
    Q3. PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 候補版 9351f7a8f58d3266099a9c347a97f1b3eba64c70 でこのチケットを閉じてよいかを選んでください。
    
    ## このチケットで達成したこと
    
    対象は PDH の配布元の `scripts/`・`install.py`・文書と、pdh の repo の全体試験の入口です。このリポジトリに入っている `pdh/` の写しは入れ替えていません。PDH を入れた製品で、依頼者と PM の動きが次のように変わります。
    
    1. 全体試験のコマンドは `scripts/test-all.sh` の1つになりました。`pdh.py test` と `--at` は無くなり、打つと使い方の誤り（終了コード 2）で終わります。前の版の全体試験は、その版の worktree を作って `scripts/test-all.sh` を打ちます。
    2. `scripts/test-all.sh` の2行目でヘルパー（`pdh/scripts/pdh.py`）を呼ぶと、`tickets/` を除いた tree と環境（OS と CPU、`scripts/test-env.sh` の出す値）が同じで、終了コード 0 で終わった記録があれば、全体試験を回さずに、通った commit と記録の場所を1行出して 0 で終わります。記録は `.git/pdh-suite/`（Git の共通のディレクトリ）に置くので、チケットの worktree で通った記録を、close のあとの base branch の checkout でも使い回します。0 以外で終わった回と、`tickets/` の外に commit していない変更がある回は記録しません。終了コードは全体試験のまま変わりません。
    3. `suite-pass` を書く番の `pdh.py next` は、前と同じ検査（合意、`ac-check`・`ac-read`、commit していない変更、`pdh/checks` を `PDH_PHASE=test` で）を通したあと、同じ鍵の記録があれば全体試験を起こさずに `suite-pass` を書きます。記録が無ければ `scripts/test-all.sh` を worker として会話から切り離して起こし、待たずに `waiting=worker` を返します。PM は `pdh.py worker wait` で待ち、終わったら `next` で結果を受け取ります。長い全体試験も、PM のコマンドの時間制限で止められません。
    4. 導入と更新（`install.py`。`--check` も）は、製品の `AGENTS.md`・`CLAUDE.md`・`README.md`・`.github/workflows/*.yml|yaml` に `scripts/test-all.sh` 以外の全体試験のコマンド（`tools/test-all.sh` など）があると、ファイルと行を示して何も変えずに止まります。`scripts/test-all.sh` の無い製品には、全体試験を書くまで 0 以外で終わる雛形を置きます。ヘルパーを呼ばない `scripts/test-all.sh` は書き換えず、先頭に足す1行を `note` の行で示します（`INSTALL.md` にも同じ1行）。
    5. pdh の repo の `scripts/test-all.sh` は、repo の `scripts/pdh.py` のヘルパーを呼び、`AGENTS.md`・CI・`tools/update-ticket-sh.sh` は `bash scripts/test-all.sh` を打ちます。pdh の repo の全体試験は、導入と同じ検査を pdh の repo に当てます。
    6. `docs/known-limits.md` に4行を足しました: (a) 別のコマンドで回した全体試験は記録しない、(b) GitHub の bot の記録は run の中にしか残らない、(c) 製品が `pdh.py test` を呼んでいると更新のあと使い方の誤りで落ちる、(d) bash 以外のシェルで起こした本体は `sh` で動くので、zsh だけの構文は動かない。`skills/pdh/SKILL.md` は 8,556 文字です（直す前は 8,562）。
    
    ## 確かめたことと、確かめる方法
    
    - AC 9つは 944a2b7 で確かめました（`evidence.md` の AC ごとの行）。候補版の `scripts/` を使い捨ての製品の `pdh/` に置く gate の試験 23 件と、導入の試験 3 件が通りました。確かめる方法: チケットの worktree で `bash tickets/261206-161232-suite-runs-once-per-tree/tests/gate-junit.sh /tmp/junit.xml test_pdh.GateTest test_pdh_status.NextTest` と `python3 -B -m unittest tests.test_install_minimal` を打ちます。
    - 手で5つの場面を確かめました（`coverage-results.json` の manual の行）。文書の検索と文字数、pdh の repo の `AGENTS.md` に `bash tools/test-all.sh` を足すと全体試験の最初の段で止まること、旧コマンドが終了コード 2 になること、全体試験の途中でチケットの記録だけを commit しても記録が残ること、shebang の `-e` と dash での起こし方です。
    - 全体試験は、この repo の `next`（直す前の `pdh/` の `pdh.py test`）が cb4d19d で回して通りました（約10分。gate 158 件、ほかの試験 97 件と 26 件など）。そのとき新しい `scripts/test-all.sh` のヘルパーが `.git/pdh-suite/` に記録を残しました。9351f7a は cb4d19d に `suite-pass` を足しただけです。
    - close のあとの使い回しは、同梱の ticket.sh を使う試験（`test_ticket_worktree_restore_and_normal_close`）で確かめました。この repo での close のあとの使い回しは、まだ見ていません。
    - 読み手と直したもの:
      - 証拠を取る番に、PM が AC と違う所を2つ見つけて直しました。全体試験の途中で `tickets/` の中だけを commit すると記録が残らず、同じ tree がもう一度回る（AC5）。`myscripts/test-all.sh` を導入が止める（AC2）。
      - 反例の読み手（review-1）は、shebang の `-e`（`#!/bin/bash -e`）がヘルパーの起こし直しで効かず、落ちた全体試験が通った記録になる場面を選びました（AC5）。直しました。打ち直しの途中で PM が、bash 以外のシェルで起こすと実行権限の無いファイルが Permission denied で回らないこと、`dash -e` の `-e` が効かないことを見つけ、これも直しました。
      - 差分の読み手（review-2）の指摘3件（`scripts/README.md` の status の表の行、文末に「.」の付いたコマンドの見逃し、通らない近道）を直しました。修正の差分の読み手（review-3）は、3件が直り、新しい指摘は0件と答えました。
      - 実装の worker は5回（implement-1〜5）起こしました。Codex の設定は、毎回のあとに変わっていないことを確かめました。
    
    ## 閉じる前に知っておいてほしいこと
    
    - AC の合意（Q1・Q2）は、依頼者が寝ているあいだに監督の Claude が推奨の 1 を選んだものです。依頼者が自分で答えたのではありません。AC か「閉じたあとにすること」を変えるなら、2 を選んでメモに書いてください。
    - ヘルパーの1行は 345 文字（INSTALL.md の形は 349 文字）あります。bash のオプション（`$-`、`set +o`、`shopt -p`）を本体の起こし直しに渡すためです。短い1行（本体を `bash` で起こし直すだけ）では、反例の場面で落ちた全体試験が通った記録になりました。
    - PDH の全体試験の worker は、前の `pdh.py test` と同じく `bash scripts/test-all.sh` で起こします。そのため、製品の `scripts/test-all.sh` が shebang だけで `-e` を付けていると、worker の回では `-e` が効きません。このチケットの前からある動きで、AC の外なので直していません。起票の候補です。
    - このリポジトリの `pdh/` は直す前の版のままです。閉じたあと、#120 と同じように main の squash commit から `pdh/` を入れ替えます。入れ替えるまで、この repo の `next` は `pdh.py test` を使います。
    
    ## 選んでください
    
    Q3=1 (推奨) 9351f7a で閉じてよい。理由: 9つの AC は候補版で確かめてあり、読み手の指摘と PM が見つけた AC との違いは全部直しました。残る制約は known-limits の4行に書き、shebang の `-e` と worker の件はこのチケットの前からある動きで、原則の4（今のチケットで直すのは、満たしていない AC と、今のチケットの変更で壊したものだけ）により起票の候補にします。
    
    Q3=2 閉じずに直す。直すもの（AC の変更を含む）をメモに書いてください。PM は、AC を変えるなら PDH-agree-scope に、変えないなら PDH-implement-change に戻ります。
    
    Q3=3 閉じない（理由を書いてください）。PM は理由に合うステップへ戻ります。
    
    `Q3=1` のように番号で返してください。自由な返答も受け付けます。

## Q3 closed | human | 2026-12-07T01:15:34Z@b961ef96e924ab245ecda019d81b69cbd9af6b41 | Q3. PDH #113（全体試験を版ごとに1回だけ回す。#109 も一緒に閉じる）: 候補版 9351f7a8f58d3266099a9c347a97f1b3eba64c70 でこのチケットを閉じてよいかを選んでください。
    Q3（会話の Q168）=1（推奨）: 候補版 9351f7a8f58d3266099a9c347a97f1b3eba64c70 でこのチケットを閉じてよい。監督の Claude が推奨の 1 を選んだ。依頼者が自分で「1」と答えたのではない。依頼者の言葉（前の夜）: 「これから寝ます。その間にpmになるべく推奨で進めておいて、朝判断して必要なら手戻りしたい。」 朝、監督が Q168 を聞いたときの依頼者の言葉: 「勝手に進めてもらうことになってなかった？」 依頼者はあとで確かめ、必要なら戻す

