# テストと検収のスクリプト

普段のチケット操作にはプロジェクト直下の `./ticket.sh` を使います。このリポジトリの `scripts/` には、製品のテストやチケットを閉じる前の確認に使うファイルがあります。導入すると `pdh/scripts/` に入ります。製品全体のテストはプロジェクト側の `scripts/test-all.sh` に置きます。

## テストを実行して結果を残す

| やりたいこと | 使うファイル |
| --- | --- |
| 製品全体をテストする | [pdh.py](pdh.py) の `test` が製品の `scripts/test-all.sh` を実行します。成功すると、テストが通ったコミットをチケットの `suite-pass` に記録します。 |
| 今回のチケットだけをテストする | [test-ticket-local.sh](test-ticket-local.sh) を引数なしで実行すると、作業中のチケットの `tests/test-ticket-local.sh` が動きます。 |
| 完了条件ごとに何を確かめたかを記録する | [pdh_coverage.py](pdh_coverage.py) の `collect` はテストを実行して JUnit 形式の結果を集め、`observe` は手動で確かめた結果を記録します。`bind` はそれぞれの結果を `tests/coverage.tsv` の該当する条件に結び付け、`verify` はその対応とテストした版を確かめます。 |

## 今のステップと誰の番かを調べる

`python3 pdh/scripts/pdh.py status` は、作業中のチケット（`current-ticket` の指す先）の記録を流れ図の順に調べ、最初に欠けている記録と、そのステップ、誰の番かを表示します。`--ticket-dir <DIR>` でチケットを指定できます。パスはリポジトリ直下からの相対か絶対で書きます。読むだけで、ファイルも状態も書きません。判定は [pdh_status.py](pdh_status.py) にあり、条件は `pdh.py` の `test`・`ready` と同じ関数で調べます。

出力の1行目は次の形です。hook などはこの行と終了コードを読みます。

```text
pdh-status: ticket=<名前|none> step=<PDH-…|none> waiting=<agent|human|worker|none>
```

2行目以降は `missing: 欠けている記録`、`next: 次に実行するコマンドか人に求めること`、`note: 記録が示さないこと` です。

| 終了コード | 意味 |
| --- | --- |
| 0 | agent の番 |
| 10 | 人間の番。初回合意の人の返事が無い、再確認でも検収が保留、完了の承認の記録が無い、のどれか |
| 11 | worker の終了待ち。予約した値で、今は返しません |
| 12 | 作業中のチケットが無い |
| 2 | 実行できなかった。1行目の末尾に `error=<理由>` が付き、2行目が `detail: …` になります。理由は `bad-ticket-dir`（指定したディレクトリが無いかリポジトリの外）、`busy`（`test` か `ready` が実行中）、`git`（git が失敗した）、`internal`（そのほか） |

調べる記録は順に次のとおりです。commit 済みの記録だけを数えます。

| 調べる記録 | 欠けているときのステップ | 誰の番か |
| --- | --- | --- |
| `scope.md` に AC の行がある | `PDH-agree-scope` | agent |
| 合意した版（合意の記録が無ければ今の版）の `progress.md` に、AC ごとの `AC確認` と `AC通読` がある。Brief と scope が合意か再合意の版と同じ | `PDH-agree-scope` | agent |
| `progress.md` に `- 初回合意 \| 完全SHA \| 人の明示回答` が1行ある | `PDH-agree-scope` | 行が無いか回答の欄が空なら人間。行の形が違えば agent |
| `checklist.md` に `- [ ]`・`- [x]`・`- [-]` の行がある | `PDH-plan-tests` | agent |
| 初回合意の commit から、チケットと説明の文書を除いた差分がある | `PDH-implement-change` | agent |
| `evidence.md` の `## 差分レビュー` の行が今の版を覆い、判定が `問題なし` か `許容` | `PDH-review-change` | agent |
| `evidence.md` に AC ごとの行があり今の版を覆う。`verify-checklist.sh` と `verify-coverage.sh` が通る | `PDH-verify-behavior` | agent |
| `evidence.md` の `## 反例確認` の行が今の版を覆い、判定が `問題なし` か `許容` | `PDH-review-counterexample` | agent |
| `suite-pass` が今の版を覆い、`pdh.py ready` が通る | `PDH-check-readiness` | agent。`decision.json` の最後が再確認での `hold` で、`独立検収再開` の記録が無ければ人間 |
| `progress.md` に `- 完了承認 \| 対象の版の完全SHA \| 人の返事` があり、SHA なら今の版を覆う | `PDH-close-ticket` | 人間 |

全部あれば `step=PDH-close-ticket waiting=agent` で、次の一手は `./ticket.sh close` です。

`status` が言うのは「この記録がある・無い」「記録がこの commit を指している」までです。次のことは分かりません。

- ステップが済んだかどうか。人の返事の欄を書くのは agent なので、記録は人が承認した証明になりません。
- 会話の中で開いている依頼（`<request>`）と、記録に書かれなかった頼まれごと。費用や実機の確認で人を待っていても `waiting=agent` と出ます。
- 作業の順序。差分レビューの前に証拠を書いたことは見つけません。
- `./ticket.sh start` の前のチケット。`current-ticket` が無いので、`--ticket-dir` で指定します。

## 検収してチケットを閉じる

`bash pdh/scripts/pdh-ticket-ready.sh decision` を実行すると、実装時の会話を引き継がずに判定するための資料を確認できます。人が対象の版を承認して `./ticket.sh close` を実行すると、PDH はチケットを閉じる前にその版の記録を確認します。[コマンドの使い方](../USAGE.md)

| PDH が呼ぶファイル | 役割 |
| --- | --- |
| [pdh-ticket-ready.sh](pdh-ticket-ready.sh) | `decision` のときは人が直接実行し、`close` のときは `ticket.sh` が `pre_close_command` として呼びます。対象のチケットと、最初に完了条件に合意したコミットの SHA を調べて `pdh.py` に渡します。 |
| [pdh.py](pdh.py) | `decision` は下の `pdh_decision.py` を呼びます。`ready` は合意した条件、テスト結果、手動で確かめた記録、必要な判定が提出する版に対応しているかを確認します。 |
| [pdh_decision.py](pdh_decision.py) | 合意した条件、コードの変更内容、テストや観察の記録をまとめます。検収を依頼すると、返ってきた判定を `decision.json` に保存します。`ready` のときは保存済みの判定を照合します。 |

[pdh_judge_api.py](pdh_judge_api.py) は検収を OpenAI Responses API に依頼します。判定の指示と回答形式もここにあります。

## 命名規則・設定・旧版との互換性

| ファイル | 用途 |
| --- | --- |
| [check_ticket_name.py](check_ticket_name.py) | [ticket-name.sh](../checks/ticket-name.sh) が呼び出します。チケットのパスと、名前に含まれる作成日時・短い名前（slug）が命名規則に合っているかを調べます。 |
| [pdh-prose.txt](pdh-prose.txt) | `pdh.py` が読む設定です。ここに載っている文書だけを変更した場合は、同じ製品版のテスト結果を使えます。現在の対象は `docs/known-limits.md` です。 |
| [pdh-stop-hook.py](pdh-stop-hook.py) | Claude Code と Codex CLI の Stop hook です。agent が返答を終えるときに `pdh.py status` を呼び、次が agent の番か worker の終了待ちなら終了を止めます。登録と外し方は [INSTALL.md](../INSTALL.md#stop-hook) にあります。 |
| [pdh-session-context.sh](pdh-session-context.sh) | 旧版から更新したプロジェクトの SessionStart フックが呼ぶ入口です。いまは何もしません。 |
