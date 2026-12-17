## Q1 open | human | 2026-12-17T07:37:09Z#human-agreement | pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞る件を、下の AC で進めてよいか、SKILL.md の文字数の上限をどう扱うかを決めてください（AC を聞いた版 b17ef01c）。会話の問いの番号は Q1350。
    Q1. pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞る件を、下の AC で進めてよいか、SKILL.md の文字数の上限をどう扱うかを決めてください（AC を聞いた版 b17ef01c）。会話の問いの番号は Q1350。
    
    ## 背景と理由
    
    依頼者は 12/17 に、決まりの監査の候補 8・9 を直すと決めた（依頼者の答え「go: 1〜9」）。直すのは PM が従う `skills/pdh/SKILL.md` の 2 つの文。
    
    ### 依頼者の言葉から写した向き（出典: GitHub issue 252 の本文）
    
    - 呼び名: 製品の文書にすでに呼び名があれば PM はそれを使い、人に聞くのは製品の文書に無く本人にしか決められない呼び名のときだけにする。
    - 記録: 決まりで選んだことを `progress.md` に書くのは、AC の扱いが変わる選択と、前の返事をもとにした選択だけにする。決まりで答えが決まる問いを PM が聞かずに選ぶ向きは変えない。
    - 確かめること: 人に聞く問いが増えない。後から追うのに要る記録は残る。SKILL.md の文字数の上限を超えない。
    
    ### PM が解釈して足した部分
    
    - LLM が動く所の変更なので、PM を走らせた 1 回の結果では決めず（AGENTS.md 19 行）、文の中身と、既存の記録や検査が変わらないことで確かめる（AC 1〜5）。
    - `pdh.py` は選んだことを書いた行を数えない（今も数えない）。`ac-check`・`ac-read`・`first-agreement`・`approval` などの行の検査は `scripts/` にあり、`scripts/` は変えない（AC 4）。
    - `docs/known-limits.md` 68 行（PM が聞かずに選んだことを PDH は調べない）の回避の欄は「合意の依頼に PM が選んだことを並べ、依頼者が直す」となっている。書かなくなる選択は合意の依頼にも並ばなくなるので、その欄だけを直す（AC の読み手の指摘で足した）。
    
    ### 確かめたこと（main 206b6863）
    
    - 2 つの文を書いているのは SKILL.md の 148 行と 155 行だけで、ほかの文書に写しは無い。155 行は `tests/gate/test_pdh_status.py` の試験が文面で調べているので、試験の文面も合わせる。
    - **SKILL.md は今 8,642 文字で、試験の上限 8,642 とちょうど同じ。** 2 つの文に新しい条件を書くと、詰めても 40〜56 文字増える（下書きを当てて数えた）。2 つの項の中だけで収めるには、呼び名の項の例「（endpoint を「受け口」、version を「版」など）」を削るくらいしか無い。
    - 並行する issue 251 のチケット（261217-072923-tidy-stale-duplicate-docs）が SKILL.md の 47 行と 142 行の文を消す予定で、main に入れば 70 文字ほど空く見込み。その PM に上限を新しい長さまで下げるかを問い合わせているが、まだ返事が無い。
    
    ## AC（scope.md の全文）
    
    1. `skills/pdh/SKILL.md` の「記録と文面の言葉」の呼び名の項は、製品の文書にすでにある呼び名は PM がそれを使い、利用者に確かめるのは製品の文書に無く本人にしか決められない呼び名のときだけと書く。「新しい呼び名が要るときは先に利用者に確かめ」の文は残らない。同じ項の、その分野の開発者がふつうに書く呼び名を使うこと、英語の術語に漢字や和語を当てた呼び名を新しく作らないこと、定着した外来語と英語の識別子をそのまま使うこと、見つけた造語をその場で直すことは残る
    2. `skills/pdh/SKILL.md` の「質問と引き継ぎ」の「聞く必要があるか。」の項は、決まりで答えが1つに決まって聞かずに選んだことのうち、選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書くのは、AC の扱いが変わる選択と、前の返事をもとにした選択だけと書く。同じ項の、答えを決める材料（依頼・Brief・PDH 原則・`AGENTS.md`・記録（前の返事を含む）・今の振る舞い・調べれば分かる事実）、答えが1つに決まるなら聞かずに選ぶこと、聞くのはそれでも答えが1つに決まらないときと本人しか知らない値や事情だけであることは変わらない
    3. main との共通の祖先から閉じる版までの `skills/pdh/SKILL.md` の差分は、上の2つの項の中に収まり、利用者に聞く場面を足す文を含まない
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `skills/pdh/SKILL.md`・`tests/gate/test_pdh_status.py`・`docs/known-limits.md` の中に収まり、`docs/known-limits.md` で変わるのは、PM が聞かずに選んだことの行（main 206b6863 の 68 行）の回避の欄で、合意の依頼に並ぶ PM の選んだことが `progress.md` に書いた選択（AC の扱いが変わる選択と前の返事をもとにした選択）だけになり、ほかの選択は記録にも合意の依頼にも出ないことを書くところだけ。`scripts/`・`checks/`・`USAGE.md`・この repo に入れた写しの `pdh/` は変わらず、`pdh.py` が数える `progress.md` の行（`ac-check`・`ac-read`・`first-agreement`・`re-agreement`・`approval`・`request`）の形と検査、`ac-read` の行の処置の欄に決めた決まりを書く案内、合意の人の番が合意の依頼に PM が決まりで選んだこと（`ac-read` の行の処置の欄と、選んだことを書いた行にあるもの）を見せるよう言う案内は変わらない
    5. `tests/gate/test_pdh_status.py` の `test_skill_records_choices_when_the_rules_determine_the_answer` は、「聞く必要があるか。」の項の新しい文面（書くのは AC の扱いが変わる選択と前の返事をもとにした選択だけ）と、変わらない文面を調べる。`skills/pdh/SKILL.md` の文字数は `test_skill_describes_parallel_readers_and_suite` の上限（今は 8,642 文字）を超えず、このチケットでその上限の数を上げない
    6. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - `ac-read` の行の処置の欄に決めた決まりを書く決まり（`scripts/pdh_status.py`、`scripts/README.md`）は変えない。
    - この repo に入れた写しの `pdh/` は入れ替えない（別の commit の作業）。
    - PM が実際に聞く回数・書く行を走らせて測ることはしない。
    
    ## 確かめられなかった前提
    
    - issue 251 のチケットが SKILL.md の上限を今の 8,642 のまま残すか、新しい長さまで下げるか（問い合わせ中）。
    - 「AC の扱いが変わる選択」「本人にしか決められない呼び名」の境目は文面からは決まらない（AC の読み手の指摘）。issue 252 の言葉をそのまま使う。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手が挙げた、会話が切れたあとの再開、`pdh-update` とこの repo の写しの入れ替え、Codex CLI、完了の承認の場面は、AC に入れず、起票も known-limits への記入もしない。どれも今の版で正しく動く場面（書かなくなるのは決まりで答えが1つに決まる選択だけで、再開のときも決まりから選び直せる。`pdh-update` と Codex は同じ SKILL.md を配るだけ）。決まり: SKILL.md の PDH-agree-scope と `pdh.py status` の ac-read の needs。
    - 文字数を合わせるために呼び名の項の例を削る道は採らない。例は「新しく作らない呼び名」を PM に示す中身で、AC 1 が残すとした決まりの中身を減らすため。
    
    ## 依頼と返し方
    
    - **Q1350=1（推奨）** AC 1〜6 のまま進める。上限 8,642 は上げない。issue 251 のチケットの変更が main に入ってから、その空きで 2 つの文を書き換える（それまで実装は待つ）。issue 251 のチケットが上限を新しい長さまで下げた場合や、閉じずに終わった場合は、もう一度聞く。理由: 依頼者が issue 252 に「上限を超えない」と書いており、SKILL.md は会話の要約のあとに付け直す本文で、短く保つ向き（docs/known-limits.md 91 行）を守れる。待つのは agent の時間で、依頼者の作業は増えない。
    - **Q1350=2** AC 5 を「上限を、書き換えで増えた文字数だけ上げ、`docs/known-limits.md` 91 行の数を同じ値に直す」に変え、AC 4 の known-limits で変わる所に 91 行の数を足して、issue 251 のチケットを待たずに進める。上限を上げた例は 9d3f1d9b に 1 つある。issue 252 の「上限を超えない」とは食い違う。
    - **Q1350=3** AC 1 から「英語の術語に漢字や和語を当てた呼び名」の例（endpoint・version）を外し、例を削って今の上限に収める。待たずに進められるが、PM が造語を避ける手がかりが減る。
    - 別の案や AC の文の直しは、自由に書いてください。
    
    返事を受けたら、その番号と内容を `first-agreement` に記録して実装（`./ticket.sh start`）へ進みます（1 のときは start まで進め、issue 251 のチケットの変更が main に入って取り込んでから実装の worker を起こします）。

