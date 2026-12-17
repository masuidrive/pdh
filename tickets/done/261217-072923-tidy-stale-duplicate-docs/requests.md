## Q1 open | human | 2026-12-17T07:43:11Z#human-agreement | Q1. pdh（GitHub issue 251）: 文書の古い文と重複の整理（決まりの監査の候補 1〜7）と、足した範囲で見つけた「比べる相手が今は無い言い方」24 件（L1〜L24）を、下の AC で直してよいかを決めてください（AC を聞いた版 0c9e2f84）。
    Q1. pdh（GitHub issue 251）: 文書の古い文と重複の整理（決まりの監査の候補 1〜7）と、足した範囲で見つけた「比べる相手が今は無い言い方」24 件（L1〜L24）を、下の AC で直してよいかを決めてください（AC を聞いた版 0c9e2f84）。
    
    ## 背景と理由
    
    ### 依頼者がすでに決めたこと（写し）
    - 12/17、決まりの監査の候補 1〜7 をすべて直す（依頼者の答え「go: 1〜9」。issue 251 の本文）。6 は 7e5796d2（issue 114）で両方の文書に書く形に、7 は 09660c81 で INSTALL.md に全文を載せる形にしていたが、今回の決定で改める。
    - 12/17、範囲を足す（issue 251 のコメント）: 「新方式」「旧方式」「以前の」「従来の」「当時の」のように、比べる相手が今は無く何を指すか分からない言い方を、製品の文書・skills・scripts の説明から探して同じチケットで直す。古い記録を読む互換のための説明は消さず、何年何月のどの版の何かを書いて意味が通るようにする。見つけたものの一覧は合意のときに見せる。
    
    ### PM が探して足したこと（解釈）
    - 探した範囲: main 1986eda5 の追跡ファイルから、`tickets/`・`tests/`・この repo に入れた写しの `pdh/`・上流の写しの `ticket.sh`・skills のリンク・`.pdh-install.lock` を除いた 62 ファイル（`*.md`、`skills/`、`scripts/`、`checks/`、`tools/`、`install.py`、`migration.py`、`docs/known-limits.md`）。
    - 探し方: 次の語を含む行を全部拾い、前後を読んで、比べる相手がその場に無いものを選んだ。語: 新方式・旧方式・新しい/古い方式・新しい/古い形式・旧形式・新形式・フォーマット・以前・従来・当時・旧（旧版・旧チケット・旧配置・旧 bot・旧い）・新版・新しい/古い流れ・昔・かつて・今までどおり・これまで・この版から・この版の・前の版・入る前・前の PDH・古い PDH・新しい案内・今は・いまは・現在の・最新。英語は legacy・previous・older・newer・old/new format。日付と commit は `git log -S` で、その印・決まり・文を入れた commit を調べた（progress.md の ac-check の行）。
    - 見つけて直す案にしたのが L1〜L24（下の AC）。互換の説明（L1〜L6、L8、L15、L22）は消さずに日付と commit を足す。そのほかの行は「従来どおり」「今までどおり」を消すか、名前（stage 版、bot）に置き換える。
    - 拾ったが直さないもの（ticket.md に全部ある）: stage 版と名を書き固定の commit へリンクしている文（INSTALL.md 56・233、USAGE.md 35、claude/INSTALL.md・codex/INSTALL.md 5、product-brief.md 15、AGENTS.md 15）。比べる相手がその場にある「前の版」「旧版」（変更の前の版。PRINCIPLES.md 8、SKILL.md 81、USAGE.md 31・96、INSTALL.md 26、scripts/README.md 9・56、methods.md、implementation.md ほか）。時点を言う「以前の」（INSTALL.md 28、USAGE.md 124）。更新するときだけ出る install.py 627 の「この版から」。L7 で通じるようになる INSTALL.md 204〜208 の「旧い取り込みの行」。見出し「旧版との互換性」。known-limits の 17・61・62 行。利用者に出さないコードの注記（pdh.py 1182、test-ticket-local.sh 28）。
    
    ### 誰が何をできるようになるか
    PDH を入れる人・入れ替える人は、同じ手順を一か所で読み、ほかの所からはリンクでたどる（片方だけ古くなって食い違わない）。PM の agent は SKILL.md の重複が減る。あとから文書を読む人と agent は、「以前の」「旧」が何年何月のどの版の何かを読める。
    
    ### 今回やらないこと
    - 規則・検査・コードの振る舞いは変えない（変えるのは文書の文と、`status` の note 1つ・PM に渡す文1つの言い回し、それを照合する試験だけ）。
    - 「拾ったが直さないもの」は直さない。この repo の `pdh/` の写しは変えない（更新で入れ替わる）。
    
    ### PM が決まりで選んだこと
    - 候補 2 は issue の言葉どおり「個数を書かない文」にする（読み手は「数を合わせる」も挙げたが、依頼者の決定に従う）。
    - 候補 7 で写しを消すと、写しを照合する `tests/test_report_prompt.py` が落ちるので消す（照合する相手が無くなる）。候補 1 の文と L6・L20 の文を照合する `tests/gate/test_pdh_status.py` の行も直す。
    - L17 は並行のチケット（GitHub の別 issue、261217-064658-reworded-open-commit-stays-stale）が同じ段落を直している。案のとおり直し、ぶつかったら、あとから取り込むほうが「従来」を残さない形で合わせる。
    - 読み手（ac-read-1）の指摘で、一覧を ticket.md の表から AC に移した。ほかの指摘（製品の写しのリンク、Codex の手順へのたどり方、scripts/README.md 227 行のリンクの文）は AC に入れない。どれもバグでも制約でもないので起票しない（progress.md の ac-read の行）。
    - DB や外部が使う API・CLI の契約は変えない。
    
    ### 確かめられなかった前提
    - 無い。どの AC も、今の文とリンク先・日付・commit を main 1986eda5 で開いて確かめた（progress.md の ac-check の行）。全体試験は閉じる版で回す。
    
    ## AC（全文。scope.md）
    
    - 候補 1: `skills/pdh/SKILL.md` に「途中経過はタグで囲まず、ふつうに話す。」の文が無い。同じ行の「`next` の `goal:` の問いを確かめる。」と、「質問と引き継ぎ」の節の「返事を待たずに進めるもの、報告、復唱は囲まない。」は残る
    - 候補 2: `scripts/README.md` の「worker を起こす」の節の、入口が worker を起こさない場面を並べる前の文が、場面の個数を書かない文になっている。並べた3つの場面の文は変わらない
    - 候補 3: `skills/pdh/SKILL.md` の「worker を起こす」の節が、`workers.implement.engine` と `pm` を書かず、`scripts/README.md#worker-を起こす` へのリンクを残す。リンク先の節に、`.pdh-config.json` の `workers` で役割ごとに engine を変える書き方と、`engine` の値の `pm`（PM と同じ）の説明がある
    - 候補 4: `USAGE.md` に「新方式のチケットはチケットの worktree で通常の close を使う。」の文が無い。同じ段落の「チケットの worktree で `./ticket.sh close` を実行する」は残る
    - 候補 5: `USAGE.md` の、PDH を更新したあとに relabel を実行する手順が、`INSTALL.md` の「既知の移行手順」の節へのリンクになっている。その節に、作業中のチケットの worktree で `python3 pdh/scripts/pdh.py relabel` を1回実行して commit する手順が残る
    - 候補 6: `USAGE.md` の「Codex を PM にするとき」の節が、見出しと `INSTALL.md` の手順へのリンクだけになっている。リンク先に、project を信頼する・`/hooks` で Stop hook を信頼する・hook の項目を書き換えたという note が出たら信頼し直す、の3つの操作が残る
    - 候補 7: `INSTALL.md` の「完了承認の報告を設定する」の節に `scripts/report-prompt.txt` の全文の写しが無く、`scripts/report-prompt.txt` へのリンクがある。写しと `scripts/report-prompt.txt` が同じかを照合していた `tests/test_report_prompt.py` は、照合する写しが無くなるので消す。`scripts/report-prompt.txt` と、それを読む `scripts/pdh_status.py` の処理は変わらない
    - L1: `USAGE.md` の、回答の欄が入る前の PDH で合意したチケットの文が、回答の欄が 2026-12-02 の d8b67296（#96）で入ったことと、合意した版の `pdh.py` にこの欄の決まりが無いチケットは `first-agreement` の行が回答の欄の無い形のまま通ることを書く文になっている
    - L2: `scripts/README.md` の検査の表の `first-agreement` の行の「欄が入る前の `pdh.py` で合意したチケットは当時の形で通す」が、「合意した版の `pdh.py` に回答の欄の決まりが無いチケット（2026-12-02 の d8b67296 より前の PDH で合意したもの）は、回答の欄の無い形で通す」になっている
    - L3: `scripts/README.md` の検査の表の AC の範囲の行の「検査が入る前に初回合意したチケットは当時の決まりで通す」が、「合意した版の `pdh.py` にこの検査が無いチケット（2026-12-08 の 0be9a056、GitHub issue 143 より前の PDH で合意したもの）は、この検査をせずに通す」になっている
    - L4: `scripts/README.md` の relabel の説明の「前の版が日本語で書いた記録の印」が、「2026-12-04 の d353fff2（#107）より前の PDH が日本語で書いた記録の印」になっている
    - L5: `INSTALL.md` の「既知の移行手順」の「前の版の印を書き換え」が、「2026-12-04 の d353fff2 より前の PDH が日本語で書いた印を今の ASCII の印に書き換え」になっている
    - L6: 日本語の印のまま書いた記録があるときに `status` が出す `note:` の「前の版の印のまま書いた記録がある」が、「2026-12-04（d353fff2）より前の PDH の日本語の印のまま書いた記録がある」になっている。この文を照合する `tests/gate/test_pdh_status.py` の試験も同じ文を照合する
    - L7: `INSTALL.md` の `CLAUDE.md` と `AGENTS.md` の節の「以前の版は次の3つを製品に足していた」が「2026-12-02 の 3b99fdd3（#98）より前の PDH は、次の3つを製品に足していた」に、「以前の案内だけが入っていた」が「その PDH の案内だけが入っていた」に、「新しい案内の2行が残る」が「上の2行が残る」になっている
    - L8: `INSTALL.md` の「既知の移行手順」の「以前の PDH が改変したもの」が、「2026-11-30 の 10bacfd6（#84）より前の PDH が改変したもの」になっている
    - L9: `INSTALL.md` の「製品から GitHub coding-bot を外す」の節が、PDH の配布物から GitHub coding-bot を外したのが 2026-12-15 の 9d3f1d9b であることを書き、「この版の `pdh.py status`」が「この版からの `pdh.py status`」に、節の中の「旧 bot」が「bot」になっている
    - L10: `INSTALL.md` の「以前の `PDH_STOP_HOOK=off` はこの版から効かないため」が、「`PDH_STOP_HOOK=off` は 2026-12-15 の 9d3f1d9b（GitHub issue 216）から効かないため」になっている
    - L11: `INSTALL.md` の冒頭の「旧stage方式からの更新」が「stage 版からの更新」になっている
    - L12: `INSTALL.md` の「旧テンプレートの由来をGit履歴で照合するため」が、「製品の `.ticket-config.yaml` が stage 版のどのテンプレート（`claude/templates/`・`codex/templates/`）から作られたかを Git 履歴で照合するため」になっている
    - L13: `INSTALL.md` の「進行中の旧チケット」が「進行中の stage 版のチケット」に、`README.md` の「旧チケット用の」「進行中の旧チケット」が「stage 版のチケット用の」「進行中の stage 版のチケット」になっている
    - L14: `INSTALL.md` の「プロジェクト固有のチェックが旧配置を前提にしているとき」の節の本文の「旧配置への参照」が、「旧配置（stage 版の配置と、2026-11-26 の c5bf6bb1 より前に PDH のスクリプトを製品の `scripts/` に置いていた配置）への参照」になっている。見出しと、見出しを引く `skills/pdh-update/SKILL.md` の文は変わらない
    - L15: `scripts/README.md` の `pdh-session-context.sh` の行が、「stage 版から更新したプロジェクトの SessionStart フックが呼ぶ入口です（更新が、stage 版の `scripts/pdh-session-hook.sh` を呼ぶ行をこのファイルに向ける）。何もしません。」になっている
    - L16: `scripts/README.md` の、開いている依頼で人の番に替わる回の1行目の `reason=` が「従来の」値から `open-request` に変わると書く文が、「この回の1行目の `reason=` は、agent の番の理由（`test-failed`、`needs-request` ほか）ではなく `open-request` です」になっている
    - L17: `scripts/README.md` の「開いた commit が無ければ、閉じたときの commit を使う従来の判定に戻ります」が、「開いた commit が見つからなければ、閉じたときの commit からの差分だけで判定します」になっている。並行のチケット 261217-064658-reworded-open-commit-stays-stale が同じ段落を変えてぶつかったときは、あとから取り込むほうが、その段落に「従来」を残さない形で合わせる
    - L18: `scripts/README.md` の Stop hook の説明の「今までどおり返答の `<request>` だけで通します」が「返答の `<request>` だけで通します」になっている
    - L19: `scripts/README.md` の「終わっていなければ今までどおり `waiting=worker`」が「終わっていなければ `waiting=worker`」になっている
    - L20: 完了承認の番に `next` が PM へ渡す文の「閉じてよいかを聞く文には今までどおり候補版を示す」が「閉じてよいかを聞く文には候補版を示す」になっている。この文を照合する `tests/gate/test_pdh_status.py` の試験も同じ文を照合する
    - L21: `scripts/spawn-worker.sh` の使い方の注記の「--wait の表示も従来どおり」が「--wait の表示も再開しないときと同じ」になっている
    - L22: `docs/known-limits.md` の空のディレクトリの行の「直す前の版で stage 版か旧配置から今の配置へ更新した製品」が、「2026-12-17 の 09355335（GitHub issue 223 の直し）より前の PDH で、stage 版か 2026-11-26 の c5bf6bb1 より前の配置から今の配置へ更新した製品」になっている
    - L23: `docs/known-limits.md` の `--copy-file` の行・`worktree_copy_files` の行・Stop hook の subagent の行・製品の外の `pdh.py` の行・Git 2.38 未満の Brief の行から、「従来どおり」「今までどおり」が消え、ほかの文は変わらない
    - L24: `docs/known-limits.md` の付随ファイルの行の「`scope.md` と `tests/` は従来の規則で照合する」が「`scope.md` と `tests/` の変更は、今も取り直す差分に数える」に、「以前の証拠が通る」が「変える前に取った証拠が通る」になっている
    - 閉じる版で、`python3 tools/check-links.py` が終了値0で終わり、`skills/pdh/SKILL.md` の文字数が `tests/gate/test_pdh_status.py` の上限（8,642 文字）以下で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    - main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、上の AC が挙げたファイルと、候補 1・L6・L20 の文を照合する `tests/gate/test_pdh_status.py` に収まる。`product-brief.md`・`PRINCIPLES.md`・`AGENTS.md`・この repo に入れた写しの `pdh/` は変わらない
    
    ## 依頼と返し方
    
    - `Q1=1`（推奨）: 上の AC（候補 1〜7 と L1〜L24）で進める。依頼者が求めた一覧の全部を直し、互換の説明は日付と commit を足して残すので、issue 251 とコメントの両方を満たす。
    - `Q1=2`: L1〜L24 の一部を外して進める。外す番号を書いてください（例: `Q1=2 L21,L23`）。外した AC を消した版で、もう一度合意を聞きます。
    - `Q1=3`: 直す案の文を変える。番号と、変えたい点を書いてください。直した版で、もう一度合意を聞きます。
    
    返事を受けたら、その版を初回合意として記録し、`./ticket.sh start` してから実装の worker を起こします。

