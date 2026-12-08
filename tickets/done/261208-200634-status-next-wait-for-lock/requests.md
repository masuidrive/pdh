## Q1 open | human | 2026-12-08T20:22:05Z#human-agreement | pdh（GitHub issue 170）: 同じチケットに status と next を並べて打っても、もう片方の検査を待ってから同じ番を返すようにする AC に合意してください
    pdh（GitHub issue 170）: 同じチケットに status と next を並べて打っても、もう片方の検査を待ってから同じ番を返すようにする AC に合意してください
    
    ## 起きていること
    
    PDH を入れた製品では、同じチケットの検査（完了承認の手前の `ready` の検査と、全体試験を起こす前の検査）が重ならないよう、チケットのディレクトリに lock をかけています。ところが `pdh.py status`・`pdh.py next`・`pdh.py ready` は、lock を取れないと待たずに止まります。PM・Stop hook・監督の見張りが同じチケットに `status` や `next` を並べて打つと、後から打ったほうが `error=busy`（終了コード 2）を返すか、`PDH-check-readiness` の agent の番（`missing: ready が通る記録（…validation is already running）`）を返します。後者を受け取った PM は、直す所があると読み違えて手を止めることがあります。
    
    main 4b57ea1 の使い捨ての製品で確かめたこと:
    
    - 完了承認の番で `status` と `next` を同時に打つと、20回とも、どちらか一方が `PDH-check-readiness` の番を返した（もう一方は完了承認の番）。
    - lock をほかのプロセスが持つあいだに打つと、`status` も `next` も `error=busy` を返した。全体試験の番の `next` は `reason=test-failed` を返し、全体試験が落ちたように見えた。`pdh.py ready` は終了コード 1 で `validation is already running` を出した。
    - 監督によると、12/08 に GitHub issue 142 のチケットの `./ticket.sh close` が1回止まった。pre_close の `pdh.py ready` が見張りの `status` と重なり、この文言を出した（打ち直して通った）。この文言を出す所はコードに1か所しかないので、同じ仕組みで起きている。
    - 完了承認の依頼を開く `pdh.py request open` だけは、97f038f（GitHub issue 150 の直し）から lock を 60 秒まで待つ。
    
    ## 依頼者がすでに決めたこと（出典つき）
    
    - 「170はすすめて」（12/09、会話の Q468）
    - 「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」（12/08、会話の Q373）
    - 直し方はまだ決めていません。
    
    参考（依頼者の言葉ではありません）: GitHub issue 170 の本文は監督が起票したもので、本来の動きを「もう片方の検査が終わるのを待ち、並べずに打ったときと同じ番を返す」と書いています。
    
    ## PM が解釈して足したこと
    
    - AC1・AC2 は、issue の本文の「本来は」の文を起点にした直し方の案です。待つ上限の 60 秒は、`request open` の上限に合わせました。
    - 60 秒を過ぎても lock が空かないときは、今と同じく `error=busy` を返します（AC3）。全体試験の番の `next` も、`reason=test-failed` ではなく `error=busy` を返します。
    - AC4（`./ticket.sh close` の `ready` も待つ）は issue の本文にありません。監督が伝えた 12/08 の1回をもとに PM が足しました。Q1=2 を選べば外せます。
    
    ## このチケットのあと、誰が何をできるようになるか
    
    coding agent に製品を作らせる人とその PM は、同じチケットに `status` と `next` を並べて打っても（Stop hook や見張りが同時に打っていても）、1つずつ打ったときと同じ番を受け取ります。もう片方の検査が 60 秒以内に終われば、`error=busy` も、読み違えのもとになる `PDH-check-readiness` の番も返りません。AC4 も選べば、見張りの `status` と重なった `./ticket.sh close` も止まらなくなります。
    
    ## AC（全文）
    
    - AC1: このチケットの版の PDH を入れた製品で、`pdh.py status` と `pdh.py next` は、同じチケットのディレクトリの lock をほかのプロセスが持っているために検査（完了承認の手前の `ready` の検査と、`next` が全体試験を起こす前の検査）を始められないとき、lock が空くのを待ってから検査する。lock が `status`・`next` を打ってから 60 秒以内に空けば、`error=busy` も、`validation is already running` を理由にした番（`PDH-check-readiness` の `missing:` の `ready が通る記録（…validation is already running）`、全体試験を起こす番の `reason=test-failed`）も返さず、待っているあいだに作業ツリーと HEAD が変わらなければ、lock を持つプロセスがいないときと同じ1行目と終了コードを返す。
    - AC2: このチケットの版の PDH を入れた製品で、`pdh.py status` を1つだけ打つと `step=PDH-close-ticket` を返す番と、`ready` の検査が止まった理由で `step=PDH-check-readiness`（`missing: ready が通る記録（…）`）を返す番に、同じチケットへ `pdh.py status` と `pdh.py next` を並べて打つと（`status` を2つ、`next` を2つ並べるときも同じ）、それぞれが打ってから 60 秒以内に lock を取れる限り、どれも、並べずに1つずつ打ったときと同じ1行目と終了コードを返す。
    - AC3: このチケットの版の PDH を入れた製品で、`pdh.py status` と `pdh.py next` は、同じチケットのディレクトリの lock が打ってから 60 秒を過ぎても空かないときは、待つのをやめて、1行目の終わりを `error=busy` にして終了コード 2 で終わり、`detail:` の行で、チケットのディレクトリの lock が 60 秒以内に空かなかったことを言う。ただし、読み手と全体試験を同じ回に起こす番の `next` が全体試験を起こす前の検査で待ったときは、読み手を起こした結果を今までどおり1行目と `did:` で返し、`needs:` の行で、全体試験を起こさなかったことと、lock が 60 秒以内に空かなかったことを言う。
    - AC4（PM が足したもの）: このチケットの版の PDH を入れた製品で、`pdh.py ready`（`./ticket.sh close` が pre_close で呼ぶもの。手で打ったときも同じ）は、同じチケットのディレクトリの lock をほかのプロセスが持っているあいだに打たれても、lock が打たれてから 60 秒以内に空けば、`validation is already running` で止まらずに、空くのを待ってから検査し、待っているあいだに作業ツリーと HEAD が変わらなければ、lock を持つプロセスがいないときと同じ終了コードを返す。lock が打たれてから 60 秒を過ぎても空かないときは、今と同じく終了コード 1 で終わり、`pdh.py ready` が標準エラーに出す最後の行で、チケットのディレクトリの lock が 60 秒以内に空かなかったことを言う（`./ticket.sh close` は今と同じく止まり、その行は pre_close の出力に出る）。
    
    ## 今回やらないこと
    
    - `ready` の検査の途中に commit が入ると、`HEAD changed during readiness validation` を理由に `PDH-check-readiness` の番が返ること。検査のコマンドどうしではなく commit と検査が重なって起きる別のバグで、直す前の版でも起きます（0.3 秒おきに commit しながら `status` を15回打つと、15回とも起きた）。起票の候補として監督に渡します。
    - `pdh_coverage.py` の `collect`・`observe`・`bind` が lock を待たないこと（lock をほかのプロセスが持つあいだは `coverage: [Errno 35] Resource temporarily unavailable` だけを出して止まる）。証拠を取る番で使うもので、issue 170 の場面とはふつう重なりません。これも起票の候補として監督に渡します。
    - Stop hook が `status` を 20 秒で打ち切ること（打ち切ったときは、今の `error=busy` のときと同じく止まるのを許す）、`request open` の待ち方、`skills/pdh/SKILL.md`、`github-bot/` は変えません。
    
    ## 残る制約（known-limits に1行書きます）
    
    lock を 60 秒より長く持つ処理のあいだに打った `status`・`next` は、60 秒待ってから `error=busy` を返します。たとえば閉じたチケットが数百ある製品の close の `ready` です（この repo は閉じたチケットが 41 で、close だけが回す検査が約 6 秒）。打ち直せば通ります。
    
    ## 確かめられなかった前提
    
    - 12/08 の close の1回の出力そのものは見ていません。同じ文言を出す所が1か所なので、そこから判断しました。
    - issue のコメントにある 12/08 の1回（`error=busy`）が見張りの `status` と重なったものかは、記録が無く分かりません。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手（ac-read-1）の指摘を受けて、3か所を直しました。AC2 に 60 秒の条件を足し、AC3・AC4 の 60 秒の起点を「打ってから」にそろえ、AC4 の標準エラーの行を `pdh.py ready` が出す行にしました。
    - 読み手が挙げた AC の外の場面は、次のように扱いました。決まりは「issue の起きることを直すのに要るものだけを AC に入れる」です。
      - `error=busy` のあとの案内: 今の版でも同じ出力なので AC に入れません。`scripts/README.md` の `busy` の説明は直します。
      - `pdh_coverage.py` の件と、待つあいだに HEAD が変わる件: 起票の候補にします。
      - 大きな製品の close: known-limits に書きます。
    - 別の進め方の読み手（alternatives-1）は3案を挙げました。そのうち、今の AC の「検査の入口で lock を待つ」案を採りました。
    - この repo では、起票の候補は PM が起票せず、監督に渡します。
    
    ## 選んでください
    
    - Q1=1（推奨）AC1〜AC4 で進める。
      - 得るもの: 見張りの `status` と重なった `./ticket.sh close` も止まらなくなり、打ち直す1回と、止まった理由を調べる時間がなくなります（12/08 に1回起きた）。lock を取る入口（`status`・`next`・`ready`）がすべて同じ待ち方になり、`validation is already running` で止まる所が残りません。待つ処理は AC1〜AC3 のために書くものと同じなので、保守するコードはほとんど増えません。
      - 失うもの: ほかの検査と重なった close は、lock を待つ分（最大 60 秒）遅れることがあります。
    - Q1=2 AC4 を外し、AC1〜AC3 で進める。
      - 得るもの: 変えるのは issue 170 の場面（`status` と `next`）だけになります。
      - 失うもの: close の pre_close の `ready` は今のまま待たず、見張りの `status` と重なると止まります（打ち直せば通る）。この件は起票の候補として監督に渡します。lock を待つ入口と待たない入口が残ります。
    - ほかの形にしたいときは、自由に書いてください。
    
    推奨の理由: Brief の完成時の操作は「答えたあとは見張らずに待てる」です。close はチケットの最後の操作で、止まると完了の記録がそのぶん遅れます。依頼者は Q373 で、ある条件のときだけ起きるものは直すと決めており、close の件も同じ仕組みの「ある条件のときだけ起きるもの」です。ただし Brief の費用の行では、直す順番を決めるのは依頼者です。issue に無い場面なので、外す選択肢も示しました。
    
    返し方: `Q1=1` のように番号で返してください。返事を受けたら合意として記録し、`./ticket.sh start` で実装に入ります。

