## Q1 open | human | 2026-12-08T21:17:02Z#human-agreement | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    依頼者が 12/09 に起票した issue です。導入先の製品で、`pdh.py next` の全体試験だけが、自分に SIGINT を送って終了値 130 を期待する試験で毎回落ちました（手で回すと通ります）。
    
    今のコードで確かめたこと（main の使い捨ての clone で、macOS と Ubuntu 24.04 の docker で再現しました）:
    
    - `scripts/spawn-worker.sh` は、worker の子（全体試験、実装の worker、読み手）を、job control の無い非対話の bash から `&` で起こします。そう起こされた子は SIGINT と SIGQUIT を無視して始まり、その下の製品の試験まで引き継がれます。bash の `trap` では戻せません。
    - issue の本文は、入口が supervisor を `setsid … &` で起こす所（483 行。Linux だけ）を原因に挙げていますが、supervisor が子を起こす所（285・287 行、混雑のあとの 447・452 行）も同じ `&` です。そのため `setsid` の無い macOS でも同じことが起きます。
    - `next` の全体試験の中で製品の試験が `sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` を走らせると、今は macOS でも Linux でも `$?` が 0 になり、全体試験が落ちます。手で打つと 130 と 131 です。
    - 試しに直した版（子を起こす4か所で、SIGINT と SIGQUIT を既定の扱いに戻してから `exec` する `python3 -c` を通す版。issue の「直し方の候補」の1つ目）では、macOS でも Linux でも 130 と 131 になりました。全体試験も通りました。混雑のあとの再開と起動し直しでも既定の扱いになり、`tests/spawn-worker/test-spawn-worker-resume.sh` の79件も通りました。
    
    このチケットが終わると、PDH を入れた製品の人（会話で頼む人も、`pdh.py next` を回す GitHub の bot に任せる人も）は、製品にシグナルで止めたときの終了値や後片付けを確かめる試験があっても、`next` の全体試験で手で回したときと同じ結果を受け取ります。手で回す回避策を取らずに `suite-pass` まで進めます。落ちた原因を「負荷で落ちる不安定な試験」と取り違えることもなくなります。
    
    **依頼者がすでに決めた向き（写し）**
    
    - 会話の Q373 の答え（原文）:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。監督はこの issue をこれに当てて始めました。
    - issue 181 の本文（依頼者が書いたもの）の「影響」:「SIGINT・SIGQUIT の扱いを試す製品の試験（シグナルで止めたときの終了値・後片付けなど）が、`next` の全体試験でだけ落ちる」「`next` の経路で `suite-pass` を書けず、PM は手で回す回避策を取ることになる」。AC はこの逆を起点にしました。
    - issue 181 の本文の「直し方の候補」:「worker の子を起こす直前に、SIGINT と SIGQUIT を既定の扱いに戻す。bash 自身では戻せないので、`exec` で引き継げる外の道具を使う」（例として `python3 -c '… signal.SIG_DFL …; os.execvp(…)'` と、macOS に無い `env --default-signal`）。直し方を AC には書いていません。
    
    **完了条件（AC の全文）**
    
    - `pdh.py next` が起こす全体試験の `scripts/test-all.sh` は、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（`pdh.py next` を起こしたプロセスがそれらを無視していても同じ）。`setsid` がある Linux でも `setsid` が無い macOS でも、全体試験の中で製品の試験が `sh -c 'kill -INT $$'` を走らせるとシェルの `$?` は 130 に、`sh -c 'kill -QUIT $$'` を走らせると 131 になり、SIGINT・SIGQUIT を無視していないシェルから `./scripts/test-all.sh` を手で打ったときと同じ値になる（直す前の版では、どちらも 0）。
    - `scripts/spawn-worker.sh` が `--` のあとのコマンドとして起こすプロセスは、全体試験のほかの、実装の worker と読み手として起こす `codex`・`claude` でも、混雑のあとに再開する `codex exec` と起動し直す `codex exec review` でも、SIGINT と SIGQUIT を無視しない既定の扱いで始まる（spawn-worker.sh を起こしたプロセスがそれらを無視していても同じ。直す前の版では、どれも無視して始まる）。
    
    **PM が解釈して足したこと**
    
    - AC1 で、製品の試験から見える値として `sh -c` の `$?`（130・131）を書きました。Ubuntu の bash 5.2 は、既定の扱いでも `bash -c 'kill -QUIT $$'` で終わらず 0 を返すので、bash ではなく `sh` にしました。
    - AC2 に、全体試験のほかに spawn-worker.sh が起こすもの（実装の worker、読み手、混雑のあとの再開と起動し直し）を入れました。issue の件名が「spawn-worker.sh が起こす worker は」で、子を起こす4か所はどれも同じ作りなので、同じ直しが要ります。実装の worker が回す製品の試験も同じ形で落ちえます。
    - AC1・AC2 に「起こしたプロセスがそれらを無視していても同じ」を入れました。呼んだ側（CI や agent の shell tool など）が無視していても同じことが起き、直し方も呼んだ側を見分けないためです。
    - 会話を引き継がない読み手に AC を読ませ、AC1 を2か所直しました。
      - 既定の扱いで始まるのを `scripts/test-all.sh` に限りました（製品の試験が自分で `&` や `nohup` を使った子は、手で打っても無視して始まるため）。
      - 比べるのを `sh -c` の `$?` だけにし、「端末から打ったときと同じ」を「手で打ったときと同じ値」に狭めました（stdin と端末の違いは known-limits にすでにあります）。
    - 読み手のほかの指摘は AC に入れず、known-limits にも書かず、起票もしません。理由は `progress.md` の `ac-read` の行にあります。
      - macOS で supervisor に SIGINT を送ると、今は子が走り続け、直すと止まります。supervisor は受けたシグナルを子へ送るように書かれているので、意図どおりになるだけで、今できていることは落ちません。
      - 呼んだ側の端末で ^C を押しても worker が止まらないことは、直すと「別の session・process group に出すこと」だけで守られます。このチケットの変更で壊していないかを確かめる場面として、試験の計画に入れます。試しの版で、呼んだ側の group に SIGINT と SIGQUIT を送っても worker が止まらないことは、macOS と Linux で確かめてあります。
    
    **今回やらないこと**
    
    - supervisor 自身のシグナルの扱い。Linux では supervisor 自身が SIGINT を無視していて、178 行の INT の trap は効きません。ただ、PDH に supervisor へ SIGINT を送る呼び出し元は無く、issue の起きることにも関わりません。
    - この repo の `pdh/scripts/spawn-worker.sh`（製品として入れた写し）。close のあとの入れ替えの commit で変わります。
    - 変えるのは `scripts/spawn-worker.sh` と試験の見込みです。DB の構造や、spawn-worker.sh の引数・出力・終了コードは変えません。`github-bot/` も変えません（bot も `pdh.py next` を通してこの直しを受けます）。
    
    **確かめられなかった前提**: 本物の `codex`・`claude` は起こしていません。AC が約束するのは spawn-worker.sh が起こすプロセスまでで、`codex`・`claude` がその下で起こす子のシグナルの扱いは確かめていません。GitHub Actions の runner の実物でも回していません（push しないため）。Linux は Ubuntu 24.04 の docker で確かめました。
    
    **Brief の変更**: ありません。
    
    **依頼と返し方**
    
    1. (推奨) この AC で進める。製品にシグナルを試す試験があっても、`next` の全体試験が手で回したときと同じ結果になり、回避策なしで `suite-pass` まで進めます。落ちた原因を負荷や不安定さと取り違えて時間をかけることもなくなります（Brief の「AC に要る以上の時間をかけられる」を避けます）。
    2. そのほか、直してほしいところを書く（自由記述）。
    
    `Q1=1` のように返してください。1 なら合意を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を直して、新しい番号で聞き直します。

## Q1 closed | human | 2026-12-08T21:18:01Z@a63cf8937a2837287557d85400c93792a09a8225 | PDH GitHub issue 181（spawn-worker.sh が起こす worker が SIGINT・SIGQUIT を無視して始まり、シグナルを試す製品の試験が next の全体試験でだけ落ちる）: 完了条件（AC）に合意してください。
    Q600=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) AC1 は issue 181 の『影響』の逆（next の全体試験でも、SIGINT・SIGQUIT を試す製品の試験が手で回したときと同じ結果になる）を、そのまま確かめられる形にしたもの。(2) AC2 は、依頼者が issue に書いた直し方『worker の子を起こす直前に、SIGINT と SIGQUIT を既定の扱いに戻す』の範囲で、子を起こす4か所すべてに当てたもの。(3) 依頼者が Q373 で『ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して』と決めている。(4) Brief の差分は無い（チケットの起票は Brief を変えた ee615ba のあと）。(5) 監督が確かめた: scope.md の2つの AC が依頼の文と同じ、ac-check 2行と ac-read 1行がある、main の check-links が通る。

