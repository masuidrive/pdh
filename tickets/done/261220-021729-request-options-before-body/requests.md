## Q1 open | human | 2026-12-20T02:29:39Z#human-agreement@2cfd3495cdd0952fd02de08ee5464c9615e78d3f | pdh（GitHub issue 262）: request close・update・cancel が古い Python で番号と本文のあいだの option を断る問題を、どの広さで直すか決めてください（会話の問いの番号は Q1500。AC を聞いた版 2cfd3495）
    pdh（GitHub issue 262）: request close・update・cancel が古い Python で番号と本文のあいだの option を断る問題を、どの広さで直すか決めてください（会話の問いの番号は Q1500。AC を聞いた版 2cfd3495）
    
    ## 何が起きているか
    
    Ubuntu 24.04 の標準の Python（3.12.3）で `pdh.py request close <番号> --ticket-dir <DIR> <本文>` を打つと、`unrecognized arguments` と終了値 2 で断られ、返事が記録されません。docker で版ごとに打って確かめました。
    
    - 落ちる版: Python 3.11（全部）、3.12.0〜3.12.6、3.13.0。Ubuntu 24.04 と Debian 12 の標準の Python が当たります。
    - 通る版: 3.12.7 以降の 3.12、3.13.1 以降、3.14。手元の macOS と CI（3.12 の最新）はこちらなので、今まで気づきませんでした。
    - 根本の原因: `scripts/pdh_request.py` が `close`・`update`・`cancel` に「番号」と省ける「本文」の2つの位置引数を置いている。古い argparse は、あいだに option があると「本文」を空で使い終えたことにし、後ろの本文を余分な引数として断る。CPython は 3.12.7 と 3.13.1 で直したが、3.11 には入っていない。
    - 同じ原因で落ちる並び: あいだに置く option は `--ticket-dir`・`--file`・`--subject` のどれでも落ちます。`--` を挟んだ並びも落ちます。`open`・`show` と、option を本文の後ろに置く並びは通ります。PDH のほかのコマンドには、この形の引数はありません。
    - 同じ原因のもう1つの場面: 別の worktree で始めたチケットを指すと、PDH は引数を同じ並びのままその worktree の `pdh.py` に渡します。直したあとも、その worktree の `pdh.py` が古い版なら、`--file`・`--subject` をあいだに置いた並びは断られます。その worktree が main を取り込むまで続きます。
    
    ## 依頼者が決めたこと
    
    - 「バグチケは全部進めて」（12/20、監督が中継）。
    - issue 262 の「本来は」: PDH が求める Python 3.11 以降のどの版でも、同じ形で依頼を閉じられる。
    
    ## PM が足したこと（AC の全文は下）
    
    1. 直したあとの `request close`・`update`・`cancel` は、3.11.18・3.12.3・3.12.6・3.13.0・3.14.2 のどれで打っても、直す前の版を 3.14.2 で打ったときと同じ結果を返す。
    2. 今通る並びと、引数の誤りの扱いは変えない。
    3. 通常の試験に、この並びの試験を足す。
    4. CI に Python 3.11 の実行を足し、README.md が求める最低の版で壊れる変更に気づけるようにする。
    5. 古い worktree へ渡すときに残る失敗を known-limits に書く。
    
    ## 選択肢
    
    - Q1500=1（推奨）: 上の AC の全部で直す。issue 262 の「3.11 以降のどの版でも」を、直したあとも CI が見張り続けられます。CI の実行が1本増えます（docker の 3.11 では全体試験が約4分。並列で動くので待つ時間はほぼ同じ）。古い worktree への転送の失敗は、まれで（main を取り込む前の worktree に、`--file`・`--subject` をあいだに置いて打つときだけ）、並びを変えて打ち直せば済むので、known-limits に書いて受け入れます。
    - Q1500=2: 解析だけ直す（AC の4つ目の CI を外す）。直したコードは同じです。あとで別の変更が 3.11 で壊れても、CI は気づきません（今回と同じ形で、Linux の利用者が先に見つけます）。
    - Q1500=3: 1 に加えて、古い worktree へ渡すときも、古い版でも通る並び（番号、本文、option の順）に組み直して渡す。known-limits の行は足さず、代わりに「直したあとの `pdh.py` から、直す前の `pdh.py` を持つ worktree へ渡しても、あいだに置いた並びが通る」を AC にします。PDH を入れ替えた直後の場面まで含めて断られなくなります。保守するコードが少し増えます。
    - Q1500=4: 直さない。README の書き方（option を本文の後ろに置く）に合わせるよう known-limits に書くだけにする。Ubuntu 24.04 の標準の Python では、あいだに置いて打つたびに起きるので、推しません。
    
    ## AC の全文（Q1500=1 のとき）
    
    - 変えたあとの `pdh.py` の `request close`・`update`・`cancel` は、Python 3.11.18、3.12.3（Ubuntu 24.04 の標準）、3.12.6、3.13.0、手元の macOS の 3.14.2 のどれで打っても、変える前の版（9bce801b61508aa9574bfcac5d7cbfb05cfd3ee4。このチケットを起票したときの main。試すときはこの版のファイルを組にして使う）を Python 3.14.2 で打ったときと同じ終了値を返し、終了値0なら同じ出力を返して同じ記録を書いて commit する（記録と出力の時刻と commit の SHA は比べない）。打つ並びは少なくとも次のもの: `番号` と `本文` のあいだに option を1つ置く（`--ticket-dir <DIR>`、`--ticket-dir=<DIR>`、`--file <FILE>`、`update` の `--subject <件名>`）、`番号` の前とあいだの両方に置く、あいだに置いて `--` のあとに `-` で始まる `本文` を置く。変える前の版が 3.11.18・3.12.3・3.12.6・3.13.0 で `番号` と `本文` のあいだに option を置いた並びを `unrecognized arguments` と終了値 2 で断ることも、同じ手順で記録する
    - 変える前の版をある Python の版で打って終了値0で通る並び（option を `番号` の前か `本文` の後ろに置いたもの、`open`、`show` を含む）は、変えたあとも、その版で同じ出力と記録になる（時刻と SHA は比べない）。引数の誤り（`番号` が無い、位置引数が多すぎる、知らない option、値の無い option）は変える前の版と同じ終了値 2 で断り、`--help` は終了値 0 で使い方を出す。上の5つの版で確かめる
    - 通常の試験に、`番号` と `本文` のあいだに option を置いた `close`・`update`・`cancel` の試験を足す。その試験は、変える前の版に対して Python 3.11 で落ち、変えたあとの版で通る
    - `.github/workflows/test-all.yml` は、今の Python 3.12 に加えて、README.md が求める最低の版の Python 3.11 でも `scripts/test-all.sh` を回す。push しないので GitHub Actions の実物では確かめない。代わりに、docker の python:3.11 に git・Node・PyYAML を入れ、root でない利用者で、履歴のある clone で、閉じる版の `scripts/test-all.sh` を回して終了値0で終わることを確かめ、Node の版を記録する
    - `docs/known-limits.md` に1行足す: 変えたあとの `pdh.py` が、チケットを始めた別の worktree へ `request` を回すとき（`--ticket-dir` で指したときと、`current-ticket` が無く候補がその1件だけのとき）、その worktree の `pdh.py` が変える前の版なら、`--file`・`--subject` を `番号` と `本文` のあいだに置いた並びは同じ並びのまま届き、Python 3.11、3.12.0〜3.12.6、3.13.0 では変わらず `unrecognized arguments` で断られる（その worktree がベースを取り込むまで）。見直す条件を付ける
    - 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    
    - `close`・`cancel` に本文と `--file` を両方渡すと、本文を黙って捨てて終了値0で終わる（3.14 でも今そう動く）。原因が違うので、このチケットでは直さず、監督に報告します。AC の1つ目は、この振る舞いも 3.14.2 の今の版にそろえます。
    - 製品の `pdh/` への反映は、いつもの入れ替えと `pdh-update` で行います。
    
    ## 確かめられなかった前提
    
    - GitHub Actions の実物では回していません（push しないため）。docker の 3.11.18 では、今の main の全体試験が終了値0で通りました。
    - 古い worktree へ渡して打つ場面は、コードを読んだだけです。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘のうち、`--file` と本文の併用は原因が違うので報告に回しました（PM 共通の決まり「原因の違うバグは報告に書く」）。そのほかの指摘は AC を書き直して受けました（`progress.md` の `ac-read` の行）。
    - 同時に進む issue 261 のチケットも `scripts/pdh_request.py` の同じ関数（`main`）を変える見込みです。後に閉じる方が取り込んで合わせます。
    
    ## 返し方
    
    `Q1500=1` のように番号で答えてください。AC の文の直しや、別の広さの指定も自由に書けます。返事を受けたら、選んだ AC で初回合意を記録して実装に進みます。

