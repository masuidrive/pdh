# テストと検収のスクリプト

普段のチケット操作にはプロジェクト直下の `./ticket.sh` を使います。このリポジトリの `scripts/` には、製品のテストやチケットを閉じる前の確認に使うファイルがあります。導入すると `pdh/scripts/` に入ります。製品全体のテストはプロジェクト側の `scripts/test-all.sh` に置きます。

## テストを実行して結果を残す

| やりたいこと | 使うファイル |
| --- | --- |
| 製品全体をテストする | [pdh.py](pdh.py) の `test` が製品の `scripts/test-all.sh` を実行します。成功すると、テストが通ったコミットをチケットの `suite-pass` に記録します。 |
| 今回のチケットだけをテストする | [test-ticket-local.sh](test-ticket-local.sh) を引数なしで実行すると、作業中のチケットの `tests/test-ticket-local.sh` が動きます。 |
| 完了条件ごとに何を確かめたかを記録する | [pdh_coverage.py](pdh_coverage.py) の `collect` はテストを実行して JUnit 形式の結果を集め、`observe` は手動で確かめた結果を記録します。`bind` はそれぞれの結果を `tests/coverage.tsv` の該当する条件に結び付け、`verify` はその対応とテストした版を確かめます。 |

## 検収してチケットを閉じる

`bash pdh/scripts/pdh-ticket-ready.sh decision` を実行すると、実装時の会話を引き継がずに判定するための資料を確認できます。人が対象の版を承認して `./ticket.sh close` を実行すると、PDH はチケットを閉じる前にその版の記録を確認します。[コマンドの使い方](../USAGE.md)

| PDH が呼ぶファイル | 役割 |
| --- | --- |
| [pdh-ticket-ready.sh](pdh-ticket-ready.sh) | `decision` のときは人が直接実行し、`close` のときは `ticket.sh` が `pre_close_command` として呼びます。対象のチケットと、最初に完了条件に合意したコミットの SHA を調べて `pdh.py` に渡します。 |
| [pdh.py](pdh.py) | `decision` は下の `pdh_decision.py` を呼びます。`ready` は合意した条件、テスト結果、手動で確かめた記録、必要な判定が提出する版に対応しているかを確認します。 |
| [pdh_decision.py](pdh_decision.py) | 合意した条件、コードの変更内容、テストや観察の記録をまとめます。検収を依頼すると、返ってきた判定を `decision.json` に保存します。`ready` のときは保存済みの判定を照合します。 |

[pdh_judge_api.py](pdh_judge_api.py) は検収を OpenAI Responses API に依頼します。判定の指示と回答形式もここにあります。

## worker を起こす

PM は役割と依頼ファイルだけを渡します。どの engine で動かすか、prompt の渡し方、結果の受け取り先は [pdh_worker.py](pdh_worker.py) が決めます。`pdh.py worker` がその入口です。

```bash
python3 pdh/scripts/pdh.py worker start <役割> <依頼ファイル> [--name <名前>] [--pm-engine claude|codex] [--dry-run]
python3 pdh/scripts/pdh.py worker wait <名前> [--seconds 150] [--lines 8]
```

`start` は worker を切り離して起こし、すぐに返ります。`wait` は終わるまで最大 `--seconds` 秒待ち、1行目に状態を、続けて worker の出力の最後の数行を返します。`RUNNING` と `RESUMING` は失敗ではなく、同じコマンドを呼び直す合図です。1回の待ち時間を長くすると、PM のシェルの制限時間に近づきます。

| 役割 | 使う場面 | 既定の engine | 既定の effort |
| --- | --- | --- | --- |
| `implement` | 実装と試験 | PM と別 | `medium` |
| `review` | 差分や反例を読む読み手 | PM と同じ | `xhigh` |
| `ac-read` | 合意の前に AC を読む読み手 | PM と同じ | `high` |
| `alternatives` | 別の進め方を返す読み手 | PM と別 | `medium` |

model は既定では指定せず、それぞれの CLI の既定を使います。どちらの CLI も sandbox と承認を外して起こします。

