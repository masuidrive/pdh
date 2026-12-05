---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH 宣言を書き、全員が最初に Brief と宣言を読むようにする（GitHub #125。#124 をまとめた）"
created_at: "2026-12-05T14:06:56Z"
started_at: null  # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# PDH 宣言を書き、全員が最初に Brief と宣言を読むようにする

[完了条件](scope.md)

## 解決したいこと

PDH で働く agent（PM、worker、読み手）が何のために作業するのかを書いた宣言が無い。そのため agent は目の前のステップや指摘を片づけることに向かい、Brief に向かって作業しない。最初に Brief を読む決まりも無い。作者が決めた決まりは、Brief、SKILL.md の各ステップ、AGENTS.md、issue に散らばっている。（GitHub #125。#124 はこのチケットにまとめた）

## 依頼者（作者）が 12/05 に決めたこと

- 全ては、Brief を最小のコストで実現するために作業する。これを pdh のスキルに書く。
- simple とは、Brief を達成するための AC を、最小のコストで実現すること。
- pdh 宣言は全員が読む。PM、worker、読み手、PDH を入れた製品で作業する agent と人、pdh 自身を作る agent と人。プロジェクトの共通認識で、アジャイル宣言と同じ役割を持つ。
- 宣言は SKILL.md の中ではなく別のファイルに書く（SKILL.md を読むのは PM だけ）。SKILL.md の冒頭には「全ては、Brief を最小のコストで実現するために作業する」の1文を書き、宣言のファイルを指す。
- 最初に Brief を読むよう、CLAUDE.md や AGENTS.md に書く。
- ファイルの名前と、それぞれの読み手に宣言をどう届けるかは、このチケットの AC で決める。
- 宣言の文は、#125 の「もとにする文」（作者が選んだ案E）をもとにする。
- 自分の変更で、AC に書いていない既存の使い方が壊れたときは、通常の試験が通ることを、どのチケットにも付く AC として扱う。試験で落ちたら今のチケットで直す。試験で見つからず、読み手だけが見つけた壊れは起票する。
- pdh の repo を pdh で作る準備のすぐあと、流れの見直し（#120）より先に進める。

## このチケットで扱わないこと

- SKILL.md の各ステップの書き直し（流れの見直し #120 で扱う）。
