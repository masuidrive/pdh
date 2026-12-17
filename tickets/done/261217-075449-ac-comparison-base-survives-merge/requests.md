## Q1 open | human | 2026-12-17T08:01:20Z#human-agreement | QQ1. PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直し方と AC に合意してください
    QQ1. PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直し方と AC に合意してください
    
    ## 依頼者の言葉と issue に書いた向き
    
    - 依頼者: 「バグチケは全部進めて」「全部進めて」（監督が渡した）
    - issue 236 の本文（監督が書いたもの。依頼者の言葉ではない）の直し方の候補: `checks/` か `ready` が、「変わるファイル」の AC の確かめ方に動く名前（`git diff main` など）を使っていないかを数える。文で足すなら `skills/pdh/SKILL.md` の `PDH-agree-scope` と `skills/pdh/references/` に2行足す。
    
    ## PM が調べて足したこと
    
    - 12/16 の3回は、どれも AC が地の文で、バッククォートの git のコマンドではなかった（261215-231053 の AC 4「初回合意の版から閉じる版までの差分で」と AC 3 の直す前の版、issue 217 のチケットの AC 4 の同じ文、issue 221 のチケットの試験の直す前の版）。
    - 崩れる原因は名前が動くことだけではない。初回合意の版のような固定の SHA でも、そこから2つの版を直に比べる差分は、取り込んだ変更を含む。古い版のファイルを1つだけ取り込んだ版に差し替えると、ほかのファイルと合わない。使い捨ての repo で、`<初回合意の版>..HEAD` は取り込んだ main のファイルを含み、`main HEAD` は取り込んでいない main のファイルを含み、`main...HEAD` はどちらも含まないことを確かめた。
    - 全 114 の `scope.md` の AC で、2つの版を直に比べる git のコマンドは 4 件で、4 件とも製品の振る舞いや文書の例を書いたもの。数える検査は、3回のどれも止めず、この 4 件を止める。
    - `skills/pdh/SKILL.md` は 8,642 文字で、試験の上限 8,642 にちょうど達している。issue 251・252 のチケットも SKILL.md を変えている。
    
    ## 選択肢
    
    1. （PM の推し）`pdh.py status` と `next` が、AC の記録（`ac-check`）の雛形を出す回に、比べる起点の書き方を1行出す。変えるのは `scripts/pdh_status.py` と試験だけ。
       - よい点: PM が AC を実物で確かめて直す回（合意の前なので直しても再合意が要らない）に出る。地の文の AC にも効く。SKILL.md の上限にも、issue 251・252 の変更にもかからない。
       - 悪い点: 人（agent）が従う文で、数える形ではない。守るかは保証しない。合意の前の回に `needs:` が1行増える。
    2. `pdh.py` が合意の前に、AC のバッククォートの git のコマンドで2つの版を直に比べる形（`git diff <版> HEAD`、`<版>..HEAD`）を止める（`など` の検査と同じ形）。
       - よい点: 数える形で、AGENTS.md の「`checks/` や `ready` が数える形を先に検討する」に合う。
       - 悪い点: 12/16 の3回はどれも止めない（地の文だった）。製品の振る舞いとして git のコマンドを書いた AC（今まで 4 件）を止め、抜け道が要る。直す前の版の書き方は見ない。
    3. issue の候補どおり、`skills/pdh/SKILL.md` の `PDH-agree-scope` と `skills/pdh/references/` に2行足す。
       - よい点: スキルを読み込んだときに PM の目に入る。
       - 悪い点: SKILL.md は上限ちょうどなので、ほかの文を削るか上限（と known-limits の行）を上げる必要がある。issue 251・252 のチケットと同じファイルを変えてぶつかる。人が従う文である点は 1 と同じ。
    4. 変えない。監督の PM への共通の指示で防げているので、`docs/known-limits.md` に1行足すだけにする。
       - よい点: コードも試験も増えない。
       - 悪い点: 配布元の外の製品の PM には、その共通の指示が無い。
    
    ## AC（案 1 のとき。全文は scope.md）
    
    1. PDH を入れた製品（閉じる版の `scripts/`・`checks/`・`skills/` を `pdh/` の下に置いた製品）で、`python3 pdh/scripts/pdh.py status` と `python3 pdh/scripts/pdh.py next` が `PDH-agree-scope` で AC の記録の行の雛形（`- ac-check` で始まる雛形）を `needs:` の行に出す回（初回合意の前）は、その雛形の `needs:` の行の直後に、次の文の `needs:` の行を1行出す。初回合意のあとに、合意した版の AC の記録が合わず再合意を求める回（`missing:` が `合意した版の Brief・scope・ac-check` で始まる回。AC の範囲が開いている回は除く）は、同じ文の `needs:` の行を `needs:` の行の最後に1行出す。「AC で比べる起点は、作業中にベースのブランチを取り込んでも、ほかのチケットが閉じてベースのブランチが進んでも変わらない形で書く。変わるファイルは、ベースのブランチとの分かれ目から数える（`git diff <ベースのブランチ>...HEAD`。ベースのブランチが main なら `git diff main...HEAD`）。初回合意の版やベースのブランチとの差分（`git diff <版> HEAD`）で数えると、取り込んだ変更や、まだ取り込んでいないベースのブランチの変更まで入る。直す前の版は、ベースのブランチの名前ではなく完全SHA で書き、試すときはその版のファイルを組にして使う（1つのファイルだけを差し替えると、取り込んだほかのファイルと合わないことがある）」。どちらの回も、ほかの `needs:` の行は文字も並びも変えない
    2. AC 1 の文は、AC 1 の回のほかには出ない（例: `scope.md` に AC の行が無い回、AC の範囲が開いている回、`ac-read` の読み手が動いている回、人の合意を待つ回、ほかのステップの回）
    3. 直す前の版は main の 1a1aabb7d7fbc5372e18c119c006051e7efb6ac5 とする。チケットの試験は、この版の `scripts/`・`checks/`・`skills/` を組にして `tools/test-shared-gate.sh` と同じ並べ方で置いた写しと、閉じる版の同じ組を置いた写しを作り、どちらにも閉じる版の `tests/gate/` と `integration/` を置いて、AC 1 と AC 2 を見張る試験を回す。直す前の版の写しでは、AC 1 の文が出ることを確かめる試験が、その文が無い所で落ちる。閉じる版の写しでは、AC 1 と AC 2 を見張る試験がすべて通る（skip は通ったに数えない）。チケットの試験は `claude` と `codex` を PATH から外し、`OPENAI_API_KEY` を外して回す
    4. main との分かれ目から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_status.py` と `tests/gate/test_pdh_status.py` だけ。`skills/pdh/SKILL.md`、`skills/pdh/references/`、`docs/known-limits.md`、この repo に入れた写しの `pdh/` は変わらない
    5. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    誰が何をできるようになるか（AC の読み手の答え）: PDH を入れた製品で AC を書く PM が、初回合意の前の `ac-check` の番で比べる起点の書き方の指示を受け取り、頼んだ人は作業中にベースのブランチを取り込んでも崩れない AC に合意できる。
    
    ## 今回やらないこと
    
    - すでに合意したチケットの AC を見つけたり止めたりすること（案 2 を選ばない限り）。
    - `scope.md` に AC がまだ無い回に文を出すこと（合意の前は AC を直しても再合意が要らないので、`ac-check` の回で足りる）。
    - 配布元のこの repo では、`pdh/` を入れ替えるまで文は出ない（close のときに入れ替える決まりのとおり）。
    
    ## 確かめられなかった前提
    
    - PM（agent）がこの文を読んで従うかは保証しない（1回走らせた結果では決めない）。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘で AC 1〜3 を書き直した。合意のあとに AC を直す番に文を出すことは、issue の損失（書き直しと再合意）にあたり依頼を果たすのに要るので AC 1 に足した（決まり: AC に入れるのは依頼を果たすのに要る場面だけ）。
    - 読み手の挙げた場面のうち、AC に入れなかったものは今の版で正しく動く場面なので、起票も known-limits への記入もしていない。
    
    答え方: `Q1=1`（案 1 と AC 1〜5 で進める）、`Q1=2`・`Q1=3`・`Q1=4`（その案で AC を書き直して聞き直す）、ほかは言葉で。

## Q1 closed | human | 2026-12-17T08:02:22Z@6016a3e21782ee27be3a9504b4e93b6f8dfe793f | QQ1. PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直し方と AC に合意してください
    Q1=1（会話の Q1360=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。案 1: status と next が ac-check の雛形を出す回と再合意を求める回に、比べる起点の書き方を needs で1行出す。AC 1〜5 で進める。決まり（監督）: 依頼者の「バグチケは全部進めて」「全部進めて」。案 2 は3回のどれも止めず正しい4件を止める。案 3 は SKILL.md の上限（issue 252 で上げないと決めた）にかかり issue 251・252 とぶつかる。案 4 は配布元の外の製品の PM に届かない。案 1 は AC を直しても再合意の要らない回に出て地の文の AC にも効く）

## Q2 open | human | 2026-12-17T08:08:04Z#question | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: AC 1 の、再合意を求める回に文を出す位置の書き直しを選んでください
    PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: AC 1 の、再合意を求める回に文を出す位置の書き直しを選んでください
    
    ## 前の答えで決まっていること
    
    - Q1360=1（監督の Claude が依頼者に代わって選んだ）: 案 1。`status` と `next` が `ac-check` の雛形を出す回と、再合意を求める回に、比べる起点の書き方を `needs:` で1行出す。変えるファイルは `scripts/pdh_status.py` と `tests/gate/test_pdh_status.py` だけ（AC 4）。
    
    ## PM が見つけたこと
    
    - 合意した AC 1 は、再合意を求める回に「同じ文の `needs:` の行を `needs:` の行の最後に1行出す」と書いている。
    - 実装の worker（implement-1）が止めて知らせた。再合意を求める回は、`forms` の行のあとに、`status` は `scripts/pdh_status.py` の `human_turn` が、`next` は `scripts/pdh_next.py` が、再合意の依頼を開く案内（「変更を選んでもらう依頼を … request open …」）を足す。そのため文を最後に置くには `scripts/pdh_next.py` も変える必要があり、AC 4（変わるのは2ファイルだけ）と両立しない。
    - このチケット自身の再合意の回の `status` で、`needs:` は「再合意の依頼では、…」の行、続いて「変更を選んでもらう依頼を …」の行の順に出ることを確かめた。
    - 合意の前の回（雛形の直後に出す）は、AC 1 のとおり実装して試験が通っている。
    
    ## 選択肢
    
    1. （PM の推し）AC 1 の再合意の回の位置を、「`再合意の依頼では` で始まる `needs:` の行の直後に1行出す」に書き直す。AC 4 は変えない。
       - 変更案の得失: 変えるのは `forms` の中だけで、`status` と `next` で同じ位置になる。文は、AC の書き直しの決まり（「再合意の依頼では…」）のすぐあと、依頼の開き方の案内の前に出る。再合意と、証拠・読み手の取り直しは要らない（実装はこれから）。
    2. AC 1 を保つ（最後に出す）。
       - 維持案の得失: `scripts/pdh_next.py` の出力の順を変えることになり、AC 4 を書き直して3ファイルにする再合意が要る。`next` と `status` の2か所で順を合わせる変更と試験が増える。利用者（PM）が受け取る中身は 1 と同じで、位置が1行違うだけ。
    
    改訂後の AC 1（全文は scope.md。変わったのは «再合意の依頼では» の所だけ）:
    PDH を入れた製品（閉じる版の `scripts/`・`checks/`・`skills/` を `pdh/` の下に置いた製品）で、`python3 pdh/scripts/pdh.py status` と `python3 pdh/scripts/pdh.py next` が `PDH-agree-scope` で AC の記録の行の雛形（`- ac-check` で始まる雛形）を `needs:` の行に出す回（初回合意の前）は、その雛形の `needs:` の行の直後に、次の文の `needs:` の行を1行出す。初回合意のあとに、合意した版の AC の記録が合わず再合意を求める回（`missing:` が `合意した版の Brief・scope・ac-check` で始まる回。AC の範囲が開いている回は除く）は、同じ文の `needs:` の行を、`再合意の依頼では` で始まる `needs:` の行の直後に1行出す。（文は合意したものと同じ）。どちらの回も、ほかの `needs:` の行は文字も並びも変えない
    
    答え方: `Q2=1`（改訂後の AC 1 で進める）、`Q2=2`（AC 1 を保ち、AC 4 を書き直して聞き直す）、ほかは言葉で。

## Q2 closed | human | 2026-12-17T08:08:32Z@977aeb54851da4efb8fb61d2306e37e731b9a853 | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: AC 1 の、再合意を求める回に文を出す位置の書き直しを選んでください
    Q2=1（会話の Q1361=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1 の再合意の回の位置を「再合意の依頼では で始まる needs の行の直後に1行出す」に書き直した版 4db9bc34 で再合意。決まり（監督）: PM が受け取る中身は 1 と 2 で同じで位置が1行違うだけ。2 は pdh_next.py の出力の順を変え、変更と試験と AC 4 の範囲が増える。Brief の費用の文（手順・記録・確かめを増やさない）で 1 に決まる）

## Q3 open | human | 2026-12-17T08:45:30Z#approval | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 4312130aa1dca95faf6d2d2cb7fee71acf76a58f で閉じてよいかを答えてください
    PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 4312130aa1dca95faf6d2d2cb7fee71acf76a58f で閉じてよいかを答えてください
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で AC を書く PM（agent）が、`python3 pdh/scripts/pdh.py status` と `next` の `needs:` の行で、AC の比べる起点の書き方を受け取れるようになった。受け取るのは、次の2つの回。
    - 初回合意の前に AC の記録（`ac-check`）を求める回: AC を実物で確かめて直す回で、直しても再合意は要らない。
    - 合意のあとに AC を直して再合意を求める回。
    
    文の中身は次の3つ。
    - 変わるファイルは、ベースのブランチとの分かれ目から数える（`git diff <ベースのブランチ>...HEAD`）。
    - 初回合意の版や main との差分で数えると、取り込んだ変更まで入る。
    - 直す前の版は完全SHA で書き、その版のファイルを組にして使う。
    
    このチケット自身の試験も、直す前の版を固定の 1a1aabb7 にし、ファイルを組にして置いている。そのため main を取り込んでも AC を書き直さずに済んだ。
    
    - 利用者が確かめる方法: PDH を入れた製品でチケットを起こし、`scope.md` に AC を書いて commit する。`ac-check` の行を書かずに `python3 pdh/scripts/pdh.py status` を打つ。`- ac-check` の雛形の `needs:` の行の直後に「AC で比べる起点は、…」の行が1行出れば成功。
    - 試験の開始条件: 配布元の `tests/gate` の一時の製品（閉じる版の scripts・checks・skills を `pdh/` に置く）で、claude と codex を PATH から外して回した。
    
    ## AC ごとに確かめたこと（版はどれも 1ac260d1。main 5754172c を取り込んだ版で、そのあとの commit は記録だけ）
    
    1. AC 1（文を出す回と位置）: `test_comparison_base_is_told_where_criteria_records_are_asked` が通った。`status` と `next` の `needs:` の並び全体を照合した。
       - 合意の前の3つの回（`ac-check` が無い回、形が違う回、別の依頼が開いた回）は、雛形の直後に文が1行出る。
       - 再合意を求める回と、再合意の依頼を開いたあとの `next` は、`再合意の依頼では` の行の直後に文が1行出る。
    2. AC 2（ほかの回には出ない）: `test_comparison_base_is_not_told_elsewhere` が通った。次の回で文が出ないことを確かめた。
       - AC が無い回
       - `など` が残る回
       - 読み手が動いている回
       - 人の合意を待つ回（再合意の依頼を開いたあとの `status` を含む）
       - `PDH-plan-tests` の回
    3. AC 3（直す前の版で落ち、閉じる版で通る）: チケットの試験が終了値0で終わった。
       - 直す前の 1a1aabb7 の組では、AC 1 の試験が9つの subTest で落ちた（文が無い）。AC 2 の試験は通った。
       - 閉じる版の組では2つとも通り、skip は0。
    4. AC 4（変わるファイル）: `git diff main...HEAD` で、`tickets/` の外で変わるのは `scripts/pdh_status.py` と `tests/gate/test_pdh_status.py` だけ。
    5. AC 5（全体試験）: 全体試験 suite-2 が終了値0で終わった（shared gate 400 tests、0 skipped）。
    
    ## 読み手の指摘と直し
    
    - 反例の読み手と差分の読み手が、同じ場面を挙げた。再合意の依頼を開いたあとの `status` に文が出て、AC 2 に反していた。
      - `human_turn` で、依頼の返事を待つ回にはこの文を外すように直した。
    - 修正の差分の読み手は、この直しで起きた場面を挙げた。初回合意の前に別の依頼が開いていると、雛形の直後の文も消えていた。
      - 文を外すのを初回合意のあとに限った。
    - どちらも試験を足し、直す前の scripts では落ちることを PM が確かめた。最後の読み手の指摘は 0 件。
    - AC 1 の位置は実装中に一度書き直した（Q1361=1 の再合意）。
    
    ## 未確認のことと懸念
    
    - PM（agent）がこの文を読んで従うかは保証しない。人が従う文で、数える検査ではない（Q1360 で案 2 を採らなかった理由のとおり）。
    - この repo のチケットでは、close のときに `pdh/` を入れ替えるまで文は出ない。
    - 依頼の返事を待つ回の文の出方は、`status` と `next` で違う。初回合意のあとに再合意の依頼を開いたとき、`status` は文を出さず、`next` は出す。`next` の `missing:` は AC 1 の回に当たるので、AC のとおり。`scripts/pdh_next.py` は変えていない。
    
    ## DB の変更
    
    なし。
    
    最後に: 候補版 4312130aa1dca95faf6d2d2cb7fee71acf76a58f を閉じてよいですか。`Q3=1` 閉じてよい、`Q3=2` 直す所がある（言葉で）。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `4312130aa1dca95faf6d2d2cb7fee71acf76a58f`。初回合意の版 `e8f76d10d01f4158333a9f192e324321443382fd`。再合意で改訂した版 `4db9bc34a33abd01cbcbdc4b4b11142a475e26e7`。
    - 全体試験を通した版（`suite-pass`）`1ac260d1f344ab8b6b28993636265fca22a9b53c`。その版から候補版までに変わったファイルは `tickets/261217-075449-ac-comparison-base-survives-merge/checklist.md`、`tickets/261217-075449-ac-comparison-base-survives-merge/coverage-results.json`、`tickets/261217-075449-ac-comparison-base-survives-merge/evidence.md`、`tickets/261217-075449-ac-comparison-base-survives-merge/suite-pass`、`tickets/261217-075449-ac-comparison-base-survives-merge/ticket.md`、`tickets/261217-075449-ac-comparison-base-survives-merge/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 cancelled | human | 2026-12-17T08:55:42Z | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 4312130aa1dca95faf6d2d2cb7fee71acf76a58f で閉じてよいかを答えてください
    会話の Q1362 を取り下げる（12/17、監督の指示）。同じ scripts/pdh_status.py と tests/gate/test_pdh_status.py を変える issue 234 のチケットを先に閉じ、その版を取り込んで記録を取り直してから、完了の承認を会話の Q1363 で開き直す

