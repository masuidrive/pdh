---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "文書の古い文と重複を整理する（決まりの監査の候補 1〜7 と、比べる相手が今は無い言い方。GitHub issue 251）"
created_at: "2026-12-17T07:29:23Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

[完了条件](scope.md)

## 依頼

GitHub issue 251。決まりの監査（`tickets/done/261216-160931-rule-reason-audit/`）が「消せる」「まとめられる」とした候補 1〜7 を、依頼者が 12/17 に「直す」と決めた（依頼者の答え「go: 1〜9」。6 は 7e5796d2（issue 114）、7 は 09660c81 の前の決定を今回改める）。12/17 に依頼者が範囲を足した: 候補 4 の「新方式のチケット」と同じく、比べる相手が今は無く何を指すか分からない言い方を、製品の文書・skills・scripts の説明から探して同じチケットで直す。古い記録を読む互換のために残す説明は消さず、いつのどの版の何かを書いて意味が通るようにする。見つけたものの一覧は AC の合意のときに依頼者に見せる。

issue の行番号は main 26a9f5f6 のもの。起票した main 1986eda5 では、候補 1 は `skills/pdh/SKILL.md` 47 行、2 は `scripts/README.md` 204 行、3 は `skills/pdh/SKILL.md` 142 行、4・5 は `USAGE.md` 31・33 行、6 は `USAGE.md` 37〜43 行（`INSTALL.md` 151〜155 行と同じ）、7 は `INSTALL.md` 83〜90 行（`scripts/report-prompt.txt` の写し）にある。relabel の手順は `INSTALL.md` 237 行。

## 範囲を足した分の一覧（main 1986eda5 で探した）

探した範囲: main の `git ls-files` から、`tickets/`・`tests/`・この repo に入れた写しの `pdh/`（更新で入れ替わる）・上流の写しの `ticket.sh` と `integration/ticket.sh`・`.claude/skills/` と `.agents/skills/` のリンク・`.pdh-install.lock` を除いた 62 ファイル（`*.md`、`skills/`、`scripts/`、`checks/`、`tools/`、`install.py`、`migration.py`、`docs/known-limits.md` ほか）。

探し方: 次の語を含む行を全部拾い、1行ずつ前後を読んで、比べる相手がその場に無いものを選んだ。語: 新方式・旧方式・新しい方式・古い方式・新しい形式・古い形式・旧形式・新形式・フォーマット・以前・従来・当時・旧（旧版・旧チケット・旧配置・旧 bot・旧い ほか）・新版・新しい流れ・古い流れ・昔・かつて・今までどおり・これまで・この版から・この版の・前の版・入る前・前の PDH・古い PDH・新しい案内・今は・いまは・現在の・最新。英語は legacy・previous・older・newer・old format・new format。日付と commit は `git log -S` でその語や決まりを入れた commit を調べた。

### 直す案（L1〜L24）

