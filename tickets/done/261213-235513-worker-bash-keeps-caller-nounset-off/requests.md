## Q1 open | human | 2026-12-14T00:00:57Z#human-agreement | PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かないようにする AC に合意してください
    PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かないようにする AC に合意してください
    
    ## 背景と理由
    
    `SHELLOPTS` を環境に export した shell から PDH の worker を起こすと、worker の CLI（claude・codex）が中で起こす bash に `set -u` が付き、定義していない変数を読むコマンドが落ちます。起きる仕組みは、`scripts/spawn-worker.sh` が自分のために打つ `set -u` が、export された `SHELLOPTS` を通って worker の環境に写ることです。`SHELLOPTS` が export されていなければ起きません（多くの環境はこちらです。実際に起きたことはまだ観察していません）。
    
    直す前の版（main）で、偽の CLI を `claude` の名前で起こして確かめました（本物の claude・codex は PATH から外した）。macOS と Linux のコンテナのどちらでも、worker の中の bash の `$-` に `u` が付き、未定義の変数で終了値127で落ちました。`spawn-worker.sh` の `exec_worker`（worker の CLI を起こす関数）の始めに `set +u` を1行足す下書きでは、どちらの OS でも落ちなくなりました。
    
    ## 依頼者が言葉で決めた向き
    
    - 12/14 の指示（監督から受け取った。そのまま）: 「両方ともコード量や副作用ないならなおして。」（両方は GitHub issue 212 と 215）
    - 依頼者の目標（そのまま）: 「pdhをsimpleにすることです。性能をおとさずに。」
    - 依頼者の決まり（そのまま）: 「coding botは触らなくていい」（`github-bot/` は変えない）
    
    ## PM が解釈して足したこと
    
    - 「コード量や副作用ない」を、足すのが `scripts/spawn-worker.sh` の1行だけで、worker に渡る環境変数は `SHELLOPTS` の `nounset` のほかは変わらない、と読みました（AC 2 と 5）。
    - 直し方は3つ比べ、1行の `set +u` を選びました。`export -n SHELLOPTS` も1行ですが、呼び出し側がわざと export した `pipefail` なども worker に渡らなくなり、今の振る舞いが変わります。起動時の `nounset` の有無を覚えて戻す形は、覚えた値を supervisor に環境で渡す行が要り、数行になります。
    - 1行の直し方で変わることは1つだけです。呼び出し側がわざと `nounset` を入れた `SHELLOPTS` を export していた場合も、worker には `nounset` が渡らなくなります（AC 2 の4つめの環境）。
    
    ## 誰が何をできるようになるか
    
    PDH で worker を起こす人（会話でも bot でも）は、`SHELLOPTS` を export した shell から worker を起こしても、worker の中のコマンドが `set -u` で落ちなくなります。呼び出し側が付けた `pipefail` などは今のまま worker に渡ります。PDH を直す人は、この問題がまた起きると落ちる試験を全体試験に持ちます。
    
    ## AC（全文）
    
    1. `SHELLOPTS` を環境に置いた shell（`SHELLOPTS=braceexpand:hashall:interactive-comments` を渡す場合と、`SHELLOPTS=braceexpand:hashall:interactive-comments:pipefail` を渡す場合）から `scripts/spawn-worker.sh` で起こした worker の CLI（偽の CLI）が起こす `bash -c` の中で、`$-` に `u` が無く、定義していない変数を読むコマンドが終了値0で終わる。これを、本物の `claude`・`codex` を PATH から外し（PATH にあれば試験を始めずに止まる）、偽の CLI を `claude` の名前で起こすチケットの試験で、macOS と Linux のコンテナ（`--linux`）のそれぞれで確かめる。直す前の版では、同じ試験の2つの環境のどちらでも `$-` に `u` が付き、そのコマンドが0以外で終わる
    2. 直したあとの版で worker の CLI が受け取る環境変数の一覧と値は、次の4つの環境のそれぞれで、直す前の版と比べて `SHELLOPTS` の値から `nounset` の1語が消えたことだけが違う（`SHELLOPTS` を置かない環境では、どちらの版でも CLI の環境に `SHELLOPTS` が無く、違いも無い）。環境は、`SHELLOPTS` を置かない環境、`SHELLOPTS=braceexpand:hashall:interactive-comments`、`SHELLOPTS=braceexpand:hashall:interactive-comments:pipefail:monitor`（どちらの版でも CLI の `SHELLOPTS` に `pipefail` があり、`monitor` が無い）、`SHELLOPTS=braceexpand:hashall:interactive-comments:nounset`（呼び出し側がわざと `nounset` を置いた場合も、直したあとの版では CLI の `SHELLOPTS` に `nounset` が無い）。偽の CLI は shell を通さずに python3 で受け取った環境を書き出し、2つの版を同じ PATH・HOME・書き出し先で起こして比べる。これを1つめの AC と同じチケットの試験で、macOS と Linux のコンテナのそれぞれで確かめる
    3. `bash scripts/test-all.sh` が回す試験に、`SHELLOPTS=braceexpand:hashall:interactive-comments` を環境に置いて `scripts/spawn-worker.sh` で起こした worker の CLI の `SHELLOPTS` に `nounset` が無いことを確かめる場面が1つ足され、その場面が直したあとの版で通り、直す前の版の `scripts/spawn-worker.sh` に戻すと落ちる
    4. 直したあとの版でも、GitHub issue 213 のチケットの試験（`tickets/done/261213-180809-gate-worker-path-blocks-real-cli/tests/test-ticket-local.sh`）を、`claude`・`codex` を PATH から外して macOS と Linux のコンテナ（`--linux`）で回すと、どちらも終了値0で終わり、見張りの行は0行のまま
    5. このチケットの差分で、`tickets/` の外で変えるのは `scripts/spawn-worker.sh` と `tests/` の下だけで、`scripts/spawn-worker.sh` で変えるのは、worker の CLI を起こす関数 `exec_worker` の始めに足す1行（理由を書く行末のコメントを含む）だけ
    
    ## 今回やらないこと
    
    - `github-bot/` は変えません。
    - AC の読み手が挙げた場面（`codex` の名前、混雑のあとの再開、`--stdin` での起動、GitHub Actions の runner、製品に PDH を入れる・入れ替える場面、本物の CLI の shell tool）は AC に入れません。どれも同じ `exec_worker` を通り、CLI の名前や起動の形で `SHELLOPTS` の扱いは変わらないので、同じ1行で直ります。起票も known-limits への記入もしません（progress.md の `ac-read` の行）。
    
    ## 確かめられなかった前提
    
    - 実際の Claude Code・Codex・GitHub Actions の runner が `SHELLOPTS` を export して worker を起こすかは調べていません（AC の読み手の Bash には `SHELLOPTS` がありませんでした）。issue の頻度の欄のとおり、未観察です。
    - AC 3 の試験が直す前の版で落ちること、AC 4 の GitHub issue 213 のチケットの試験が直したあとの版で通ることは、実装のあとで確かめます。
    
    ## 選んでください
    
    - Q1=1 (推奨) この AC で合意する。足すのは1行で、`SHELLOPTS` が無いときの振る舞い、GitHub issue 213 で直した `monitor` の扱い、ほかの環境変数は変わりません（Brief の「AC に要る以上のコードを書かれる」を避け、依頼者の「コード量や副作用ないなら」に合う）。失うもの: 呼び出し側がわざと export した `nounset` も worker に渡らなくなります。
    - Q1=2 わざと export した `nounset` は worker に残す形にする。得るもの: 今の振る舞いはこの1点も変わりません。失うもの: 足すコードが数行になり（起動時の値を supervisor に渡す行が要る）、AC 2 と 5 を書き直して合意し直します。
    - Q1=3 直さない。チケットを取り下げ、GitHub issue 215 は開いたままにします。
    
    `Q1=1` のように番号で返してください。1 なら実装に進み、完了の承認を聞く所で止まります。2 なら AC を書き直してもう一度合意を聞きます。

