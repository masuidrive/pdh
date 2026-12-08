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

