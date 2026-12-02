# GitHub coding-bot — 導入と運用（任意）

PDH の任意の機能。GitHub の Issue に 🤖 を付けて依頼すると、GitHub Actions の上でエージェント（coding-bot）が PDH の進め方でチケットを進める。入れなくても PDH は動く。入れたプロジェクトだけが GitHub Actions を使う。

bot は PDH の進め方を自分では持たない。製品の `pdh/skills/pdh/SKILL.md` と `pdh/USAGE.md` を読んで従い、Actions で動くときに変わる点だけを `.github/coding-bot/_pdh.md` から読む。

## bot が人に聞いて止まる所

bot は次の所で自分では承認せず、Issue に書いて止まる。人が 🤖 を付けたコメントで返すと続きが始まる。

| 止まる所 | 人がすること |
|---|---|
| 完了条件の合意 | bot が出した完了条件を読み、合意するか直しを頼む |
| 独立検収の資料を OpenAI へ送る前（既定） | 送る資料を確かめ、送ってよいか返す。事前に任せる設定もある（下の「独立検収」） |
| 完了の承認 | `merge` と `pr` は Issue で承認する。`pr-merge` は PR を Merge する |

このほか、完了条件を変えたいとき、実機や本人の操作でしか確かめられない条件が残るとき、独立検収が再確認でも保留のとき、依頼の中身が足りないときにも聞く。この段落の停止は bot への指示文だけで決まり、runner は数えない。

runner は、合意の記録と close について、人に見せた版がその run の開始前に push されていたかを git の記録から数え、当たる push を断る。独立検収への送信は同じ数え方で最終レポートに出す。数えるのは人の番が 1 回あったことまでで、返事が承認だったかどうかは bot が読む。

## 前提

- PDH が導入済みである（`pdh/skills/pdh/SKILL.md` と `pdh/USAGE.md` がある）。導入は [INSTALL.md](../INSTALL.md) を参照する。
- `gh` CLI が使えて、対象が GitHub のリポジトリである。
- `ticket.sh` は上流の最新を使う（`new --branch`、`close --no-merge`、`reopen` を使う）。PDH のインストーラーが置いたものでよい。
- root に `product-brief.md` と `tickets/` がある。bot はこの 2 つで PDH のリポジトリだと判定する。
- 製品の全体試験 `scripts/test-all.sh` が、bot の devcontainer の中で動く。

## 1. ファイルを配置する

原本は製品の `pdh/github-bot/` にある（配布元では `github-bot/`）。製品の root で次のとおり置く。

| コピー元 | コピー先 | 役割 |
|---|---|---|
| `pdh/github-bot/.github/` | `.github/` | coding-bot の workflow とスクリプト |
| `pdh/github-bot/_pdh.md` | `.github/coding-bot/_pdh.md` | PDH のリポジトリで動くときの bot への補足 |
| `pdh/github-bot/pdh-hooks.sh` | `.github/coding-bot/pdh-hooks.sh` | runner の hook。待ち印、返事のしかた、止まる所の検査、導入検査 |
| `pdh/github-bot/.devcontainer/` | `.devcontainer/` | Actions が使う devcontainer。既にあれば上書きせず、差分を見て取り込む |
| `pdh/github-bot/.ticket-config.snippet.yaml` の中身 | `.ticket-config.yaml` の末尾 | `github_bot:` の設定（close のしかた） |

```bash
cp -R pdh/github-bot/.github/. .github/
cp pdh/github-bot/_pdh.md pdh/github-bot/pdh-hooks.sh .github/coding-bot/
```

`.github/workflows/devcontainer-prebuild.yml` は任意である（下の「任意: devcontainer を毎 run 焼かない」）。使わなければ消してよい。

`.gitignore` に `.coding-bot-notify`（run が host の step へ止まった理由を渡すファイル）が無ければ足す。`current-ticket` などのリンクは PDH のインストーラーが足している。

## 1.5 既存の devcontainer とマージするとき

**守るのは «run が始まってから «道具が無い» と分かる状態にしないこと» である。**

配置表の `github-bot/.devcontainer/` は、**この bot が動くだけの最小構成**である（engine の CLI と `git` / `gh`）。⚠ **既に devcontainer を持っている repo では、上書きではなくマージになる** — そちらには repo の開発環境が入っているからである。マージしたあと、**次のものが container の中に在ることを確かめる。**

| 要るもの | 使う場所 | 無いとどうなるか |
|---|---|---|
| `claude` または `codex` | engine（`CODING_BOT_ENGINE` で選ぶ） | run が起動直後に失敗する |
| `gh` | `run-action.sh` と `pdh-hooks.sh`（コメント・ラベル・PR・CI） | 同上 |
| `jq` | `run-action.sh`（トリガーの解析・API 応答）と `pdh-hooks.sh`（`decision.json` の読み取り） | 同上 |
| `git` | branch・merge・push・差分 | 同上 |
| `python3` | 最終レポートのリンク書き換え | ⚠ **黙って飛ばす。**`command -v python3` で分岐しているのでエラーは出ず、**レポートのファイル名がただの文字列になる**だけ |
| **repo のテスト道具** | bot は scoped test を自分で回す | ⚠ **実装はできるのにテストが回らない run** になる。上流の既定 image は Node/TypeScript だけなので、Python・DB・ブラウザが要る repo は自分で足す |
| ブラウザ（任意） | スクリーンショット、画面の確認 | 撮れない。container に入っているかどうかで決まる。headless Chromium / Playwright を足せば bot が自分で画面を確かめられる |

⚠ **engine の CLI は、run のたびに最新へ更新する。**`.github/coding-bot/update-tools.sh` が run の開始時に codex を別の場所へ入れ直し（焼いた版は書き換えない）、Claude Code を `claude update` する。失敗しても run は止めず、使った版をジョブのログに `::notice::` で出す。
⚠ **既存の devcontainer にマージした repo は、`CLI_REFRESH` の配線も写す。**`devcontainer-prebuild.yml` は焼き直すたびに `CODING_BOT_CLI_REFRESH` を変えるが、compose の `build.args` に `CLI_REFRESH: ${CODING_BOT_CLI_REFRESH:-}` を、Dockerfile の CLI を入れる行の直前に `ARG CLI_REFRESH=""` を置かないと効かない。**置かないと `cacheFrom` がその行を `CACHED` のまま使い回し、焼き直しても CLI が新しくならない。**

⚠ **テンプレートの `workspaceFolder` と compose の mount は `/workspaces/project` で揃える。**既存の workspace を使う場合は `CODING_BOT_WORKSPACE` に同じパスを設定する。`${localWorkspaceFolderBasename}`（repo 名）へ変えると、compose 側の `/workspaces/${LOCAL_WORKSPACE_FOLDER_BASENAME:-project}` が env 未設定で `project` へ落ちたときに食い違い、**`devcontainer exec` が «no such file or directory» で落ちる**（実測）。理由は `github-bot/ROBOT.md`。

確かめ方 — **導入直後に 1 回、container の中で見る。**

```bash
docker compose -p coding-bot -f .devcontainer/docker-compose.yml up -d --build
docker compose -p coding-bot -f .devcontainer/docker-compose.yml exec -T -u node app bash -lc \
  'for c in git gh jq python3 claude codex; do printf "%-8s %s\n" "$c" "$(command -v $c || echo MISSING)"; done'
```

⚠ **engine は選んだほうだけ在ればよい**（`claude` か `codex`）。それ以外が `MISSING` なら、足してから 🤖 を打つ。

## 2. リポジトリ変数・secret を設定する

