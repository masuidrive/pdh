## Q1 open | human | 2026-12-12T10:28:14Z#human-agreement | PDH（GitHub issue 203）: `pdh.py status`・`next`・`request open` が `ready` の検査を子の process で起こさず自分の process で行うチケットの、完了条件（AC）に合意してください。
    PDH（GitHub issue 203）: `pdh.py status`・`next`・`request open` が `ready` の検査を子の process で起こさず自分の process で行うチケットの、完了条件（AC）に合意してください。
    
    ## 何が起きているか
    
    `pdh.py status`・`next`・`request open` は、PDH-check-readiness から後のステップで `ready` の検査をするとき、`pdh.py ready` を子の process として起こしています（`scripts/pdh_status.py` の `run_ready`）。子に lock を渡すための環境変数と `pass_fds`、閉じたほかのチケットの検査を飛ばす印の環境変数、子の標準エラーの最後の行から理由を読む処理があります。同じ process の中で呼べば、これらが要らなくなり、Python の起動と、`status` がすでに読んだ git の結果の読み直しが無くなります。
    
    ## 今の main（0ec09752）で測り直した結果（12/12）
    
    gate の試験の fixture で、承認を記録したあとの close の番のチケットを作り、`status` を20回ずつ打ちました（macOS。ほかの作業と同時に走っていて load average は 5〜11）。
    
    - `status` 1回: 2.107 秒（中央値）。そのうち子の `ready` が 1.029 秒（51%）。issue の本文の数（12/10、1.23 秒のうち 0.76 秒、約6割）より全体が遅いのは load のためと見ています。
    - 子の `ready` の時間のほとんどは `ready` 自身の仕事でした。Python の起動は 0.04 秒だけで、大きいのは `ready` が起こす検査のスクリプト4本（約 0.57 秒）です。
    - 同じ process の中で呼ぶ試作と交互に測ると、`status` 1回は 2.275 秒から 1.894 秒（-0.38 秒、-17%）、起こす git の process は 181 から 155 に減りました。
    - issue の本文の見込み（`status` の約 25% 減）より小さくなります。検査のスクリプトの時間は残るためです。
    
    ## 依頼者がすでに決めたこと（出典つき）
    
    - 12/12 の Q800=1: GitHub issue 199・203・185・187 を並行して進める（199 を最初に閉じる）。
    - 依頼者の大きな目標（そのまま）:「pdhをsimpleにすることです。性能をおとさずに。」
    - issue 203 の本文（監督か PM が書いたもので、依頼者の言葉ではありません）: lock の持ち方と、ready の失敗が status の出力にどう出るかを変えないことが要る。
    
    ## AC（全文。PM が上の向きから書いたもの）
    
    - `pdh.py status`・`pdh.py next`・`pdh.py request open` は、`ready` の検査を、`pdh.py ready` を子の process として起こさずに、自分の process の中で行う。`./ticket.sh close` が `pre_close_command` で起こす `pdh.py ready` の出力と終了コードと、そこで走る検査（閉じたほかのチケットの検査 `closed-with-acceptance.sh` を含む）は、変える前の版と同じ
    - `status`・`next`・`request open` は、`ready` の検査を始める時点から終わるまで、チケットのディレクトリの lock を持っている（そのあいだ、ほかの process はその lock を取れない）。lock が時間内に空かないときの出力と終了コード（`status`・`next` は `error=busy`、`request open` は依頼を `#question` で記録して `note:` に理由を出す）は、変える前の版と同じ
    - `ready` の検査が通るときと止まるとき（`ready` の中で例外が出て止まるときを含む）の、`status`・`next`・`request open` の出力と終了コードは、変える前の版と同じ。`status`・`next`・`request open` の `ready` の検査が閉じたほかのチケットの検査（`closed-with-acceptance.sh`）を飛ばすことも、変える前の版と同じ
    - 完了の承認を記録したあとの close の番のチケット（`status` が `step=PDH-close-ticket waiting=agent` を返す。gate の試験の fixture、`tests/gate/test_pdh_git_calls.py` の `build_close_ticket`）で、変える前の版（このチケットの初回合意の版）と変えた版の `pdh.py status` を交互に20回ずつ打つと、1回の時間の中央値と、1回が起こす git の process の数が、どちらも変えた版のほうが小さい。両方の版の中央値と git の process の数を `evidence.md` に書く
    
    誰が何をできるようになるか: 人ができることは増えません。coding agent（会話と GitHub の bot）と、`status` を呼ぶ Stop フックが、`ready` の検査が走るステップで前より早く答えを受け取ります。出力と終了コードは変わりません。
    
    ## 変える gate の試験（`tests/gate/test_pdh_status.py`）
    
    次の3つは、`subprocess.run` を差し替えて「子の `pdh.py ready` を起こす時点」でほかの process から lock を取ろうとし、取れないことを確かめています。子を起こさなくなると差し替える所が無くなり、lock を確かめないまま落ちます。3つとも、同じ process の中で `ready` を始める所を差し替えて、同じこと（その時点で lock を取れない）を確かめる形に直します。
    
    - `test_status_holds_the_lock_at_ready_launch`
    - `test_approval_request_keeps_the_lock_through_child_validation`
    - `test_approval_request_retries_both_validation_lock_races`（子を起こす所を差し替える場面だけ）
    
    ## 今回やらないこと
    
    - `status` が `ready` の前に自分で起こす検査のスクリプト（`verify-checklist.sh`・`verify-coverage.sh`）を、`ready` がもう一度起こすこと。`status` 1回あたり約 0.3 秒で、子の process とは別の重なりです。issue 203 の範囲の外なので、起票の候補として完了の報告に並べます。
    - `ready` の理由が複数行のとき、最後の行だけを出す今の形（全部の行を出す形には変えません）。
    
    ## PM が決まりで選んだこと（詳しくは `progress.md`）
    
    - AC の読み手の指摘で AC を書き直しました: close の `ready` で「変えない」ものを書いた、比べる相手を「変える前の版の出力」にして例外で止まる場面を含めた、測る場面の呼び名を fixture に合わせ、git の process の数も求めた。
    - 読み手が挙げた、AC が扱っていない場面（製品の大きさ、Stop フックの時間切れ、別の worktree への転送、bot と engine、導入・更新）は AC に入れません。どれも今の版で正しく動き、この変更で変わらない場面だからです。起票も known-limits への記入もしません。
    - `next --alternatives` は回しません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです（消す環境変数2つは子へ渡すためだけのもので、文書にも試験にも出てきません）。
    
    ## 確かめられなかった前提
    
    - 時間の差は、load の高いときに試作で測った値です。実装した版で測り直して `evidence.md` に書きます。git の process の数はぶれません。
    
    ## 選んでください
    
    - Q1=1（推奨）この AC で進める。依頼者の目標「simple にする、性能を落とさずに」に合います。lock の受け渡しと理由の読み取りのコードが消え、`status` が速くなり、出力は変わりません。得るもの: 子の process の分の時間（試作で -0.38 秒 / status 1回）と、消えるコード。失うもの: 3つの gate の試験の差し替え方が変わります（確かめる中身は同じ）。
    - Q1=2 この AC に、検査のスクリプトの二重起動をやめる AC を足して進める。得るもの: `status` 1回あたりさらに約 0.3 秒。失うもの: issue 203 の範囲が広がり、`status` が自分で検査する所（どのステップで止まるかを決める所）にも手が入るので、変える所と確かめる場面が増えます。
    - Q1=3 このチケットをやめる（減る時間が issue の見込みより小さいため）。得るもの: 何も変えないので手間がかかりません。失うもの: 子の process を使うためのコード（環境変数2つ、`pass_fds`、標準エラーの読み取り）が残り、`status` も速くなりません。
    
    Q1=1 のように番号で返してください。自由な返答も受け付けます。Q1=1 なら合意を記録して `./ticket.sh start` し、実装に進みます。

## Q1 closed | human | 2026-12-12T10:44:12Z@8831d411186a841e5565be83ac9356bc6e9af60c | PDH（GitHub issue 203）: `pdh.py status`・`next`・`request open` が `ready` の検査を子の process で起こさず自分の process で行うチケットの、完了条件（AC）に合意してください。
    Q820=1（記録の Q1。12/12、依頼者の原文「推奨」。この AC で進める。監督が伝えた依頼者の答え）

