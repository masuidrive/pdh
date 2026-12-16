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