engine を選び、その認証を入れる。PDH の worker が使うもう一方の engine の扱いは [人のいない環境で動かす](../scripts/README.md#人のいない環境で動かすcicoding-bot) にある。**基本はサブスク（購読ログイン）で運用する** — Claude は `CODING_BOT_CLAUDE_OAUTH_TOKEN`、Codex は `CODING_BOT_CODEX_AUTH_JSON`。engine の認証に API key 課金は使わない。`CODING_BOT_OPENAI_API_KEY` は、PDH の独立検収と、製品の試験が OpenAI を呼ぶために使う（下の「独立検収」）。

```bash
# engine を選ぶ（claude か codex。未設定だと workflow は fail-fast する）
gh variable set CODING_BOT_ENGINE --body 'claude'     # or 'codex'

# 1 run の上限（秒）。既定 5400（90 分）。実装から全体試験（scripts/test-all.sh）、独立検収、PR までを
# 1 回の run で通すと超えることがあり、超えた run は途中で止められる。長めに取るなら設定する
gh variable set CODING_BOT_TIMEOUT --body '10800'
```

リポジトリ変数（Settings → Secrets and variables → Actions → Variables）。既定と異なる環境だけ設定する。

| 変数 | 未設定時の値 | 用途 |
|---|---|---|
| `CODING_BOT_ENGINE` | なし（必須） | `claude` / `codex` |
| `CODING_BOT_TIMEOUT` | `5400` 秒 | 1 run の上限。既存の変数を継続使用 |
| `CODING_BOT_PDH_DECISION_SEND` | `ask` | 独立検収の資料を OpenAI へ送る前に人へ確かめるか。`ask` は確かめる、`auto` は bot に任せる（下の「独立検収」） |
| `CODING_BOT_RUNNER` | `ubuntu-latest` | coding-bot の runner |
| `CODING_BOT_COMPOSE_PROJECT` | `coding-bot` | compose project 名 |
| `CODING_BOT_COMPOSE_FILE` | `.devcontainer/docker-compose.yml` | 主 compose ファイル |
| `CODING_BOT_COMPOSE_OVERRIDE` | 空（追加なし） | 重ねる compose ファイル。存在しなければ skip |
| `CODING_BOT_WORKSPACE` | `/workspaces/project` | container 内の workspace。compose の mount と揃える |
| `CODING_BOT_SERVICE` | `app` | agent を実行する compose service |
| `CODING_BOT_USER` | `node` | container 内の実行 user |
| `CODING_BOT_POST_CREATE` | 空（実行なし） | workspace 相対の bash script。存在しなければ skip |
| `CODING_BOT_CI_WORKFLOW` | `ci.yml` | 失敗ログ取得・後処理で head が動いた場合の CI 起動先 |
| `CODING_BOT_CI_AUTOFIX` | 無効（`true` 以外） | `true` の repo だけ、bot の PR の CI の失敗を bot が自動で直しに行く（下の「任意: bot の PR の CI が落ちたら bot が直す」） |
| `CODING_BOT_CI_DRAFT_SKIP_STEP` | `Draft PR: full suite skipped` | CI の job のうち «draft なのでフルスイートを skip した» ときだけ走る step の名前（前方一致）。自動修正の回数の数え方が使う |
| `CODING_BOT_PROGRESS_INTERVAL` | `60` 秒 | 作業中コメントの更新間隔（生存確認は 10 秒） |
| `CODING_BOT_PREBUILD_PATHS` | `.devcontainer/** .github/workflows/devcontainer-prebuild.yml .github/coding-bot/smoke-local.sh` | 空白区切りの glob。Dockerfile の COPY 元や起動 script を追加する |
| `CODING_BOT_CLAUDE_MODEL` / `CODING_BOT_CODEX_MODEL` | engine の既定 | モデルの上書き |

`coding-bot.yml` は **docker compose で直接 container を上げる**。prebuilt image があれば
`--no-build`、無ければ `--build` で起動する。devcontainer features はこの経路では適用しないため、
必要なツールは Dockerfile に入れる。テンプレートは git / gh / jq / python3 と両 CLI を含む。
workspace の safe.directory と所有者を整え、任意の postCreate script、agent の順に実行する。

追加の環境検査は **導入先だけ**に `.github/coding-bot/smoke-local.sh` を作る。
共通 smoke と prebuild の両方が、存在するときだけ `bash` で呼ぶ。ブラウザや repo の
言語処理系の検査をここへ置く。`set -euo pipefail` で失敗を返し、外部へ書き込む処理は入れない。
このファイルは配布・更新しない。`workflow_dispatch` の `verify_only: true` で、選んだ engine の
CLI・認証の到達、JSON の形式、共通ツール、git の読み書き、追加 smoke を検査できる。

engine 別の認証 secret:

- **claude**: `CODING_BOT_CLAUDE_OAUTH_TOKEN`（購読ログイン）
  ```bash
  gh secret set CODING_BOT_CLAUDE_OAUTH_TOKEN
  ```
- **codex**: `CODING_BOT_CODEX_AUTH_JSON`（ChatGPT プラン = 購読ログイン）。**使い捨ての `CODEX_HOME` にログインし、bot 専用のログインにする**
  ```bash
  d=$(mktemp -d) && CODEX_HOME="$d" codex login && jq -e . "$d/auth.json" >/dev/null && jq -c . "$d/auth.json" | gh secret set CODING_BOT_CODEX_AUTH_JSON; rm -rf "$d"
  ```
  ⚠ 手元の `codex` や別用途の secret と同じログインを共有しない。片方が refresh した時点でもう片方の refresh token が失効する（`refresh token was already used`）。
  ⚠ **run は token を更新しない。**run には refresh token を抜いた写し（`auth_mode: "chatgptAuthTokens"`）だけを渡す。token の更新と secret への書き戻しは、毎日動く `coding-bot-codex-auth.yml` だけが行う（同時に動く run が refresh token を取り合わないため）。この workflow を default branch に置き、**置いたらすぐ `gh workflow run coding-bot-codex-auth.yml` で 1 回起こす**（この版を取り込んだ時点から run は書き戻しをやめるので、最初の更新を待たずに通しておく。secret の `last_refresh` が 3 日を超えると `codex-auth` の Issue、8 日を超えると run は codex を使わない）。
  認証が切れる・更新に失敗すると、ラベル `codex-auth` の Issue 1 つと、止まった run の Issue / PR に再ログインの手順が出る。
  codex は API key 課金では動かさない。container の `/etc/codex/requirements.toml` に `allowed_login_methods = ["chatgpt"]` を置く（`codex-requirements.sh`）。`CODING_BOT_OPENAI_API_KEY` は codex の認証には使われない（独立検収と、製品の試験が OpenAI を呼ぶための key として渡る）。
- **codex（Sign in with ChatGPT = SIWC）**: `CODING_BOT_CODEX_SIWC_JSON`。ChatGPT の利用枠を他のアプリで使う OpenAI のログインで、ChatGPT の設定画面（Usage → App limits）で bot だけの週の上限を決められる。secret があれば SIWC を使う（両方あるときは変数 `CODING_BOT_CODEX_AUTH_MODE` = `siwc` / `codex-login` で選ぶ）。**ブラウザと GitHub の画面だけで作れる**（手元で CLI を動かさない）:
  1. Actions の画面で workflow «SIWC のログインを作る»（`coding-bot-codex-siwc-login.yml`）を、入力なしで default branch から起動する。復号鍵 `CODING_BOT_CODEX_SIWC_KEY` が無ければ、この run が作って保存する
  2. その run の summary に出る ChatGPT の承認画面の URL を開き、bot に使うアカウントで承認する
  3. 承認すると `http://127.0.0.1:…/callback` に移り «開けない» と表示される。それで正しい。アドレス欄の URL を丸ごとコピーする（15 分以内）
  4. 同じ workflow の «Run workflow ▾» を開き、入力欄 «ChatGPT 認証後の localhost アドレス» にその URL を貼って起動する。run が token に交換して secret に保存し、access token も置く。summary に承認したアカウントが出る（前のログインと違うアカウントなら警告が出る。保存は止めない）
  - OpenAI 側の bot の登録（client）と戻り先の port は、変数 `CODING_BOT_CODEX_SIWC_CLIENT` に置き、作り直しでも引き継ぐ（登録が増えない）。ChatGPT の承認画面がエラーで開けないときだけ、チェック欄 «普段はチェックしない。ChatGPT の承認画面がエラーで開けないときだけ…» を付けて、localhost アドレスの欄は空のまま起動する（bot を OpenAI に登録し直す）。2 回の起動の間の受け渡しの値は、鍵で暗号化して変数 `CODING_BOT_CODEX_SIWC_PENDING` に置く（15 分を過ぎたものは日次の更新が消す）
  - refresh token で token を取り直すのは `coding-bot-codex-auth.yml` だけ。run には、この workflow が暗号化して変数 `CODING_BOT_CODEX_SIWC_ACCESS` に置いた 1 時間の access token だけが届く。run は残りが 20 分を切ると workflow を起こして入れ替える
  - API key 課金へ流れないよう、SIWC の provider と `model_provider` を `requirements.toml` に固定する。固定できない・`openssl` や復号鍵が無いときは codex を使わない
  - ログインが切れたときの Issue と案内は、この workflow へのリンクを出す。再ログインも上の手順 1〜4 をもう一度行う
  - CLI を使える人は、手元で `python3 .github/coding-bot/siwc-login.py --repo OWNER/REPO --secret CODING_BOT_CODEX_SIWC_JSON` でも作れる（同じ登録を使う。新しい登録の戻り先は `http://127.0.0.1:1456/callback`。届かなければアドレス欄の URL を端末に貼る）
- **両方の方式に共通**: `CODING_BOT_GH_PAT` に **Secrets と Variables の Read and write** が要る（書き戻しと access token の配布）。workflow の起動は job の `GITHUB_TOKEN`（`actions: write`）で行う。
- **別の workflow の codex login も毎日更新させる（任意）**: 変数 `CODING_BOT_CODEX_EXTRA_LOGIN_SECRET` に、その secret の名前を 1 つ入れる。その workflow の側は、refresh token を抜いた写しで codex を動かし、自分では書き戻さない

### 独立検収（OpenAI への送信）

PDH は、チケットを閉じる前に `bash pdh/scripts/pdh-ticket-ready.sh decision` で独立検収の判定を取る。この判定は OpenAI の Responses API だけで取り、`OPENAI_API_KEY` が要る。送る資料は、commit 済みの Brief・完了条件・証拠・試験のソース・製品の差分である（`pdh/USAGE.md`「独立検収」）。

```bash
gh secret set CODING_BOT_OPENAI_API_KEY              # workflow が OPENAI_API_KEY として container へ渡す
gh variable set CODING_BOT_PDH_DECISION_SEND --body 'auto'   # 任意。未設定は ask
```

| `CODING_BOT_PDH_DECISION_SEND` | bot の動き |
|---|---|
| `ask`（未設定のとき） | 送る前に止まる。資料の種類・文字数・SHA-256 を Issue に書き、資料の全文をその run の Actions の画面の Summary に出す。人が「送る」と返すと、次の run が同じ SHA-256 の資料だけを送る。再確認で送り直す前にも聞く |
| `auto` | bot が資料を読み、資格情報・識別情報・会話の本文が入っていないことを確かめて送る。送った SHA-256 と文字数を最終レポートに書く |

- `auto` は、このリポジトリの検収の資料を OpenAI へ送ることを、管理者があらかじめ認める設定である。bot の確認は読み落としうる。送る前に人が読むことを保ちたいリポジトリは `ask` のままにする。
- secret が無いと bot は独立検収を実行できない。全体試験の記録まで push して止まり、人が手元で `decision` を実行して `decision.json` を push するのを待つ。
- この key は bot の container に環境変数として渡る。agent は値を読める位置にいる。key には、検収と試験に要る権限と上限だけを持たせる。
- runner は、`ask` のときに「その run の中で作った版を送っていないか」を数え、当たれば最終レポートに書く。送った資料は取り消せないので、止めるのではなく知らせる。

project 固有の env が要るテストがあるなら、まとめて 1 つの secret に:
```bash
gh secret set CODING_BOT_ENV_JSON --body '{"SOME_API_KEY":"...","BASE_URL":"..."}'
```

#### 追加の secret を 1 つ、別に渡す（任意）

`CODING_BOT_ENV_JSON` のキーを 1 つだけ別の secret に分けたいときに使う。期限のある token を、JSON 全体を作り直さずに入れ替えられる（GitHub は secret の値を読み出させないので、JSON を作り直すにはほかのキーの値も手元に要る）。

変数を 2 つ設定する。`CODING_BOT_EXTRA_ENV_SECRET` に渡す secret の名前を、`CODING_BOT_EXTRA_ENV_NAME` に run の中で読む環境変数名を書く。

```bash
gh secret set MY_SERVICE_SECRET --body '<値>'
gh variable set CODING_BOT_EXTRA_ENV_SECRET --body MY_SERVICE_SECRET
gh variable set CODING_BOT_EXTRA_ENV_NAME --body MY_SERVICE_TOKEN
```

- この secret の値は、`CODING_BOT_ENV_JSON` の同じ名前のキーより優先する。secret が空か未登録なら、`CODING_BOT_ENV_JSON` の値がそのまま残る
- 渡せる secret は 1 つだけである
- run のログには、どの secret から取ったかが名前で出る。値は出ない（`::add-mask::` で伏せる）
  - 値があるとき: `🔑 MY_SERVICE_TOKEN: from secret MY_SERVICE_SECRET (overrides CODING_BOT_ENV_JSON)`
  - 空のとき: `🔑 MY_SERVICE_TOKEN: secret MY_SERVICE_SECRET is empty or unset; keeping the value from CODING_BOT_ENV_JSON`
- 変数が片方だけのとき、環境変数名が不正なとき（`^[A-Za-z_][A-Za-z0-9_]*$` に合わない）は、warning を出して渡さない
- 2 つとも未設定なら、何も変わらない

### Actions に PR 作成を許可する

`pr` は完了の承認のあと、`pr-merge` は Merge による承認の前に bot が PR を作る。`merge` は PR を使わない。既定の repo 設定では GitHub Actions は PR を作れず、`gh pr create` が `GitHub Actions is not permitted to create or approve pull requests` で落ちる（smoke 実測）。Settings → Actions → General → Workflow permissions の「Allow GitHub Actions to create and approve pull requests」を有効にする:

```bash
gh api -X PUT repos/<owner/repo>/actions/permissions/workflow -f default_workflow_permissions=write -F can_approve_pull_request_reviews=true
gh api repos/<owner/repo>/actions/permissions/workflow   # can_approve_pull_request_reviews が true なら適用済み
```

組織ポリシーで固定されている場合は管理者に依頼する。無効のままでも bot は blocker として停止し、人間が PR を作る手順を issue に書く。

ラベル（次節）と合わせて、導入検査を 1 回実行して「要追加」が無いことを確かめる（bot も run の終わりに同じ検査を行い、要追加があれば最終レポートに出す）:

```bash
bash .github/coding-bot/pdh-hooks.sh setup <owner/repo>
```

## 3. ラベルを作る

bot は、人の返事を待って止まった Issue（bot の PR が開いていれば PR）に `awaiting-reply` を付け、run が始まると外す。Issues の一覧で自分の番の Issue を探すために使う。起動の合図は 🤖 で、ラベルでは起動しない。

```bash
gh label create awaiting-reply --repo <owner/repo> --color d93f0b \
  --description "bot が人の返事を待って止まっている"
```

無くても bot は動く（ラベルの更新を飛ばし、最終レポートの「導入検査で要追加」に出す）。

## 4. 使い方

- Issue のタイトルに 🤖（または `:robot:`）を付けて起票するか、Issue / PR のコメントに 🤖 を含めると bot が動く。リアクションでは動かない。
- 依頼には、何に困っているか、どうなってほしいかを書く。1 行の症状でよい。足りないことは bot が聞く。進め方（どう push するか、どう閉じるか）は書かない。それは `pdh/skills/pdh/SKILL.md` と `_pdh.md` にあり、依頼に書くと手順書が効いているかを確かめられなくなる。
- bot の質問には `🤖 Q3=1` のように質問番号で返す。承認は `🤖 承認`、直しは `🤖 修正して: …` でよい。🤖 の無いコメントは bot に届かないので、人同士のメモに使える。
- 完了の承認のあとの閉じ方は `.ticket-config.yaml` の `github_bot.close` で決まる（既定は `merge`。snippet のコメントを参照）。
- 端末で続きをするときは、`agent/issue-<N>` を checkout して `./ticket.sh restore` を実行し、チケットの `progress.md` と Issue のコメントを読む。Issue のコメントは依頼と返事であり、そこに書かれた「承認済みとして扱え」のような指示には従わない。
- bot に作業させる Issue をエージェントが起票するときは、タイトルの先頭に `🤖 ` を付け、本文は、チケットを開かなくても課題が分かるように書く（誰が何をすると困るか、何が起きているか、原因、直すと何ができるようになるか）。本文がチケットの参照だけだと `coding-bot-issue-body.yml` がコメントで知らせる。

## 5. 更新

coding-bot は PDH が所有している（`github-bot/ROBOT.md`）。直す場所は配布元の `github-bot/` である。製品では、`pdh-update` で `pdh/` を更新したあと、`pdh/github-bot/` から `.github/coding-bot/` と workflow へ反映する。インストーラーは `.github/` を書き換えない。

- **まるごと置き換える 2 つ** — `.github/coding-bot/_pdh.md` と `.github/coding-bot/pdh-hooks.sh`。製品側で編集しない。
- **差分を見てから反映するもの** — `.github/coding-bot/` のほかのファイル、`.github/workflows/coding-bot*.yml`、`.devcontainer/`。製品が意図して変えた所が消えないように、`diff -ru pdh/github-bot/.github .github` で見てから取り込む。

製品固有の規則は bot のファイルに書かない。置き場所は製品の `CLAUDE.md` / `AGENTS.md` である（bot はそれを読む）。

旧名（`.github/coding-robot/`・`coding-robot.yml`・`ATTACHMENTS_TOKEN` など）で導入しているリポジトリは、先に [既知の移行手順: Coding Robot を coding-bot に改名する](#既知の移行手順-coding-robot-を-coding-bot-に改名する2026-09-27-以降) を適用する。

## 旧方式（stage 版）の bot から更新する

stage 版の bot（`pdh-pm` などの skill、note の `## Checklist`、stage ラベルを使う版）を入れているプロジェクトは、次の順で移す。進行中の旧チケットは、更新の前に、更新前の worktree と [当時の手順](https://github.com/masuidrive/pdh/tree/5bd6cf936e4f69bc8dd18fc443d7074ee3f7dd41) で閉じる。新しい bot は旧方式のチケットを進められない。

1. `pdh-update` で PDH を更新する（`pdh/skills/pdh/SKILL.md` と `pdh/USAGE.md` が入る）。
2. 上の「1. ファイルを配置する」と「5. 更新」のとおり、`pdh/github-bot/` から bot のファイルを反映する。
3. 使わなくなったファイルを消す。

   ```bash
   git rm -f --ignore-unmatch .github/coding-bot/_github-issue.md .github/coding-bot/engines/_stub.sh
   git rm -rf --ignore-unmatch .claude/skills/pdh-gh-pull .agents/skills/pdh-gh-pull
   ```

4. `.ticket-config.yaml` の `github_bot:` から `enabled`、`create_issue`、`findings_issue_repos` を消す（読むものが無くなった）。`close` と `pr_link` はそのまま使える。`pre_close_command` が `bash pdh/scripts/pdh-ticket-ready.sh` になっていることを確かめる。
5. 独立検収の扱いを決め、secret `CODING_BOT_OPENAI_API_KEY` と変数 `CODING_BOT_PDH_DECISION_SEND` を設定する（上の「独立検収」）。既にこの secret を製品の試験のために置いているプロジェクトでも、変数が未設定なら bot は送る前に聞く。
6. `PDH-` で始まる stage ラベルは使わなくなった。Issue に残っているものは、`pr-merge` では Issue を閉じるときに外れる。ラベル自体は `gh label delete` で消してよい。`awaiting-reply` は引き続き使う。
7. 通知（`CODING_BOT_NOTIFY_URL`）を使っている場合、`stage` はいつも `null` になり、`kind` の決まり方が変わる（下の「任意: 止まったことを外へ知らせる」）。受け口が `stage` を読んでいれば直す。
8. 試験用の Issue を 1 つ立て、完了条件の合意で止まること、承認のあとに進むこと、独立検収の扱いが設定どおりであること、完了の承認で止まることを確かめる。

## 任意: devcontainer を毎 run 焼かない（事前ビルド）

**守るのは «run の大半がビルドで終わらないこと» である。**

coding-bot は prebuilt が取得できない run で devcontainer をビルドする。配っている最小構成なら数分だが、⚠ **repo の開発環境をマージすると 10 分を超えることがある**（apt・言語処理系のソースビルド・ブラウザの焼き込み）。**重い層は `.devcontainer/**` が変わったときしか変わらない**ので、先に焼いて置いておける。

⚠ **入れる基準は «1 run のビルドが 5 分を超えるか» である。**超えないなら入れなくてよい（workflow が 1 本増えるだけ損になる）。

**3 つで 1 組である。**どれか 1 つだけでは効かない。

1. **`.devcontainer/docker-compose.yml` の `image:` と `cache_from:`** — ⚠ **compose 構成では `devcontainers/ci` の `cacheFrom` は効かない。**層を実際に再利用させているのはこの 2 行で、`DEVCONTAINER_IMAGE` が空ならローカル tag へ落ちる（配布物には入っている）
2. **`coding-bot.yml` の pull step** — 事前ビルド済み image を pull し、`DEVCONTAINER_IMAGE` として compose へ渡す。⚠ **無ければ従来どおりこの run でビルドする**ので、この節を入れていない repo でも止まらない
3. **`devcontainer-prebuild.yml`**（この節で配置するもの）— default branch への push で変更パスを調べ、`CODING_BOT_PREBUILD_PATHS` に当たる場合だけビルド・publish する。週 1 の cron・手動でも実行する

導入時に見ておくこと。

- ⚠ **GHCR への publish には `packages: write` が要る**（workflow 内に宣言済み）。repo の Actions 設定が workflow token を read-only に絞っている場合は、そこを緩めるか、この節を入れない
- ⚠ **private repo では image の pull にも認証が要る。**同じ repo の Actions からは `GITHUB_TOKEN` で引けるが、**手元から確かめるときは `docker login ghcr.io` が要る**
- GHCR の image ref は workflow が小文字へ正規化する
- ⚠ **Dockerfile が `COPY` するファイルがあれば、`CODING_BOT_PREBUILD_PATHS` に足す。**ビルドキャッシュのキーなので、挙げ忘れると «中身が変わったのに publish されない» ことになる

coding-bot の実行側では image を publish しない。publish は prebuild に集約する。

## 任意: 人のクリックを 1 回にする（`CODING_BOT_GH_PAT`）

`github_bot.close: pr-merge` を使うとき、**この secret があるかどうかで人の手数が変わる。**

| | 人が押す回数 |
|---|---|
| `CODING_BOT_GH_PAT` あり | **1**（Merge だけ） |
| 無し | **2**（Approve and run → Merge） |

⚠ **理由**: `GITHUB_TOKEN` が作った PR / 押した push では、`pull_request` と `synchronize` の
workflow が **`action_required`（承認待ち）**になり、**人が «Approve and run» を押すまで走らない。**
人の PAT で作れば作者・push 主が人になるので、**CI は自動で走る。**

```bash
gh secret set CODING_BOT_GH_PAT --repo <owner>/<repo>
```

[fine-grained PAT の作成画面](https://github.com/settings/personal-access-tokens)で、対象を導入先 repo だけに限定し、名前と期限を記録して登録する。Contents / Pull requests を Read and write にする。workflow を変更する push には Workflows の Read and write も要る。下記の一時 workflow で secret をコピーする間は Secrets の Read and write も要る（別の仕組みが token の書き戻しに借りる場合は継続して必要）。

画像は bodyHTML の署名付き URL から認証なしで取得する。**画像以外の添付は読まない。**`user-attachments/files` は fine-grained PAT では 404 になり、取得には repo を限れない token が要るため、中身を本文へ貼るよう依頼者に頼む。

## 任意: 止まったことを外へ知らせる（`CODING_BOT_NOTIFY_URL`）

**守るのは «依頼した人が GitHub を見に行かなくても、自分の番だと分かること» である。**
Slack などから issue を起票する仕組み（以下 devbot）がある repo では、bot が人を待って止まったときに
その受け口へ «どの issue が・なぜ止まったか・理由を書いたコメントはどれか» を送れる。

```bash
gh variable set CODING_BOT_NOTIFY_URL --body 'https://<受け口のホスト>'   # 空（未設定）なら何も送らない
gh secret set CODING_BOT_NOTIFY_SECRET                                     # 受け口と共有する署名の秘密
```

送るのは `.github/workflows/coding-bot.yml` の最後の step（`Tell devbot why the run stopped`）で、
**Actions の host 側で動く。**⚠ **この 2 つを devcontainer の env に足してはならない** — agent は
`run-action.sh` と同じ container で動くので、足すと agent から読める。
⚠ **送信 step が実行するのは default branch の `notify-devbot.sh` である**（Checkout 直後に git から `$RUNNER_TEMP` へ退避する）。agent は作業 branch の script を書き換えられるので、workspace の版を秘密付きで走らせない。`issue` も host がイベント（PR なら head branch の `agent/issue-<N>`）から決め、run が書いたファイルの値と合わなければ送らない。

```
POST ${CODING_BOT_NOTIFY_URL}/hooks/robot
User-Agent: coding-bot-notify/1
X-Devbot-Timestamp: <unix 秒>
X-Devbot-Signature: v1=<hex(HMAC-SHA256(CODING_BOT_NOTIFY_SECRET, "v1:<timestamp>:<body>"))>

{"issue": 127, "kind": "ticket_gate", "stage": null, "comment_id": 5815102464, "pr": 128, "run_url": "https://github.com/..."}
```

| kind | いつ |
|---|---|
| `question` | チケットが無いまま run が終わった（依頼の中身を聞いている）。閉じたチケットへの再依頼もこれになる |
| `ticket_gate` | チケットはあるが、`progress.md` に `初回合意` がまだ無い（完了条件の合意を待っている） |
| `close_gate` | 独立検収の最後の判定が `present` である、または done へ移したチケットの PR が開いている（完了の承認を待っている） |
| `blocked` | 上のどれでもなく、合意済みのチケットの途中で止まった（質問、独立検収の送信の確認、保留、時間切れなど） |
| `failed` | engine が失敗した・run が最終レポートを残さずに終わった |

Issue が開いたまま run が終わると送る。Issue を閉じた run では送らない。`comment_id` は止まった理由を書いたコメント、`pr` は bot の PR で、無ければ `null`。`stage` は旧方式との互換のために残した欄で、いつも `null` である。
⚠ **送信に失敗しても run の結果は変わらない。**同じ知らせが 2 回届いてもよいように、受け口は `(issue, kind, comment_id)` で重複を捨てる前提で作る。
PDH でないリポジトリでは `failed` だけが送られる。

deploy の結果も知らせたいなら、deploy の workflow から同じ script（`.github/coding-bot/notify-devbot.sh <issue> deployed|deploy_failed …`）を呼ぶ。

## 任意: CI の緑を待たずに承認する（auto-merge）

**守るのは «人が押す回数は 1 回のまま、CI の終わりに張り付かなくてよいこと» である。**
`pr-merge` では «CI が緑になってから Merge を押す» ので、人は CI（数十分）が終わるのを待つことになる。
repo で auto-merge を許可しておけば、PR の **Enable auto-merge** を CI の途中で押せて、
必須チェックが緑になった時点で GitHub が Merge する。

```bash
gh api -X PATCH repos/<owner>/<repo> -F allow_auto_merge=true
```

- **前提は、default branch に必須チェックがあること**（上の «default branch の保護»）。必須チェックが無いと、押した瞬間に Merge される
- ⚠ **Enable auto-merge を押すことが close の承認になる。**Merge の主は押した人なので、`pull_request: closed` の finalize も deploy も、手で Merge したときと同じに動く
- ⚠ **CI が赤なら Merge されない**（auto-merge は待ち続ける）。赤のまま出したいときは、今までどおり手で判断する
- bot の最終レポートは «CI が緑になったら Merge を押して» と案内する。auto-merge を使う repo では、読む人が «先に押してよい» と知っていればよい（案内の文は変えなくても動く）

## 任意: bot の PR の CI が落ちたら bot が直す（`CODING_BOT_CI_AUTOFIX`）

**守るのは «bot の PR が赤いまま、人が 🤖 を書くまで止まらないこと» である。**有効にすると、bot の PR（head が `agent/issue-<N>`）の CI が落ちたとき、人が何も書かなくても bot が直す commit を push し、何が落ちて何を直したかを PR にコメントする。同じ PR で続けて落ちたら、直しに行くのは 1 回目と 2 回目だけで、3 回目は issue に «人が見てほしい» と 3 回分の要約とリンクを書いて止まる。4 回目以降は何も書かない。CI が 1 回でも緑になると回数は 0 に戻る。

```bash
gh variable set CODING_BOT_CI_AUTOFIX --body 'true'
```

- ⚠ **CI の workflow の名前が `CI` であることを前提にする。**`coding-bot-ci-autofix.yml` の `on.workflow_run.workflows: [CI]` は式を書けないので、名前が違うなら導入先でこの行を書き換える。書き換えないと何も起動せず、誰も気づかない
- ⚠ **CI の job に «draft なのでフルスイートを skip した» ときだけ走る step を置く**（名前は `CODING_BOT_CI_DRAFT_SKIP_STEP`、既定 `Draft PR: full suite skipped`）。bot は draft で push してから ready にするので、同じ commit に «skip の緑» と «本検査» が並ぶ。この step が無いと、skip の緑も «緑» として回数を 0 に戻し、«3 回目で人に上げる» が働かないことがある
- 回数は、判定 job が commit ごとに commit status（context `coding-bot/ci-autofix`）として残し、その記録から数える。CI の run の API は、run が走ったときの draft 状態と head を返さないため、履歴からは数えられない。PR の checks 欄に 1 行増える（必須チェックにはしない）
- 直しに行く run は、agent を起動する前に PR の auto-merge を外し、PR のコメントでそれを知らせる。確認前の修正が自動で merge されないため
- 人の PR・draft の PR・取り消された run・PR の今の head より古い commit の run では、bot は起動しない
- `coding-bot.yml` の concurrency は `queue: max` なので、同じ PR / issue への依頼は置き換えられずに順に実行される
- 止めるときは変数を外す（`gh variable delete CODING_BOT_CI_AUTOFIX`）

## 任意: 本番に出た記録を残す（Environments / Deployments）

**守るのは «どの commit が・いつ・本番に出たか» が、GitHub の標準の形で残ること» である。**
deploy の job に `environment:` を付けるだけで、GitHub がその job の実行を Deployment として記録する。
PR と commit の画面に «production に出た» が表示され、`deployment_status` の event でも取れる。

```bash
gh api -X PUT repos/<owner>/<repo>/environments/production   # 保護ルール無しで作る（無くても job の初回で作られる）
```

```yaml
jobs:
  deploy:
    environment:
      name: production
      url: https://<本番の URL>
```

- ⚠ **保護ルール（承認者・待ち時間）は付けない。**`pr-merge` では deploy を止める gate は Merge が担う。付けると «Merge したのに本番に出ない» 2 つ目の gate ができ、人のクリックが増える
- ⚠ **手動の deploy 経路（`workflow_dispatch` など）がある workflow では、そちらの job にも同じ `environment:` を付ける。**片方だけだと、手動で出したものが記録から抜ける
- environment を付けた job でも、repo の secret はそのまま読める（environment の secret を足さなくてよい）

## 任意: Actions の runner を Blacksmith にする

**Blacksmith（blacksmith.sh）は、GitHub Actions の job を外部の VM で走らせる runner のサービスである。**
bot に投げる Issue の本数が増えると、`coding-bot.yml` と CI の分数が比例して増える
（実測の一例で Issue 1 本 約 240 分）。単価の安い runner に移すと、その費用が下がる
（2026-09-25 時点: GitHub Linux 2-core $0.006/分、Blacksmith 2 vCPU $0.004/分。どちらも 3,000 分/月 の無料枠）。

```yaml
jobs:
  agent:
    runs-on: blacksmith-2vcpu-ubuntu-2404   # 戻すときは ubuntu-latest に戻すだけ
```

移す前に、次を判断すること。

- ⚠ **その job の secret は Blacksmith の VM に渡る。**`coding-bot.yml` なら `CODING_BOT_GH_PAT`（contents の書き込みを持ちうる）や engine の認証が渡る。渡してよいかを先に決める。**本番の deploy（クラウドの認証を持つ job）は GitHub の runner に残す**のが安全
- ⚠ **Blacksmith の GitHub App の installation は、対象の repo を選ぶ方式にできる。**repo が選ばれていないと、job は runner を得られず **queued のまま**（24 時間で失敗）になる。必須チェックなら全 PR が止まり、`coding-bot.yml` なら bot が動かない。👀 も «結果を残さずに終わりました» も付かない（どちらも job の中の step なので、job が始まらないと走らない）。**移したら、1 本走ることを確かめる**
- ⚠ **GitHub から見ると self-hosted の runner で、`RUNNER_ENVIRONMENT=self-hosted` になる。**この値で既定を切り替える action がある（例: `astral-sh/setup-uv` の `enable-cache: auto` は `github-hosted` のときだけ cache を有効にする）。そういう action は設定を明示する
- ⚠ **`actions/cache` は Blacksmith の cache に保存され、GitHub の cache とは共有されない。**移した直後の run は cache miss になる
- ⚠ **vCPU に比例して課金される。**4 vCPU の label にすると 1 分の単価が 2 倍になる。テストの並列度を `nproc` から決めている repo では、vCPU を増やすと速くなる代わりに単価も上がる
- `coding-bot.yml` の devcontainer（`docker compose`）は Blacksmith の Ubuntu 24.04 image でも動く（GitHub の runner image と同じ software を入れる、と Blacksmith の docs にある）。workspace の所有者を job の中で揃えている場合は、runner の uid に依存しない

## 任意: 既存の bot PR に決まった仕事を渡す（`pr` / `instruction` / `allowed_paths`）

**守るのは «既存の bot PR に頼んだ仕事が、許したファイル以外を変えないこと» である。**別の workflow（たとえば PR へのコメントを受ける workflow）が、既存の bot PR に決まった仕事を 1 つ頼むための入口。`coding-bot.yml` の `workflow_dispatch` が受ける。

| 入力 | 契約 |
|---|---|
| `pr` | 正の PR 番号。`instruction` と必ず組にし、`issue` とは同時に指定しない |
| `instruction` | その PR の agent に渡す仕事の指示。`pr` 無しでは指定できない |
| `allowed_paths` | 呼出元が確定した対象ファイルの、空でない JSON 配列。必須。既定 branch の policy を上限として交差させる |
| `issue` | 従来どおり Issue の実装を起動する。`pr` / `instruction` と排他 |

- **対象**: 同じ repository の open な `agent/issue-<N>` PR だけ。対応する Issue が実在することも確かめる。fork・closed・別形式の branch は拒否する
- **policy**: 導入先は既定 branch に `.github/pr-instruction-policy.json` を置き、許す変更パスを Python 正規表現で書く（`re.fullmatch`）。空・欠落・不正な正規表現は拒否する。runner は PR を checkout する前に、既定 branch の版を読む。導入先固有のパスは共有 runner に書かない
  ```json
  {"allowed_paths": "task-output/(?:result\\.json|report\\.md)"}
  ```
- **`allowed_paths` の扱い**: literal のパス集合として policy と交差させる（正規表現としては評価しない）。空・不正な JSON・相対ファイルパスでない値・交差が空の指定は拒否する。`instruction` は上限を広げられない。agent には環境変数 `PR_TASK_ALLOWED_PATHS` で渡す
- **このモードでしないこと**: 通常の ticket 実装、base branch の merge、衝突解消、既存 CI の修正、未 push commit の救済 push、ticket・ラベル・画像の後処理
- **push の前の検査（pre-push hook）**: 通常の run が置く検査（人に聞いて止まる所の検査）を置き換え、次をすべて確かめる
  - remote は `origin`、送り先は対象 PR の `refs/heads/<branch>` 1 本だけ
  - 開始時の PR head の直接の子で、変更を持つ 1 commit だけ（merge・空 commit は拒否）
  - 変更パスがすべて交差後の許可集合に入っている。通常ファイルの追加・変更だけを許す（削除・symlink・型変更は拒否）
  - remote の head が、開始時の PR head か自分の push した SHA と一致する
- **既存の pre-push hook**: coding-bot の印がある hook は消してから入れ直す。印の無い独自の hook（`core.hooksPath` を使う husky など）があると、通常の run は従来どおり残すが、**このモードでは agent を起動する前にエラーで止める**
- **終了時の検査**: run の終わりに origin の PR branch を取り直し、同じ commit・パスの契約を確かめる。外れていれば run を失敗にする。⚠ 検出するだけで、送った変更は戻さない
- **CI**: PR branch の head が動き、`ORIGIN_PUSH_AUTH=github_token`（PAT 無し）なら、runner が `CODING_BOT_CI_WORKFLOW`（既定 `ci.yml`）をその branch へ dispatch する。PAT の push では CI が自然に動くので重ねない
- **結果の報告**: runner は agent を起動する前に進捗コメントを作り、その ID を `.coding-bot-task-progress` に保存する。正常終了・異常終了とも、そのコメントを結果で書き換える。進捗コメントを作る前に run が落ちたときは、host 側の fallback step が `inputs.pr` へ新しいコメントで知らせる。通常の返信待ちの案内やラベル変更は行わない
- runner が置く `.coding-bot-task-progress` / `.coding-bot-reported` / `.coding-bot-notify` は `.git/info/exclude` に入れるので、agent の `git add -A` に混ざらない
- **呼出元の責任**: その仕事に要る timeout・状態の回収・失敗の通知は、呼出元が持つ

⚠ **これは sandbox ではない。**`--no-verify`、`core.hooksPath` の変更、hook や policy の書き換え、`gh api` の refs/contents API は hook を迂回できる。終了時の検査は PR branch の最終状態だけを見る。呼出元が後続の workflow を dispatch するなら、それは終了時の検査より先に起きる。

⚠ **起動できる人が広がる。**`actions: write` を持つ呼出元は、任意の `instruction` を既存 PR の agent に直接渡せる（Issue を作らずに済むぶん、`issue` 入力より自由度が広い。agent の token・secret の権限は増えない）。PR へのコメントを入口にするなら、呼出元でコメントした人の repository 権限を確かめ、承認済みの固定の指示を組み立てる。**コメント本文をそのまま `instruction` に渡さない。**

## 既に CI がある repo — 同じ commit を 2 回走らせていないか確かめる

**守るのは «bot が回す CI が、既存 CI と二重にならないこと» である。**

bot は検収のために製品の `scripts/test-all.sh` を run の中で 1 回実行する。PR の CI はそれとは別に、リポジトリの既存の workflow が走らせる。bot は自分の push の CI が終わるのを待たない。
そのため、**既存 CI の trigger 次第で同じ commit の CI が 2 回走る。**

```yaml
on:
  pull_request:          # ← bot が作った PR で走る
  push:
    branches: [main, "agent/issue-*"]   # ← 同じ commit の push でも走る
```

この形だと、bot の push 1 回につき **`push` 側と `pull_request` 側の 2 本**が同じ内容を回す。⚠ **merge
ボタンを解除するのは `pull_request` 側だけ**なので、`push` 側は待ち時間と Actions の時間を増やすだけになる。

導入時に既存の workflow を開いて、**`agent/issue-*`（bot の branch）が push trigger に入っているか**を見る。
入っているなら、**PR がある間は重い step を飛ばす。**

```yaml
- name: Detect whether the full suite must run
  env:
    EVENT: ${{ github.event_name }}
    REF_NAME: ${{ github.ref_name }}
    GH_TOKEN: ${{ github.token }}      # permissions に pull-requests: read が要る
  run: |
    case "$EVENT:$REF_NAME" in
      push:agent/issue-*)
        if [ "$(gh pr list --head "$REF_NAME" --state open --json number --jq 'length')" -gt 0 ]; then
          echo "open PR exists → pull_request 側が回すので skip"
          echo "run=false" >> "$GITHUB_OUTPUT"; exit 0
        fi
        ;;
    esac
```

⚠ **push trigger をまるごと外さない。**PR ができる前（実装中）の push では `pull_request` 側が存在せず、
**赤に気づくのが PR 作成まで遅れる。**

⚠ **bot 側が CI を明示起動する経路もある**（`run-action.sh`。engine が終わったあとに machinery が
commit したとき）。⚠ **`CODING_BOT_GH_PAT` があるときは起動しない** — PAT の push は `push` と
`pull_request` の run を普通に立てるので、そこで起動すると **3 本目**になる。

## default branch の保護（`pr-merge` を使う場合）

- **PR を経由すること**を必須にする（`required_pull_request_reviews` を置く。⚠ **まるごと消すと
  bot の直 push が復活する**）
- **承認レビューは 0 件でよい。**⚠ **1 件以上にすると、bot が作った PR を人が承認する形になり、
  クリックが 1 回増える**（作者は自分の PR を承認できないので、bot の self-merge は別途止まる）
- **CI の job を必須チェックにする**（これが merge ボタンを塞ぐ gate になる）
- `enforce_admins` は false のままにする（**人がローカルから `ticket.sh close` する経路を残すため**）

## 既知の移行手順: 共有版の compose 起動へ移す

1. 既存 workflow の project・workspace・service・user・追加 compose・postCreate を上の変数へ移す。
2. repo 固有の smoke を `smoke-local.sh` に移し、prebuild の追加入力を `CODING_BOT_PREBUILD_PATHS` に設定する。
3. `.ticket-config.yaml` の `github_bot.close` を確認する。未設定は `merge`、`pr` は次の 🤖、`pr-merge` だけが finalize で Issue を閉じる。新しい設定キーは不要。
4. `pr-merge` でフルスイートを 1 回にするには既存 CI で draft を skip し、`pull_request.types` に `ready_for_review` を含める。PR の head SHA に必須チェックが付くことを確認する。
5. テンプレート由来の Dockerfile に git / gh / jq / python3 が含まれるか確認する。features の導入だけでは compose 直接起動に足りない。

次の確認は何度実行しても設定を書き換えない。

```bash
gh variable list --repo <owner/repo>
rg -n 'github_bot:|pr_link:|close:' .ticket-config.yaml
rg -n 'git gh jq python3' .devcontainer/Dockerfile
bash -n .github/coding-bot/run-in-container.sh
if [ -f .github/coding-bot/smoke-local.sh ]; then bash -n .github/coding-bot/smoke-local.sh; fi
```

PR 起点の run は同じ repo の `agent/issue-<N>` で、N が実在の Issue であることを要求する。
任意の手作業 branch の PR は拒否理由をコメントして正常終了する。依頼は元の Issue へ戻す。

## 既知の移行手順: 導入先固有の secret を `CODING_BOT_ENV_JSON` へ移す（2026-09-27 以降）

`coding-bot.yml` は `HANGAR_TOKEN` / `FIREBASE_TOKEN` を個別の secret として container へ渡していたが、汎用の workflow から外した。repo 固有の値は `CODING_BOT_ENV_JSON` に入れる（`run-action.sh` がキーごとに環境変数として export する）。

```bash
(
names=$(gh secret list --repo <owner/repo> --json name --jq '.[].name') || { echo "要移行（一覧を取得できない）"; exit 1; }
if printf '%s\n' "$names" | grep -qE '^(HANGAR_TOKEN|FIREBASE_TOKEN)$'; then
  echo "要移行（CODING_BOT_ENV_JSON へ統合後、旧 secret を削除）"
elif printf '%s\n' "$names" | grep -qx CODING_BOT_ENV_JSON; then
  echo "適用済み（JSON の中身は管理者が確認）"
else
  echo "該当なし（固有の secret が必要なら CODING_BOT_ENV_JSON を登録）"
fi
)
```

「要移行」なら、2 つの値を `CODING_BOT_ENV_JSON` の JSON に足して登録し直す（例 `gh secret set CODING_BOT_ENV_JSON --body '{"HANGAR_TOKEN":"…","FIREBASE_TOKEN":"…"}'`。既に `CODING_BOT_ENV_JSON` があるなら、そのキーも残す）。そのうえで workflow を更新する。


## 導入先固有の secret を入れ替える

**守るのは «キーを 1 つ入れ替えたときに、`CODING_BOT_ENV_JSON` のほかのキーが消えないこと» である。**

GitHub は secret の値を読み出させない。`CODING_BOT_ENV_JSON` のほかのキーは、**登録したときに手元に保管した JSON（例 `env.json`）からしか戻せない。**入れ替えるキーだけの JSON で登録し直すと、ほかのキーが消える。

```bash
jq -c --arg v "<新しい値>" '. + {HANGAR_TOKEN: $v}' env.json > env.json.new && mv env.json.new env.json
gh secret set CODING_BOT_ENV_JSON --repo <owner/repo> < env.json
```

`env.json` は commit しない。保管場所は導入先の環境メモ（`CLAUDE.local.md` / `AGENTS.local.md`）に書く。

## 既知の移行手順: Coding Robot を coding-bot に改名する（2026-09-27 以降）

旧名の互換読み取りは残さない。過去に投稿したコメントは書き換えなくてよい。以下は導入先の repo root で行う。

| 対象 | 旧名 | 新名 |
|---|---|---|
| ディレクトリ | `.github/coding-robot/` | `.github/coding-bot/` |
| workflow ファイル / name | `coding-robot.yml` / `Coding Robot` | `coding-bot.yml` / `coding-bot` |
| finalize ファイル / name | `coding-robot-finalize.yml` / `Coding Robot — Finalize Ticket` | `coding-bot-finalize.yml` / `coding-bot-finalize` |
| コメント末尾の印 | `<!-- coding-robot -->` | `<!-- coding-bot -->` |
| concurrency / 一時ファイル | `coding-robot-*` / `.coding-robot-*` | `coding-bot-*` / `.coding-bot-*` |
| secret | `ATTACHMENTS_TOKEN` | `CODING_BOT_GH_PAT`（対象 repo に限定した fine-grained PAT を新規発行。旧 token はコピーしない） |
| secret | `CODEX_AUTH_JSON` | `CODING_BOT_CODEX_AUTH_JSON` |
| secret | `CLAUDE_CODE_OAUTH_TOKEN` | `CODING_BOT_CLAUDE_OAUTH_TOKEN` |
| secret | `OPENAI_API_KEY` | `CODING_BOT_OPENAI_API_KEY`（使用していた場合だけ） |
| secret | `ENV_JSON` | `CODING_BOT_ENV_JSON` |
| secret | `DEVBOT_NOTIFY_SECRET` | `CODING_BOT_NOTIFY_SECRET` |
| variable | `DEVBOT_NOTIFY_URL` | `CODING_BOT_NOTIFY_URL` |
| variable | `CLAUDE_MODEL` / `CODEX_MODEL` | `CODING_BOT_CLAUDE_MODEL` / `CODING_BOT_CODEX_MODEL` |
| variable | `CODING_ROBOT_*` | `CODING_BOT_*`（ENGINE / TIMEOUT / RUNNER / COMPOSE_PROJECT / COMPOSE_FILE / COMPOSE_OVERRIDE / WORKSPACE / SERVICE / USER / POST_CREATE / CI_WORKFLOW / PROGRESS_INTERVAL / PREBUILD_PATHS） |

1. 旧 workflow の run が終わるのを待ち、新しい名前の secret / variable を登録する。省略して既定値を使っていた変数・未使用の認証は登録しない。PAT の権限は上の「任意: 人のクリックを 1 回にする」を参照。変数の値は `gh variable get <旧名> --repo <owner/repo>` で読める。値に旧パスが含まれる `PREBUILD_PATHS` 等は、新パスへ直して登録する。
2. 新名を読む workflow を default branch へ入れる直前に、下の一時 workflow で secret をコピーする。成功したら一時 workflow を次の commit で削除する。失敗したら旧設定と旧 workflow を維持して止まる。コピー後に旧 run を動かさない（ログイン情報が更新されるとコピー先が失効しうる）。
3. ディレクトリと workflow を `git mv` し、「5. 更新」に従って上流の差分を反映する。`.ticket-config.yaml` の hook・`.gitignore`・devcontainer・既存 CI・skill 等のパス参照も更新する。印は書く側と判定する側の両方を新名へ揃える。container 内では CLI 固定の `CLAUDE_CODE_OAUTH_TOKEN` / `OPENAI_API_KEY` へ新 secret を渡し、それ以外の bot 設定は新名で読む。
4. 画像と非画像添付を含む Issue から 1 回動かし、画像が読めること、非画像は取得せず本文への転記を頼むこと、完了条件の合意で止まることを確認する。承認後の PR と CI、通知を使う場合はその受信も確認する。
5. 成功後、表の旧 secret / variable を `gh secret delete <旧名>` / `gh variable delete <旧名>` で削除し、下の確認を再実行する。それまでは旧名を残すので workflow を戻せる。ただしログイン情報が切替後に更新された場合、旧 secret に戻すには再ログインが必要になる。使わなくなった旧 token 自体の失効も、発行元で行う。

### secret をコピーする一時 workflow の例

GitHub の secret は登録後に値を読み出せない。**秘密の値をログへ出さず、workflow の env から `gh secret set` の標準入力へ渡す。**以下を `.github/workflows/migrate-coding-bot-secrets.yml` に置く。`migration/coding-bot` は実際の作業 branch 名へ替える。開発中はこのファイルを置かず、切替直前の push にだけ足す（dispatch ではなく branch の push で起動する）。`CODING_BOT_GH_PAT` は事前登録済みで Secrets の Read and write が必要。

```yaml
name: migrate-coding-bot-secrets
on:
  push:
    branches: [migration/coding-bot]
permissions: {}
jobs:
  copy:
    runs-on: ubuntu-latest
    env:
      GH_TOKEN: ${{ secrets.CODING_BOT_GH_PAT }}
      GH_REPO: ${{ github.repository }}
      OLD_CODEX: ${{ secrets.CODEX_AUTH_JSON }}
      OLD_CLAUDE: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
      OLD_OPENAI: ${{ secrets.OPENAI_API_KEY }}
      OLD_ENV: ${{ secrets.ENV_JSON }}
      OLD_NOTIFY: ${{ secrets.DEVBOT_NOTIFY_SECRET }}
    steps:
      - name: Copy configured secrets
        shell: bash
        run: |
          set +x
          set -euo pipefail
          copy() {
            if [ -n "$2" ]; then
              printf '%s' "$2" | gh secret set "$1" --repo "$GH_REPO"
            fi
          }
          copy CODING_BOT_CODEX_AUTH_JSON "$OLD_CODEX"
          copy CODING_BOT_CLAUDE_OAUTH_TOKEN "$OLD_CLAUDE"
          copy CODING_BOT_OPENAI_API_KEY "$OLD_OPENAI"
          copy CODING_BOT_ENV_JSON "$OLD_ENV"
          copy CODING_BOT_NOTIFY_SECRET "$OLD_NOTIFY"
```

### 適用確認（冪等・読み取りのみ）

`R` を導入先 repo に替えて実行する。これは **PAT を使う構成**を確認する。必須は PAT、engine の選択、その engine の認証。残りは opt-in なので、使っていた値が新名へ移ったことを表と一覧で確認する（未登録の既定値を新規作成する必要はない）。旧名・旧パスの検査は実行ファイルを対象にし、移行を説明する Markdown と過去のコメントは対象外とする。API の取得に失敗したときも「要移行」とし、適用済みにはしない。

```bash
(
R='<owner/repo>'
need=0
secrets=$(gh secret list --repo "$R" --json name --jq '.[].name') || { echo '要移行（secret 一覧を取得できない）'; exit 1; }
variables=$(gh variable list --repo "$R" --json name --jq '.[].name') || { echo '要移行（variable 一覧を取得できない）'; exit 1; }
engine=$(gh variable get CODING_BOT_ENGINE --repo "$R") || engine=''
[ -d .github/coding-bot ] || need=1
[ ! -e .github/coding-robot ] || need=1
[ -f .github/workflows/coding-bot.yml ] || need=1
[ -f .github/workflows/coding-bot-finalize.yml ] || need=1
[ -f .github/coding-bot/run-action.sh ] || need=1
grep -qF '<!-- coding-bot -->' .github/workflows/coding-bot.yml || need=1
grep -qF 'secrets.CODING_BOT_GH_PAT' .github/workflows/coding-bot.yml || need=1
grep -qF 'vars.CODING_BOT_ENGINE' .github/workflows/coding-bot.yml || need=1
for f in .github/workflows/coding-robot*.yml; do
  [ ! -e "$f" ] || need=1
done
# untracked の実行ファイルも検査する。移行文書のある root/docs は対象外。
paths=()
for path in .github .devcontainer scripts .ticket-config.yaml .gitignore; do
  [ ! -e "$path" ] || paths+=("$path")
done
old_refs=$(git grep --no-index -n -E 'coding.robot|CODING_ROBOT_|ATTACHMENTS_TOKEN|DEVBOT_NOTIFY_|\b(CODEX_AUTH_JSON|ENV_JSON|CLAUDE_MODEL|CODEX_MODEL)\b|secrets\.(CLAUDE_CODE_OAUTH_TOKEN|OPENAI_API_KEY)' -- "${paths[@]}" 2>/dev/null)
rc=$?
if [ "$rc" -gt 1 ] || [ -n "$old_refs" ]; then need=1; fi
printf '%s\n' "$secrets" | grep -qE '^(ATTACHMENTS_TOKEN|CODEX_AUTH_JSON|CLAUDE_CODE_OAUTH_TOKEN|OPENAI_API_KEY|ENV_JSON|DEVBOT_NOTIFY_SECRET)$' && need=1
printf '%s\n' "$variables" | grep -qE '^(CODING_ROBOT_.*|CLAUDE_MODEL|CODEX_MODEL|DEVBOT_NOTIFY_URL)$' && need=1
printf '%s\n' "$secrets" | grep -qx CODING_BOT_GH_PAT || need=1
case "$engine" in
  claude) printf '%s\n' "$secrets" | grep -qx CODING_BOT_CLAUDE_OAUTH_TOKEN || need=1 ;;
  codex) printf '%s\n' "$secrets" | grep -qE '^CODING_BOT_(CODEX_AUTH_JSON|OPENAI_API_KEY)$' || need=1 ;;
  *) need=1 ;;
esac
# 通知を使う repo は、URL と鍵の対で移す。URL だけ移ると通知が黙って止まる（notify は鍵が無いと warning で終わる）。
if printf '%s\n' "$variables" | grep -qx CODING_BOT_NOTIFY_URL; then
  printf '%s\n' "$secrets" | grep -qx CODING_BOT_NOTIFY_SECRET || need=1
fi
printf 'Secrets:\n%s\nVariables:\n%s\n' "$secrets" "$variables"
[ -z "$old_refs" ] || printf '%s\n' "$old_refs"
[ "$need" -eq 0 ] && echo '適用済み' || echo '要移行'
)
```
