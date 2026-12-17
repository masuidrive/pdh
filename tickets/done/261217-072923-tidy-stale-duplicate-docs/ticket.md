---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "文書の古い文と重複を整理する（決まりの監査の候補 1〜7 と、比べる相手が今は無い言い方。GitHub issue 251）"
created_at: "2026-12-17T07:29:23Z"
started_at: 2026-12-17T09:30:51Z # Do not modify manually
closed_at: 2026-12-17T10:15:11Z # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 依頼

GitHub issue 251。決まりの監査（`tickets/done/261216-160931-rule-reason-audit/`）が「消せる」「まとめられる」とした候補 1〜7 を、依頼者が 12/17 に「直す」と決めた（依頼者の答え「go: 1〜9」。6 は 7e5796d2（issue 114）、7 は 09660c81 の前の決定を今回改める）。12/17 に依頼者が範囲を足した: 候補 4 の「新方式のチケット」と同じく、比べる相手が今は無く何を指すか分からない言い方を、製品の文書・skills・scripts の説明から探して同じチケットで直す。古い記録を読む互換のために残す説明は消さず、いつのどの版の何かを書いて意味が通るようにする。見つけたものの一覧は AC の合意のときに依頼者に見せる。

issue の行番号は main 26a9f5f6 のもの。起票した main 1986eda5 では、候補 1 は `skills/pdh/SKILL.md` 47 行、2 は `scripts/README.md` 204 行、3 は `skills/pdh/SKILL.md` 142 行、4・5 は `USAGE.md` 31・33 行、6 は `USAGE.md` 37〜43 行（`INSTALL.md` 151〜155 行と同じ）、7 は `INSTALL.md` 83〜90 行（`scripts/report-prompt.txt` の写し）にある。relabel の手順は `INSTALL.md` 237 行。

## 範囲を足した分の探し方（main 1986eda5 で探した）

探した範囲: main の `git ls-files` から、`tickets/`・`tests/`・この repo に入れた写しの `pdh/`（更新で入れ替わる）・上流の写しの `ticket.sh` と `integration/ticket.sh`・`.claude/skills/` と `.agents/skills/` のリンク・`.pdh-install.lock` を除いた 62 ファイル（`*.md`、`skills/`、`scripts/`、`checks/`、`tools/`、`install.py`、`migration.py`、`docs/known-limits.md` ほか）。

探し方: 次の語を含む行を全部拾い、1行ずつ前後を読んで、比べる相手がその場に無いものを選んだ。語: 新方式・旧方式・新しい方式・古い方式・新しい形式・古い形式・旧形式・新形式・フォーマット・以前・従来・当時・旧（旧版・旧チケット・旧配置・旧 bot・旧い ほか）・新版・新しい流れ・古い流れ・昔・かつて・今までどおり・これまで・この版から・この版の・前の版・入る前・前の PDH・古い PDH・新しい案内・今は・いまは・現在の・最新。英語は legacy・previous・older・newer・old format・new format。日付と commit は `git log -S` でその語や決まりを入れた commit を調べた。

### 直す案

見つけて直す案にしたものは、`scope.md` の L1〜L24 に1件1行で書いた（ファイル、今の文、直す案）。ac-read の指摘（AC だけで判定できない）を受けて、ticket.md の表から scope.md の AC に移した。

### 拾ったが直さないもの

- stage 版と名を書き、固定の commit へのリンクがある: `INSTALL.md`:56・233（当時の配置表）、`USAGE.md`:35（当時の手順）、`claude/INSTALL.md`:5、`codex/INSTALL.md`:5、`product-brief.md`:15、`AGENTS.md`:15（いまは）。
- 比べる相手がその場にある「前の版」「旧版」（変更の前の版、作り直す前の製品）: `PRINCIPLES.md`:8、`skills/pdh/SKILL.md`:81、`USAGE.md`:31（前の版は）・96、`INSTALL.md`:26、`scripts/README.md`:9・56、`scripts/pdh_next.py`:414、`scripts/pdh_status.py`:504、`skills/pdh/references/implementation.md`:19、`skills/pdh/references/methods.md`:16・18。
- 時点を言う「以前の」: `INSTALL.md`:28、`USAGE.md`:124（2か所）。
- `install.py`:627 の「この版から」: 前の版から更新するときだけ出る note で、比べる相手（更新前の PDH）がその場にある。
- `INSTALL.md`:204・206・208 の「旧い取り込みの行」: 189 行の3つを指し、例も書いてある（L7 で 189 行が通じるようになる）。
- `scripts/README.md`:352 の見出し「旧版との互換性」: 中の行（L15）を直せば通じる。
- `docs/known-limits.md`:17（日付と issue がある）・61（`@PDH-AGENTS.md` と名を書く）・62（「4欄の」で形が決まる）。
- コードの中の注記（利用者に出さない）: `scripts/pdh.py`:1182 の "as in the previous version"、`scripts/test-ticket-local.sh`:28 の "legacy flat layout"。
