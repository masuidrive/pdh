---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "spawn-worker.sh が起こす全体試験と worker を、SIGINT と SIGQUIT を無視しない状態で始め、next の全体試験でもシグナルを試す製品の試験が手で回したときと同じ結果になるようにする（GitHub issue 181）"
created_at: "2026-12-08T21:09:04Z"
started_at: 2026-12-08T21:18:13Z # Do not modify manually
closed_at: 2026-12-08T22:29:27Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# spawn-worker.sh が起こす worker の SIGINT・SIGQUIT（GitHub #181）

[完了条件](scope.md)

## 解決したいこと（GitHub #181）

GitHub #181 は、依頼者が 12/09 に自分で起票した issue（作者は依頼者）。導入先の製品で `pdh.py next` の全体試験だけが毎回同じ試験で落ちたことから見つかった。依頼者は 12/08 の会話の Q373 で「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」と決めていて、監督はこの issue をそれに当てて始めた。直し方は依頼者は決めていない。

- issue の本文（依頼者が書いたもの）の起きること: `scripts/spawn-worker.sh` が起こす worker は、SIGINT と SIGQUIT を無視した状態で始まる。そのため、自分に SIGINT を送って終了を確かめる製品の試験は、`pdh.py next` が起こす全体試験でだけ毎回落ちる。同じ試験を手で回すと通るので、PM は負荷で落ちる不安定な試験と取り違えやすく、`next` の経路では `suite-pass` を書けない。
- issue の本文の「影響」: SIGINT・SIGQUIT の扱いを試す製品の試験（シグナルで止めたときの終了値・後片付けなど）が、`next` の全体試験でだけ落ちる。`next` の経路で `suite-pass` を書けず、PM は手で回す回避策を取ることになる。
- issue の本文の「直し方の候補」（依頼者が書いたもの）: worker の子を起こす直前に、SIGINT と SIGQUIT を既定の扱いに戻す。bash 自身では戻せないので、`exec` で引き継げる外の道具を使う（`python3 -c '… signal.SIG_DFL …; os.execvp(…)'`。PDH は python3 を前提にしているので macOS でも使える。coreutils の `env --default-signal` は macOS に無い）。戻したことは、worker の中でシグナルの扱いを見る試験か、SIGINT で止まる子を worker として起こして終了値を見る試験で確かめられる。

## 今のコードで分かったこと（main a9c96b0 の使い捨ての clone で確かめた）

- 非対話の bash が job control なしに `&` で起こした子は、SIGINT と SIGQUIT を無視した状態で始まり、`exec` した先にも引き継がれる。非対話のシェルは、起動時に無視されていたシグナルを `trap` で戻せない。
- `scripts/spawn-worker.sh` で `&` を使う所は2段ある。(1) 入口が supervisor を起こす所（483〜489 行）。`setsid` がある Linux では非対話の `&` なので、supervisor 自身が SIGINT・SIGQUIT を無視する。`setsid` が無い macOS は `set -m` の下で起こすので、supervisor は無視しない。(2) supervisor が worker の子を起こす所（初回の起動の 285・287 行、混雑時の起動し直しの 447 行と再開の 449〜452 行）。ここは job control なしの `&` なので、macOS でも Linux でも子は SIGINT・SIGQUIT を無視して始まる。issue の本文は (1) だけを挙げているが、macOS でも (2) で同じことが起きる。
- `scripts/pdh_worker.py` の `launch_suite`（495〜525 行）は、全体試験を `bash scripts/spawn-worker.sh <dir> -- ./scripts/test-all.sh`（または `bash … scripts/test-all.sh`）で起こす。実装の worker と読み手（477・518 行）も同じ spawn-worker.sh を通る。
- 製品の試験の側で見ると、自分に `kill -INT` を送る `sh -c 'kill -INT $$'` は、端末から打つと終了コード 130、今の `next` の全体試験の中では 0 になる（macOS の bash 3.2 と、Ubuntu 24.04 の docker の bash 5.2 で確かめた）。
- `tests/spawn-worker/test-spawn-worker-resume.sh` は、1〜13 行で自分の SIGINT・SIGHUP を既定に戻し、637〜668 行で「setsid 分岐は SIGINT の無視を継承する」として、待機中の INT の場面を `set -m` 分岐だけで試している（supervisor 自身の扱いを前提にした試験）。
- この repo の `pdh/scripts/spawn-worker.sh` は、製品として入れた写し（`scripts/` と同じ中身）で、close のあとの入れ替えの commit で変わる。

## この issue の範囲（監督から受けたもの）

- 直すのは上の起きることだけ。AC の起点は issue の「影響」の逆（`next` の全体試験でも、SIGINT・SIGQUIT を試す製品の試験が手で回したときと同じ結果になる）。AC に要る以上のコードを足さない（Brief の費用の行）。
- 変えるのは `scripts/spawn-worker.sh` と、`scripts/pdh_worker.py` と試験の見込み。その外を変えることになったら、合意の依頼の前に監督に知らせる。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。bot のファイルは spawn-worker.sh を直接呼ばないが、bot も `pdh.py next`（`github-bot/_pdh.md` 75 行）を通して spawn-worker.sh を使うので、この変更を受ける。
- 製品側の記録は非公開の repo にあるので読まず、その中身をこの repo に写さない。
- 並行しているほかの PM（GitHub #170、#172、#178・#179、#180）は scripts/spawn-worker.sh と scripts/pdh_worker.py を変えない見込み。承認の前の main とのぶつかりは PDH が知らせる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
- checklist の効き目を数える（12/09 の Q473=1）: 完了の承認の依頼を開く前に、`progress.md` に `- checklist で変えたこと（Q473）: ` で始まる1行を書く。
