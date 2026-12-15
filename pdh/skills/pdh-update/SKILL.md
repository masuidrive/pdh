---
name: pdh-update
description: 既存プロジェクトのPDHを配布元の最新版へ更新する。pdh-update と依頼されたときに使う。
---

# PDHを更新する

対象プロジェクトのGitルートで [配布元の更新手順](https://github.com/masuidrive/pdh/blob/main/INSTALL.md) を読む。配布元を新しい作業用ディレクトリに取得し、同じ版の install.py で変更予定を確認して適用する。製品のBrief・固有の試験・進行中のチケットを保ち、再実行で追加の差分が出ないことを確かめる。製品の軽量チェックも実行し、旧配置に依存する検査が失敗した場合は、配布元の更新手順にある「プロジェクト固有のチェックが旧配置を前提にしているとき」に従う。報告には配布元の版、変わった入口、未確認の利用場面、更新中に `install.py` が出した `note` で始まる行（どの回の出力も対象に、行全体をそのまま、同じ行は1回だけ）を記す。

GitHub coding-bot を使わなくなった製品（外部の bot に移行した製品を含む）は、[製品から GitHub coding-bot を外す](../../INSTALL.md#製品から-github-coding-bot-を外す)の手順に沿って `.github/coding-bot/` と bot の workflow を削除する。
