---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "Claude Code が要約のあとに PDH のスキルを付け直さなかったときも、agent が SKILL.md を読み直せるように、要約のあとに読み直す案内を出す hook を製品に入れる（GitHub issue 161）"
created_at: "2026-12-08T06:57:04Z"
started_at: 2026-12-08T07:09:19Z # Do not modify manually
closed_at: 2026-12-08T08:15:58Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 要約のあとに PDH のスキルが付け直されなくても、agent が SKILL.md を読み直せるようにする

[完了条件](scope.md)

## 解決したいこと（GitHub #161）

依頼者が 12/08 に会話で「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」と答えた（監督の問い Q373 への答え。#161 は「ある条件のときだけ起きるもの」に入っていた）。監督からこのチケットを受けた。

- Claude Code 2.1.334 は、会話を要約（compaction）したあとにスキルを付け直すとき、付け直すスキルの見積もり（本文の文字数（UTF-16 の単位）を 4 で割った値。1つにつき 5,000 で切る）の合計にも上限（25,000）を持つ。新しく呼んだ順に足し、上限を超えたスキルは付け直さない。
- PDH のスキル（`skills/pdh/SKILL.md`）を呼んだあとに 20,000 文字を超えるスキルを5つ呼んで要約が入ると、PDH のスキルは付け直されず、案内も出ない。agent は PDH の手順を読まないまま作業を続ける。
- `docs/known-limits.md` には、1つのスキルを先頭から 20,000 文字に切る行はあるが、合計の上限の行は無い。
- 本来は、要約のあとも、agent が PDH の手順を読み直せるか、読めていないことに気づけるはず。

## 今のコードと実物で分かったこと（起票したときの main）

- 製品に入る hook は、インストーラー（`install.py` が呼ぶ `migration.py` の `register_stop_hook`）が `.claude/settings.json` と `.codex/hooks.json` の `hooks.Stop` に足す Stop hook（`scripts/pdh-stop-hook.py`）だけ。要約のあとに働くものは無い。`scripts/pdh-session-context.sh` は stage 版から更新した製品の SessionStart の hook が呼ぶ入口で、何もしない。
- Claude Code 2.1.334 で、使い捨ての project に SKILL.md の写しと 24,000 文字を超えるスキル5つを置き、project の `.claude/settings.json` に SessionStart の hook（`matcher` が `compact`）を置いて、1つの process に `/pdh-copy`・長いスキル5つ・`/compact`・問いを送った（PM の再現。repo の外）。
  - 要約のあとの transcript の `invoked_skills` は長いスキル5つだけで、SKILL.md の写しは無かった（issue の場面を再現した）。
  - hook は入力に `"source": "compact"` を受けて動き、その標準出力は要約のあとの transcript に `hook_success`（`hookName` が `SessionStart:compact`）の `content` として入った。要約のあとに「hook が伝えた文をそのまま答えて」と聞くと、model はその文を答えた。
  - hook が動いた時点の transcript には、まだ要約の境目（`compact_boundary`）も `invoked_skills` も無かった。hook の中で、PDH のスキルが付け直されたかを transcript から見分けることはできない。
- Codex CLI は、信頼した hook だけを実行し、hook の信頼は `~/.codex/config.toml` に記録される（`INSTALL.md` の Stop hook の節）。`.codex/hooks.json` に項目を足すと、その項目を信頼し直すまで Codex は飛ばす。Codex CLI で要約のあとにスキルの本文が残るかは確かめていない（`docs/known-limits.md` の「確かめていないこと」）。
- GitHub の coding-bot は、製品の `.claude/settings.json` を読む（`github-bot/.github/coding-bot/run-action.sh` の Stop hook を止める所の注記）。
- `pdh.py worker` は `claude -p` を `--setting-sources` なしで起こすので、worker と読み手の会話でも製品の project の hook が動く。Stop hook は環境変数 `PDH_WORKER` があると何もしない。

## この issue の範囲（監督から受けたもの）

- 直すのは issue の「起きること」（要約のあとに agent が PDH の手順を読み直せるか、読めていないことに気づけるようにする）だけ。
- Brief の外部制約「Claude Code と Codex CLI で動き、会話でも GitHub の bot でも動く」を守る。
- 利用者の手元の `~/.claude` と `~/.codex` の設定を書き換える形は選ばない。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- coding bot は触らなくていい（`github-bot/` は変えない）。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。ほかは known-limits に書くか起票の候補にし、どちらにしたかと理由を `progress.md` に書く。
