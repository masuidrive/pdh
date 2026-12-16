---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: [CANCELED] PDH から GitHub coding-bot 固有の部分（github-bot/・bot の tools と試験・pr-merge の承認の特例・bot の記述）を削り、文書の agent が PDH の中の PM と worker・読み手を指すと明記する
created_at: "2026-12-12T08:25:45Z"
started_at: 2026-12-12T09:33:30Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: 2026-12-16T01:46:52Z # Do not modify manually
---

# PDH から GitHub coding-bot 固有の部分を削る

[完了条件](scope.md)

## 依頼（2026-12-12、依頼者が会話で渡した原文）

## 背景

GitHub の Issue から実装を任せる役は、PDH の外の製品が持つようになった。PDH を使う製品のうち、少なくとも 1 つは Actions の coding-bot を止め、外の bot に移している。外の bot は PDH の進め方（`skills/pdh/SKILL.md`・`USAGE.md`）を runner の agent にそのまま使わせ、bot 固有の確かめと設定は自分で持つ。

PDH の中に bot 固有の部分が残っていると、次のことが起きる。
- PDH の文書に出てくる «agent» を、PDH の中の PM agent ではなく、外の bot のことと読む余地がある。
- 特例が検査に残る（`pdh_status.py` の `approval | pr-merge` は、版を照らさずに通る）。
- 使われない workflow・script・試験の保守が続く。

### してほしいこと

1. `github-bot/` を丸ごと消す（workflow、`.github/coding-bot/`、`pdh-hooks.sh`、`_pdh.md`、`ROBOT.md`、`INSTALL.md`、`.ticket-config.snippet.yaml`）。
2. bot 用の tools と試験を消す（`tools/check-github-bot.sh`、`tools/smoke-github-bot.sh`、`tools/test-bot-attachments.sh`、`tests/scripts/coding_bot_*`、`tests/scripts/pdh_hooks_*`、ほかの試験の中の bot の場面）。
3. 検査から bot の特例を消す。
   - `scripts/pdh_status.py` の `APPROVAL_BY_MERGE`（`- approval | pr-merge | …` を版を照らさずに通すこと）と、`pr-merge` の PR の本文に触れた案内の文。
   - `scripts/README.md` の承認の行の表にある `pr-merge` の例外。
4. 文書から bot の記述を消す（`README.md`・`INSTALL.md`・`AGENTS.md`・`scripts/README.md` の «人のいない環境で動かす（CI、coding-bot）» のうち bot 固有の所・`docs/known-limits.md` の bot の行）。人のいない環境で PM を動かす一般の説明（`PDH_STOP_HOOK` など）は、bot に限らない形で残すかを決める。
5. PDH の文書で «agent» と書いている所が、PDH の中の PM agent（と PM が起こす worker・読み手）を指すことを明記する。外の bot や、その bot が依頼者の代わりに返す返事は、PDH にとって «人の側» の入力であり、PDH の agent ではない。

### 移行の注意

- 消す前に、PDH を入れた製品のうち `.github/coding-bot/` を使う製品が残っていないかを確かめる（残っていれば、その製品が先に移る）。
- `.ticket-config.yaml` の `github_bot` の節は ticket.sh（上流）と製品の設定。PDH の文書と snippet から触れないようにする。外の bot はこの節を読まない形に移す予定。
- 外の bot は `pdh-hooks.sh` の gate と同じ 2 つの確かめ（完了条件を push する前の `first-agreement`、全体試験に通った版を push する前の done への移動）と、進捗の一覧を自分で持つ。PDH 側でこれらに当たる確かめを残す必要は無い。

## 起票のときに調べたこと

- PDH を入れている repo は llmhub・hanger-cloudflare・megane-kun（外の bot 本体）。`.github/workflows/coding-bot.yml` が残っているのは、bot の動作確認用の masuidrive/pdh-ghbot-smoke（最後の run は 2026-09-28）と bloom-and-co/llmhub-bot-sandbox（最後に動いた run は 2026-10-19、2026-11-19 は skipped）だけで、どちらも製品ではない。llmhub は 2026-12-09 に Actions の coding-bot を止めて外の bot に移した（llmhub #402）。llmhub の `.github/coding-bot/` に残る script（devbot への通知・codex の認証など）は llmhub の workflow が読む llmhub の持ち物で、`pdh/github-bot/` を読まない
- 外の bot（megane-kun）は今、製品の作業の branch にある `pdh/github-bot/pdh-hooks.sh` を読み（`src/integrations/coding-agent.ts:207`）、`pr-merge` の repo では承認の特例に頼る。これをやめる megane-kun のチケット 261211-060834-own-pdh-bot-parts は、2026-12-12 の時点で完了条件の合意待ち。製品の `pdh/` はその製品で pdh-update を実行するまで変わらないので、配布元で消しても、すぐには製品に届かない
- インストーラーは、配布元から消えた `pdh/` の下のファイルを更新のときに消す（`install.py:489`）。製品の `.github/` と `.ticket-config.yaml` の `github_bot` の節は書き換えない

## 影響の範囲

- 変える: `github-bot/`（消す）、`tools/`、`tests/`、`scripts/pdh_status.py`・`scripts/pdh_relabel.py`・`scripts/pdh-stop-hook.py`・`scripts/spawn-worker.sh` の bot に触れた所、`README.md`・`INSTALL.md`・`AGENTS.md`・`scripts/README.md`・`docs/known-limits.md`・`skills/pdh/SKILL.md`
- 変える（実装中に追加）: `install.py` の、更新で消したファイルの後に空になった `pdh/` の下のディレクトリを消す所（implement-1 の stop。progress.md の decision の行）
- 変えない: `product-brief.md`（外の bot も PDH を人のいない環境で動かすので、「GitHub の bot でも動く」は今も成り立つ）、`integration/ticket.sh`、この repo の `pdh/` の写し（close の後にいつもの手順で入れ替える）
