## Q1 open | human | 2026-12-17T10:50:18Z#human-agreement | GitHub issue 257 の AC の合意: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    GitHub issue 257 の AC の合意: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    
    ## 依頼者がすでに言葉で決めた向き
    
    - 依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。
    - issue 257 の本文（監督が書いた）: 全体試験が、shared gate の試験がすべて通ったあとに test-all の「PATH の偽の claude が呼ばれた」見張りで終了値1になることがある。原因は issue 246 の試験が読み手を待たせたまま終わることだと見立てていた（コードを読んだだけ）。直し方は本文に書いていない。
    
    ## PM が調べて足した部分
    
    ### 原因（見立てとは違った）
    
    - 見張りの行の一時ディレクトリの形（`pdh-worker-<乱数>/product`）は `tests/gate/test_pdh_worker.py` の `WorkerTest` のもので、issue 246 の試験（`pdh-status-<乱数>`）ではない。
    - 後始末 `stop_unended_workers` は supervisor とその process group に SIGKILL を1回ずつ送る。macOS では、supervisor が子を fork している最中に止めると、group へ送った時点にまだ無かった子があとから group に入って残る。残った子は、試験の一時ディレクトリが消えたあとに claude を exec し、PATH の次にある見張りに当たる。
    - 回数（手元の macOS）:
      - fork し続ける leader を今の形で止めると 100 回中 42 回、子が残る。group が空になるまで送り直すと 0 回。
      - `spawn-worker.sh` の worker では、今の形で 2000 回中 13 回、送り直すと 1000 回中 0 回。
      - 全体試験と同じ壊れ方: 読み手を起こしてすぐ終わる試験を、見張りを置いて回した。負荷なし 600 回で 0 回、CPU 負荷あり 240 回で 1 回、issue と同じ形の行が出た。
      - 実際の2つの試験と全体試験では再現していない（2つの試験を負荷なしで 80 回、`test_pdh_worker` 全体を 8 並列で 16 回）。
    - Linux（Docker）では今の形でも 100 回中 0 回。Linux の kernel は fork の途中の group への signal を取りこぼさない。
    - issue 255（Ctrl-C で偽の読み手が残る）とは別の件: 255 は後始末そのものが走らない件で、この直しでは直らない。255 を直してもこの競り合いは残る。
    
    ### 誰が何をできるようになるか
    
    PDH を開発する人が全体試験を回したとき、shared gate の試験の worker が後始末の最中に fork した子を残さなくなり、見張りに当たって全体試験が落ちることが無くなる。PDH を使う製品の人には何も変わらない（製品は配布元の shared gate を回さない）。
    
    ### AC の全文
    
    1. shared gate の試験の後始末 `stop_unended_workers`（`tests/gate/test_pdh_worker.py`）から戻ったとき、止めた run（`pid.txt` があり `rc.txt` が無い run）の `pid.txt` の PID を番号とする process group に、zombie でないプロセスが残っていない。止めている最中に supervisor が fork した子も残らない。2 秒たっても zombie でないプロセスが残るときは、その group の番号を挙げて例外を出し、その試験を失敗にする（黙って戻らない）。zombie だけが残った group は、macOS でも Linux でも（Linux ではその group への `killpg` が成功を返す）2 秒の上限を待たずに戻る。止める run の選び方と、呼び出す側（`tests/gate/` の3つのファイル）は変えない
    2. shared gate に、fork し続ける group の leader（別 session で起こした bash）の PID を `pid.txt` に書いた run を 20 個作り、1つずつ `stop_unended_workers` で止め、1 秒待ってから、子が印のファイルを書いた run が 0 個であることを確かめる試験を足す。git も `ps` も要らない形にする。チケットの試験で、手元の macOS で同じ形の run を 100 個にして数え、直す前の版（main の 57003bd2f2208811c2cc86052eaca99a6130522f の `tests/gate/test_pdh_worker.py` の `stop_unended_workers`）では 1 個以上、閉じる版では 0 個になる。直す前で 0 個なら、試し方が効いていないので失敗とする。あわせて、Linux（Docker の `python:3.12-slim`）で、足した試験が通ることと、zombie だけが残った group を止める `stop_unended_workers` が 1 秒未満で戻ることを確かめる
    3. main との分かれ目から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `tests/gate/test_pdh_worker.py` だけ。製品のコード（`scripts/`、`checks/`）、`tools/test-all.sh`、`docs/known-limits.md`、この repo に入れた写しの `pdh/` は変わらない
    4. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ### 今回やらないこと
    
    - 製品のコードにある、時間切れの group へ SIGKILL を1回だけ送る2か所（`scripts/pdh.py` の全体試験の前の検査の時間切れ、`scripts/pdh-stop-hook.py` の status の時間切れ）。同じ形だが、製品の場面で起きるかは確かめていない。起票するかは監督に知らせ済み。
    - issue 255（Ctrl-C で後始末が走らない件）。
    - 全体試験を何度も回して頻度が下がったことを示すこと（1回の全体試験では起きる頻度が低すぎて示せない）。
    
    ### 確かめられなかった前提
    
    - 実際の2つの試験と全体試験の中では再現していない。同じ仕組み（読み手を起こしてすぐ終わる試験を負荷の下で回す）で再現した。
    - GitHub の CI（ubuntu-latest）で zombie が残るかは確かめていない。AC 1 はどちらでも上限を待たない形にしている。
    
    ### PM が決まりで選んだこと
    
    - AC を読む読み手の指摘で、AC 1 を手順から結果の形に書き直し、上限 2 秒と、超えたら試験を失敗にすることと、Linux の zombie の扱いを足した。
    - 戻りを見張るため、チケットの下だけでなく shared gate に試験を足した（20 個で、直す前の形で見逃す見込みは 1 万分の 2 未満。直した形では揺れて落ちない）。
    - 読み手が挙げた「GitHub の bot（Linux）の場面」は AC 2 に入れた。「製品の repo に PDH を入れる場面」は今の版で正しく動く場面（製品は gate の試験を回さない）なので、起票も known-limits への記入もしない。
    
    ## 選択肢
    
    - Q1=1: この AC 1〜4 で合意する（おすすめ）。直す所が試験の側の1つのファイルで済み、macOS の再現と Linux の振る舞いの両方を確かめる。
    - Q1=2: AC 2 の shared gate の試験を足さず、チケットの試験だけで確かめる。全体試験が数秒短くなるが、閉じたあとに戻っても見張るものが無い。
    - Q1=3: 製品の2か所（`scripts/pdh.py`、`scripts/pdh-stop-hook.py`）も同じチケットで直す。範囲が製品のコードに広がり、製品の場面での再現から始める必要がある。

