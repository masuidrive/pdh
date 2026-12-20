# テストと検収のスクリプト

普段のチケット操作にはプロジェクト直下の `./ticket.sh` を使います。このリポジトリの `scripts/` には、製品のテストやチケットを閉じる前の確認に使うファイルがあります。導入すると `pdh/scripts/` に入ります。製品全体のテストはプロジェクト側の `scripts/test-all.sh` に置きます。

## テストを実行して結果を残す

| やりたいこと | 使うファイル |
| --- | --- |
| 製品全体をテストする | `scripts/test-all.sh` を実行します。前の版は、その版の worktree を作って同じコマンドを実行します。[ヘルパー](../INSTALL.md) があれば、`tickets/` を除く tree と環境が同じときに、Git の共通ディレクトリにある成功記録を使います。環境には OS・CPU と `scripts/test-env.sh` の `NAME=VALUE`（絶対パスのファイルなら内容も）が入ります。起動時に `tickets/` の外に commit していない変更が無ければ、本体のあいだに `tickets/` の外が変わると成功を記録せず、失敗で終わります。引数を渡した回は成功を記録しません。`PDH_SUITE_RERUN=1` で回し直せます。 |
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

   合わせて1件ならそれを調べます。start 済みのチケットは、見つけた worktree で同じコマンドを実行し、その出力と終了コードをそのまま返して、最後に worktree の場所を `note:` と `moved-worktree: <path>` の行で示します（Stop hook は後者を読みます）。元の checkout の会話でも、worktree の記録どおりに人間の番なら止まれ、agent の番なら続きます。ただし Stop hook は、こうして見つけたチケットを、その会話が触ったときだけ調べます（[INSTALL.md](../INSTALL.md#stop-hook)）。worktree にリンクだけが無いときは `./ticket.sh restore` を `next:` に返します。worktree がどこにも無いときは、そのチケットを調べず、チケットが無いとき（12）と同じに終わり、`./ticket.sh start <名前>` で worktree を作れることを `next:` と `note:` で知らせます。別のマシンで start したチケットや、worktree を消したチケットが1件あるだけで、その checkout の会話がすべて agent の番になるのを避けるためです。2件以上なら一覧を `candidate: tickets/<名前>`（start 済みは `worktree=<場所>` 付き）の行で出して 13 で終わります。どのチケットの話かは記録から分からないので、選びません。

判定は [pdh_status.py](pdh_status.py) にあり、条件は 全体試験を起こす前の検査や `ready` と同じ関数で調べます。

出力の1行目は次の形です。hook などはこの行と終了コードを読みます。

```text
pdh-status: ticket=<名前|none> step=<PDH-…|none> waiting=<agent|human|worker|none> [next=<次に実行するコマンド|ask-human|write-record>]
```

1行目の `next=` は、次に実行するコマンドが1つで言えるときはそのコマンド、人に聞く番なら `ask-human`、記録を書く番なら `write-record` です（`pdh-next:` の1行目も同じ）。2行目以降は `missing: 欠けている記録`、`next: 次に実行するコマンドか人に求めること`、`needs: その記録の行の形と、書く内容`（0行以上。今のステップの分だけ）、`note: 記録が示さないこと` です。

| 終了コード | 意味 |
| --- | --- |
| 0 | agent の番 |
| 10 | 人間の番。初回合意の人の返事が無い、完了の承認の記録が無い、人間宛ての依頼が開いている、同じ仕事の worker が続けて 2 回 0 以外で終わった、修正の差分を 2 回読ませたあとも今の製品を読んだ記録が無い、のどれか |
| 11 | worker の終了待ち。[worker の記録](#記録と出力の場所)に、走っている worker がある |
| 12 | 調べるチケットが無い。start 済みで worktree がどこにも無いチケットしか無いときも、ここに入る |
| 13 | 作業が始まっていて閉じていないチケットが2件以上あり、1つに決められない。1行目の末尾に `candidates=<件数>` が付く |
| 2 | 実行できなかった。1行目の末尾に `error=<理由>` が付き、2行目が `detail: …` になります。理由は `bad-ticket-dir`（指定したディレクトリが無いかリポジトリの外）、`busy`（チケットのディレクトリの lock がコマンドを打ってから 60 秒以内に空かなかった）、`git`（git が失敗した）、`config`（承認の番で設定を読めないか形式が違う）、`internal`（そのほか） |

調べる記録は順に次のとおりです。`progress.md` は commit した内容を読みます。`scope.md`・`checklist.md`・`evidence.md`・`suite-pass` は作業ツリーのファイルを読むので、commit していない行も数えます。ただし `scope.md` は、commit した内容に AC の行が1つも無ければ、AC が無いものとして扱います。チケットに commit していない変更があるときは、そのファイルを `note:` に出します。

| 調べる記録 | 欠けているときのステップ | 誰の番か |
| --- | --- | --- |
| `scope.md` に AC の行がある | `PDH-agree-scope` | agent |
| `first-agreement` の SHA は、この repo の commit であること、HEAD の祖先であること、チケットの `scope.md` を含むことの順に調べる | `PDH-agree-scope` | agent。SHA が指す版に問題があれば、合意を聞いた版の完全な SHA に直して commit する |
| 今の版（初回合意後は最後に合意した版）の AC にバッククォートの外の `など` が無い。合意した版の `pdh.py` にこの検査が無いチケット（2026-12-08 の 0be9a056、GitHub issue 143 より前の PDH で合意したもの）は、この検査をせずに通す。合意の前に `ac-check`・`alternatives`・`ac-read` の行も足りなければ、それも合わせて示す | `PDH-agree-scope` | agent |
| 合意の記録が無ければ今の版、あれば合意か再合意の版の `progress.md` に、AC ごとの `ac-check` と読み手の `alternatives`・`ac-read` の行がある。合意した版の `pdh.py` に `alternatives` の検査が無い場合は、その行を求めない。Brief は合意か再合意の版の比べる木の Brief と同じで、scope はその合意の版の scope と同じ | `PDH-agree-scope` | agent |
| `progress.md` に `- first-agreement \| 完全SHA \| 人の明示回答` が1行ある。回答の欄が要るかは 全体試験を起こす前の検査や `ready` と同じ関数で決め、合意した版の `pdh.py` に回答の欄の決まりが無いチケット（2026-12-02 の d8b67296 より前の PDH で合意したもの）は、回答の欄の無い形で通す | `PDH-agree-scope` | 行が無いか回答の欄が空なら人間。行の形が違えば agent |
| `checklist.md` に `- [ ]`・`- [x]`・`- [-]` の行がある | `PDH-plan-tests` | agent |
| 初回合意の比べる木から、チケットと説明の文書を除いた製品の差分がある。説明の文書の外に製品の差分が無ければ、説明の文書とチケットのディレクトリにある成果物の差分を数える。チケットの記録、`ticket.md`、`note.md`、`tests/` の下の変更は成果物の差分に数えない。インストーラーが置くもの（`pdh/`、`.pdh-install.lock`、lock の `files` に載っているもの）と、worker の engine を決める `.pdh-config.json`の変更は、ここと、読み手に渡す差分では数えない（合意のあとに pdh を更新しても、実装を飛ばさない）。全体試験を起こす前の検査や `ready` では差分に数えるので、pdh を更新すると、前の版で取った記録（証拠、反例と差分レビューの行、`suite-pass`）は取り直しになる | `PDH-implement-change` | agent |
| `evidence.md` に AC ごとの行があり今の版を覆う。`verify-checklist.sh` と `verify-coverage.sh` が通る | `PDH-verify-behavior` | agent |
| `evidence.md` の `## counterexample` の行が今の版を覆い、判定が `ok` か `accepted` | `PDH-review-counterexample` | agent |
| `evidence.md` の `## diff-review` の行が今の版を覆い、判定が `ok` か `accepted`。`next` が起こして `DONE` で受け取った差分の読み手（`diff-full`・`diff-fix`）の記録が `workers.json` に1件でもあるチケットでは、今の版の製品を読んだ差分の読み手の記録も要る（`ready` も同じ検査をする。AC の読み手や反例の読み手だけを `next` で起こしたチケットには求めない。`workers.json` が読めないときは、そのことを返して止まる） | `PDH-review-change` | agent |
| `suite-pass` が今の版を覆い、`ready` の承認前の検査が通る | `PDH-check-readiness` | agent |
| `progress.md` に `- approval \| 対象の版の完全SHA \| 人の返事` があり、承認した版の比べる木から今の版までに承認の判定で数えるファイルの差が無く、`product-brief.md` の中身が承認した版と同じ | `PDH-close-ticket` | 人間。2つ目の欄が完全な commit SHA でなければ agent（行の形を直す） |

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
- `pdh.py request open` で記録していない依頼と、記録に書かれなかった頼まれごと。記録した人間宛ての依頼は、人の番として返します。
- 作業の順序。証拠や反例を確かめる前に差分を読んだことは見つけません。
- 実装を worker が行ったかどうか。初回合意のあとに製品が変わっているのに、`next --request` が起こして `DONE` で受け取った実装の worker（`implement`）の記録が `workers.json` に無いときは、`note:` を1行出します。番は変えません。PM と別の engine の CLI が無い環境では、`.pdh-config.json` の `workers.implement.engine` を `"pm"` にして worker を起こします（`next` が `needs:` と `detail:` でこの書き方を返します）。
- 読み手を実際に起こしたかどうか。`alternatives`・`ac-read`・`diff-review`・`counterexample` の行があるのに、`next` が起こして `DONE` で受け取った読み手の記録（`diff-review` は今の版の製品を読んだもの）が `workers.json` に無いときは、`note:` を1行出します。読み手を別の方法で起こすこともあるので、番は変えません。

`./ticket.sh start` が worktree を新しく作ったときも、`.ticket-config.yaml` の `post_start_command` がこのコマンドを呼びます。start は止めず、表示するだけです。[設定と外し方](../INSTALL.md#start-の直後に表示する状態)

## 今のステップを進める

`python3 pdh/scripts/pdh.py next` は、PM が「今のステップの作業は済んだ」と合図するコマンドです。`status` と同じ判定で最初に欠けている記録を調べ、その記録に向けて機械にできることがあれば始めます。無ければ、PM か人間に要るものを返して止まります。判定と資料の組み立ては [pdh_next.py](pdh_next.py) にあります。

```bash
python3 pdh/scripts/pdh.py next [--ticket-dir <DIR>] [--request <依頼ファイル>] [--alternatives <依頼の原文のファイル>] [--allow-reread] [--pm-engine claude|codex]
```

| 欠けている記録 | `next` がすること | 1行目の `did=` と `reason=` |
| --- | --- | --- |
| `scope.md` の AC、`ac-check` の行 | 止まる。行が無い AC を挙げる | `none`、`needs-pm` |
| `alternatives` の行 | AC ごとの `ac-check` がそろったら、どのチケットでも `--alternatives <依頼の原文のファイル>` を案内し、その指定で読み手を起こす。資料は依頼の原文・Brief・AC・known-limits のファイル名。根本の原因、同じ原因の開いている issue と known-limits の行、広さの違う案と効き目・変更コストを受け取り、`alternatives` の行に残す。もう起こしてあれば、結果の場所を返す | `started-worker` / `none`、`read-used` |
| `ac-read` の行 | 読み手（`ac-read`）を起こす。資料は Brief と AC の全文。Brief にあって AC が扱っていない場面も挙げてもらう。PM は依頼を果たすのに要る場面だけを AC に入れる。ほかの場面は AC に入れない。今の版でもおかしく動くバグなら `pdh/skills/pdh-file-issue/SKILL.md` に従ってこの番で起票するか known-limits に書く。バグではないが今の版で思いどおりに動かない場面（制約）なら known-limits に書く。今の版で正しく動く場面なら、起票も known-limits への記入もしない。この3つのどれにしたかと決めた決まりと、起票した issue の番号（同じバグの issue に発生を足したならその番号、チケットに起票したならチケットの名前）を `ac-read` の行の処置の欄に書く。同じ原因の場面は起票か known-limits への記入に加えて合意の問いの広い案に入れる。同じ原因でない場面は依頼者への問いにしない。もう起こしてあれば、結果の場所を返す | `started-worker` / `none`、`read-used` |
| 初回合意の人の返事 | 止まる。人に見せるものを返す | `none`、`needs-human` |
| 作業用の worktree（合意のあと `start` されていない） | 止まる。`./ticket.sh start <名前>` を返す | `none`、`needs-start` |
| `checklist.md` の試す操作 | 止まる | `none`、`needs-pm` |
| 製品の差分 | `--request` があれば実装の worker（`implement`）を起こす。資料は依頼ファイルの本文に Brief と AC の全文を足す。前の会話を再開するときも同じ。依頼ファイルが無ければ書く項目を `needs:` で返す | `started-worker` / `none`、`needs-request` |
| AC ごとの証拠、`checklist.md`、`coverage` | 止まる | `none`、`needs-pm` |
| `counterexample` の行 | 今の版を覆う行がなく、`DONE` の反例読み手がいなければ起こす。資料は Brief・AC・既知の制約・差分とテストコード。読み手を起こさず結果を返す回は、反例と今の製品を読んだ差分の読み手の結果の場所を返す。反例を試した結果・差分の指摘・全体試験の結果がそろってから、直すことと AC を変える問いをまとめる | `started-worker` / `none`、`read-used` |
| `diff-review` の行 | 反例の行が今の版を覆うと仮定して差分レビューの番なら、必要な読み手を起こす。初回は初回合意の比べる木からの差分全体。以後、製品が変わっていれば前に読ませた版の比べる木からの修正の差分を読み、前の指摘も1件ずつ確かめる。製品が変わっていなければ結果の場所と指摘の扱いを返す | `started-worker` / `none`、`read-used` |
| （最後に受け取った実装の worker の結果が `stop:` で始まるとき） | 止めた理由を返す。理由を解消し、依頼を出し直す（`--request`）か、AC を変えるなら人に聞く | `none`、`implement-stopped` |
| `suite-pass` | 今の版を覆わなければ、読み手を起こす回か全体試験の番に、成功記録を使うか `scripts/test-all.sh` を起こす。ベースとの照合で `ready` が止まる状態なら、どちらも行わず `needs:` で `git merge <ベース>` を案内する。全体試験が終わったら `next` で受け取る。その回も今の版に必要な読み手と全体試験を起こす。記録やチケットの試験など照合から除くファイルだけが変わった場合も、成功時は起動時の完全な SHA を書く | 起動は `started-worker`、受け取りのみの成功は `ran-test`、失敗は `reason=test-failed`、照合対象が変わったときは `reason=head-changed` |
| `ready` が通る記録 | 止まる | `none`、`needs-pm` |
| 完了の承認 | 止まる | `none`、`needs-human` |
| なし | 止まる。`./ticket.sh close` を返す | `none`、`nothing-missing` |

AC ごとの証拠・チェックリスト・カバレッジの検査が通ると、`next` は必要な読み手と全体試験を同じ回に起こし、それぞれの `did:` と `worker wait` を返します。1行目の `next=` は最初の待ちコマンドです。読み手は専用の checkout で動きます。`status` と `next` は実行中の名前と待ちコマンドを返し、待っている間は `--request` でも新しい worker を起こしません。

合意の問いには `alternatives` の行の案を選択肢として並べます。1番は書いた AC での合意です。違う広さなら AC と変えた AC の `ac-check` を更新し、AC の全文を示す新しい問いで合意を聞きます。作らない案なら `./ticket.sh cancel` で取り下げます。初回合意と再合意では、依頼の原文や issue 本文の直し方は出典を添えた案として示し、前の問いで依頼者が選んだ答えは決まった向きとして示します。

読み手を起こす回数は `pdh_next.py` の `ONCE` にあります。別の進め方と AC の通読はこの順で合意の前に各1回、差分の全体を読むのは1回で、直したあとは修正の差分だけを 2 回まで（3 回目は人の番。下の段落）、反例を新しく探すのは1回です。回数は worker の記録（下の `kind`）から数え、`DONE` で受け取ったものだけを数えます。失敗した worker は数えないので、もう一度 `next` を実行すれば起こし直します。走っている worker か、結果を受け取っていない worker があるあいだは何も始めず、`worker wait` を返します（`reason=worker-running`・`result-unreceived`）。`--request` は、初回合意の人の返事と `checklist.md` の行がそろい、`start` 済みのチケットでだけ受け付けます。それより前の `--request` と、AC を書く前か合意のあとの `--alternatives` には、何も始めずに `reason=out-of-order` を返します。終了コードは 2 ではなく、そのときの番（0 か 10）です。

修正の差分を読ませるのは、`next` が自分で起こす分は 2 回までです。2 回を `DONE` で受け取ったあと、製品がまた変わって今の製品を読んだ読み手の記録が要るとき、`next` は起こさずに `waiting=human reason=reread-limit`（10）を返し、`status` も人の番を返します。`needs:` に、最後の読み手の結果の場所、`diff-review` の行の指摘と処置、人に聞くこと（直す／`accepted` にする／範囲外として起票する／もう1回読ませる）が出ます。人の返事を `pdh.py request close` で残すと、`status` は `next=… next --allow-reread` を返し、`next --allow-reread` が1回だけ読み手を起こします（`--allow-reread` が無ければ `reason=needs-allow`）。受けるのは、上限で人の番になっているあいだに開いて閉じた人間宛ての依頼（`request open` が見出しに `#reread-limit` を付ける）が、最後の修正の読み手が終わったあとに記録にあり、その依頼をまだ使っていないときだけです。ほかの質問への返事では起こしません（使った依頼の番号は worker の記録の `allowed_by` に入ります）。落ちた読み手（`FAILED`・`EMPTY`・`LOST`）と、製品が変わっていないので起こさなかった回は数えません。記録が消えていても、出力のディレクトリ（`rc.txt` が 0、`result.md` があり、`prompt.md` が修正の差分の依頼）から数えます。`ready` の検査は変えていません。

製品の差分の判定、差分全体と反例の読み手、完了承認の `git diff` は、初回合意の比べる木から候補版までを使います。比べる木は、その版と「候補版と手元のベースのブランチの merge-base」を `git merge-tree --write-tree` で合わせた木です。作業中のブランチがベースのブランチと同じ場合は、元の版を使います。修正の差分と `diff-review` の照合では、読んだ版の比べる木を使います。AC ごとの証拠、`counterexample`、coverage、`suite-pass` は取り込み後の版で取り直します。承認した版の比べる木から今の版までに承認の判定で数えるファイルの差やぶつかりが無く、`product-brief.md` の中身が承認した版と同じなら、記録済みの `approval` を引き継ぎます。

読み手に渡す資料は、`next` が記録と差分から作ります。PM は依頼文を書きません。差分全体を読むときと反例を探すときは、依頼、Brief、AC、既知の制約（`pdh-prose.txt` に載っている文書）、差分を渡します。新しい会話で修正の差分を読むときは、前の差分の読み手ごとに名前と `result.md` を添え、結果が残っていないときは、誰の指摘を渡していないかを資料と `note:` に書きます。差分からはチケットの記録のファイル（`evidence.md`、`checklist.md`、`progress.md` など）を除くので、実装者の説明と試験の結果は渡りません。対象のチケットが決まっている場合、読み手の checkout では、そのチケットのディレクトリに `scope.md` と `tests/` の下のファイルだけが残ります。差分が 150,000 文字を超えるときは、ファイルの一覧と `git diff` のコマンドだけを入れます。渡した資料は、役割の文を前に付けて worker の出力のディレクトリの `prompt.md` に残ります。worker の記録に入るのは、役割の文を除いた資料の SHA-256（`prompt.md` のものとは違う）と対象の commit です。

出力の1行目は次の形です。調べるチケットを決められないとき（終了コード 12・13）は `did=` も `next=` も付かず、`status` と同じ1行目と `missing:`・`next:` の行を、先頭を `pdh-next:` に替えて返します。

```text
pdh-next: ticket=<名前> step=<PDH-…|none> did=<started-worker|ran-test|none> waiting=<agent|human|worker> [reason=<理由>] next=<次に実行するコマンド|ask-human|write-record>
```

2行目以降は、`did: 今回実行したことと対象の commit`、`missing: 欠けている記録`、`needs: PM か人間に要るもの`（2行目からは `status` と同じ、記録の行の形と書く内容。worker を待つあいだは出さない）、`goal: …`（チケットが決まり、実行できたときは毎回、1行目の直後に Brief の全文、scope.md の AC の行、そのステップでしたことを Brief と AC に照らす問いを出す）、`note: …` です。終了コードは `status` と同じ区分で、worker を起こしたときは 11 です。実行できなかったときは 2 で終わり、1行目が `error=<理由>` で終わります。理由は `status` のものに加えて、`no-request`（`--request` か `--alternatives` のファイルが読めないか空）、`sandbox`（書き込みを断られた。`detail:` が場所を返す）、`from-worker`（worker の中から worker を起こそうとした。環境変数 `PDH_WORKER` がある）、`no-cli`（engine の CLI が無い）、`launch-failed`（CLI はあるが起こせなかった）、`config`（設定か PM の engine が決まらない）、`out-of-order`（順序を外した起動を入口が断った）です。

`next` が言うのは「この記録がある・無い」「この commit で実行した」までです。ステップが済んだとは言いません。`./ticket.sh close` は、`next` からは始めません。

## チケットを閉じる

人が対象の版を承認して `./ticket.sh close` を実行すると、PDH はチケットを閉じる前にその版の記録を確認します。[コマンドの使い方](../USAGE.md)

| PDH が呼ぶファイル | 役割 |
| --- | --- |
| [pdh-ticket-ready.sh](pdh-ticket-ready.sh) | `close` のときに `ticket.sh` が `pre_close_command` として呼びます。対象のチケットと、最初に完了条件に合意したコミットの SHA を調べて `pdh.py` に渡します。`first-agreement` の行は `pdh.py agreement <チケット>…` が読みます（`<チケット>⇥<SHA>` を1行ずつ返す）。`pdh.py` の検査、`status`、`checks/closed-with-acceptance.sh` も同じ関数で読みます。 |
| [pdh.py](pdh.py) | `ready` は合意した条件と試験・観察の記録を候補版に照らします。製品の差分が説明の文書だけのチケットでは、close 時に今の版への承認も照合します。手元の close 先とぶつかるか、合わせた木が全体試験の照合対象のファイルで候補版と異なると、ファイル名と worktree で `git merge` して記録を取り直す手順を表示します。 |

## 人への依頼と返事を残す

人に聞いたことと返事は、会話の中だけでなくチケットに残します。次の会話や run が、番号の続きと、前の質問・返事を読めます。

```sh
python3 pdh/scripts/pdh.py request open [<短い依頼>] [--file <質問のファイル|->] [--subject <件名>] [--to human|browser-agent|…] [--id Q<n>] [--ticket-dir <DIR>]
python3 pdh/scripts/pdh.py request update <番号> [<短い依頼>] [--file <質問のファイル|->] [--subject <件名>] [--ticket-dir <DIR>]
python3 pdh/scripts/pdh.py request close <番号> [<短い返事>] [--file <返事のファイル|->] [--ticket-dir <DIR>]
python3 pdh/scripts/pdh.py request cancel <番号> [<短い理由>] [--file <理由のファイル|->] [--ticket-dir <DIR>]
python3 pdh/scripts/pdh.py request show [<番号>] [--ticket-dir <DIR>]
```

- `open` は、実行した作業ツリーの `tickets/` と `tickets/done/`、同じ clone のほかの作業ツリーの `tickets/` 直下にある、読める `requests.md` の最大の番号に1を足します。本文と件名の中の `{Q}` をその番号に置き換えます。選択肢を `{Q}=1` のように書いておけます。番号の無い `Q=1` が本文にあると `note:` で知らせます。人間宛てでは、1行目に `pdh-request: ticket=<名前> id=Q5 state=open to=human for=<印>` を、続けて会話にそのまま出せる `<request id="Q5" action="open">`…`</request>`（本文の先頭に `Q5. `）を返します。件名は本文の1行目です。`--file` を使う場合は `--subject` で指定できます。
- 会話の側で番号を振った依頼は、小さい番号から順に `request open --id Q1491 --file <質問のファイル>` のように開きます。指定した番号が記録の最大以下か、`Q` に続く0で始まらない正の整数の形を外れると、`error=bad-id` と `detail:` の行を出し、終了コード 2 で断ります。記録と commit は作りません。大きすぎる番号を渡すと、それ以降に取る番号はさらに大きくなり、元の続きには戻せません。
- 初回合意を聞く番に Brief の差分があれば、人間宛ての依頼を開く `open` は、今回の本文か、記録済みの人間宛ての依頼1件の本文に、`needs:` に出た差分の全行が先頭の `-`・`+` も含めてそのまま入っているかを調べます。どの本文にも全行がそろわなければ `error=brief-diff`（終了コード 2）で断ります。番号は使われず、記録と commit は作られません。`detail:` に今回の本文に足す行が出ます。
- `update` は開いている依頼の本文と件名を差し替え、`open` と同じ規則で本文と件名の `{Q}` を置き換えます。件名は `--subject`、指定がなければ新しい本文の1行目です。初回合意か完了承認のために開いた依頼は `error=reask` で断ります。その場合は `cancel` で取り下げ、新しい番号を `open` で取って聞き直します。
- `close` は返事を、`cancel` は取り下げの理由を記録します。タグに入るのは返事や理由の1行目です。取り下げた依頼は、開いている依頼にも人の返事にも数えません。
- 4つのコマンドはすべて `<request id="Q5" action="…">`…`</request>` を返します。`action` はコマンド名と同じで、人間以外が宛先なら、その後ろに `to="browser-agent"` などが付きます。`update`・`close`・`cancel` は、無い番号を `error=no-request`、閉じた番号と取り下げた番号を `error=closed` で断ります。本文が空か `--file` を読めないときは `error=no-text` です。どれも終了コードは 2 です。
- `python3 pdh/scripts/pdh.py evidence-lines [--ticket-dir <DIR>]` は、今の番に `evidence.md` へ書く行の雛形を出します。証拠を書く番は、まだ行の無い AC ごとに `- AC の原文 | 今の commit | TODO: 観察を書く: …` の1行。差分レビューと反例確認の番は、判定の1行（`- TODO: 判定を書く: 候補 | 今の commit | … | … | TODO: 処置を書く。accepted なら impact: … / workaround: … / revisit: …`。節がまだ無ければ見出しつき）で、貼る場所と「節の中はこの1行だけにする」を標準エラーに出します。それぞれの番の `needs:` が案内します。AC の観察欄や判定行のいずれかの欄が `TODO:` で始まると、`status` も `ready` もその行を記録に数えません。
- `python3 pdh/scripts/pdh.py relabel [--check]` は、2026-12-04 の d353fff2（#107）より前の PDH が日本語で書いた記録の印（`初回合意`・`## 差分レビュー`・判定の値・`requests.md` の見出し・`checklist.md` の `根拠:`・done の `## 独立検収`・`pdh/checks` の見出しなど）を今の ASCII の印に1回だけ書き換え、書き換えたファイルを `update\t<path>` で出します。2回目は何も変えません。表は [pdh_relabel.py](pdh_relabel.py) の1か所で、インストーラーも同じ表で製品の `tickets/` と `pdh/checks/` を書き換えます。古い印の行は数えず、`status` と `ready` は、古い印の行があれば relabel を案内する1行を出します。`pdh_relabel.py` の無い版で合意したチケットだけは、合意した版の `progress.md` をこの表で読み替えます。
- `show` は、番号なしで開いている依頼の一覧、番号つきで依頼と、返事または取り下げ理由の全文を出します。
- 全文は `tickets/<名前>/requests.md` に置きます。`## Q5 open | 宛先 | 時刻 | 件名` の形で操作ごとに見出しを足し、操作に応じて `open`・`updated`・`closed`・`cancelled` を使い、本文は4字下げでそのまま（改行、`|`、`<`、行頭の `- ` や `## ` を含めて）残します。`progress.md` には操作ごとに1行を足します。`open`・`updated` の後ろには宛先と件名、`closed`・`cancelled` の後ろには返事か理由の1行目を記録します。4つのコマンドは、この2つのファイルだけを自分で commit します（`git commit --only`。ほかの staged・未 commit の変更は巻き込まない。件名は `[<名前>] 依頼 Q5 を開く: 件名`）。会話が質問の直後に終わっても、次の会話や新しい clone に依頼が残ります。commit を断られたとき（sandbox の中など）は、`note: commit できなかった（理由）` を出し、2つのファイルを commit するよう返します。`progress.md` に PM の未 commit の変更があれば、同じ commit に入ります。`requests.md` は、全体試験を起こす前の検査と `ready` ではチケットの記録として扱います。
- `status` は `requests.md` を作業ツリーから読みます。人間宛て（`to=human`）の開いている依頼があれば、ステップはそのままで `waiting=human`（10）を返し、`missing:` に番号と件名を出します。ほかの宛先の依頼は番を変えません。開いている人間宛ての依頼が無く、記録から人の番のとき（初回合意、完了承認）は、`needs:` が `request open` で番号を取ることを返します。記録からは agent の番のとき、`missing:` は依頼の番号と件名のあとに、依頼が無いときの `missing:` の文を続けます。`needs:` は「返事を待つあいだに進められる作業」の1行に続いて、依頼が無いときの `needs:` の行をすべて同じ順で出します。開いている依頼があっても、`next` は返事に依存しない仕事を始めます（worker を起こしたときは 11）。開いている人間宛ての依頼によって agent の番から人の番（10）に替わる回は、1行目に `reason=open-request` を出します。この回の1行目の `reason=` は、agent の番の理由（`test-failed`、`needs-request` ほか）ではなく `open-request` です。agent の番の理由がある場合は、`needs:` の「返事を待つあいだに進められる作業（reason=<理由>）」の行に出ます。
- 人の番のとき、`status` は `next:` の次に `asked: open Q5`（人がまだ答えていない）か `asked: none` を出します。Stop hook は、`open` では止めません。`none` なら1回止めて `request open` を求めます。
- `open` は、人間宛ての依頼を開くとき、記録が何を待っていたか（`human-agreement`・`approval`・`reread-limit`・`stuck`。待っていなければ `question`）を、見出しの時刻に `#<語>` で残します。`#human-agreement` と `#approval` には、開いたときの HEAD があれば完全な SHA を足し、`<時刻>#<語>@<SHA>` として残します。agent が書く欄ではありません。その依頼が閉じてあり、そのあとに変わったファイルがそのチケットの `requests.md` と `progress.md` だけなら（初回合意と完了承認の番では `checklist.md` と `ticket.md` の変更も許す。初回合意の番では、`tickets/` の下でそのチケットのディレクトリの外にあるファイルの変更も許す。閉じたときの commit を `@<SHA>` で残し、commit していない変更も含めて比べる）、`status` は、返事を受けたあとに agent がすることが残る場合（初回合意・完了承認・worker を起こせる環境）を **agent の番**として返し、`next:` が「返事を記録に反映して進む」と、書く行の形を返します。初回合意・完了承認の番で、開いている人間宛ての依頼がなく、最後に閉じた人間宛ての依頼より後の番号の人間宛ての依頼を取り下げてあれば、人の番として `asked: none` と `request open` の案内を返します。`next` も同じ判定をします。
- 4つのコマンドは、依頼の状態を調べてから commit するまで、チケットの lock（worker の記録と同じ `tmp/pdh-workers.lock`）を取ります。`open` は番の判定が終わったあと、最大の番号を調べて記録を書くまで、clone で共有する Git ディレクトリ内の `pdh-request.lock` も取ります。共有の lock を開けないとき（sandbox が書き込みを止めた場合など）も依頼は記録し、同時に開くと番号が重なりうることを `note:` で知らせます。 Git からほかの作業ツリーの場所を特定できなかった場合も依頼を記録し、数えられなかった記録があることを `note:` で知らせます。
- 人間宛ての `open`（`--to` を省いた場合も含む）の `for=<印>` は、見出しの `#` のあとの語と同じです。番の判定に必要なチケットのディレクトリの lock は最大60秒待ち、取得したら `ready` の検査が終わるまで保持します。待つ上限に達した場合や判定で例外が出た場合は、依頼を `#question` で記録して commit し、理由と開き直し方を `note:` に出します。
- `#approval` の依頼では、本文の最後に「合意のあとに known-limits に足した行」と「機械で確かめたこと」の2つの節が付きます。返された `<request>` は、この2つの節を含めて人に見せます。
- 初回合意と完了承認の依頼では、見出しの `@<SHA>` の commit が clone にあれば、その SHA から比べます。`git commit --amend` で開いたときの HEAD が書き換わった場合も同じです。`request open` の commit が断られ、別の commit や `request close` の commit が初めて見出しを保存した場合も同じです。完了承認では、そのチケットの `requests.md`・`progress.md`・`checklist.md`・`ticket.md` 以外のファイルに差分があれば、`status` と `next` は依頼を古いものとして扱います。ほかのチケットや作業ツリーの差分も数えます。初回合意で数えるのは `product-brief.md` とそのチケットの `scope.md` の差分で、ステージ済み・作業ツリー・未追跡の変更も含めます。どちらの依頼でも、`git commit --amend` で開いた commit にまとめた変更を数えます。開いたままなら、どのステップでも `needs:` に `request cancel <番号>` が出ます。閉じた依頼の返事は反映の対象から外れます。初回合意・完了承認の番では新しい依頼を開くよう案内します。見出しに `@<SHA>` が無いとき、またはその SHA の commit が clone に無いときは、HEAD からたどって `## <番号> open |` の見出しを足した最も古い commit の親から比べます。親の無い commit は空のツリーと比べます。commit の件名は判定に使いません。この方法で見出しがまだどの commit にも無い場合と、`request close` の commit が初めて見出しを入れた場合は、閉じたあとの変更で判定します。
- Stop hook は、返答の `<request>` の番号が、そのチケットの記録に開いている依頼としてあれば通します。記録に無い番号だけなら、1回止めて `request open` を求めます。調べるチケットがその checkout に無いとき（チケットを作る前の質問など）は、返答の `<request>` だけで通します。
- 返事を書くのは agent なので、記録は人が答えた証明にはなりません。開いている依頼があっても、全体試験を起こす前の検査と `ready` は行います。

## worker を起こす

読み手は `pdh.py next` が起こします。PM が自分で起こすときは、役割と依頼ファイルだけを渡します。どの engine で動かすか、prompt の渡し方、結果の受け取り先は [pdh_worker.py](pdh_worker.py) が決めます。`pdh.py worker` がその入口です。

```bash
python3 pdh/scripts/pdh.py worker start <役割> <依頼ファイル> [--name <名前>] [--pm-engine claude|codex] [--dry-run]
python3 pdh/scripts/pdh.py worker wait <名前> [--seconds 150] [--lines 8] [--ticket-dir <チケット>]
```

`start` は worker を切り離して起こし、すぐに返ります。`wait` は終わるまで最大 `--seconds` 秒待ち、1行目に状態を、続けて worker の出力の最後の数行を返します。`RUNNING` と `RESUMING`（終了コード 75）は失敗ではなく、同じコマンドをそのまま呼び直す合図です。出力は捨てません（終わり方と結果の場所は、1行目に出ます）。1回の待ち時間を長くすると、PM のシェルの制限時間に近づきます。

どのチケットの worker かは、`status` と同じやり方で決めます。`current-ticket` があればそのチケット、無ければ1件だけの候補です。start 済みのチケットを元の checkout から呼んだときは、`start` も `wait` もチケットの worktree で同じコマンドを実行し、最後に worktree の場所を `note:` で示します。候補が2件以上あるときは `wait` に `--ticket-dir` を渡します。`status` と `next` は、`--ticket-dir` 付きで呼ばれたときに、それを付けた `worker wait` のコマンドを返します。

| 役割 | 使う場面 | 既定の engine | 既定の effort |
| --- | --- | --- | --- |
| `implement` | 実装と試験 | PM と別 | `medium` |
| `review` | 差分や反例を読む読み手 | PM と同じ | `high` |
| `ac-read` | 合意の前に AC を読む読み手 | PM と同じ | `high` |
| `alternatives` | 別の進め方を返す読み手 | PM と別 | `medium` |

model は既定では指定せず、それぞれの CLI の既定を使います。読み手と実装の worker は、PM とは別に CLI を1回ずつ動かすので、チケット1件で PM の費用のほかに worker の費用と待ち時間がかかります（[known-limits](../docs/known-limits.md) に測った数字があります）。effort と model は下の設定で役割ごとに変えられます。どちらの CLI も sandbox と承認を外して起こします。読み手（`implement` 以外）は、対象の commit で作った専用の checkout（出力のディレクトリの `.tree/`、`git worktree add --detach`）で起こし、その中で動くコマンドには専用の `CODEX_HOME`（同じく `codex-home/`）を渡します（Claude は環境変数で、Codex は `shell_environment_policy` で。CLI 自身のログインには利用者のものを使う）。会話を再開するときは記録にある checkout の場所を使います。`worker start` は同じ役割の worker が動いている間はその役割を起こしません。対象のチケットが決まっている場合、読み手の checkout では、そのチケットのディレクトリに `scope.md` と `tests/` の下のファイルだけが残ります。終わりを受け取った `wait` が checkout を消し、checkout の変更と、利用者の設定（`settings.json` と `$CODEX_HOME/config.toml`。Codex が自分で足す project の信頼は除く）が起こしたときから変わったことを `note:` で知らせます。起こす CLI の環境変数 `PDH_WORKER` に worker の名前を入れます。製品の Stop hook はこの変数があると何もしないので、worker は返答を終えたところで終わります。

| `wait` の1行目 | 意味 | 終了コード |
| --- | --- | --- |
| `DONE` | CLI が 0 で終わり、結果が空でない。実装の worker の結果が `stop:` で始まるとき（AC・契約・公開する入口や権限の変更が要る、credential が無いなど、役割の文が挙げる場面）は、`note:` で知らせる。`status` も、そのあとに読み手を受け取るまで同じ `note:` を出し、`next` は読み手も全体試験も始めずに止まる（`reason=implement-stopped`） | 0 |
| `FAILED` | CLI が 0 以外で終わった。出力の末尾から、認証できていない・Codex の app-server を起こせない・`Operation not permitted` を見分けられたときは、2行目の `detail:` に原因と、PM を起こす側で許すことを返す | 1 |
| `KILLED` | signal で止められた。送り主の親子関係は `diag.txt` にある | 3 |
| `EMPTY` | CLI は 0 で終わったが、結果が空 | 4 |
| `LOST` | 終了コードを残さずに worker が消えた | 5 |
| `RUNNING` | 実行中 | 75 |
| `RESUMING` | Codex がモデルの混雑で止まり、同じ会話で再開している | 75 |

依頼を実行できなかったときは標準エラーに理由を出し、依頼ファイルや記録が無ければ 66、CLI が無ければ 69、同じ役割の worker が走っていれば 75、順序を外した起動なら 77、設定か PM の engine が決まらなければ 78 で終わります。

入口は次の場合に worker を起こしません。

- 同じ役割の worker が走っているあいだの、もう1つの worker。再開のあとに同じ仕事を二重に起こさないためです。
- worker の中（環境変数 `PDH_WORKER` がある）からの worker。`worker start` は 77、`next` は `error=from-worker` で断ります。全体試験は最後の版で `next` が回します。`status` や `request show` など、読むだけのものは通します。
- 人の返事つきの `first-agreement` が commit されていないチケットと、合意はあるが `./ticket.sh start` されていないチケットでの、実装（`implement`）の worker。`status`・`next` は、`--ticket-dir` でチケットを指定されても、start の前なら `./ticket.sh start <名前>` を返し、別の worktree で start 済みならその worktree で実行します。作業中のチケットを1つに決められないときも起こしません。`.pdh-config.json` に `"order_check": "warn"` を書くと、理由を標準エラーに出して起こします。既定は `"refuse"` です。読み手の役割には、この確認はありません。

### 役割ごとの割り当てを変える

製品のリポジトリ直下に `.pdh-config.json` を置いて commit します。書いたキーだけが既定を上書きします。PDH の更新はこのファイルを変更しません。

```json
{
  "pm_engine": "claude",
  "order_check": "refuse",
  "workers": {
    "implement": {"engine": "codex", "model": "<model 名>", "effort": "high"},
    "review": {"effort": "high"}
  }
}
```

`engine` は `claude`・`codex`・`pm`（PM と同じ）・`other`（PM と別）のどれかです。PM の engine は、`--pm-engine`、環境変数 `PDH_PM_ENGINE`、`.pdh-config.json` の `pm_engine`、CLI が自分の実行するコマンドに渡す環境変数（Claude Code は `CLAUDECODE`、Codex は `CODEX_THREAD_ID`）の順に調べ、最初に見つかったものを使います。最後の方法で印が両方あるか両方無いときは、理由を出して止まります。`engine` を `claude` か `codex` に固定した役割は、PM の engine が分からなくても起こせます。

完了承認の報告の書き方は `prompts.report`（空でない文字列の配列）で置き換えられます。[設定の例とデフォルト](../INSTALL.md#完了承認の報告を設定する)を参照してください。

### 記録と出力の場所

| 状況 | 記録 | worker の出力 |
| --- | --- | --- |
| 作業中のチケットがある | `tickets/<名前>/workers.json` | `tickets/<名前>/tmp/workers/<worker の名前>/` |
| チケットが無い | `.git/pdh-workers/workers.json` | `.git/pdh-workers/<worker の名前>/` |
| `next` が `start` の前のチケットで起こした | `tickets/<名前>/workers.json` | `tickets/<名前>/tmp/workers/<worker の名前>/` |

`start` の前に起こした worker の出力は `start` のあとも元の checkout に残り、チケットの worktree で動く PDH はそこから出力を読みます。

`workers.json` には worker ごとに、名前、役割、engine、model、effort、PM の engine、起こした時点の commit、依頼ファイルのパス（checkout 内なら相対パス、外ならファイル名）と SHA-256、開始と終了の時刻、終了コード、最後に見た状態、出力の場所、PDH の版が入ります。`next` が起こした worker には、何の仕事か（`kind`: `ac-read`・`alternatives`・`diff-full`・`diff-fix`・`counterexample`・`implement`）、チケット、差分の起点（commit または木の OID）も `base` に入ります。読み手には専用の checkout の場所（`tree`）、前の worker の会話を再開した worker には再開した相手の名前（`resumed`）も入ります。読み手を起こしたときの利用者の設定ファイルのパスと SHA-256 は、出力のディレクトリの `watched.json` に置きます。`wait` はそのファイルを読んで設定に変更があれば知らせます。会話を再開するときは、前の worker の出力（Claude は `stdout.txt` の `session_id`、Codex は `stderr.txt` の `session id:`）から会話の id を読みます。再開した worker は最初の会話の id を出力のディレクトリの `session.txt` に残し、次の再開ではそのファイルを使います。再開するのは、前の worker が `DONE` で、今と同じ engine で動き、出力のディレクトリから会話の id を読めるときです。再開した読み手の checkout は、回ごとに作り直しますが、場所は会話を始めた読み手の checkout と同じです（Claude は会話を、それを始めたディレクトリで探す）。終了コードと終了時刻は、終わったあとの `wait` が書き込みます。`wait` が `LOST` を返したときは、状態だけを `LOST` に書き換えます。`pdh.py status` はこの記録と出力のディレクトリを読み、走っている worker と、結果を受け取っていない worker を返します。名前は記録ファイルごとの連番なので、`status`・`next`・`wait` が読むのは、そのチケットの `workers.json` と `.git/pdh-workers/workers.json` だけです。ほかのチケットの同じ名前の worker は探しません。連番は、記録に無くても出力のディレクトリが残っている番号を飛ばします（`git stash -u` などで記録が巻き戻っても、次の worker を起こせます）。start の前のチケットでは、作業ツリーがそのチケットのベースのブランチにあるとき、`next` と `worker wait` は `workers.json` を書くたびにそのファイルだけを commit します。そのほかの場面では、チケットの `workers.json` はほかの記録と一緒に commit します。全体試験の前の検査と `ready` は、このファイルの変更を製品の変更として扱いません。全体試験の worker の記録と出力は worktree の Git ディレクトリに置きます。CLI の worker の出力ディレクトリには、渡した prompt（`prompt.md`）、結果（`result.md`）、標準出力と標準エラー、終了コード（`rc.txt`）が残ります。`next` は worker を起こしたあと最大 2 秒だけ待ち（環境変数 `PDH_NEXT_EARLY_SECONDS` で変えられる）、その間に 0 以外で終わっていれば `waiting=agent reason=worker-failed` と原因を返します（終わっていなければ `waiting=worker`）。記録を書き換えるときの lock は、チケットの worker ならチケットの `tmp/pdh-workers.lock`、チケットが無ければ `.git/pdh-workers.lock` です（worktree の外へ書けない sandbox の中でも、チケットの worker を起こせます）。`--pm-engine` は `next` も受け取り、起こす worker の入口へ渡します。チケットの `tmp/` が Git の無視対象でないときは、出力を `.git/pdh-workers/` に置きます。

切り離し、区切って待つ処理、Codex の混雑時の再開、`--resume <会話の id>` での前の会話の再開（codex exec は混雑時と同じ組み立てで `exec resume` に、claude は `--resume` を足す）は [spawn-worker.sh](spawn-worker.sh) が行います。再開の上限と待ち秒数は環境変数 `PDH_CODEX_RESUME_MAX`（既定 4）と `PDH_CODEX_RESUME_DELAY_SECONDS`（既定 60、以後は倍）で変えられます。

## 人のいない環境で動かす

製品のルートで PM の CLI を非対話で起こし、依頼を標準入力で渡します。あとのコマンドは対話のときと同じです。

```bash
claude -p --dangerously-skip-permissions < 依頼.md
codex exec --dangerously-bypass-approvals-and-sandbox - < 依頼.md
```

下の「実測」は 2026-12-02 に手元（macOS、Claude Code 2.1.332、codex-cli 0.166.0）で確かめたものです。worker の起動は、下の「Codex を PM にするときの sandbox」に書いた実走のほかは、偽の CLI で確かめました。GitHub Actions の上では確かめていません。

### PM の engine

`claude -p` と `codex exec` も、自分が実行するコマンドに `CLAUDECODE`・`CODEX_THREAD_ID` を渡します（実測）。その中から呼ぶ `pdh.py` には何も足しません。

workflow の step など CLI の外から `pdh.py worker start` を呼ぶと印が無く、78 で止まります（実測）。その job の環境変数に `PDH_PM_ENGINE=claude`（か `codex`）を置きます。`.pdh-config.json` の `pm_engine` でも通りますが、CLI の印より先に読まれ、対話の会話にも効きます。

### worker の engine と認証

既定では `implement` と `alternatives` を PM と別の engine で起こすので、両方の CLI と両方の認証が要ります。

| engine | 認証 |
| --- | --- |
| claude | 環境変数 `CLAUDE_CODE_OAUTH_TOKEN`（`claude setup-token` で作る）か `ANTHROPIC_API_KEY`（[Claude Code の文書](https://code.claude.com/docs/en/authentication)で確認） |
| codex | `CODEX_HOME`（既定 `~/.codex`）の `auth.json`。API key は `codex login --with-api-key` に標準入力で渡す（help で確認。実行は未確認） |

片方の CLI か認証しか無い環境では、製品の `.pdh-config.json` で全部の役割を PM の engine に寄せます（実測）。実装と読み手が同じ engine になります。

```json
{
  "workers": {
    "implement": {"engine": "pm"},
    "alternatives": {"engine": "pm"}
  }
}
```

寄せないまま起こすと、CLI が無ければ `start` が 69 で断り、CLI はあって認証が無ければ `wait` が `FAILED` を返します（実測）。

### Codex を PM にするときの sandbox

Codex CLI の sandbox の中から起こした worker は、同じ sandbox の中で動きます。下の「実測」は 2026-12-02 に手元（macOS、codex-cli 0.166.0）で、実走の担当が確かめたものです。

次の形で、実装の worker（claude）と読み手3回が動き、全体試験の記録まで着きました（実測、1回）。

```bash
TMPDIR=/tmp codex exec --disable shell_snapshot --sandbox workspace-write -c sandbox_workspace_write.network_access=true - < 依頼.md
```

```json
{"workers": {"review": {"engine": "claude"}, "ac-read": {"engine": "claude"}, "alternatives": {"engine": "claude"}}}
```

- 通信を許さない既定の `workspace-write` では worker は動きません（実測）。claude の worker は `Not logged in`、codex の worker は `failed to initialize in-process app-server client: Operation not permitted` で、起こした直後に終わります。`next` と `worker wait` は、この終わり方を `detail:` で返します。
- 読み手を claude に割り当てれば、`~/.codex` を書き込み可にしなくて済みます（実測）。入れ子の codex は `~/.codex` に書けないと起動しません。書き込み可にすると、PM が Stop hook の信頼の記録を書き換えられるようになります。
- sandbox の中では、別の session の process に信号を送れません（いる process は `Operation not permitted`、いない pid は `No such process`。実測）。`spawn-worker.sh` は断られた信号を「いない」と読みますが、`pdh_worker.py` が断られた process を「いる」と数えるので、`worker wait` は走っている worker に `RUNNING` を返します（直したあとの実走1回で、`wait` 3回とも `LOST` は出ていません。直す前は実走2回で `LOST` を返しました）。`LOST` と記録された worker も、あとで終了コード（`rc.txt`）が現れていれば、次の `wait` が `DONE`／`FAILED` に直します。`spawn-worker.sh` は変えていません。
- sandbox の中の worker は、worktree で commit できません（実測）。`.git/worktrees/<名前>/index.lock` を作れず、`.git` を書き込み先に足すだけでは書けませんでした。worker は DONE で終わり、変更は作業ツリーに残ります。`status`・`next`・`worker wait` が `note:` でそれを知らせるので、PM が内容を確かめて commit します（`worker wait` の `note:` を見て PM が commit するところまで、実走1回で確認）。
- PM の `git commit` は、sandbox の外へ出る許可を通して実行されます。この環境では `approvals_reviewer = "auto_review"` があって自動で通りました（実測）。
- sandbox の中では既定の `$TMPDIR` に書けず、`TMPDIR=/tmp` で通りました（実測）。`pdh.py` が一時ファイルを置くのはチケットの `tmp/` です（`pdh_coverage.py collect` の JUnit の出力先も、チケットの `tmp/` が Git の無視対象ならそこに置きます）。Stop hook が止めた回数を置くのは `$TMPDIR` で、書けないと hook は回数を数えられません（engine が `stop_hook_active` を渡すときは1回止めてから通し、渡さないときは止めずに通します）。
- `--disable shell_snapshot` を付けないと、`~/.zshrc` で export した変数が、`env -u` で外しても Codex のシェルから見える回がありました（実測）。
- `.pdh-config.json` は初回合意より前に commit しました。合意のあとに commit しても、ステップの判定では製品の差分に数えません。合意のあとに `pdh/` を更新しても実装を飛ばさないことは、実走で確かめてあります（1回）。全体試験を起こす前の検査や `ready` では差分に数えます。
- 今のステップが起こす役割（合意の前は `alternatives` と `ac-read`、実装は `implement`、差分レビューと反例は `review`）で、同じ仕事の worker が続けて 2 回、0 以外で終わると、`status` は人の番（10）を返し、原因を `missing:` に、`pdh.py request open` を `needs:` に返します。1 回目は既定の engine、2 回目は設定を1つ変えた試しです。`review` では反例と差分レビューの失敗を別々に数え、差分全体と修正の差分は同じ仕事として数えます。記録の無い `review` は `prompt.md` の資料の先頭から仕事を調べ、仕事が分からない worker は役割ごとにまとめます。出力のディレクトリ（`tmp/workers/<名前>/rc.txt`）も数えるので、`workers.json` の記録が消えていても人の番になり、記録の無い worker は `note:` に挙げます。

未確認: `auto_review` の無い環境、worker が自分で commit できる設定、`/tmp` 以外に置いた製品、全体試験より先。

### root で動かさない

Claude Code は Linux と macOS で、root か `sudo` での `--dangerously-skip-permissions` を拒みます（[Claude Code の文書](https://code.claude.com/docs/en/permission-modes)で確認。実行は未確認）。PM も worker もこの指定で起こすので、root でない user で動かします。文書は「認識した sandbox の中ではこの検査を飛ばす」とも書いていますが、何を認識するかは書いていません。環境変数 `IS_SANDBOX=1` で通す方法は公式の文書に無く、未確認です。Codex が root で拒むかも未確認です。

### Stop hook

| 起こし方 | 製品の Stop hook |
| --- | --- |
| `claude -p` | フォルダを信頼していなくても実行する（[Claude Code の文書](https://code.claude.com/docs/en/headless)で確認、実測）。その起動だけ止めるには `--settings '{"disableAllHooks":true}'` を付ける（実測） |
| `codex exec` | 信頼していない hook は黙って飛ばすので、新しい runner では実行しない（実測）。その起動だけ実行させるには `--dangerously-bypass-hook-trust` を付ける（実測） |
| `pdh.py worker` が起こした worker | hook が実行されても、`PDH_WORKER` があるので何もしない |

hook が働くと、agent の番か worker の終了待ちのまま PM が run を終えるのを止めます。人の番では、チケットの記録に人への依頼が無いとき（`status` の `asked: none`）だけ1回止めます。

人の番で Stop hook に止められずに run を終えるには、次のどちらかを使います。

- `pdh.py request open` で人への依頼を記録してから終えます。`status` が `asked: open` を返すときは、Stop hook は止めません。
- `claude -p` に `--settings '{"disableAllHooks":true}'` を付けると、その起動では製品のほかの hook と要約のあとの hook も止まります（要約のあとの hook については実測していません）。製品の設定で止める方法は [INSTALL.md](../INSTALL.md#stop-hook) にあります。

### 人の番

返事をする人がその場にいないので、`status` が 10（人間の番）を返したら、聞くことを人に届けて run を終え、返事を受けてから次の run で続けます。agent の判断は合意にも承認にもなりません。外の bot が依頼者の代わりに返す返事は、人の側の入力として扱います。

### worker を待つ

`worker start` は worker を別の session に切り離すので、起こした側が止められても worker は走り続けます（実測: 起こした側の process group を SIGKILL したあと、`wait` が `RUNNING`、のちに `DONE` を返した）。job や container が終わると worker も消え、結果は残りません（実測: worker のプロセスを SIGKILL すると `wait` は `LOST`）。

- `wait` が `RUNNING`・`RESUMING`（75）以外を返すまで run を終えない。
- 1回の `wait` は既定の 150 秒のまま呼び直す。延ばすと PM の CLI の1コマンドの制限時間に近づきます。
- job の timeout は、PM の作業と worker の所要時間を合わせたより長く取る。Stop hook が worker の終了待ちで止めるのは2時間までです。

CLI の外から待つ step は次の形です（実測。`bash -e` でも動く）。

```bash
export PDH_PM_ENGINE=claude
python3 pdh/scripts/pdh.py worker start review 依頼.md --name ci-review
while :; do
  rc=0
  python3 pdh/scripts/pdh.py worker wait ci-review || rc=$?
  [ "$rc" -eq 75 ] || break
done
exit "$rc"
```

## 命名規則・設定・旧版との互換性

| ファイル | 用途 |
| --- | --- |
| [check_ticket_name.py](check_ticket_name.py) | [ticket-name.sh](../checks/ticket-name.sh) が呼び出します。チケットのパスと、名前に含まれる作成日時・短い名前（slug）が命名規則に合っているかを調べます。 |
| [pdh-prose.txt](pdh-prose.txt) | `pdh.py` が読む設定です。説明の文書の外でも製品を変更したチケットでは、ここに載っている文書を直しても同じ製品版のテスト結果を使えます。製品の差分が説明の文書だけなら、文書やチケットの成果物を変えると、AC の証拠・反例・coverage・diff-review・`suite-pass`・`approval` を取り直します。現在の対象は `docs/known-limits.md` です。 |
| [pdh-stop-hook.py](pdh-stop-hook.py) | Claude Code と Codex CLI の Stop hook です。agent が返答を終えるときに `pdh.py status` を呼び、PDH のコマンドを実行した会話で、次が agent の番か worker の終了待ちなら終了を止めます。次が人間の番で、チケットの記録に人への依頼が無いとき（`asked: none`）は1回止めます。登録と外し方は [INSTALL.md](../INSTALL.md#stop-hook) にあります。 |
| [pdh-compact-hook.sh](pdh-compact-hook.sh) | Claude Code の要約のあとに、PDH のスキルを読み直して `pdh.py status` を実行するよう案内します。登録と外し方は [INSTALL.md](../INSTALL.md#要約のあとの-hook) にあります。 |
| [pdh-session-context.sh](pdh-session-context.sh) | stage 版から更新したプロジェクトの SessionStart フックが呼ぶ入口です（更新が、stage 版の `scripts/pdh-session-hook.sh` を呼ぶ行をこのファイルに向ける）。何もしません。 |