## Q4 open | human | 2026-12-17T09:23:21Z#approval | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 9943dcf92f75d00a1e2e42bac2f8ca306d82b723 で閉じてよいかを答えてください
    PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 9943dcf92f75d00a1e2e42bac2f8ca306d82b723 で閉じてよいかを答えてください
    
    ## このチケットで達成したこと
    
    PDH を入れた製品で AC を書く PM（agent）が、`python3 pdh/scripts/pdh.py status` と `next` の `needs:` の行で、AC の比べる起点の書き方を受け取れるようになった。受け取るのは、次の2つの回。
    - 初回合意の前に AC の記録（`ac-check`）を求める回: AC を実物で確かめて直す回で、直しても再合意は要らない。
    - 合意のあとに AC を直して再合意を求める回。
    
    文の中身は次の3つ。
    - 変わるファイルは、ベースのブランチとの分かれ目から数える（`git diff <ベースのブランチ>...HEAD`）。
    - 初回合意の版や main との差分で数えると、取り込んだ変更まで入る。
    - 直す前の版は完全SHA で書き、その版のファイルを組にして使う。
    
    このチケット自身の試験も、直す前の版を固定の 1a1aabb7 にし、ファイルを組にして置いている。そのため main を取り込んでも AC を書き直さずに済んだ。
    
    - 利用者が確かめる方法: PDH を入れた製品でチケットを起こし、`scope.md` に AC を書いて commit する。`ac-check` の行を書かずに `python3 pdh/scripts/pdh.py status` を打つ。`- ac-check` の雛形の `needs:` の行の直後に「AC で比べる起点は、…」の行が1行出れば成功。
    - 試験の開始条件: 配布元の `tests/gate` の一時の製品（閉じる版の scripts・checks・skills を `pdh/` に置く）で、claude と codex を PATH から外して回した。
    
    ## AC ごとに確かめたこと（AC 1〜4 は版 95f4e06f、AC 5 は 09dbbf11。どちらも issue 234 のチケットを閉じた main 5aa77196 を取り込んだ版で、そのあとの commit は記録だけ）
    
    1. AC 1（文を出す回と位置）: `test_comparison_base_is_told_where_criteria_records_are_asked` が通った。`status` と `next` の `needs:` の並び全体を照合した。
       - 合意の前の3つの回（`ac-check` が無い回、形が違う回、別の依頼が開いた回）は、雛形の直後に文が1行出る。
       - 再合意を求める回と、再合意の依頼を開いたあとの `next` は、`再合意の依頼では` の行の直後に文が1行出る。
    2. AC 2（ほかの回には出ない）: `test_comparison_base_is_not_told_elsewhere` が通った。次の回で文が出ないことを確かめた。
       - AC が無い回
       - `など` が残る回
       - 読み手が動いている回
       - 人の合意を待つ回（再合意の依頼を開いたあとの `status` を含む）
       - `PDH-plan-tests` の回
    3. AC 3（直す前の版で落ち、閉じる版で通る）: チケットの試験が終了値0で終わった。
       - 直す前の 1a1aabb7 の組では、AC 1 の試験が9つの subTest で落ちた（文が無い）。AC 2 の試験は通った。
       - 閉じる版の組では2つとも通り、skip は0。
    4. AC 4（変わるファイル）: `git diff main...HEAD` で、`tickets/` の外で変わるのは `scripts/pdh_status.py` と `tests/gate/test_pdh_status.py` だけ。
    5. AC 5（全体試験）: 全体試験 suite-3 が終了値0で終わった（shared gate 402 tests、0 skipped）。
    
    ## 読み手の指摘と直し
    
    - 反例の読み手と差分の読み手が、同じ場面を挙げた。再合意の依頼を開いたあとの `status` に文が出て、AC 2 に反していた。
      - `human_turn` で、依頼の返事を待つ回にはこの文を外すように直した。
    - 修正の差分の読み手は、この直しで起きた場面を挙げた。初回合意の前に別の依頼が開いていると、雛形の直後の文も消えていた。
      - 文を外すのを初回合意のあとに限った。
    - どちらも試験を足し、直す前の scripts では落ちることを PM が確かめた。最後の読み手の指摘は 0 件。
    - AC 1 の位置は実装中に一度書き直した（Q1361=1 の再合意）。
    
    ## 未確認のことと懸念
    
    - PM（agent）がこの文を読んで従うかは保証しない。人が従う文で、数える検査ではない（Q1360 で案 2 を採らなかった理由のとおり）。
    - この repo のチケットでは、close のときに `pdh/` を入れ替えるまで文は出ない。
    - 依頼の返事を待つ回の文の出方は、`status` と `next` で違う。初回合意のあとに再合意の依頼を開いたとき、`status` は文を出さず、`next` は出す。`next` の `missing:` は AC 1 の回に当たるので、AC のとおり。`scripts/pdh_next.py` は変えていない。
    
    ## main の取り込み
    
    main を2回取り込んだ（5754172c と、issue 234 のチケットを閉じた 5aa77196）。そのたびに、証拠・反例・coverage・チケットの試験・全体試験を取り直した。取り込みでぶつかった所は無い。前の完了の承認の依頼（会話の Q1362）は、issue 234 のチケットを先に閉じるために取り下げた。
    
    ## DB の変更
    
    なし。
    
    最後に: 候補版 9943dcf92f75d00a1e2e42bac2f8ca306d82b723 を閉じてよいですか。`Q4=1` 閉じてよい、`Q4=2` 直す所がある（言葉で）。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `9943dcf92f75d00a1e2e42bac2f8ca306d82b723`。初回合意の版 `e8f76d10d01f4158333a9f192e324321443382fd`。再合意で改訂した版 `4db9bc34a33abd01cbcbdc4b4b11142a475e26e7`。
    - 全体試験を通した版（`suite-pass`）`09dbbf1198b4fd87a6fc32427d181b8ae9b8c366`。その版から候補版までに変わったファイルは `tickets/261217-075449-ac-comparison-base-survives-merge/checklist.md`、`tickets/261217-075449-ac-comparison-base-survives-merge/coverage-results.json`、`tickets/261217-075449-ac-comparison-base-survives-merge/evidence.md`、`tickets/261217-075449-ac-comparison-base-survives-merge/suite-pass`、`tickets/261217-075449-ac-comparison-base-survives-merge/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-17T09:24:45Z@43d28ce0e12b721c42d0bbb515fd073dc6590273 | PDH（配布元。チケット 261217-075449-ac-comparison-base-survives-merge）: GitHub issue 236 の直しを、候補版 9943dcf92f75d00a1e2e42bac2f8ca306d82b723 で閉じてよいかを答えてください
    Q4=1（会話の Q1363=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 9943dcf92f75d00a1e2e42bac2f8ca306d82b723 で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」「全部進めて」）