## Q1 closed | human | 2026-12-17T09:30:46Z@5aa7719656e57f78b2c4dd0ad8ac2b9b1d09681e | Q1. pdh（GitHub issue 251）: 文書の古い文と重複の整理（決まりの監査の候補 1〜7）と、足した範囲で見つけた「比べる相手が今は無い言い方」24 件（L1〜L24）を、下の AC で直してよいかを決めてください（AC を聞いた版 0c9e2f84）。
    Q1=1（会話の Q1340=1。12/17、依頼者本人が会話で「1」と答えた（監督から受けた）。候補 1〜7 と L1〜L24 をすべて直す。AC の版 0c9e2f84）

## Q2 open | human | 2026-12-17T10:13:13Z#approval | Q2. pdh（GitHub issue 251）: 文書の古い文と重複の整理（候補 1〜7）と、比べる相手が今は無い言い方 24 件（L1〜L24）の直しを終えました。候補版 f62d2778 で閉じてよいかを決めてください。
    Q2. pdh（GitHub issue 251）: 文書の古い文と重複の整理（候補 1〜7）と、比べる相手が今は無い言い方 24 件（L1〜L24）の直しを終えました。候補版 f62d2778 で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    - PDH を入れる人・入れ替える人（配布元の文書の読み手）は、同じ手順を一か所で読めるようになった。USAGE.md の relabel の手順は INSTALL.md の「既知の移行手順」へのリンクに、USAGE.md の「Codex を PM にするとき」は INSTALL.md の Stop hook の節へのリンクに、INSTALL.md の完了承認の報告のプロンプトの全文の写しは `scripts/report-prompt.txt` へのリンクにした（候補 5〜7）。`skills/pdh/SKILL.md` の重複した2つの文と、`scripts/README.md` の個数の合わない文を直した（候補 1〜3）。USAGE.md の「新方式のチケット」の文を消した（候補 4）。
    - あとから文書を読む人と agent は、「以前の」「旧」「従来」「当時の」「この版から」が何年何月のどの版の何かを読めるようになった。古い記録を読む互換の説明（回答の欄の無い first-agreement、`など` の検査、日本語の印、pdh-flow.md、ticket.sh の改変、SessionStart の入口、空のディレクトリ）は消さず、2026-11-26〜12-17 の commit と日付を書いた（L1〜L8、L15、L22）。ほかは「旧 bot」を「bot」、「旧チケット」を「stage 版のチケット」にするなど名前に置き換えるか、「従来どおり」「今までどおり」を消した（L9〜L14、L16、L18〜L21、L23、L24）。
    - L17（`scripts/README.md` の開いた commit の段落）は、並行のチケット（261217-064658、main 480a6514）が先に段落を書き換えて「従来」の文が無くなっていたので、AC の決まりのとおり変えていない（progress.md の choice の行）。
    - `skills/pdh/SKILL.md` は 8,642 文字から 8,565 文字になった。試験の上限の数（8,642）は変えていない。
    - 変わったファイルは文書のほか、`status` の note の文1つ（`scripts/pdh.py`）、完了承認の番に PM へ渡す文1つ（`scripts/pdh_status.py`）、`scripts/spawn-worker.sh` の注記、それを照合する `tests/gate/test_pdh_status.py` の3行、消した `tests/test_report_prompt.py`（写しを照合していた試験）。規則・検査・出力の形（`note:` などのラベル、終了値）は変わらない。DB は無く、外部が使う API・CLI の契約（出力の形・終了値）も変えていない。
    
    ### 利用者が確かめる方法
    
    - チケットの worktree（または閉じたあとの main）で `git diff b099fc02..f62d2778 -- . ':!tickets'` を開き、11 ファイル・38 行足して 68 行消した差分を読む。案の文は scope.md の各 AC に書いたとおり。
    - 同じ場所で `bash tickets/261217-072923-tidy-stale-duplicate-docs/tests/test-ticket-local.sh`（claude と codex を PATH から外して）を打つと、C1〜C33 が ok と出る。初回合意の版の木を引数に渡すと C1〜C31 が NG と出る。
    
    ## AC ごとの確かめ（evidence.md の各 AC の行、版 548333550d）
    
    - 候補 1〜7（C1〜C7）: チケットの試験が ok（初回合意の版では NG）。リンク先に手順・設定・プロンプトが残ることも照合した。
    - L1〜L24（C8〜C31）: チケットの試験が ok（初回合意の版では NG）。日付と commit の 8 件（d8b67296・0be9a056・d353fff2・3b99fdd3・10bacfd6・9d3f1d9b・c5bf6bb1・09355335）は `git log -S` で照らして合った。L17 は段落に「従来」が無いことを照合した。
    - 閉じる版の検査（C32）: `tools/check-links.py` が終了値0、SKILL.md 8,565 文字、上限の数は 8,642 のまま。全体試験 `scripts/test-all.sh` は 548333550d で終了値0（suite-pass）。
    - 変わるファイルの範囲（C33）: `tickets/` の外は上の 11 ファイルだけで、`product-brief.md`・`PRINCIPLES.md`・`AGENTS.md`・`pdh/` を含まない。
    - 読み手: 反例の読み手 review-1 は反例を見つけず（ok）、差分の読み手 review-2 は指摘なし（ok）。どちらも 32e43fb5 で読み、そのあとの main の取り込み2回（480a6514 以降の main）はこのチケットの差分を変えていない。
    
    ## 承認の前に知ってほしいこと
    
    - 下の「合意のあとに known-limits に足した行」に出る known-limits の行は、新しい制約ではない。L22〜L24 で既にある行の言い回しを直した（日付と commit を足した、「従来どおり」「今までどおり」を消した）だけで、制約の中身は変わらない。
    - この repo に入れた写しの `pdh/` は変えていないので、写しの `scripts/pdh_status.py` は今も「今までどおり候補版を示す」と出す。写しは close のあとの pdh/ の入れ替えで新しい文になる。
    - 起票した issue は無い（ac-read の指摘はどれもバグでも制約でもなかった）。
    - 作業中に main を3回取り込み、そのたびに証拠・coverage・全体試験を取り直した。
    
    ## 依頼と返し方
    
    - `Q2=1`: 候補版 f62d2778d4f702af88c6d9be5f797563af98d414 で閉じてよい。返事を `approval` の行に記録し、チケットの worktree で `./ticket.sh close` を実行します（監督の close の指示を受けてから）。
    - `Q2=2`: 差し戻す。直してほしい AC の番号と点を書いてください。実装に戻ります。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 2026-12-17 の 09355335（GitHub issue 223 の直し）より前の PDH で、stage 版か 2026-11-26 の c5bf6bb1 より前の配置から今の配置へ更新した製品の、`pdh/` の外に残った空のディレクトリ（`scripts/checks/bin`、`scripts/pdh-checks`、`.claude/agents`、`.codex/agents`）は、直した版へ更新しても消えない（GitHub issue 223） / 作業ツリーに空のディレクトリが残り、git も `install.py --check` も知らせない / 中が空のことを確かめてから `rmdir` で消す（`rmdir` は中身のあるディレクトリを消さない） / 残ったディレクトリで製品の検査や試験が失敗した報告が出たら見直す / `install.py` の `Plan.apply` / 見張り: 試験なし
    - `./ticket.sh start --copy-file <path>` で渡した名前は設定や記録に残らない（12/10、GitHub issue 196） / PDH はそのファイルを見分けず、`ready` は `uncommitted paths must be committed before validation` を出す / 写すファイルは `worktree_copy_files` に書く / `--copy-file` で写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_file_argument_is_not_in_the_configured_list`
    - チケットの branch で `worktree_copy_files` から外した path は、その branch の作業ツリーで PDH が見分けない（12/10、GitHub issue 196）。`start` と `pdh.py` はそれぞれを実行した作業ツリーの一覧を読む / 写したファイルが Git の無視対象でなければ、`ready` は commit を勧める / 一覧から名前を外す変更は、そのファイルを Git に無視させてから入れる / 一覧を変えたチケットで写したファイルが commit された例が1件出たら見直す / `./ticket.sh start`、`scripts/pdh.py` / 見張り: `tests/gate/test_pdh_ticket.py` の `test_constraint_copy_removed_from_feature_config_is_not_identified`
    - 説明の文書の外にも製品の差分があるチケットで、製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。成果物だけのチケットと説明の文書だけのチケットでは、成果物や説明の文書を変えたらこれらの記録と `suite-pass`・`approval` を取り直す。このチケットの `scope.md` と `tests/` の変更は、今も取り直す差分に数える（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても変える前に取った証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    - PM が、`type` が `subagent` でない Claude Code の background の作業（background の Bash の `shell` を含む）か、`status` が `running` でない subagent（Claude Code 2.1.340 の本体の説明には `pending` もある。どの時点でそうなるかは未確認）か、Codex CLI の subagent の終わりを待つあいだ、Stop hook は agent の番で3回まで止める。Codex CLI の Stop 入力には `background_tasks` が無い。background の Bash を数えると、dev server のように終わらないコマンドが動いているあいだ hook が止めなくなるため、対象から外している / PM が待つために返答を終えると、hook に続行を求められる / 無し / この形で止まって進まなかった会話が報告されたら、待っている作業の見分け方を見直す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_constraint_background_tasks_without_running_subagent_keep_stop_decisions`
    - Stop hook が会話の触ったチケットとして数えるのは、PDH のコマンドが指定したもの、シェルのリダイレクトと `tee` の書き先、Claude Code の Write・Edit・MultiEdit・NotebookEdit と Codex の apply_patch で書いたもの、`./ticket.sh close` で閉じたものだけ。`./ticket.sh new` での起票（名前の日時がコマンドに無い）や、スクリプトが書いたファイル（`python3 - "$T"` など）は数えない。相対パスの `cd`、前のコマンドから引き継いだ作業ディレクトリ、`cd` をせずに製品の外の `pdh/scripts/pdh.py` を絶対パスで呼ぶ形、製品の checkout の下に置いた clone は、製品の外で動いても数える。subshell の `( … )` の中で製品の外へ `cd` したあと、同じコマンドの中で subshell の後ろに書いた操作や、hook が動くまでに消えて一覧から外れた worktree の中で動いた操作は、製品の中で動いても外と数える / ほかのチケットを触った会話は、こうしてだけ触ったチケットが `tickets/` を探して見つかるものなら、そのチケットが agent の番でも止められずに終わる。触ったチケットが1つも無い会話は、止める / `pdh.py status --ticket-dir` でチケットを指定する / 止めるべき会話を hook が通した報告が出たら、数える書き方を足す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_ticket_whose_files_the_session_wrote_is_one_it_works_on`
    - 手元のベースのブランチか `.ticket-config.yaml` が無いとき、手元のベースのブランチが古いまま `origin/<ベース>` を取り込んだとき、Git 2.38 未満で合意の版がベースとの merge-base の祖先でないときは、Brief を合意した版と比べる（GitHub issue 186） / ベースで入った Brief の変更でも再合意を求められる / 手元のベースのブランチを更新し、そこから取り込む / 手元にベースを置けない運用で再合意を求められた例が報告されたら見直す / `scripts/pdh.py` の `check_tree`・`BaseComparison` / 見張り: `test_constraint_base_brief_without_local_base_or_config_needs_reagreement`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `f62d2778d4f702af88c6d9be5f797563af98d414`。初回合意の版 `0c9e2f845194a5565c9cfea21514e0c702776608`。
    - 全体試験を通した版（`suite-pass`）`548333550dbe03e8a73cd700962335dcd5ae3aee`。その版から候補版までに変わったファイルは `tickets/261217-072923-tidy-stale-duplicate-docs/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T10:14:39Z@a72087a28228ed120be1128f482a8eb93a7f8e9d | Q2. pdh（GitHub issue 251）: 文書の古い文と重複の整理（候補 1〜7）と、比べる相手が今は無い言い方 24 件（L1〜L24）の直しを終えました。候補版 f62d2778 で閉じてよいかを決めてください。
    Q2=1（会話の Q1341=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 f62d2778d4f702af88c6d9be5f797563af98d414 で閉じてよい。根拠: 範囲は依頼者本人が Q1340=1 で決めた、依頼者の「全部進めて」）

