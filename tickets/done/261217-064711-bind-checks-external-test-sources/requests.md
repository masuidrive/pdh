## Q1 open | human | 2026-12-17T06:54:18Z#human-agreement | Q1. pdh（GitHub issue 235）: チケットの外に置いた auto の試験のファイルが変わると、coverage の `bind` は通るのに `status` と `ready` は止まる件です。どちらの判定に合わせるかと、AC 1〜5 で進めてよいかを決めてください。
    Q1. pdh（GitHub issue 235）: チケットの外に置いた auto の試験のファイルが変わると、coverage の `bind` は通るのに `status` と `ready` は止まる件です。どちらの判定に合わせるかと、AC 1〜5 で進めてよいかを決めてください。
    
    ## 依頼者がすでに決めた向き（写し）
    - issue 235 の本文: 「本来は、`bind` が通った結果を `status` も受け入れるか、`bind` も同じ理由で止まるはず。」（どちらに合わせるかは書いていない）
    - 依頼者の言葉（監督経由）: 「バグチケは全部進めて」
    
    ## 確かめたこと（PM が解釈して足した部分はここから下）
    - 再現: 使い捨ての repo（`tests/gate` の Fixture）で、AC に結び付けた auto の試験のファイル（`collect --source`）を別のチケットのディレクトリに置いて `collect`・`bind`・commit しました。そのあとそのファイルだけを変えると、`bind` は終了値 0 で通りました。一方、`status` は `PDH-verify-behavior`「coverage: list: <ファイル> differs from the observed revision」で止まり、`ready` も同じ理由で終了値 1 でした。自分のチケットの `tests/` の外（`tickets/<名前>/demo/`）に置いた場合と、`docs/known-limits.md` を渡した場合も同じでした。自分のチケットの `tests/` の下と製品のパスでは、`bind` も止まり、食い違いは起きません。
    - 原因: `bind` は、後回しでない AC の試験について、版の照合（`tickets/` の下と説明の文書を一部外す）だけを見ます。`status` と `ready` が呼ぶ `verify` は、加えて試験のファイルの中身を比べます。issue 228 の直しで、後回しの AC だけの試験には `bind` でも中身を比べるようにしましたが、ほかの試験はそのままです。
    
    ## どちらに合わせるか（Brief で確かめた）
    - A（AC はこの形）: `bind` も試験のファイルの中身を比べ、`status`・`ready` と同じ理由で止まる。
      - 良い点: `status`・`ready` の判定は変わらない。AC を確かめた試験のファイルが今の版と違えば、その結果は今の版で確かめたことにならないので、Brief の許せない失敗「確かめていない AC…があるのに完了と言われる」を守る側にそろう。PM は `bind` の時点で取り直しに気づける。
      - 悪い点: `bind` が止まる場面が増える（今も `status` と `ready` で止まる場面だけ）。
    - B: `status`・`ready` を `bind` に合わせ、チケットの外の試験のファイルが変わっても古い結果を受け入れる。
      - 悪い点: 中身の変わった試験の古い結果で AC を確かめたことになり、Brief の許せない失敗に近づく。採らない。
    - C: 直さず、known-limits に書く。
      - 良い点: 変更が無い。issue の書くとおり、実際の発生はまだ無く、止まる側に倒れるので完了と誤って言われることは無い。
      - 悪い点: 起きたとき、PM が `bind` が通ったのに止まる理由を探す時間を使う。直す場所は `scripts/pdh_coverage.py` の1か所で小さい。
    
    ## 誰が何をできるようになるか
    PDH のチケットで coverage を記録する agent が、AC の auto の試験のファイルを変えたときに、`bind` を打った時点で `status` と同じ理由で止められ、その場で `collect` をやり直せるようになります。今は `bind` が通り、`status`・`ready` に止められて初めて分かります。
    
    ## AC（scope.md の全文）
    1. 説明の文書の外に製品の差分がある（または初回合意の前の）チケットで、後回しでない AC に結び付けた auto の試験の、`collect` の `--source` に渡したファイルが、`bind` の版の照合（`check_revision`）で外れる場所（別のチケットのディレクトリ、自分のチケットのディレクトリの `tests/` の外、`pdh-prose.txt` に載る文書）にあり、結果の版のあとにそのファイルだけが変わって commit されたとき、`pdh_coverage.py bind` は終了値1で終わり、理由の行に `<ファイル> differs from the observed revision`（`verify-coverage.sh` と同じ文）と試験の名前を出す。その試験の古い結果は `coverage-results.json` に書かず、ほかの試験の結果は今と同じく書く。成果物だけのチケットと説明の文書だけのチケットでは、今と同じく `validated files differ since …` で止まればよい。`tests/gate` の試験の使い捨ての repo で、別のチケットのディレクトリに置いた場合と自分のチケットの `tests/` の外に置いた場合と `docs/known-limits.md` を渡した場合を確かめ、同じ試験が直す前の版では（`bind` が終了値0で通るため）落ちる
    2. AC 1 の場面で（直す前の版でも通る、取り直しの手順を壊さない確認）、今の版で `collect` をやり直して `bind` し、`coverage-results.json` を commit すると、`status` と `next` は coverage を理由に `PDH-verify-behavior` を返さず、ほかの記録がそろっていれば `pdh.py ready` が通る。`tests/gate` の試験の使い捨ての repo で確かめる
    3. `status`・`next`・`ready` の判定は変わらない。試験のファイルを自分のチケットの `tests/` の下か製品のパスに置いた場合の `bind` の結果（今も `validated files differ since …` で終了値1）、manual の結果の `bind`、後回しの AC だけに結び付けた試験の扱い（`tests/gate/test_pdh_status.py` の `test_deferred_coverage_bind_omits_result_with_changed_external_source` を含む、GitHub issue 228 のチケットで足した試験）は変わらず、`tests/gate/test_pdh_coverage.py` と `tests/gate/test_pdh_status.py` の既存の試験は、このチケットで試験の関数を変えずに通る
    4. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_coverage.py`・`tests/gate/` の下の試験のファイル・`USAGE.md`・`scripts/README.md` の中に収まる。`product-brief.md`・`checks/`・この repo に入れた写しの `pdh/` は変わらない
    5. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - `status`・`next`・`ready` の判定の変更。
    - 製品が `tickets/` の付随ファイルを読む場合の known-limits の制約（GitHub issue 182。`--source` のファイルとは別）。
    - 製品の repo への配布（閉じたあと、この repo の `pdh/` の入れ替えと `pdh-update` のいつもの手順で届く）。
    
    ## 確かめられなかった前提と、知っておいてほしいこと
    - 並行して #246 のチケットが `tests/gate/test_pdh_status.py` を変える見込みです。main が動いたら取り込み、記録を取り直します。
    - AC 2 は直す前の版でも通ります（取り直しの手順を壊さない確認）。
    
    ## PM が決まりで選んだこと（ac-read の読み手の指摘への処置）
    - (a) 成果物だけのチケットでは今も別の理由で止まる → AC 1 を、説明の文書の外に製品の差分がある（または合意の前の）チケットに絞った。成果物だけ・説明の文書だけのチケットは今の理由のままでよいとした。
    - (b) 理由の文の一致の度合い → 理由の行に `<ファイル> differs from the observed revision` と試験の名前を含むことにした。
    - (c) AC 2 は直す前でも通る → 壊さない確認だと明記した。
    - (d) 製品の差分があるチケットで `pdh-prose.txt` に載る文書を `--source` に渡すと同じ食い違い → 同じ原因・同じ直しなので AC 1 に足した（PM が実物で再現した）。
    - (e) 製品の repo への届け方 → AC にしない（決まった手順）。起票も known-limits への記入もしない。
    
    ## 決めてほしいこと
    1. (推奨) A で、AC 1〜5 で進める。理由: `status`・`ready` の判定は変えずに、`bind` を Brief を守る側の判定にそろえるだけで、直す所は1か所です。
    2. C: 直さず、`docs/known-limits.md` に食い違いを1行書いて issue を閉じる。
    （B は採らない理由を上に書きました。B を選ぶ場合はその旨を書いてください。）
    返事（例: `Q1=1`）を受けたら、初回合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-17T06:54:54Z@bef15cd9c50d7036b1d23cc22fc19c91c2578bca | Q1. pdh（GitHub issue 235）: チケットの外に置いた auto の試験のファイルが変わると、coverage の `bind` は通るのに `status` と `ready` は止まる件です。どちらの判定に合わせるかと、AC 1〜5 で進めてよいかを決めてください。
    Q1=1（会話の Q1310=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。A: bind も試験のファイルの中身を比べて止まる。AC 1〜5 で進める。決まり: 依頼者の「バグチケは全部進めて」（C の known-limits で受け入れる案は直すよう頼まれたバグに当たらない）。B は中身の変わった試験の古い結果で AC を確かめたことにするので Brief の許せない失敗に当たり採れない。A は status・ready の判定を変えず直す所も scripts/pdh_coverage.py の1か所。PM が実物で再現しており AGENTS.md の、規則を強める前に失敗の場面を再現する決まりも満たす）

## Q2 open | human | 2026-12-17T07:10:07Z#approval | Q2. pdh（GitHub issue 235）: `pdh_coverage.py bind` が、チケットの外などに置いた試験のファイルの変化を見落として古い結果を書く件の直しです。候補版 69002d29d9b5458667721fce1670609caa4a66ea で閉じてよいかを決めてください。
    Q2. pdh（GitHub issue 235）: `pdh_coverage.py bind` が、チケットの外などに置いた試験のファイルの変化を見落として古い結果を書く件の直しです。候補版 69002d29d9b5458667721fce1670609caa4a66ea で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    - PDH を使う agent が、AC の auto の試験の `collect --source` に渡したファイル（別のチケットのディレクトリ、自分のチケットの `tests/` の外、`pdh-prose.txt` に載る文書に置いたもの）を結果の版のあとに変えると、`bind` を打った時点で終了値1で止まり、`status`・`ready`（`verify-coverage.sh`）と同じ理由 `<試験>: <ファイル> differs from the observed revision` が出るようになりました。その試験の古い結果は `coverage-results.json` に書かず、ほかの結果は今までどおり書きます。今までは `bind` が通り、後の `status`・`ready` で初めて止まっていました。
    - 直した所は `scripts/pdh_coverage.py` の1行で、後回しの AC だけの試験に限っていた試験のファイルの中身の照合（issue 228 の直し）を、auto の試験すべてに広げました。`status`・`next`・`ready` のコードは変えていません。
    - 利用者が確かめる方法: 配布元の worktree で、claude と codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を実行します。初回合意の版 e1918b3b の scripts では新しい試験の3つの場面がすべて落ち、候補版の scripts では coverage の試験17件と status の coverage の試験9件が通り、最後に `issue 235 ticket checks passed` と出ます（約4分）。
    
    ## AC ごとの確かめ（evidence.md の行。証拠と全体試験の版は 1dfa2c5f、その後に変わったのはチケットの記録だけ）
    1. 3つの場所で bind が止まる: `test_bind_rejects_changed_external_auto_sources`（3つの subTest。`verify` も同じ理由で止まることも照合）。直す前の版では3つとも bind が終了値0で落ちた。
    2. collect をやり直せば進める: `test_recollecting_changed_external_source_restores_readiness`（`status`・`next` が `PDH-close-ticket`、`ready` が終了値0）。直す前の版でも通る、壊さない確認。
    3. 判定と既存の試験は変わらない: `test_pdh_coverage.py` の17件と、issue 228 の試験を含む `test_pdh_status.py` の coverage の試験9件が通る。既存の試験の関数（20件と415件）は ast で比べて初回合意の版と同じ。
    4. `tickets/` の外で変わったのは `scripts/pdh_coverage.py` と `tests/gate/test_pdh_coverage.py` の2つだけ。
    5. 全体試験: `next` が起こした suite-1 が 1dfa2c5f で終了値0。
    
    ## 読み手の結果
    - 差分全体の読み手 review-2: 指摘はありませんでした。補足として、成果物だけのチケットでも、別のチケットのディレクトリの試験のファイルが変わると `bind` が differs で止まるようになると挙げました。`verify` は前からこの場面で止まっていたので、通っていた手順が新しく落ちるものではないと判断しています（AC 1 の文とも食い違わない）。
    - 反例の読み手 review-1: 別のチケットのディレクトリにある試験のファイルの **実行権限だけ** を外して commit すると（中身は同じ）、`bind` が通って古い結果を残すと指摘しました。PM も同じ場面を再現し、`verify-coverage.sh` も終了値0で通ることを確かめました。試験のファイルの照合が中身だけで mode を比べないためで、`bind` と `status`・`ready` はこの場面でも同じ判定です。直す前の版でも通る場面なので、このチケットで悪くなったものではありません。
      - 判定は `accepted` にしました。mode も比べるように直すと `status`・`ready` の判定が変わり AC 3 に反します。known-limits に行を書くことは AC 4 の範囲の外です。
      - そのため、別のバグとして pdh-file-issue の流れで起票し、別のチケットで直す案を監督に知らせています（まだ起票していません）。
    
    ## 知っておいてほしいこと
    - 試験のファイルの mode だけが変わる場面は、上のとおり、このチケットのあとも `bind`・`status`・`ready` を通ります。回避するには、試験のファイルを変えたら `collect` をやり直します（実行できなくなった runner は collect で失敗するので気づけます）。
    - main には、このチケットを始めたあとに別のチケットの記録（`tickets/` の下）だけが入っています。製品のファイルは動いていないので、取り込んでいません。#246 が main に入ったら取り込んで記録を取り直します。
    
    返事（例: `Q2=1`）を受けたら承認を記録し、監督の指示を待って close します。
    1. 候補版 69002d29d9b5458667721fce1670609caa4a66ea で閉じてよい
    2. 閉じない（直してほしい所を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `69002d29d9b5458667721fce1670609caa4a66ea`。初回合意の版 `e1918b3bd9702d3d21f57d84880e6a7beb533614`。
    - 全体試験を通した版（`suite-pass`）`1dfa2c5fd67b0fde1cd8f015790daaac57fc755e`。その版から候補版までに変わったファイルは `tickets/261217-064711-bind-checks-external-test-sources/checklist.md`、`tickets/261217-064711-bind-checks-external-test-sources/coverage-results.json`、`tickets/261217-064711-bind-checks-external-test-sources/evidence.md`、`tickets/261217-064711-bind-checks-external-test-sources/suite-pass`、`tickets/261217-064711-bind-checks-external-test-sources/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T07:13:05Z@43f27a2b6b212fe92caa3d6f8527350390a47e62 | Q2. pdh（GitHub issue 235）: `pdh_coverage.py bind` が、チケットの外などに置いた試験のファイルの変化を見落として古い結果を書く件の直しです。候補版 69002d29d9b5458667721fce1670609caa4a66ea で閉じてよいかを決めてください。
    Q2=1（会話の Q1311=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 69002d29d9b5458667721fce1670609caa4a66ea で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」。反例（mode だけの変更）は直す前からあり AC 3 の外なので accepted のままでよい。別のバグは GitHub issue 250 に起票した）

