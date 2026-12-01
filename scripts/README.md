# テストと検収のスクリプト

普段のチケット操作にはプロジェクト直下の `./ticket.sh` を使います。このリポジトリの `scripts/` には、製品のテストやチケットを閉じる前の確認に使うファイルがあります。導入すると `pdh/scripts/` に入ります。製品全体のテストはプロジェクト側の `scripts/test-all.sh` に置きます。

## テストを実行して結果を残す

| やりたいこと | 使うファイル |
| --- | --- |
| 製品全体をテストする | [pdh.py](pdh.py) の `test` が製品の `scripts/test-all.sh` を実行します。成功すると、テストが通ったコミットをチケットの `suite-pass` に記録します。 |
| 今回のチケットだけをテストする | [test-ticket-local.sh](test-ticket-local.sh) を引数なしで実行すると、作業中のチケットの `tests/test-ticket-local.sh` が動きます。 |
| 完了条件ごとに何を確かめたかを記録する | [pdh_coverage.py](pdh_coverage.py) の `collect` はテストを実行して JUnit 形式の結果を集め、`observe` は手動で確かめた結果を記録します。`bind` はそれぞれの結果を `tests/coverage.tsv` の該当する条件に結び付け、`verify` はその対応とテストした版を確かめます。 |

## 今のステップと誰の番かを調べる

`python3 pdh/scripts/pdh.py status` は、チケットの記録を流れ図の順に調べ、最初に欠けている記録と、そのステップ、誰の番かを表示します。読むだけで、ファイルも状態も書きません。

調べるチケットは次の順に決めます。

1. `--ticket-dir <DIR>` で指定したチケット。パスはリポジトリ直下からの相対か絶対で書きます。
2. 作業中のチケット（`current-ticket` の指す先）。
3. `current-ticket` が無いときは、`tickets/<名前>/` に `scope.md` があり、閉じていないチケットを `ticket.md` の frontmatter から探します。`tickets/done/` と、frontmatter の無いチケットは数えません。
   - `./ticket.sh start` の前のチケット（`started_at`・`closed_at`・`canceled_at` がどれも `null`）のうち、合意の作業が始まっているもの。`scope.md` に AC の行（`- 条件`）があるか、`progress.md` があれば、始まっていると数えます。`./ticket.sh new` が作るのは見出しだけの `scope.md` で、`progress.md` は作りません。起票しただけのチケットを数えると、backlog が1件あるだけで、その製品のすべての会話を Stop hook が止めるためです。
   - start 済みのチケット（`started_at` があり、`closed_at` と `canceled_at` が `null`）。`ticket.sh` は start を base branch に記録し、`current-ticket` はチケットの worktree にだけ作ります。そこで `git worktree list` から、`current-ticket` がそのチケットを指す worktree か、チケットの branch（frontmatter の `branch:`、無ければ名前が `<名前>` で終わる branch）を持つ worktree を探します。

   合わせて1件ならそれを調べます。start 済みのチケットは、見つけた worktree で同じコマンドを実行し、その出力と終了コードをそのまま返して、最後に worktree の場所を `note:` で示します。元の checkout の会話でも、worktree の記録どおりに人間の番なら止まれ、agent の番なら続きます。worktree が無いときは `./ticket.sh start <名前>`、worktree にリンクだけが無いときは `./ticket.sh restore` を `next:` に返します。2件以上なら一覧を `candidate: tickets/<名前>`（start 済みは `worktree=<場所>` 付き）の行で出して 13 で終わります。どのチケットの話かは記録から分からないので、選びません。

判定は [pdh_status.py](pdh_status.py) にあり、条件は `pdh.py` の `test`・`ready` と同じ関数で調べます。

出力の1行目は次の形です。hook などはこの行と終了コードを読みます。

```text
pdh-status: ticket=<名前|none> step=<PDH-…|none> waiting=<agent|human|worker|none>
```

2行目以降は `missing: 欠けている記録`、`next: 次に実行するコマンドか人に求めること`、`note: 記録が示さないこと` です。