## Q1 closed | human | 2026-12-20T03:34:09Z@16e5dd692cf4cc95fe719310cae5ad9fb5c11d32 | pdh（GitHub issue 262）: request close・update・cancel が古い Python で番号と本文のあいだの option を断る問題を、どの広さで直すか決めてください（会話の問いの番号は Q1500。AC を聞いた版 2cfd3495）
    Q1500=1（依頼者本人の答え。12/20、監督が中継）: 解析を直し、試験を足し、CI に Python 3.11 を足し、古い worktree へ回す場面は known-limits に書く案で進める

## Q13 open | human | 2026-12-20T04:54:46Z#approval@169114e2a3f837d0663f289e3984d531f17b91ad | pdh（GitHub issue 262）: request close・update・cancel の番号と本文のあいだの option を、古い Python でも受けるようにした版を閉じてよいか決めてください（会話の問いの番号は Q1501。候補版 169114e2）
    pdh（GitHub issue 262）: request close・update・cancel の番号と本文のあいだの option を、古い Python でも受けるようにした版を閉じてよいか決めてください（会話の問いの番号は Q1501。候補版 169114e2）
    
    ## このチケットで達成したこと
    
    - PDH を使う coding agent（会話でも bot でも）が、Python 3.11、3.12.0〜3.12.6、3.13.0 でも、`pdh.py request close|update|cancel <番号> --ticket-dir <DIR> <本文>` のように番号と本文のあいだに option を置いて、返事・差し替え・取り下げを記録できるようになりました。Ubuntu 24.04（3.12.3）や Debian 12（3.11）の標準の Python のままで使えます。結果は、直す前の版を Python 3.14.2 で打ったときと同じです。
    - 今通る並び（option を番号の前か本文の後ろに置く、`open`、`show`）と、引数の誤りの扱いは変わりません。
    - CI（GitHub Actions）は、Python 3.12 に加えて 3.11 でも全体試験を回します。3.11 で壊れる変更が入ると、CI が落ちて気づけます。
    - 直し方: `scripts/pdh_request.py` の `main` は、`close`・`update`・`cancel` だけ、Python の版によらず同じに動く argparse の解析（`parse_known_intermixed_args`）を使います。`--` のあとの語、負の数に見える語、末尾の `--` を、3.14 と同じに扱うための処理も足しました。
    
    ## 利用者が確かめる方法
    
    - docker の Ubuntu 24.04（標準の Python 3.12.3）に、候補版の `scripts/` を `pdh/scripts/` として置いた git repo を作ります。チケットを1つ作り、`python3 pdh/scripts/pdh.py request open --ticket-dir <T> 質問` のあと `python3 pdh/scripts/pdh.py request close Q1 --ticket-dir <T> 返事` を打ちます。直したあとは終了値 0 で返事を記録し、commit します。直す前の版（9bce801b）は `unrecognized arguments: 返事` と終了値 2 で断ります。
    - まとめて確かめるときは、候補版の worktree で `bash pdh/scripts/test-ticket-local.sh 261220-021729-request-options-before-body` を打ちます。docker の image（pdh262-py311:local、pdh103-ubuntu:local、pdh262-py3126:local、pdh262-py3130:local）が要ります。最後の行が5つの版とも `ok AC1 …` と `ok AC2 …` なら成功です。
    
    ## AC ごとの確かめ（evidence.md）
    
    - AC1（5つの版で、直す前の版の 3.14.2 と同じ結果）: PM の ticket test で、30 の並びを 3.11.18・3.12.3・3.12.6・3.13.0・3.14.2 で実際に打ちました。比べたのは終了値、出力、`requests.md`・`progress.md`、commit の件名です。5つの版とも違いは 0 件でした。直す前の版は、3.14.2 以外の4つの版で、あいだに option を置いた 12 件をすべて断りました。版は 2ebad845 です。
    - AC2（今通る並びと、引数の誤りを変えない）: 同じ ticket test で、直す前の版がその Python で通した並び（12 件か 24 件）を比べ、違いは 0 件でした。誤り5件は終了値 2、`--help` は終了値 0 です。版は 2ebad845 です。
    - AC3（通常の試験を足す）: `RequestTest.test_request_option_between_number_and_body` を足しました。直す前の `scripts/` と組にすると docker の 3.11.18 で落ち、直した版では通ります。版は 2ebad845 です。手元の 3.14 では直す前の版でも通るので、この試験が戻りを拾うのは 3.11 で回したときです。
    - AC4（CI に 3.11 を足す）: workflow の matrix は `3.11` と `3.12` です。docker の 3.11.18（Node v20.19.2、root でない利用者、履歴のある clone）で、2ebad845 の全体試験が終了値 0 で通りました。
    - AC5（known-limits の1行）: 下の「合意のあとに known-limits に足した行」の1行を足しました。古い worktree へ回す場面は、実装の worker と差分の読み手が 3.11.18 で再現しました。版は 2ebad845 です。
    - AC6（手元の macOS の全体試験）: `next` の全体試験が 1407e146 で終了値 0 でした。1407e146 は 2ebad845 に記録の commit だけを足した版です。
    
    ## 読み手の結果
    
    - 反例の読み手と差分の読み手が、同じ1件を挙げました。番号と本文のあいだと本文の後ろの両方に option を置き、末尾に余った `--` を付けると、古い4つの版だけが断らずに記録してしまう、というものです。直したあと、PM がその形を4つの版で打ち、すべて終了値 2 で断ることを確かめました。修正の差分の読み手は、新しい指摘を挙げませんでした。
    
    ## 確かめていないこと・懸念
    
    - GitHub Actions の実物では回していません（push しないため）。CI の Node は 22 で、docker の確かめでは Node 20 を使いました。
    - 古い worktree へ回す場面を、PM は 3.12.3 では打っていません（worker と読み手が 3.11.18 で確かめました）。
    - 解析の直しは、argparse の版の違いを吸収するための処理を含むので、短くはありません（`main` の 26 行）。読み手は、AC1 の「同じ終了値」に要るものと読みました。
    - 取り込んだ main の GitHub issue 261 の直し（`open` の `--id`、番号の取り方）とは衝突しませんでした。取り込んだあとの版で、上の確かめを取り直しました。
    
    ## このチケットで起票したもの
    
    - 原因の違うバグとして、`close`・`cancel` に本文と `--file` を両方渡すと本文を黙って捨てる件を、監督が GitHub issue 264 に起票しました。このチケットでは直していません。
    
    ## 選んでください
    
    - Q1501=1: 候補版 169114e2 で閉じてよい。
    - Q1501=2: 閉じない。直すことを書いてください。
    
    返事を受けたら、Q1501=1 なら監督の指示を待って close し、Q1501=2 なら書かれたことを直します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 修正後の `pdh.py` が、開始済みチケットの別の worktree に `request` を回すとき（`--ticket-dir` で指したとき、または `current-ticket` が無く候補がその1件だけのとき）、番号と本文のあいだに置いた `--file`・`--subject` は同じ並びで届く（GitHub issue 262。12/20 に依頼者が受け入れた。会話の Q1500=1） / 転送先が修正前の版なら、ベースを取り込むまで Python 3.11、3.12.0〜3.12.6、3.13.0 では `unrecognized arguments` で断られる / option を本文の後ろに置く / 回避が必要な事例が1件報告されたら、転送する引数の並びを見直す / `scripts/pdh_request.py` の `main`、`scripts/pdh_status.py` の `elsewhere` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `169114e2a3f837d0663f289e3984d531f17b91ad`。初回合意の版 `2cfd3495cdd0952fd02de08ee5464c9615e78d3f`。
    - 全体試験を通した版（`suite-pass`）`1407e146b2e4960c89c41e8127aac254f801e0a9`。その版から候補版までに変わったファイルは `tickets/261220-021729-request-options-before-body/checklist.md`、`tickets/261220-021729-request-options-before-body/coverage-results.json`、`tickets/261220-021729-request-options-before-body/evidence.md`、`tickets/261220-021729-request-options-before-body/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q13 closed | human | 2026-12-20T06:01:38Z@8dd2fffd7ff0bc540f0511273278267f4c333114 | pdh（GitHub issue 262）: request close・update・cancel の番号と本文のあいだの option を、古い Python でも受けるようにした版を閉じてよいか決めてください（会話の問いの番号は Q1501。候補版 169114e2）
    Q1501=1（依頼者本人の答え「推奨」。12/20、監督が中継）: 候補版 169114e2 で閉じてよい

