## Q1 open | human | 2026-12-16T16:58:08Z#human-agreement | Q1（会話の問いの番号 Q1250）. PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）の AC に合意してください。
    Q1（会話の問いの番号 Q1250）. PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）の AC に合意してください。
    
    ## 背景と理由
    
    PDH の配布元で開発する人と PM の agent は、機械が混んでいても、PDH を変えていなければ全体試験が通ることを前提に、自分の変更が壊したかを判断します。`tests/gate/test_pdh_status.py` の `NextTest.test_failed_reader_commits_keep_the_pm_changes` は、12/16 に負荷の高い中で1回、`waiting=worker` の期待に `waiting=agent reason=worker-failed` を受け取って落ちました。そのたびに全体試験の取り直し（約4〜5分）と、自分の変更を疑う調べが要ります。
    
    確かめたこと（合意の前、12/17）:
    - 原因: `scripts/pdh_next.py` の `check_early_starts` は、起こした worker を待つ時間（この試験は 0 秒）のあとに `rc.txt` を1回読み、0 以外なら worker-failed と報告します。この試験の偽の読み手（mode=fail）は `exit 1` するだけですぐ終わるので、`next` が遅れると、読む前に終わっています。`next` の動きは正しく、試験の前提（`next` が返るまで worker が走っている）が原因です。
    - 負荷をかけずに、仕掛けで決まって再現しました。今の main（1f351b41）の写しで、mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡す（`next` が worker の終わりを見てから返る）と、3回とも issue と同じ所で落ちました。仕掛けなしでは通ります。
    - 直す形の下書き（この試験だけ、偽の読み手を「`release-reader` ができるまで待ってから失敗する」ものにし、`next` の確かめが済んでから release する。同じ file のほかの試験と同じ形）は、仕掛けありで3回、なしで1回とも通りました。
    - 同じ file で mode=fail の `next` を待ち 0 秒で呼ぶほかの2つの試験は、時刻に左右されません（1つは全体試験の worker も起こすので1行目が `waiting=worker` のまま。仕掛けでも通った。もう1つは1行目を見ない）。
    
    ### 依頼者がすでに決めた向き（写し）
    - 「バグチケは全部進めて」（依頼者の言葉。監督が渡した）。
    - issue 243 の本文（監督が書いたもの）: `next` の動きは正しく、試験の前提が原因と見ている。負荷が高くても PDH の変更が無ければ全体試験は通るはず。
    
    ### PM が解釈して足した部分
    - 直すのは試験の側だけ（製品のコードは変えない）。負荷はかけず、仕掛けで再現して確かめる（負荷をかけないのは監督の指示）。
    
    ## AC（scope.md の全文）
    
    1. `tests/gate/test_pdh_status.py` の `NextTest.test_failed_reader_commits_keep_the_pm_changes` は、偽の読み手（mode=fail）が `pdh.py next` の返ったあとに終わる形で、今と同じ3つ（`next` の1行目が `waiting=worker` で workers.json の RUNNING の commit が1つ足されること、`worker wait` が `FAILED` を返し FAILED の commit が1つ足されること、その前後で PM の staged と unstaged の変更が残ること）を確かめる。負荷をかけずに、偽の worker が `next` より先に終わる場面を仕掛けで作って確かめる。手元の macOS で、チケットの試験が、mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡す（`next` が worker の終わりを見てから返る）形でこの試験を、直す前（1f351b41 の `tests/gate/test_pdh_status.py`）と直したあとでそれぞれ3回回す。直す前は3回とも `next` の1行目の比較で `waiting=agent reason=worker-failed` を受け取って落ち、直したあとは3回とも通り、その3回とも mode=fail の `next` が 10 秒以上待ってから返る（仕掛けが `next` に届いた印）。直す前で落ちない回か、直したあとで `next` が 10 秒待たない回があれば、仕掛けが効いていないので失敗とする
    2. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_status.py` だけで、その中で変わる行は `test_failed_reader_commits_keep_the_pm_changes` の関数の中だけ（補助・定数・ほかの試験は変えない）。製品のコード（`scripts/`、`checks/`）と、この repo に入れた写しの `pdh/` は変わらない
    3. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - `next` の動き（起こした直後の失敗の報告）は変えない。
    - 負荷をかけた全体試験で通ることは確かめない（仕掛けで代わりに確かめる）。
    - GitHub の CI（ubuntu）では確かめない。直しは試験の中の bash の待ちだけで OS に依らない。push は監督が決める。
    
    ## PM が決まりで選んだこと（AC の読み手の指摘への処置。progress.md の ac-read の行）
    - 読み手の指摘で AC1 に「直したあと `next` が 10 秒以上待つ」を足し、AC2 を「変わる行はこの試験の関数の中だけ」に絞った。
    - CI と負荷の場面は AC に入れない。どちらも今の版で正しく動かない場面ではないので、起票も known-limits への記入もしない。
    
    ## 確かめられなかった前提
    - 今の main での `bash scripts/test-all.sh` 全体の結果（閉じる版で回す）。
    
    ## 依頼と返し方
    - Q1=1 (推奨) この AC で進める。issue の失敗を負荷なしで決まって再現し、直したことを同じ仕掛けで確かめられ、製品の動きは変わらないため。返事のあと `./ticket.sh start` して実装に進む。
    - Q1=2 AC を直す（直し方を添えてください）。直した AC で読み手を通し直さず、もう一度合意を求めます。
    - Q1=3 このチケットを進めない（理由を添えてください）。

## Q1 closed | human | 2026-12-16T16:58:58Z@7acab47121d00654aa1c05a6fb608f6efb7d387a | Q1（会話の問いの番号 Q1250）. PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）の AC に合意してください。
    Q1=1（会話の Q1250=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 3件で進める。監督の確認: 原因は next ではなく試験の前提で、負荷なしに PDH_NEXT_EARLY_SECONDS=10 の仕掛けで決まって再現している。確かめる中身は今と同じで、変わるのはこの試験の関数の中だけ）

## Q2 open | human | 2026-12-16T17:32:48Z#approval | 会話の問いの番号 Q1251。PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）のチケットを、候補版 f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5 で閉じてよいか決めてください。
    会話の問いの番号 Q1251。PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）のチケットを、候補版 f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5 で閉じてよいか決めてください。
    
    ## このチケットで達成したこと
    
    PDH の配布元で開発する人と PM の agent は、機械が混んで `pdh.py next` が遅れても、PDH を変えていなければ `tests/gate/test_pdh_status.py` の `NextTest.test_failed_reader_commits_keep_the_pm_changes` の偶然の失敗で全体試験を取り直さなくてよくなりました。この試験の偽の読み手（mode=fail）は、`next` が返り、試験が RUNNING の commit と PM の変更を確かめるまで終わらないようになりました。確かめる中身（`next` の1行目が `waiting=worker`、RUNNING と FAILED の commit が1つずつ足される、PM の staged と unstaged の変更が残る）は変わっていません。`next` と製品のコードは変えていません。
    
    変更はこの試験の関数の中の4行の追加だけです（同じ file のほかの試験で使っている待たせ方と同じ形）。
    
    ## AC ごとの確かめ（evidence.md）
    
    1. 仕掛けで偽の worker を next より先に終わらせると、直す前は落ち、直したあとは通る: チケットの試験が mode=fail の `next` にだけ `PDH_NEXT_EARLY_SECONDS=10` を渡し、直す前（1f351b41 の試験）とこの版を3回ずつ回した。直す前は3回とも issue と同じ `waiting=agent reason=worker-failed` で落ち、直したあとは3回とも通り、`next` は 10.4〜10.5 秒待った（仕掛けが届いた印）。仕掛けなしでも通る。確かめた版は main を取り込んだ b1ebe2b3。
    2. 変わるのはこの試験の関数の中だけ: `git diff main...HEAD` で `tickets/` の外は `tests/gate/test_pdh_status.py` の追加4行だけで、2つの hunk とも関数の中。`scripts/`・`checks/`・`pdh/` は変わらない。確かめた版は b1ebe2b3。
    3. `bash scripts/test-all.sh` が0で終わる: `pdh.py next` が起こした全体試験 suite-3 が bde342fc で exit 0（test-all: all checks passed）。bde342fc から候補版までに変わったのはチケットの記録だけ。
    
    読み手: 反例の読み手は反例なし（main を取り込んだあと PM が同じ確かめを取り直した）。差分の読み手は指摘なし。
    
    ## 利用者が確かめる方法
    
    チケットの worktree（features/261216-165149-failed-reader-test-holds-worker）で、claude と codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を実行する。`before 1/3`〜`3/3` が `failed as expected (waiting=agent reason=worker-failed)`、`candidate 1/3`〜`3/3` が `passed` で `next=` が 10 秒以上なら成功。約50秒かかる。
    
    ## 未確認のことと懸念
    
    - 負荷をかけた全体試験での再現と直ったことは確かめていない（負荷をかけないのは監督の指示。仕掛けで代わりに確かめた）。
    - GitHub の CI（ubuntu）では回していない。直しは試験の中の bash の待ちだけで、OS に依らない見込み。
    - チケットの試験は、claude と同じディレクトリに python3 や git がある環境では、PATH の絞り込みでそれらも消えて落ちる（落ちる側に倒れるので、通るのに満たさない場面ではない）。
    - このチケットで起票した issue は無い。main を2回取り込み、そのたびに証拠と全体試験を取り直した。
    
    ## 依頼と返し方
    
    - Q2=1 (推奨) 候補版 f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5 で閉じてよい。issue の失敗を負荷なしで決まって再現し、直したあとは同じ仕掛けで通ることを確かめ、製品の動きは変わっていないため。返事のあと、監督が close の番を渡したら `./ticket.sh close` する。
    - Q2=2 差し戻す（理由を添えてください）。理由に応じて実装か証拠に戻ります。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5`。初回合意の版 `ec98984ff7905adfe0950adf8a99f3fc4fc0fff0`。
    - 全体試験を通した版（`suite-pass`）`bde342fc0cf9b23d85948828cd94cae5ce7f6baa`。その版から候補版までに変わったファイルは `tickets/261216-165149-failed-reader-test-holds-worker/checklist.md`、`tickets/261216-165149-failed-reader-test-holds-worker/coverage-results.json`、`tickets/261216-165149-failed-reader-test-holds-worker/evidence.md`、`tickets/261216-165149-failed-reader-test-holds-worker/progress.md`、`tickets/261216-165149-failed-reader-test-holds-worker/suite-pass`、`tickets/261216-165149-failed-reader-test-holds-worker/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T17:34:12Z@c6ed96540b0d124de16698b4ed76c37a9680c9d1 | 会話の問いの番号 Q1251。PDH の配布元: GitHub issue 243（失敗する読み手の試験が、偽の worker が next より先に終わって落ちる）のチケットを、候補版 f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5 で閉じてよいか決めてください。
    Q2=1（会話の Q1251=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 f19b9ca5c8962541bcbc53dfd5807fa707f1a6a5 で閉じてよい。監督の確認: merge-base からの差分は tests/gate/test_pdh_status.py のこの試験の中の4行だけ、main と merge-tree でぶつかりなし、first-agreement から scope.md と product-brief.md は変わっていない、suite-pass の版 bde342fc と候補版は tickets の外で差が無い、監督の clone でチケットの試験が rc=0）