| 終了コード | 意味 |
| --- | --- |
| 0 | agent の番 |
| 10 | 人間の番。初回合意の人の返事が無い、再確認でも検収が保留、完了の承認の記録が無い、のどれか |
| 11 | worker の終了待ち。[worker の記録](#記録と出力の場所)に、走っている worker がある |
| 12 | 調べるチケットが無い |
| 13 | 作業が始まっていて閉じていないチケットが2件以上あり、1つに決められない。1行目の末尾に `candidates=<件数>` が付く |
| 2 | 実行できなかった。1行目の末尾に `error=<理由>` が付き、2行目が `detail: …` になります。理由は `bad-ticket-dir`（指定したディレクトリが無いかリポジトリの外）、`busy`（`test` か `ready` が実行中）、`git`（git が失敗した）、`internal`（そのほか） |

調べる記録は順に次のとおりです。commit 済みの記録だけを数えます。

| 調べる記録 | 欠けているときのステップ | 誰の番か |
| --- | --- | --- |
| `scope.md` に AC の行がある | `PDH-agree-scope` | agent |
| 合意した版（合意の記録が無ければ今の版）の `progress.md` に、AC ごとの `AC確認` と `AC通読` がある。Brief と scope が合意か再合意の版と同じ | `PDH-agree-scope` | agent |
| `progress.md` に `- 初回合意 \| 完全SHA \| 人の明示回答` が1行ある。回答の欄が要るかは `pdh.py` の `test`・`ready` と同じ関数で決め、欄が入る前の `pdh.py` で合意したチケットは当時の形で通す | `PDH-agree-scope` | 行が無いか回答の欄が空なら人間。行の形が違えば agent |
| `checklist.md` に `- [ ]`・`- [x]`・`- [-]` の行がある | `PDH-plan-tests` | agent |
| 初回合意の commit から、チケットと説明の文書を除いた差分がある | `PDH-implement-change` | agent |
| `evidence.md` の `## 差分レビュー` の行が今の版を覆い、判定が `問題なし` か `許容` | `PDH-review-change` | agent |
| `evidence.md` に AC ごとの行があり今の版を覆う。`verify-checklist.sh` と `verify-coverage.sh` が通る | `PDH-verify-behavior` | agent |
| `evidence.md` の `## 反例確認` の行が今の版を覆い、判定が `問題なし` か `許容` | `PDH-review-counterexample` | agent |
| `suite-pass` が今の版を覆い、`pdh.py ready` が通る | `PDH-check-readiness` | agent。`decision.json` の最後が再確認での `hold` で、`独立検収再開` の記録が無ければ人間 |
| `progress.md` に `- 完了承認 \| 対象の版の完全SHA \| 人の返事` があり、SHA なら今の版を覆う | `PDH-close-ticket` | 人間 |

全部あれば `step=PDH-close-ticket waiting=agent` で、次の一手は `./ticket.sh close` です。初回合意の記録があるのに `start` されていないチケットでは、その先の記録の代わりに `./ticket.sh start <名前>` を `next:` に返します。

上の表でステップを決めたあと、worker の記録（チケットの `workers.json` と `.git/pdh-workers/workers.json`）を読みます。終了コードの記録が無い worker について、出力のディレクトリを見て次のように返します。ステップは表で決めたままです。

| worker の様子 | 誰の番か | `next:` |
| --- | --- | --- |
| 走っている（`pid.txt` のプロセスがある） | worker（11）。人間の番より先に返す | `python3 pdh/scripts/pdh.py worker wait <名前>` |
| 終わったが、`wait` が結果を記録していない（`rc.txt` がある） | agent | 同じ |
| 終了コードを残さずに消え、`wait` がまだ `LOST` を返していない | agent | 同じ |
| 出力のディレクトリが無い | 変えない。`note:` に書く | |

`status` が言うのは「この記録がある・無い」「記録がこの commit を指している」までです。次のことは分かりません。

- ステップが済んだかどうか。人の返事の欄を書くのは agent なので、記録は人が承認した証明になりません。
- 会話の中で開いている依頼（`<request>`）と、記録に書かれなかった頼まれごと。費用や実機の確認で人を待っていても `waiting=agent` と出ます。
- 作業の順序。差分レビューの前に証拠を書いたことは見つけません。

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

`workers.json` には worker ごとに、名前、役割、engine、model、effort、PM の engine、起こした時点の commit、依頼ファイルのパスと SHA-256、開始と終了の時刻、終了コード、最後に見た状態、出力の場所、PDH の版が入ります。終了コードと終了時刻は、終わったあとの `wait` が書き込みます。`wait` が `LOST` を返したときは、状態だけを `LOST` に書き換えます。`pdh.py status` はこの記録と出力のディレクトリを読み、走っている worker と、結果を受け取っていない worker を返します。チケットの `workers.json` はほかの記録と一緒に commit します。`pdh.py test` と `ready` は、このファイルの変更を製品の変更として扱いません。出力のディレクトリには、渡した prompt（`prompt.md`）、結果（`result.md`）、標準出力と標準エラー、終了コード（`rc.txt`）が残ります。チケットの `tmp/` が Git の無視対象でないときは、出力を `.git/pdh-workers/` に置きます。

切り離し、区切って待つ処理、Codex の混雑時の再開は [spawn-worker.sh](spawn-worker.sh) が行います。再開の上限と待ち秒数は環境変数 `PDH_CODEX_RESUME_MAX`（既定 4）と `PDH_CODEX_RESUME_DELAY_SECONDS`（既定 60、以後は倍）で変えられます。

## 命名規則・設定・旧版との互換性

| ファイル | 用途 |
| --- | --- |
| [check_ticket_name.py](check_ticket_name.py) | [ticket-name.sh](../checks/ticket-name.sh) が呼び出します。チケットのパスと、名前に含まれる作成日時・短い名前（slug）が命名規則に合っているかを調べます。 |
| [pdh-prose.txt](pdh-prose.txt) | `pdh.py` が読む設定です。ここに載っている文書だけを変更した場合は、同じ製品版のテスト結果を使えます。現在の対象は `docs/known-limits.md` です。 |
| [pdh-stop-hook.py](pdh-stop-hook.py) | Claude Code と Codex CLI の Stop hook です。agent が返答を終えるときに `pdh.py status` を呼び、次が agent の番か worker の終了待ちなら終了を止めます。登録と外し方は [INSTALL.md](../INSTALL.md#stop-hook) にあります。 |
| [pdh-session-context.sh](pdh-session-context.sh) | 旧版から更新したプロジェクトの SessionStart フックが呼ぶ入口です。いまは何もしません。 |