## Q1 closed | human | 2026-12-14T00:05:18Z@371b176236151150244704794926b654c9956157 | PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かないようにする AC に合意してください
    Q1=1 を依頼者から受け取った（会話の Q950、監督が伝えた依頼者の答え。監督が選んだものではない）。依頼者には、変わる点（呼び出す人がわざと nounset を入れて SHELLOPTS を export した場合も worker に渡らなくなる）と、nounset を残す数行の直し方・直さない選択肢を、pros/cons 付きで示したうえで、依頼者が「1行で直す」を選んだ。この AC で合意とし、exec_worker の始めに set +u を1行足して進める。

## Q2 open | human | 2026-12-14T00:19:32Z#approval | PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かない直しを、候補版 73e945c8 で閉じてよいか決めてください
    PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かない直しを、候補版 73e945c8 で閉じてよいか決めてください
    
    ## このチケットで達成したこと
    
    - 対象: PDH で worker を起こす人（会話でも GitHub の bot でも）。`SHELLOPTS` を環境に export した shell から worker を起こす場合。
    - できるようになったこと: その shell から `scripts/spawn-worker.sh` で worker を起こしても、worker の CLI が中で起こす bash に `set -u` が付かず、定義していない変数を読むコマンドが落ちなくなりました。直す前は、macOS と Linux のどちらでも、その bash が `set -u` で動き、終了値127で落ちていました。
    - 変えたこと: `scripts/spawn-worker.sh` の `exec_worker`（worker の CLI を起こす関数）の始めに `set +u` を1行足しました（行末に理由のコメント）。全体試験の `tests/spawn-worker/test-spawn-worker-resume.sh` に、この問題がまた起きると落ちる場面を1つ足しました（12行）。`tickets/` の外の変更はこの2ファイルだけです。`github-bot/` は変えていません。
    - 変わらないこと: `SHELLOPTS` が無いときは worker の環境は何も変わりません。呼び出し側が export した `pipefail` などは今までどおり worker に渡り、GitHub issue 213 で直した `monitor` は今までどおり渡りません。worker に渡るほかの環境変数も変わりません。
    - 合意で示した変わる点（Q1=1 で依頼者が選んだもの）: 呼び出し側がわざと `nounset` を入れて export した場合も、worker には `nounset` が渡らなくなります。試験でそのとおりであることを確かめました。
    - 試験の開始条件: どの試験も、本物の `claude`・`codex` を PATH から外し、偽の CLI を `claude` の名前で起こしました。Linux は `pdh144-ubuntu-py:local` のコンテナ（`--network none`）です。
    
    ## AC ごとの確かめたこと（evidence.md）
    
    1. AC1（SHELLOPTS を置いた shell から起こした worker の bash に `u` が無く、未定義の変数を読んでも0で終わる）: チケットの試験を macOS と `--linux` で、版 7dcc57f9 で回しました。直す前の版（15de5d85）は `$-=huBc`・終了値127、この版は `$-=hBc`・終了値0。製品のファイルは候補版と同じです。
    2. AC2（worker の環境の違いは `SHELLOPTS` の `nounset` の1語だけ）: 同じ試験で、4つの環境の両版の環境を全部比べました。`SHELLOPTS` 無しは違いなし。ほかは `nounset` の1語だけが違い、`pipefail:monitor` は両版とも `pipefail` あり・`monitor` なし（版 7dcc57f9、両方の OS）。
    3. AC3（全体試験に場面が足され、直す前の版で落ちる）: 足した場面がこの版で通り、`spawn-worker.sh` だけを直す前の版に替えると `worker の SHELLOPTS に nounset がある` で落ちました（版 7dcc57f9。差分の読み手も別に同じ結果を確かめた）。全体試験 `bash scripts/test-all.sh` は版 4165cb29 で通りました。
    4. AC4（GitHub issue 213 のチケットの試験が通る）: macOS と `--linux` で、6組とも注入した失敗 5/5、見張りの行0、終了値0（版 7dcc57f9）。
    5. AC5（変えたのは `spawn-worker.sh` の1行と `tests/` だけ）: 初回合意の版 371b1762 からの差分で確かめました（版 7dcc57f9）。
    
    ## レビュー
    
    - 反例の読み手（review-1）: `ok`。チケットの試験が試していない入口（`--stdin` を付けた起動、claude の `--resume`、`codex exec review` が混雑で終わったあとの起動し直し）を macOS と Linux で試し、どれも直っていました。
    - 差分の読み手（review-2）: `ok`。指摘はありませんでした。
    - 読み手が AC の外で挙げたこと: この repo の中の写し `pdh/scripts/spawn-worker.sh` には、まだこの1行がありません。close のあとの写しの入れ替えで入ります（ほかのチケットと同じ手順）。起票はしていません。
    
    ## 起票した issue
    
    ありません。
    
    ## 未確認のこと
    
    - 本物の Claude Code・Codex・GitHub Actions の runner が `SHELLOPTS` を export して worker を起こすかは調べていません。issue の頻度の欄のとおり、まだ実際に起きたことは観察していません。
    - 本物の `claude`・`codex` では動かしていません（偽の CLI で確かめる AC です）。
    - macOS で Homebrew などの bash 5 を PATH の先頭に置いた場合は試していません（Linux のコンテナの bash 5.2 では確かめました）。
    
    ## 利用者が確かめる方法
    
    worktree で、本物の `claude`・`codex` を PATH から外して `bash tickets/261213-235513-worker-bash-keeps-caller-nounset-off/tests/test-ticket-local.sh`（Linux は `--linux` を付ける。Docker のイメージ `pdh144-ubuntu-py:local` が要る）を回します。各環境の行で `after` の `$-` に `u` が無く `rc=0` で、最後に終了値0なら成功です。
    
    ## 選んでください
    
    候補版は `73e945c8cc3171390a73ef16841e5073102b9f48` です。
    
    - Q2=1 この版で閉じてよい
    - Q2=2 差し戻す（理由を添えてください。理由に合うステップへ戻ります）
    
    `Q2=1` のように番号で返してください。1 なら、close の番を受けてから `./ticket.sh close` します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `73e945c8cc3171390a73ef16841e5073102b9f48`。初回合意の版 `371b176236151150244704794926b654c9956157`。
    - 全体試験を通した版（`suite-pass`）`4165cb298aff469884131f94e22a86e1bafc17f6`。その版から候補版までに変わったファイルは `tickets/261213-235513-worker-bash-keeps-caller-nounset-off/evidence.md`、`tickets/261213-235513-worker-bash-keeps-caller-nounset-off/suite-pass`、`tickets/261213-235513-worker-bash-keeps-caller-nounset-off/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-14T00:21:49Z@551a1ef0c73de4eb9c2014851ce8e616d7047a23 | PDH（GitHub issue 215）: SHELLOPTS を export した shell から worker を起こしても worker の中の bash に nounset が付かない直しを、候補版 73e945c8 で閉じてよいか決めてください
    Q2=1（会話の Q951。候補版 73e945c8 で閉じてよい）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。決まり: 監督の手順の「完了の承認の依頼が来たとき、監督が自分で確かめること」の7項目がすべて通った（main...73e945c8 の tickets の外は scripts/spawn-worker.sh の1行と tests/spawn-worker の12行だけ、merge-tree でぶつからない、初回合意 371b1762 から github-bot/ と docs/ の差分なし、監督の clone で claude・codex を外した PATH でチケットの試験が候補版で macOS・--linux とも rc=0（直したあとは $-=hBc rc=0、違いは SHELLOPTS の nounset の1語だけ）、371b1762 では rc=1、suite-pass 4165cb29 から候補版まで tickets の外は同じ、known-limits の追加なし、AC の文は閉じている）

