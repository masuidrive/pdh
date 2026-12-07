# PDH — Product Delivery Hierarchy

PDHは、coding agentが製品の利用場面を実装し、利用者と同じ入口で結果を確かめ、人がチケットを閉じてよいか判断するためのスキルと検収ツールです。

[導入・pdh-updateの手順](INSTALL.md) · [スキル本文](skills/pdh/SKILL.md) · [チケット操作](USAGE.md) · [PDH 原則](PRINCIPLES.md)

## チケットで何をするか

Product Brief と利用者に約束する完了条件を合意した版に残します。実装者は変更に合った方法を選び、試した操作・期待する結果・実際に観察した結果を記録します。通常の製品試験と、今回のチケットで必要な計測や実機確認を使えます。[実装とテストの指示](skills/pdh/references/implementation.md)・[手法の選び方](skills/pdh/references/methods.md)

提出前には、実装時の会話を引き継がない読み手が試験が通っても完了条件を満たさない場面を1つ選び、PM が利用者と同じ入口から確かめます。そのあと、別の読み手が差分全体を完了条件に照らして読みます。製品の通常試験、各条件と試験の対応、対象コミットを `ready` で照合します。最後に人がその版を承認して `ticket.sh close` を実行します。

## ディレクトリ構成

| ディレクトリ | 何があるか |
| --- | --- |
| [skills/](skills/) | 開発を進める `pdh`、導入済みの PDH を更新する `pdh-update`、バグを起票する `pdh-file-issue` の指示書。 |
| [integration/](integration/) | 導入先のプロジェクト直下に置くファイルの原本。チケットの設定（`.ticket-config.yaml`）と、PDH のテストを通した上流の `ticket.sh` の写し（改変しない。写した commit は `ticket.sh.upstream`）。 |
| [scripts/](scripts/README.md) | 製品のテストを実行し、結果をチケットに記録して、完了条件を満たしたか確認するスクリプト。CI や coding-bot での起こし方は[人のいない環境で動かす](scripts/README.md#人のいない環境で動かすcicoding-bot)。 |
| [checks/](checks/) | チケット名やチェックリスト、完了条件とテスト結果の対応など、各チケットに共通する検査。 |
| [claude/](claude/INSTALL.md) | Claude Code を使う人向けの導入・更新手順への案内。 |
| [codex/](codex/INSTALL.md) | Codex CLI を使う人向けの導入・更新手順への案内。 |
| [github-bot/](github-bot/INSTALL.md) | GitHub Issue のコメントからエージェントを動かす、任意の coding-bot の実装と運用手順。bot も `pdh` スキルに従い、人の合意と承認が要る所では Issue で聞いて止まる。 |
| [tests/](tests/) | PDH 自体の導入・更新、チケットの検収、coding-bot の動作を確かめるテスト。 |
| [tools/](tools/) | PDH の開発に使うコマンド。全テストの実行や文書のリンク切れの確認に使います。 |
| [.github/](.github/) | このリポジトリへの push とプルリクエストで PDH のテストを実行する GitHub Actions の設定。 |

## エンジンと配布ファイル

- このリポジトリの指定コミットを、導入先の `pdh/` に通常の Git ファイルとして配置します。導入先を clone すると、同じ版の PDH も揃います。Claude Code・Codex CLIから同じ `pdh` を使えます。進行役（PM）はどちらでもよく、実装の worker は既定で PM と別のエンジンで起こします（[役割ごとの割り当て](scripts/README.md#worker-を起こす)）。
- `install.py` と `migration.py` は新規導入・更新に使います。製品のルートに置く `.ticket-config.yaml` と `ticket.sh` の原本は `integration/` にあり、両エンジンのスキルは `skills/` を参照します。実行にはGit、Bash、Python 3.11以降が必要です。

旧チケット用のスキル・テンプレート・評価資料は [stage 版の最終コミット](https://github.com/masuidrive/pdh/tree/5bd6cf936e4f69bc8dd18fc443d7074ee3f7dd41) にあります。進行中の旧チケットは、更新前のプロジェクトの worktree で扱ってください。
