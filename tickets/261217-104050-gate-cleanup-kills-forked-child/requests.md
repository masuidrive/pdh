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