## Q1 closed | human | 2026-12-08T20:25:11Z@f54eb645bc139152a083c315e10db5ca98b8ffdc | pdh（GitHub issue 170）: 同じチケットに status と next を並べて打っても、もう片方の検査を待ってから同じ番を返すようにする AC に合意してください
    Q560=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) AC1〜AC3 は issue 170 の本文の『本来は、もう片方の検査が終わるのを待ち、並べずに打ったときと同じ番を返す』を、そのまま観察できる形にしたもので、待つ上限は request open（97f038f）と同じ 60 秒。(2) AC4 は issue の外だが、同じ lock を待たずに取る同じ所（pdh.py の validation is already running）で起き、12/08 に GitHub issue 142 のチケットの close で1回起きた。依頼者が Q373 で決めた『ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して』に当たる。(3) 監督が確かめた: scope.md の4つの AC が合意の依頼の文と同じ、ac-check が4行と ac-read が1行ある、依頼を開いた commit は 8e70a8c。

## Q2 open | human | 2026-12-08T21:49:06Z#approval | pdh（GitHub issue 170）: status と next を並べて打っても待ってから同じ番を返す版を閉じてよいですか
    pdh（GitHub issue 170）: status と next を並べて打っても待ってから同じ番を返す版を閉じてよいですか
    
    ## このチケットで達成したこと
    
    対象は、PDH を入れた製品で coding agent に作業させる人と、その PM・Stop hook・監督の見張りです。macOS と Linux の、同じ機械の同じ worktree で、同じチケットに `pdh.py status`・`pdh.py next`・`pdh.py ready` を重ねて打つ場面です。
    
    - 同じチケットに `status` と `next` を並べて打っても（`status` 2つ、`next` 2つでも）、後から打ったほうはもう片方の検査が終わるのを待ち、1つずつ打ったときと同じ番を返すようになりました。今までは `error=busy` か、`validation is already running` を理由にした `PDH-check-readiness` の番（全体試験の番の `next` では `reason=test-failed`）が返っていました。
    - ほかのプロセス（`./ticket.sh close` の `ready`、別の `status` など）がチケットのディレクトリの lock を持っているあいだに打った `status`・`next`・`pdh.py ready` も、lock が打ってから 60 秒以内に空けば、待ってから同じ結果を返します。12/08 に GitHub issue 142 のチケットで起きた「`./ticket.sh close` が見張りの `status` と重なって止まる」も、同じ仕組みで起きなくなります。
    - 60 秒を過ぎても空かないときは、`status`・`next` は `error=busy`（終了コード 2）を返し、`detail:` で「チケットのディレクトリの lock が 60 秒以内に空かなかった」と言います。`pdh.py ready` は終了コード 1 で、標準エラーの最後の行で同じことを言います。読み手と全体試験を同じ回に起こす番の `next` だけは、読み手を起こした結果を返し、`needs:` で全体試験を起こさなかったことを言います。
    - 直し方: 親の `status`・`next` が lock を待って取り、取ったまま子の `ready` に渡すようにしました（`request open` が 97f038f から使っている形と同じ）。今までは、lock を確かめてから子が取り直すまでのすき間で、もう片方に先を越されていました。
    
    結果を左右した試験の開始条件: 使い捨ての製品（`tools/test-shared-gate.sh` と同じ置き方で、この版の scripts を `pdh/` に入れる）で、別のプロセスがチケットのディレクトリに flock をかけて持つか、2つのコマンドを Barrier で同時に打ちます。権限は利用者のままで、特別な設定はありません。
    
    ### 利用者が確かめる方法
    
    worktree のルートで次を打ちます。どちらもチケットの `tmp/` に使い捨ての製品を作り、JUnit XML を書きます。
    
    - 通常の試験（約3分）: `bash tickets/261208-200634-status-next-wait-for-lock/tests/gate-junit.sh tmp/normal.xml test_pdh_status.ValidationLockTest test_pdh_status.ParallelValidationTest test_pdh_status.NextTest.test_next_waits_to_start_suite_with_or_without_readers test_pdh_status.NextTest.test_suite_lock_timeout_keeps_started_reader_results`。最後に `OK` が出れば成功です。
    - 実際に 60 秒待つ試験と `./ticket.sh close` の試験（約9分）: `bash tickets/261208-200634-status-next-wait-for-lock/tests/gate-junit.sh tmp/heavy.xml tickets/261208-200634-status-next-wait-for-lock/tests/acceptance_170.py`。途中に `status (test_status): 60.05 s` のような待った秒数が出て、最後に `OK` が出れば成功です。
    - 直す前の版と比べるときは、頭に `GATE_SCRIPTS_REVISION=cb6bafc` を付けます。足した試験が落ちます。
    
    ## AC ごとの確かめ
    
    どれも `evidence.md` のその AC の行で、版は b3109c5（製品は 64b5acc から変わっていません）。
    
    - AC1（lock が 60 秒以内に空けば待ってから同じ1行目と終了コード）: lock を3秒持たせて、完了承認の番の `status`・`next`、全体試験の番の `next`、読み手と全体試験を同じ回に起こす番の `next` を打ち、lock なしと同じ1行目と終了コードを3秒以上かけて返した。`status` が子の `ready` を起こす瞬間に別のプロセスが lock を取りに来ても取れなかった。
    - AC2（並べて打っても1つずつと同じ）: 完了承認の番と、`ready` の検査が落ちる番で、`status` と `next`・`status` 2つ・`next` 2つを組ごとに10回同時に打ち（120 の出力）、どれも1つずつ打ったときと同じだった。`validation is already running` は0回。
    - AC3（60 秒で空かなければ `error=busy`）: 実際の上限で `status`・`next`（完了承認の番と全体試験の番）が 60.05 秒待って `error=busy`、終了コード 2、`detail:` の文を返した。読み手と同じ回の番は、上限を 1.5 秒に縮めた試験で、読み手の結果と `needs:` を返し、全体試験を起こさなかった。
    - AC4（`pdh.py ready` も待つ）: lock を3秒持たせた `ready` は lock なしと同じ終了コード 0 と出力を返した。離さないと 60.05 秒で終了コード 1、標準エラーの最後の行に lock の文。lock を3秒持たせた `./ticket.sh close` は 4.58 秒で通り、離さないと 60.39 秒で止まって pre_close の出力にその行が出た。
    
    足した通常の試験10件は、初回合意の版 cb6bafc の scripts ではすべて落ちました（早すぎる `error=busy`、`validation is already running`、上限より早い戻り）。`request open` の試験（ApprovalRequestTest 14件）は前の版でも今の版でも通り、`request open` の動きは変わっていません。
    
    ## 読み手の指摘と扱い
    
    - 反例の読み手: 確定した反例なし。最有力の場面（下の「懸念」の3つ目）は、読み手が macOS で4回・Linux で3回、PM が macOS で4回試して、一度も起きませんでした。判定は ok です。
    - 差分の読み手: 指摘なし。期限ちょうどに lock が取れた瞬間と時間切れが重なると `busy` を返しうること（AC3 の 60 秒の境目）を、確かめていないこととして挙げました。
    
    ## 全体試験
    
    0e1095a で `scripts/test-all.sh` が exit 0（`test-all: all checks passed`）。そのあとに変えたのはチケットの記録だけです。
    
    ## 懸念と起票の候補
    
    起票はしていません。どれも、このチケットの AC では直していません。
    
    1. `ready` の検査中に同じ worktree で commit すると、`HEAD changed during readiness validation` で `PDH-check-readiness` の番が返る（前からあるバグ。今回の待つ処理とは別の起き方）。
       - 頻度: 実際の作業では観察していません。使い捨ての製品で 0.3 秒おきに commit しながら `status` を打つと、15回とも起きました。PM の commit と Stop hook や見張りの `status` が数秒のうちに重なると起きます。
       - 1回の損失: 打ち直す1回。データは失いません。
       - 見直す時期の案: 実際の作業で1回起きたら起票して直す。それまでは置く。
    2. `pdh_coverage.py` の `collect`・`observe`・`bind` は、チケットのディレクトリの lock を待たずに取りにいき、取れないと `coverage: [Errno 35] Resource temporarily unavailable` で止まる（前からあるバグ）。
       - 頻度: 実際の作業では観察していません。PM が `collect` を打った瞬間に、見張りの `status` や `close` の `ready` が検査を走らせているときだけ起きます。
       - 1回の損失: 打ち直す1回。`collect` は lock を取ってから試験を回すので、回した試験は失いません。
       - 見直す時期の案: 実際の作業で1回起きたら起票し、このチケットの `validation_lock` を使って待つようにする。
    3. 全体試験の番の `next` は、worker の記録の lock を持ったまま、チケットのディレクトリの lock を最大 60 秒待つ。記録の lock を待っている別の `next` が、記録の lock が離れた瞬間に後から来た `next` に先を越されると、打ってから約 120 秒で `busy` を返す余地がコードの上に残る（このチケットで入ったもの）。
       - 頻度: ディレクトリの lock を 60 秒より長く持つ処理があり、そのあいだに全体試験の番の `next` を3つ以上打ち、そのうち1つがちょうど lock が離れた瞬間に着いたときだけです。上限を 6 秒に縮め、離れる前後に後続の `next` を21〜22本打つ形で計11回試し、0回でした。
       - 1回の損失: 最大でさらに 60 秒待ってから `busy` を返し、打ち直す1回。
       - 見直す時期の案: 打ってから 60 秒を大きく超えて `busy` が返ったと報告されたら起票し、記録の lock を待つ時間も同じ期限で区切る。それまでは置く。
    
    ほかに受け入れる制約は、下の「合意のあとに known-limits に足した行」の1行（60 秒より長く lock を持つ処理のあいだは `busy` が返る）です。通常の試験は、足した試験の分だけ時間が延びます（Stop hook の 20 秒の打ち切りを待つ試験を含む）。
    
    ## 閉じたあとにすること
    
    監督の手順で、main に squash したあと、この repo の `pdh/` を INSTALL.md のとおり入れ替えます。push はしません。
    
    ## 聞きたいこと
    
    候補版 6d6bc3d224d2b6c3f5b0785b9383173131990de5 を閉じてよいですか。
    
    - Q2=1: 閉じてよい。起票の候補3つの行き先は監督が決める。
    - Q2=2: 閉じない。直してほしい所を書く。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - チケットのディレクトリの lock を 60 秒より長く持つ処理がある（閉じたチケットが数百ある製品での close の `ready`、テストを回す `pdh_coverage.py collect`） / そのあいだに打った `status`・`next` は、lock が打ってから 60 秒以内に空かなければ `error=busy` を返す / lock が空いたあとに同じコマンドを打ち直す / 時間切れが頻発したら lock を持つ処理の所要を見直す / `scripts/pdh.py`、`scripts/pdh_status.py`、`scripts/pdh_next.py` / 見張り: `tests/gate/test_pdh_status.py` の `test_approval_and_ready_lock_timeout` と `test_suite_lock_timeout`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `6d6bc3d224d2b6c3f5b0785b9383173131990de5`。初回合意の版 `cb6bafcc1cacdc6bbb44c0c90b8597855739e93e`。
    - 全体試験を通した版（`suite-pass`）`0e1095afe22ed682cc03ed13332ac56a4b6148f0`。その版から候補版までに変わったファイルは `tickets/261208-200634-status-next-wait-for-lock/evidence.md`、`tickets/261208-200634-status-next-wait-for-lock/progress.md`、`tickets/261208-200634-status-next-wait-for-lock/suite-pass`、`tickets/261208-200634-status-next-wait-for-lock/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-08T21:55:45Z@c0a005558cc938ce106d64e05299cf1b5afc0ebb | pdh（GitHub issue 170）: status と next を並べて打っても待ってから同じ番を返す版を閉じてよいですか
    Q561=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 合意からの製品の差分は scripts/pdh.py・pdh_next.py・pdh_status.py・scripts/README.md・docs/known-limits.md・tests/gate/test_pdh_status.py の6つで、AC1〜AC4 と合う。(2) git merge-tree で main とぶつからず、並行している #172・#180・#181 の branch ともぶつからない。#178・#179 の branch とは scripts/pdh_status.py でぶつかるが、後から main に入る側が合わせる。(3) github-bot/ と pdh/ の差分が無い。(4) チケットの gate-junit.sh で ValidationLockTest・ParallelValidationTest・NextTest の新しい9件を回すと、GATE_SCRIPTS_REVISION=6d6bc3d では通り、cb6bafc（初回合意の版）では落ちる（25 failures）。(5) 全体試験 suite-1 は 0e1095a で rc 0（test-all: all checks passed）、0e1095a と 6d6bc3d は tickets の外で同じ。(6) known-limits に足した1行は60秒より長く lock を持つ処理のあいだの busy で、AC3 の約束どおりで AC を打ち消さない。(7) scope.md に『など』は無い。

