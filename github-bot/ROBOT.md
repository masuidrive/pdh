# coding-bot — Issue に 🤖 と書くと動く bot 一式

このディレクトリ配下の `.github/` と `.devcontainer/` が **PDH が配布する coding-bot の実体**である。`INSTALL.md` の配置表がこれを導入先の repo へ配る。

**直すのはここである。**別の repo を探しに行かない。

## 出どころ

もとは [masuidrive/github-bots](https://github.com/masuidrive/github-bots) の `coding-bot/` から vendoring していた。**いまは PDH が所有者である。**

⚠ **昇格でいちばん変わったのは «直す場所» である。**vendoring の間は「ここを書き換えず上流へ出す」が規約で、PDH 側の変更は *移植性パッチ* として記録し、再同期のたびに再適用する必要があった。**その運用はもう無い。**

## 何を持っているか

```
.github/workflows/coding-bot.yml            # 🤖 トリガー・devcontainer 実行
.github/workflows/coding-bot-finalize.yml   # merge された PR の Issue を閉じる / merge せず閉じた PR を Issue に知らせる
.github/coding-bot/run-in-container.sh      # compose 内の入口・共通 smoke
.github/coding-bot/run-action.sh            # prompt 組み立て・agent 実行・進捗コメント
.github/coding-bot/system.md  system-claude.md  system-codex.md
.github/coding-bot/_issue.md  _pr.md
.github/coding-bot/engines/_claude.sh  _codex.sh   # ← engine で割れるのはここだけ
.github/coding-bot/trigger-source.sh        # event 別の本文取得・PR の出自検査
.github/coding-bot/notify-devbot.sh         # 止まったことを外の受け口へ署名付きで知らせる（host 側だけで動く）
.github/coding-bot/codex-auth.sh            # codex の購読ログインの用意・確認・更新された token の書き戻し
.github/coding-bot/codex-requirements.sh    # codex を購読ログインだけで動かす managed 設定を置く
.devcontainer/Dockerfile  docker-compose.yml  devcontainer.json
```

PDH のリポジトリで動くときの分は、このディレクトリの直下に 2 つある。INSTALL がそれぞれ `.github/coding-bot/` へ配る。

- `_pdh.md` — bot への補足。進め方は `pdh/skills/pdh/SKILL.md` と `pdh/USAGE.md` にあり、ここには Actions で動くときに変わる点（人とのやり取りが Issue のコメントであること、止まって聞く所、再開に読むもの、独立検収の送信、close、権限）だけを書く。PDH の進め方をここに書き写さない。`.github/coding-bot/` の下には置かない（`tools/check-github-bot.sh` が検査する）。
- `pdh-hooks.sh` — runner の hook。待ち印（`awaiting-reply`）、返事のしかたの補い、止まって聞く所の検査（gate）、導入検査を、agent の申告に頼らずに行う。

## 設計上の決め事（消さないこと）

- **`.devcontainer/devcontainer.json` の `workspaceFolder` は `/workspaces/project` 固定である。**repo 名（`${localWorkspaceFolderBasename}`）にすると、compose 側の `/workspaces/${LOCAL_WORKSPACE_FOLDER_BASENAME:-project}` が env 未設定で `project` へ落ちたときに食い違い、`devcontainer exec` が «no such file or directory» で落ちる。**実測**: smoke（`pdh-ghbot-smoke`）の 1 回目がこの mismatch で失敗し、固定にした 2 回目が成功した。
- **`run-action.sh` は、agent の起動前に push 前の hook を置き、最終レポートの投稿直前に `$SCRIPT_DIR/pdh-hooks.sh final` を通す。**どちらも `pdh-hooks.sh` の gate を呼ぶ。gate は、人に見せた版が run の開始前に push されていたかを git の記録から数える。hook が無い環境では何もしない。`tools/check-github-bot.sh` がこの配線を守る。
- **`run-action.sh` は engine を `PDH_STOP_HOOK=off` で起こし、PDH の Stop hook を働かせない。**hook は人の番で `<request>` を書かせるが、bot は Issue のコメントを `<request>` で囲まない（`_pdh.md`）。止まる所は `_pdh.md` と gate が持つ。`tools/check-github-bot.sh` がこの配線を守る。
- **gate が数えるのは、人の番が 1 回あったことまでである。**run は人の 🤖 でしか始まらないので、「開始前に push 済み」が成り立てば、見せた版と操作の間に人のコメントがある。返事が承認だったかどうかは agent が読む。
- **独立検収の資料は、既定では人に確かめてから送る（`CODING_BOT_PDH_DECISION_SEND`）。**`OPENAI_API_KEY` は agent の container に渡るので、送信そのものは止められない。`ask` を守ったかは gate が数え、守らなかった run は最終レポートに出る。
- **branch への push は `CODING_BOT_GH_PAT`（fine-grained PAT）で行う。**`GITHUB_TOKEN` で押すと、その SHA の `pull_request` run が `action_required`（承認待ち）になり、人が «Approve and run» を押すまで走らない。run の最後の push がこれだと、**PR は «緑にできない» 状態で人に渡る。**

- **coding-bot は compose を直接起動する。**prebuilt があればビルドせず、無ければ Dockerfile から作る。features に依存せず、テンプレートの Dockerfile が runner の共通ツールを入れる。
- **環境値は repo 変数に置く。**project / workspace / compose override / service / user / postCreate / runner の既定と設定方法は INSTALL の表を参照する。
- **repo 固有の smoke は `smoke-local.sh` に置き、配布しない。**共通 smoke と prebuild の両方から任意で呼ぶ。
- **close の既定は `merge`。**`pr` は merge 後の 🤖 を待つ。`pr-merge` は finalize が設定と done 移動を API で確認して Issue を閉じる。
- **PR 出自は fail-closed。**同じ repo の `agent/issue-<N>` と実在の Issue を要求し、拒否は障害扱いせず理由をコメントする。
