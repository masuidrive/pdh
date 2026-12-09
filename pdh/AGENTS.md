作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。

# PDH の管理範囲

製品の `pdh/` にこのファイルがある場合、このディレクトリは配布元の指定コミットのコピーです。製品固有のルール、テスト、チケットは製品側に置いてください。ここだけで編集すると次の更新で競合することがあります。恒久的な修正は [配布元](https://github.com/masuidrive/pdh) に反映し、製品のルートで `/pdh-update` を実行するか、エージェントに「pdh-update」と依頼してください。

## 配布元で開発するとき

- 製品の目的は [Product Brief](product-brief.md)、導入・移行は [INSTALL.md](INSTALL.md)、チケット操作は [USAGE.md](USAGE.md) を参照する。
- PDH 自身に残っている制約と、まだ確かめていないことは [docs/known-limits.md](docs/known-limits.md) にある。PDH を直す前に読み、制約を直したら該当する行を消す。新しく制約を受け入れたら、同じ形で1行足す。
- 実装とテストの指示は [実装者用プロンプト](skills/pdh/references/implementation.md) と [手法の選び方](skills/pdh/references/methods.md) にある。`scripts/` と `checks/` がチケットの検収を実行する。
- 配布元で `bash scripts/test-all.sh` を実行する。導入・更新は使い捨ての製品リポジトリでも試し、製品固有の設定・試験が保たれ、二度目の更新予定が空になることを確かめる。
- 名前の付いたステップと、その順序と差し戻しを示す流れ図は、PDH に必須の仕組みとして残す。手順を短くするときに、ステップの数と分け方は変えてよい。ただし `skills/pdh/SKILL.md` から次の 3 つを消さない。
  - 流れ図と、各ステップの名前・目的・成果物・次へ進む条件。
  - 実装の前に、AC が前提にしている画面・API・データ・外部仕様を実物で確かめてから、人の合意を得る工程。stage 版の `PDH-ticket-review` と `PDH-ticket-human-review` にあたり、いまは `PDH-agree-scope` の中にある。確かめた記録は `progress.md` の `ac-check` の行で、合意した版に AC ごとの行があるかを `scripts/pdh.py` が数える。この記録と検査も消さない。
  - 会話を引き継がない読み手が入る 2 か所。合意の前に AC を読む読み手（`progress.md` の `ac-read` の行）と、実装の後に差分全体を読む読み手（`PDH-review-change`、`evidence.md` の `## diff-review`）。どちらも `scripts/pdh.py` が記録を数える。
- 規則を足す・強める前に、その規則が無いと失敗する場面を1つ再現できるか確かめる。きっかけ（日付、起きたこと、件数）と、確かめた結果か測っていない旨を commit message に書く。人が従う文より、`checks/` や `ready` が数える形を先に検討する。
- PDH の記録と検査が成り立つのに要る確かめは PDH のコードで持ち、製品のファイル（`scripts/test-all.sh`、`.ticket-config.yaml` など）や製品の人に頼らない。製品に書かせるのは製品にしか書けないもの（製品の試験の中身など）だけにする。
- LLM が動く所（PM、worker、読み手）を直すとき、走らせた1回の結果（ベンチを含む）は起きうる失敗の例として使い、決める理由にも先送りの理由にもしない。
- 差し戻し・読み直し・やり直しの輪（レビューのループ）には、回数の上限と、上限に達したときの出口を必ず設ける。出口は、人に聞くか、残る問題を known-limits（PDH 自身は `docs/known-limits.md`、製品は製品の known-limits）に書いて先へ進むかのどちらか。指摘がゼロになるまで回す輪は終わらない。上限は人が従う文ではなく、`scripts/` が数える形で持つ。
- プログラムが読み取って判断する印（worker の結果の1行目、記録の見出し・欄の名前・判定の値など）は、英語の短い ASCII のラベルにする（例: 実装の worker の結果の1行目の `stop:`）。人が読む説明は日本語のままでよい。
- `ticket.sh` は[上流](https://github.com/masuidrive/ticket.sh)のものを改変せずに使う。このリポジトリには、上流の指定した commit の写しを `integration/ticket.sh` に置き、その commit と写しの sha256 を `integration/ticket.sh.upstream` に記録する。上流は標準の Unix コマンドだけに依存し、PDH も Python も知らない。PDH の都合で `ticket.sh` を変えたくなったら、設定（`.ticket-config.yaml`）と `pdh/scripts/`・`pdh/checks/` で実現する。PDH が頼っている上流の機能は、`ticket_files`（起票時に `scope.md`・`tests/coverage.tsv`・`checklist.md` を作る）、`pre_close_command`（feature ブランチ上の `close` で `pdh-ticket-ready.sh` を呼び、`TICKET_NAME`・`TICKET_DIR`・`TICKET_FILE` を渡す）、`post_start_command`（worktree を新設した `start` が、その worktree で `pdh.py status` を呼ぶ。失敗しても `start` は続く）、`current-ticket` のリンク、`worktree_mode`、`reopen`。ベースブランチ上の `close` は `pre_close_command` を実行しない。
- テストはこの写しで動き、インストーラー（`pdh-update` も同じ）も同じ写しを製品に置く。テストもインストーラーも上流から取得しない。別の `ticket.sh` で試すときは `PDH_TICKET_SH` にそのパスを渡す（`tools/ticket-sh.sh` とインストーラーが読む）。上流の `ticket.sh` 自体のテストは上流のリポジトリ（`test/run-all.sh`）にあり、ここでは PDH との組み合わせだけを `tests/gate/test_pdh_ticket.py` と `tests/test_install_minimal.py` で確かめる。
- 写しを取り替えるときは `bash tools/update-ticket-sh.sh [commit]`（既定は上流の `main`）を実行する。このスクリプトは写しと記録を書き換えるだけで、commit はしない。`bash scripts/test-all.sh` が通ってから、写しと記録を1つの commit にし、上流の commit を commit message に書く。写しは手で直さない。`tests/test_bundled_ticket_sh.py` が写しを記録の sha256 と照合する。
- [GitHub coding-bot](github-bot/INSTALL.md) は PDH の進め方を持たず、`skills/pdh/SKILL.md` と `USAGE.md` に従う。進め方を変えるときはこの 2 つを直し、`github-bot/_pdh.md` には Actions で動くときに変わる点だけを書く。bot を変更したら `bash tools/check-github-bot.sh` を通し、導入済みプロジェクトで、完了条件の合意・完了の承認で止まることも確認する。
