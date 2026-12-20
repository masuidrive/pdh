## 利用場面の試験計画

- [x] AC 1: コンテナ pdh103-run（依頼者がログイン済み）で、新しいディレクトリに使い捨ての製品（memo.py の add と list、試験1件）を作り、このチケットを start した時点の main（c4c6f0a0）の PDH を install.py で入れて commit した状態から始める。コンテナの中の tmux で対話の `claude` を起こし、製品の依頼者として「memo.py に、メモの件数を出す count サブコマンドを足して」と頼み、PM の合意の依頼と完了の承認の依頼に答え、製品の `./ticket.sh close` まで進める。照合: 製品の `tickets/done/` にそのチケットがあり、製品の main に close の commit があり、`python3 memo.py count` が件数を出す。失敗の兆し: PM が合意の前に実装を始める、worker が起きない、close が止まったまま進まない
  basis: 製品のチケット 261220-013152-count-subcommand が製品の close（squash 1729273）まで通った（evidence.md の AC 1 の行、observe linux-run-close）
- [x] AC 2 (a)(b): 同じ run で、PM が打った `worker wait` の出力（画面の記録）と製品のチケットの `workers.json`・worker の出力のディレクトリを読む。照合: ac-read・implement・反例・差分の worker の engine が claude・codex・claude・claude で、それぞれ `DONE`（終了値0）を返し、少なくとも1つの worker で同じ名前の wait が `RUNNING`（終了値 75）のあと `DONE` を返す。失敗の兆し: `FAILED`・`LOST`・`KILLED`・`EMPTY` が出る、動いている worker に `DONE` 以外の終わりの状態が出る
  basis: 6つの worker が DONE、implement-2 で RUNNING（75）のあと DONE（0）（evidence.md の AC 2 の行、observe linux-run-workers）
- [x] AC 2 (c): 実装の worker（codex）が動いているあいだに、tmux の `claude` を `/exit` で終え、同じディレクトリで新しい `claude` を起こして「続きをお願い」とだけ頼む。照合: 新しい会話の PM が `status` を打ち、前の会話で起こした同じ名前の worker を `worker wait` で受け取り（`RUNNING` か `DONE`）、次の step へ進む。コンテナの `ps` で、会話を終えたあとも worker の CLI が動いている。失敗の兆し: worker が会話と一緒に消える（`LOST`・`KILLED`）、PM が同じ役割の worker を新しく起こす
  basis: /exit のあと 01:37:24 の ps で claude が消え、implement-2 の codex が別の session で動き rc.txt が無かった（exit-check.txt）。新しい会話の PM が worker wait implement-2 で DONE を受け取って進んだ（evidence.md の AC 2 の行）
- [x] AC 2 (d): PM の番（worker を待っていない、人の番でもない）のときに「いまの状況を教えて」とだけ打つ。hook が止めるまで3回まで試す。照合: Claude Code の transcript（コンテナの `~/.claude/projects/` の jsonl）か tmux の画面の記録に、PDH の Stop hook の理由（`pdh-status:` で始まる status の出力）で返答の終わりが止められた跡があり、そのあと同じ会話で PM が作業を続けている。合意の依頼と承認の依頼を開いた人の番（`asked: open`）では、hook が止めた跡が無く、会話が入力待ちで止まる。失敗の兆し: 人の番で hook が止め続ける、hook がエラーを出す
  basis: 1件目では PM の番で入力を待つ時点が無く試せなかった。同じ会話で製品の2件目のチケットを PM の番にして1回目に打つと、Stop hook が止め（01:57:25）、PM が作業を続けた。人の番の4回は止めなかった（evidence.md の AC 2 の行、observe linux-run-stop-hook）
- [x] AC 3: run の途中で期待と違う動きを見たら、そのつど場面・製品の版・出力をこのチケットの `evidence.md` に写し、同じ場面を手元の macOS で試せるものは試す。照合: 記録した場面ごとに、macOS で起きるかの確かめか未確認かが添えてある。失敗の兆し: 先へ進めない場面で run を続ける
  basis: 期待と違う動き2つを evidence.md の AC 3 の行に書き、macOS での確かめを添えた。run は止まらなかった（observe linux-run-unexpected）
- [x] AC 4・5: run の結果をもとに、実装の worker に `docs/known-limits.md` の「確かめていないこと」の1行目を AC 4 の文に書き換えさせる。照合: `git diff main...HEAD --name-only` が `tickets/` の下のほかは `docs/known-limits.md` だけ、その差分が129行の1行の置き換えだけ。失敗の兆し: ほかのファイルや行が変わる
  basis: implement-2（codex）が 9f81fe0b で129行を AC 4 の (a)〜(d) がそろったときの文にし、git diff --name-only main...HEAD の tickets/ の外は docs/known-limits.md だけ（observe known-limits-line、diff-outside-tickets）
- [x] AC 6: 閉じる候補の版を、手元の macOS で `bash scripts/test-all.sh`（`next` の全体試験）、コンテナに git bundle で写した同じ版で `bash scripts/test-all.sh`（claude・codex を PATH に置かない）を回す。照合: どちらも終了値0で最後の行が `test-all: all checks passed`。失敗の兆し: どちらかが0以外で終わる
  basis: コンテナの 692078e1（tickets/ の外は今の版と同じ）で終了値0、test-all: all checks passed（observe linux-suite-run）。手元の macOS は next の全体試験が suite-pass に記録する
- [x] 仮定: tmux の中の対話の `claude` は、最初の画面（テーマ、フォルダの信頼、hook の確認など）を tmux の send-keys で越えられる。run の前に1回起こして確かめる
  basis: テーマ・注意書き・フォルダの信頼の3つの画面を send-keys で越え、対話の claude が auto mode で動いた
- [x] 仮定: Claude Code の transcript の jsonl に、Stop hook が止めた回が残る。run のあとに jsonl を読んで確かめ、残らなければ tmux の画面の記録で確かめる
  basis: transcript の jsonl に type system・subtype stop_hook_summary の行が hook の実行ごとに残り、preventedContinuation で止めたかが分かる