| `wait` の1行目 | 意味 | 終了コード |
| --- | --- | --- |
| `DONE` | CLI が 0 で終わり、結果が空でない | 0 |
| `FAILED` | CLI が 0 以外で終わった | 1 |
| `KILLED` | signal で止められた。送り主の親子関係は `diag.txt` にある | 3 |
| `EMPTY` | CLI は 0 で終わったが、結果が空 | 4 |
| `LOST` | 終了コードを残さずに worker が消えた | 5 |
| `RUNNING` | 実行中 | 75 |
| `RESUMING` | Codex がモデルの混雑で止まり、同じ会話で再開している | 75 |

依頼を実行できなかったときは標準エラーに理由を出し、依頼ファイルや記録が無ければ 66、CLI が無ければ 69、設定か PM の engine が決まらなければ 78 で終わります。

### 役割ごとの割り当てを変える

製品のリポジトリ直下に `.pdh-config.json` を置いて commit します。書いたキーだけが既定を上書きします。PDH の更新はこのファイルを変更しません。

```json
{
  "pm_engine": "claude",
  "workers": {
    "implement": {"engine": "codex", "model": "<model 名>", "effort": "high"},
    "review": {"effort": "high"}
  }
}
```

`engine` は `claude`・`codex`・`pm`（PM と同じ）・`other`（PM と別）のどれかです。PM の engine は、`--pm-engine`、環境変数 `PDH_PM_ENGINE`、`.pdh-config.json` の `pm_engine`、CLI が自分の実行するコマンドに渡す環境変数（Claude Code は `CLAUDECODE`、Codex は `CODEX_THREAD_ID`）の順に調べ、最初に見つかったものを使います。最後の方法で印が両方あるか両方無いときは、理由を出して止まります。`engine` を `claude` か `codex` に固定した役割は、PM の engine が分からなくても起こせます。

### 記録と出力の場所

| 状況 | 記録 | worker の出力 |
| --- | --- | --- |
| 作業中のチケットがある | `tickets/<名前>/workers.json` | `tickets/<名前>/tmp/workers/<worker の名前>/` |
| チケットが無い | `.git/pdh-workers/workers.json` | `.git/pdh-workers/<worker の名前>/` |

`workers.json` には worker ごとに、名前、役割、engine、model、effort、PM の engine、起こした時点の commit、依頼ファイルのパスと SHA-256、開始と終了の時刻、終了コード、最後に見た状態、出力の場所、PDH の版が入ります。終了コードと終了時刻は、終わったあとの `wait` が書き込みます。チケットの `workers.json` はほかの記録と一緒に commit します。`pdh.py test` と `ready` は、このファイルの変更を製品の変更として扱いません。出力のディレクトリには、渡した prompt（`prompt.md`）、結果（`result.md`）、標準出力と標準エラー、終了コード（`rc.txt`）が残ります。チケットの `tmp/` が Git の無視対象でないときは、出力を `.git/pdh-workers/` に置きます。

切り離し、区切って待つ処理、Codex の混雑時の再開は [spawn-worker.sh](spawn-worker.sh) が行います。再開の上限と待ち秒数は環境変数 `PDH_CODEX_RESUME_MAX`（既定 4）と `PDH_CODEX_RESUME_DELAY_SECONDS`（既定 60、以後は倍）で変えられます。

## 命名規則・設定・旧版との互換性

| ファイル | 用途 |
| --- | --- |
| [check_ticket_name.py](check_ticket_name.py) | [ticket-name.sh](../checks/ticket-name.sh) が呼び出します。チケットのパスと、名前に含まれる作成日時・短い名前（slug）が命名規則に合っているかを調べます。 |
| [pdh-prose.txt](pdh-prose.txt) | `pdh.py` が読む設定です。ここに載っている文書だけを変更した場合は、同じ製品版のテスト結果を使えます。現在の対象は `docs/known-limits.md` です。 |
| [pdh-session-context.sh](pdh-session-context.sh) | 旧版から更新したプロジェクトの SessionStart フックが呼ぶ入口です。いまは何もしません。 |