| No. | ファイル:行 | 今の文 | 直す案 |
| --- | --- | --- | --- |
| L1 | `USAGE.md`:29 | この欄が入る前の PDH で合意したチケットは `- first-agreement \| 完全SHA` のまま通る。 | 回答の欄は 2026-12-02 の d8b67296（#96）で入った。合意した版の `pdh.py` にこの欄の決まりが無いチケット（それより前の PDH で合意したもの）は `- first-agreement \| 完全SHA` のまま通る。 |
| L2 | `scripts/README.md`:54 | 欄が入る前の `pdh.py` で合意したチケットは当時の形で通す | 合意した版の `pdh.py` に回答の欄の決まりが無いチケット（2026-12-02 の d8b67296 より前の PDH で合意したもの）は、回答の欄の無い形で通す |
| L3 | `scripts/README.md`:52 | 検査が入る前に初回合意したチケットは当時の決まりで通す | 合意した版の `pdh.py` にこの検査が無いチケット（2026-12-08 の 0be9a056、GitHub issue 143 より前の PDH で合意したもの）は、`など` を数えずに通す |
| L4 | `scripts/README.md`:157 | 前の版が日本語で書いた記録の印 | 2026-12-04 の d353fff2（#107）より前の PDH が日本語で書いた記録の印 |
| L5 | `INSTALL.md`:237 | 前の版の印を書き換え | 2026-12-04 の d353fff2 より前の PDH が日本語で書いた印を今の ASCII の印に書き換え |
| L6 | `scripts/pdh.py`:1540（`status` の `note:`） | 前の版の印のまま書いた記録がある | 2026-12-04（d353fff2）より前の PDH の日本語の印のまま書いた記録がある（コードの文。`tests/gate/test_pdh_status.py`:1495 の照合も直す） |
| L7 | `INSTALL.md`:189 | 以前の版は次の3つを製品に足していた。…以前の案内だけが入っていた `CLAUDE.md` と `AGENTS.md` には、新しい案内の2行が残る。 | 2026-12-02 の 3b99fdd3（#98）より前の PDH は、次の3つを製品に足していた。…その PDH の案内だけが入っていた `CLAUDE.md` と `AGENTS.md` には、上の2行が残る。 |
| L8 | `INSTALL.md`:235 | 以前の PDH が改変したもの | 2026-11-30 の 10bacfd6（#84）より前の PDH が改変したもの |
| L9 | `INSTALL.md`:243・247・262 | PDH の配布物から GitHub coding-bot を外した。…この版の `pdh.py status` は…旧 bot が書く `pr-merge`…旧 bot を使っている製品…旧 bot を外すとき…旧 bot の文書名 | 2026-12-15 の 9d3f1d9b で、PDH の配布物から GitHub coding-bot（以下 bot）を外した。…この版からの `pdh.py status` は…bot が書く `pr-merge`…（以下の「旧 bot」は「bot」にする） |
| L10 | `INSTALL.md`:245 | 以前の `PDH_STOP_HOOK=off` はこの版から効かないため | `PDH_STOP_HOOK=off` は 2026-12-15 の 9d3f1d9b（GitHub issue 216）から効かないため |
| L11 | `INSTALL.md`:3 | 旧stage方式からの更新 | stage 版からの更新 |
| L12 | `INSTALL.md`:18 | 旧テンプレートの由来をGit履歴で照合するため | 製品の `.ticket-config.yaml` が stage 版のどのテンプレート（`claude/templates/`・`codex/templates/`）から作られたかを Git 履歴で照合するため |
| L13 | `INSTALL.md`:233、`README.md`:32 | 進行中の旧チケット／旧チケット用の | 進行中の stage 版のチケット／stage 版のチケット用の |
| L14 | `INSTALL.md`:266（264 の見出しと `skills/pdh-update/SKILL.md`:8 の引用は残す） | 旧配置への参照 | 旧配置（stage 版の配置と、2026-11-26 の c5bf6bb1 より前に PDH のスクリプトを製品の `scripts/` に置いていた配置）への参照 |
| L15 | `scripts/README.md`:360 | 旧版から更新したプロジェクトの SessionStart フックが呼ぶ入口です。いまは何もしません。 | stage 版から更新したプロジェクトの SessionStart フックが呼ぶ入口です（更新が、stage 版の `scripts/pdh-session-hook.sh` を呼ぶ行をこのファイルに向ける）。何もしません。 |
| L16 | `scripts/README.md`:160 | この回の1行目の `reason=` の値は、従来の `test-failed` や `needs-request` などから `open-request` に変わります。 | この回の1行目の `reason=` は、agent の番の理由（`test-failed`、`needs-request` ほか）ではなく `open-request` です。 |
| L17 | `scripts/README.md`:166 | 開いた commit が無ければ、閉じたときの commit を使う従来の判定に戻ります。 | 開いた commit が見つからなければ、閉じたときの commit からの差分だけで判定します。（並行のチケット 261217-064658-reworded-open-commit-stays-stale が同じ所を直している。その close を取り込んだあと、文が残っていれば直す） |
| L18 | `scripts/README.md`:167 | 今までどおり返答の `<request>` だけで通します | 返答の `<request>` だけで通します |
| L19 | `scripts/README.md`:239 | 終わっていなければ今までどおり `waiting=worker` | 終わっていなければ `waiting=worker` |
| L20 | `scripts/pdh_status.py`:635（完了承認の番に PM へ渡す文） | 閉じてよいかを聞く文には今までどおり候補版を示す。 | 閉じてよいかを聞く文には候補版を示す。（コードの文。`tests/gate/test_pdh_status.py`:3896 の照合も直す） |
| L21 | `scripts/spawn-worker.sh`:42（使い方の注記） | --wait の表示も従来どおり。 | --wait の表示も再開しないときと同じ。 |
| L22 | `docs/known-limits.md`:13 | 直す前の版で stage 版か旧配置から今の配置へ更新した製品 | 2026-12-17 の 09355335（GitHub issue 223 の直し）より前の PDH で、stage 版か 2026-11-26 の c5bf6bb1 より前の配置から今の配置へ更新した製品 |
| L23 | `docs/known-limits.md`:19・20・31・34（2か所）・96 | `ready` は従来どおり…／Stop hook は従来どおり…／従来どおり数える／今までどおり止める／Brief を今までどおり合意した版と比べる | 「従来どおり」「今までどおり」を消す（意味は変わらない） |
| L24 | `docs/known-limits.md`:23 | このチケットの `scope.md` と `tests/` は従来の規則で照合する…以前の証拠が通る | このチケットの `scope.md` と `tests/` の変更は、今も取り直す差分に数える…変える前に取った証拠が通る |

### 拾ったが直さないもの

- stage 版と名を書き、固定の commit へのリンクがある: `INSTALL.md`:56・233（当時の配置表）、`USAGE.md`:35（当時の手順）、`claude/INSTALL.md`:5、`codex/INSTALL.md`:5、`product-brief.md`:15、`AGENTS.md`:15（いまは）。
- 比べる相手がその場にある「前の版」「旧版」（変更の前の版、作り直す前の製品）: `PRINCIPLES.md`:8、`skills/pdh/SKILL.md`:81、`USAGE.md`:31（前の版は）・96、`INSTALL.md`:26、`scripts/README.md`:9・56、`scripts/pdh_next.py`:414、`scripts/pdh_status.py`:504、`skills/pdh/references/implementation.md`:19、`skills/pdh/references/methods.md`:16・18。
- 時点を言う「以前の」: `INSTALL.md`:28、`USAGE.md`:124（2か所）。
- `install.py`:627 の「この版から」: 前の版から更新するときだけ出る note で、比べる相手（更新前の PDH）がその場にある。
- `INSTALL.md`:204・206・208 の「旧い取り込みの行」: 189 行の3つを指し、例も書いてある（L7 で 189 行が通じるようになる）。
- `scripts/README.md`:352 の見出し「旧版との互換性」: 中の行（L15）を直せば通じる。
- `docs/known-limits.md`:17（日付と issue がある）・61（`@PDH-AGENTS.md` と名を書く）・62（「4欄の」で形が決まる）。
- コードの中の注記（利用者に出さない）: `scripts/pdh.py`:1182 の "as in the previous version"、`scripts/test-ticket-local.sh`:28 の "legacy flat layout"。