## Q1 closed | human | 2026-12-17T10:50:57Z@37d2099b6572f4e15c5f0dd8f39d824761138eb1 | GitHub issue 257 の AC の合意: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    Q1=1（監督の Q1400=1）。AC 1〜4 を版 309b901b2d2542818d5b2baa65a051473dc63721 のとおり合意。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 依頼者の「バグチケは全部進めて」。案 2 は戻りを見張るものを無くし、数秒の短縮と引き換えにする理由が無い。案 3 は範囲を製品のコードへ広げ、製品の場面での再現も済んでいないので別のチケットにする（範囲を広げるのは依頼者の判断が要る）。答えが 1 つに決まるので代わりに選んだ。

## Q2 open | human | 2026-12-17T11:32:22Z#approval | GitHub issue 257 の完了の承認: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    GitHub issue 257 の完了の承認: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    
    ## このチケットで達成したこと
    
    - 対象: PDH を開発する人が、配布元で全体試験（`bash scripts/test-all.sh`）を回す場面。macOS の手元と、Linux（GitHub の CI の ubuntu-latest、Docker の python:3.12-slim）。
    - 直す前は、shared gate の試験の後始末 `stop_unended_workers` が worker の supervisor とその process group に SIGKILL を1回ずつ送るだけだった。macOS で supervisor が子を fork している最中に止めると、子があとから group に入って残った。残った子は試験の一時ディレクトリが消えたあとに claude を exec し、test-all の見張りに当たって全体試験が終了値1になった（issue 257。12/17 に負荷を掛けた試しで 240 回中 1 回、同じ形の行を再現した）。
    - 直したあとは、後始末から戻ったとき、止めた run の group に zombie でないプロセスが残らない。2 秒たっても残れば、group の番号を挙げた例外で試験を失敗にする。zombie だけが残った group は、macOS でも Linux でも上限を待たずに戻る。Linux では /proc を読んで確かめ、hidepid で読めないほかの利用者のプロセスは飛ばす（反例の読み手が挙げた場面を直した）。
    - shared gate に `StopUnendedWorkersTest` の3つの試験を足した（約 4.5 秒）。閉じたあとに同じ形に戻れば、全体試験で落ちる。
    - 変えたのは `tests/gate/test_pdh_worker.py` だけ。製品のコード、tools/、docs/、写しの pdh/ は変えていない。PDH を使う製品の人には何も変わらない。
    
    ## 利用者が確かめる方法
    
    - チケットの worktree で、PATH から claude と codex を外し、OPENAI_API_KEY を外して `./pdh/scripts/test-ticket-local.sh` を打つ（macOS と Docker が要る）。`macOS before: N/100`（N は 1 以上）、`macOS after: 0/100`、Docker の2回（root と hidepid=noaccess・uid 1000）がどちらも OK なら成功。
    - 配布元で `bash scripts/test-all.sh` を打ち、`test-all: all checks passed` が出て終了値0なら成功。
    
    ## AC ごとの確かめ
    
    1. 後始末から戻ったとき group に zombie でないプロセスが残らない、2 秒で例外、zombie だけの group は待たずに戻る: evidence.md の AC 1 の行。gate-junit.sh で StopUnendedWorkersTest の3つが PASS、Linux（root・hidepid なし、hidepid=noaccess・uid 1000）でも通る。確かめた版 89c08bc1（製品の差分は候補版と同じ）。
    2. shared gate の 20 個の試験と、チケットの試験の直す前・閉じる版の比べ: evidence.md の AC 2 の行。直す前 57003bd2 で 48/100、閉じる版で 0/100、Docker で C1・C2 が ok。確かめた版 89c08bc1。
    3. tickets/ の外で変わるのは tests/gate/test_pdh_worker.py だけ: evidence.md の AC 3 の行。確かめた版 89c08bc1。
    4. 全体試験が終了値0: evidence.md の AC 4 の行。suite-2（fb7f44ac）で終了値0、shared gate 405 tests・0 skipped。
    
    ## 反例と差分の読み手
    
    - 反例の読み手 review-1 は、Linux の /proc が hidepid=noaccess で root でない利用者のとき後始末が PermissionError で落ちる場面を挙げた。PM が Docker で再現し（FAILED errors=3）、implement-2 で直した。直したあとは通る（ok）。
    - 差分の読み手 review-2・review-3 は指摘なし。
    
    ## 未確認の条件と懸念
    
    - 実際の2つの試験（読み手を起こしてすぐ終わる WorkerTest の試験）と全体試験の中では、見張りに当たる発生を再現していない。同じ仕組みの試しで再現した。全体試験を何度も回して頻度が下がったことは示していない。
    - 負荷が高いと競り合いが起きにくい。読み手の機械（load average 約 41）では、直す前の版でも 400 個中 0 個しか子が残らなかった。そのため shared gate の 20 個の試験が戻りを見逃す見込みは、負荷が高いと上がる。直した版で揺れて落ちることはない。
    - issue 255（Ctrl-C で後始末そのものが走らない件）は別の件で、このチケットでは直していない。
    
    ## このチケットで起票した issue
    
    - GitHub issue 258: 製品の2か所（scripts/pdh.py の全体試験の前の検査の時間切れ、scripts/pdh-stop-hook.py の status の時間切れ）で、group に SIGKILL を1回だけ送る件。製品の場面で起きるかは確かめていない。
    
    ## 選択肢
    
    候補版は 7aa1b1dda2c786a9be9bcb3f138d9fe2ca8b1280。
    
    - Q2=1: この版を閉じてよい。
    - Q2=2: 閉じない（直すことを書いてください）。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `7aa1b1dda2c786a9be9bcb3f138d9fe2ca8b1280`。初回合意の版 `309b901b2d2542818d5b2baa65a051473dc63721`。
    - 全体試験を通した版（`suite-pass`）`fb7f44ac08caa07b8c3be1c8996dfaf10a3ad075`。その版から候補版までに変わったファイルは `tickets/261217-104050-gate-cleanup-kills-forked-child/checklist.md`、`tickets/261217-104050-gate-cleanup-kills-forked-child/coverage-results.json`、`tickets/261217-104050-gate-cleanup-kills-forked-child/evidence.md`、`tickets/261217-104050-gate-cleanup-kills-forked-child/suite-pass`、`tickets/261217-104050-gate-cleanup-kills-forked-child/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T11:33:31Z@63dfc7e656b6941778f4012bda1befd415221c78 | GitHub issue 257 の完了の承認: shared gate の後始末で、止めている最中に fork された worker の子を残さない
    Q2=1（監督の Q1401=1）。候補版 7aa1b1dda2c786a9be9bcb3f138d9fe2ca8b1280 で閉じてよい。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。根拠: 依頼者の「バグチケは全部進めて」。監督が確かめたこと: main...C の tickets の外の差分は tests/gate/test_pdh_worker.py だけ、merge-tree clean、C..main に tickets の外の commit 無し、309b901b から C で scope.md と Brief は同じ、suite-2 fb7f44ac から C で tickets の外の差分無し、差分を読んだ、手元の写しでチケットの試験 rc=0（macOS 直す前 26/100、閉じる版 0/100、足した3試験 ok）

