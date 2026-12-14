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