## Q1 closed | human | 2026-12-17T07:37:44Z@1a8f202d1e26526fb5ac681215e2d84d3d32a5cc | pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞る件を、下の AC で進めてよいか、SKILL.md の文字数の上限をどう扱うかを決めてください（AC を聞いた版 b17ef01c）。会話の問いの番号は Q1350。
    Q1=1（会話の Q1350=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜6 を版 b17ef01c のとおり合意。上限 8,642 は上げず、issue 251 の変更が main に入ってから取り込み、その空きで書き換える。決まり: issue 252 の「skills/pdh/SKILL.md の文字数の上限を超えない」。2 はこれに反し、3 は依頼者が 3657215f で入れた例を減らし issue の範囲の外。issue 251 のあとも空きが足りないか、issue 251 が閉じずに終わったら聞き直す）

## Q2 open | human | 2026-12-17T10:47:19Z#approval | Q2. pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞ったチケット（261217-072943-narrow-naming-ask-and-choice-record）を、候補版 21ec93663c90fd1d88f73e3efe335a94984a6ad3 で閉じてよいかを決めてください。会話の問いの番号は Q1351。
    Q2. pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞ったチケット（261217-072943-narrow-naming-ask-and-choice-record）を、候補版 21ec93663c90fd1d88f73e3efe335a94984a6ad3 で閉じてよいかを決めてください。会話の問いの番号は Q1351。
    
    ## このチケットで達成したこと
    
    PDH を使って製品を作らせる人（依頼者）と、その PM（agent）が対象。PM が従う `skills/pdh/SKILL.md` の 2 つの文を、依頼者が 12/17 に決めた向き（issue 252）に直した。製品に届くのは、製品の root で `pdh-update` を打って取り込んだとき（この repo の写し `pdh/` は変えていない）。
    
    - 呼び名（148 行）: 「新しい呼び名が要るときは先に利用者に確かめ」を、「製品の文書にある呼び名は PM が使う。文書に無く本人にしか決められない呼び名だけ、先に利用者に確かめる。」に変えた。造語を作らない決まり（endpoint・version の例）と、見つけた造語を直す決まりは残る。
    - 記録（155 行）: 「聞かずに選び、選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書く。」を、「聞かずに選ぶ。AC の扱いが変わる選択と前の返事をもとにした選択だけ、選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書く。」に変えた。決まりで答えが決まる問いを聞かずに選ぶ向きと、聞く場面の文は変わらない。
    - `docs/known-limits.md` 68 行（PM が聞かずに選んだことを PDH は調べない）の回避の欄を、合意の依頼に並ぶのは `progress.md` に書いた選択（上の2種）だけで、ほかの選択は記録にも合意の依頼にも出ない、に直した。
    - `tests/gate/test_pdh_status.py` の `test_skill_records_choices_when_the_rules_determine_the_answer` を新しい文面に合わせた。
    - SKILL.md は 8,624 文字で、上限 8,642 は上げていない（issue 251 の変更を main から取り込んで空いた分に収めた）。
    
    ### 利用者が確かめる方法
    
    - 候補版の `skills/pdh/SKILL.md` の「記録と文面の言葉」と「質問と引き継ぎ」の節を開き、上の 2 つの文を読む。
    - `git diff 6747ba4d..21ec9366 -- . ':!tickets'` で、変わったのが 3 つのファイルの 5 行だけであることを見る。
    - 試験を回し直すには、チケットの worktree で `bash tickets/261217-072943-narrow-naming-ask-and-choice-record/tests/test-ticket-local.sh`（C1〜C5 ok が出れば成功）。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. 呼び名の項: チケットの試験 C1 ok（195f5616）。初回合意の版 b17ef01c と main との共通の祖先 6747ba4d の木では NG。
    2. 「聞く必要があるか。」の項: C2 ok。gate の試験の関数も通り、変える前の SKILL.md では同じ試験が落ちる。
    3. SKILL.md の差分は 2 つの項だけで、「確かめ」「聞」の数は増えていない: C3 ok。
    4. tickets の外で変わったのは SKILL.md・test_pdh_status.py・known-limits.md の 3 つで、known-limits は 68 行の回避の欄だけ: C4 ok。`scripts/`・`checks/`・`pdh/` は変わっていないので、`pdh.py` が数える記録の行と検査も変わらない。
    5. 試験の文面と文字数: C5 ok（8,624 文字、上限 8,642）。
    6. 全体試験: next が起こした suite-1 が 195f5616 で終了値0（test-all: all checks passed）。
    
    読み手: 反例の読み手 review-1 は、`ac-read` の行の処置の欄に書く「AC に入れない」選択が、新しい文の書く2種に入るかを挙げた。PM は、AC に入れるかを決める選択は「AC の扱いが変わる選択」に入ると読み、ok とした（決まり: issue 252 の本文の例、ticket.md、AC 4。progress.md に記録した）。差分の読み手 review-2 は指摘なし。
    
    ## 未確認のことと懸念
    
    - PM が実際に聞く回数や書く行が減るかは、走らせて測っていない（LLM が動く所は 1 回の結果で決めない決まり）。
    - 「AC の扱いが変わる選択」「本人にしか決められない呼び名」の境目は、文面だけでは決まらない（AC の読み手の指摘）。上の読み方と違う使われ方が報告されたら見直す。
    - このチケットで起票した issue は無い。
    
    ## 依頼と返し方
    
    - **Q2=1（推奨）** 候補版 21ec93663c90fd1d88f73e3efe335a94984a6ad3 で閉じてよい。AC 1〜6 をこの版の系統で確かめており、2 人の読み手の残る指摘も無い。
    - **Q2=2** 閉じない。直してほしい点を書いてください（実装か合意に戻ります）。
    
    返事を受けたら、その番号を `approval` に記録して `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - PM が依頼者に聞いた問いと、聞かずに選んだことが、決まりで答えが1つに決まるものかを PDH は調べない（`request open` は依頼の中身を調べず、選んだことの行も数えない） / 決まりで答えが決まる問いでチケットが止まることや、答えが決まらない問いを PM が選んでも依頼者が合意の依頼で気づかないことがある / `status`・`next` の案内に従い、PM は `progress.md` に書いた選択（AC の扱いが変わる選択と前の返事をもとにした選択）だけを合意の依頼に並べる。依頼者はそれを読み、合意の返事で直す。ほかの選択は記録にも合意の依頼にも出ない / 決まりで答えが決まる問いを聞いた例か、答えが決まらない問いを選んだ例が報告されたら見直す / `skills/pdh/SKILL.md` の「質問と引き継ぎ」、`scripts/pdh_status.py` の `forms` と合意の人の番 / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `21ec93663c90fd1d88f73e3efe335a94984a6ad3`。初回合意の版 `b17ef01c4c9baa6d9b1bb64439a5515d6bf1c32c`。
    - 全体試験を通した版（`suite-pass`）`195f5616e7940f15d94c99711e576e3816163cd9`。その版から候補版までに変わったファイルは `tickets/261217-072943-narrow-naming-ask-and-choice-record/checklist.md`、`tickets/261217-072943-narrow-naming-ask-and-choice-record/coverage-results.json`、`tickets/261217-072943-narrow-naming-ask-and-choice-record/evidence.md`、`tickets/261217-072943-narrow-naming-ask-and-choice-record/progress.md`、`tickets/261217-072943-narrow-naming-ask-and-choice-record/suite-pass`、`tickets/261217-072943-narrow-naming-ask-and-choice-record/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T10:48:17Z@9de52b911cfccfedba29943c0707bf8d747eff9c | Q2. pdh（GitHub issue 252）: 新しい呼び名を人に聞く場面と、決まりで選んだことを progress.md に書く場面を絞ったチケット（261217-072943-narrow-naming-ask-and-choice-record）を、候補版 21ec93663c90fd1d88f73e3efe335a94984a6ad3 で閉じてよいかを決めてください。会話の問いの番号は Q1351。
    Q2=1（会話の Q1351=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 21ec93663c90fd1d88f73e3efe335a94984a6ad3 で閉じてよい。根拠: 直す範囲は依頼者が 12/17 に決まりの監査の候補 8・9 を go と決めたもの、依頼者の「全部進めて」。監督の確認: main...候補版の tickets の外の差分は SKILL.md・known-limits.md・test_pdh_status.py の3ファイル5行、SKILL.md 8,624 文字、merge-tree でぶつかりなし、候補版から main まで tickets の外の commit なし、b17ef01c から候補版まで scope.md と Brief は同じ、suite-pass の版 195f5616 と候補版で tickets の外の差なし、差分を全部読んだ、監督の写しでチケットの試験 rc=0（C1〜C5 ok））

