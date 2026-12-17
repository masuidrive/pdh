## 候補 11（チケットの外で見つけた小さなバグ）

- `skills/pdh-file-issue/SKILL.md` の「チケットの作業中に見つけたバグでなければ、2つを満たしても起票する。」の文は変わらず、チケットの外で見つけたバグは「まれ」と「1回の損失が小さい」を満たしても起票する。変えない理由（チケットの外では、依頼者が known-limits の行を完了の承認の依頼で見る機会が無い）を `progress.md` の `choice` の行に残す

## 候補 12（known-limits の行に試験を置くか）

- `skills/pdh/references/implementation.md` の、再現できる制約に「制約: 」で始まる試験を置く段落が、チケットの AC で受け入れた制約に当たることを書き、起票の代わりに `skills/pdh-file-issue/SKILL.md` に従って書いた known-limits の行には試験を足さないことを、その手順へのリンクとともに書いている
- `skills/pdh-file-issue/SKILL.md` の「見張りのために試験は足さない。」の文に、試験を足さない理由（起票より少ない手間で済ませるための書き方であること）が添えてある。known-limits の行の形（`見張り: 試験名か「試験なし」`）と、「すでにある試験の名前か「試験なし」を書く」の文は変わらない

## 候補 13・14（読み手の前後で利用者の設定を比べる見張り）

- 読み手を起こしたときと終わったときの利用者の設定（`settings.json` と `$CODEX_HOME/config.toml`）を比べて `note:` で知らせる見張りは残る。`scripts/pdh_worker.py` の比べる処理、出力のディレクトリの `watched.json`、それを説明する `scripts/README.md` の2つの文は変わらない。変えない理由（読み手は sandbox の外で動き、`~/.claude` と `~/.codex` へ直接書くことは止めていないので、書き換える経路が残る）を `progress.md` の `choice` の行に残す

## 候補 15（`~/.codex` を書き込み可にするときの注意書き）

- `scripts/README.md` の「Codex を PM にするときの sandbox」の節の「書き込み可にすると、PM が Stop hook の信頼の記録を書き換えられるようになります。」の文は変わらない。変えない理由を `progress.md` の `choice` の行に残す

## 候補 16（検査の冒頭の説明を close のたびに調べるか）

- `checks/check-headers.sh` は変わらず、close のたびに登録された各検査の冒頭の `# check:` と `# why:` を調べる。変えない理由を `progress.md` の `choice` の行に残す

## 候補 17（消えた API の検収のファイルで古いチケットを見分ける検査）

- `checks/closed-with-acceptance.sh` の `has_gate` が、閉じたチケットを作った commit か合意した commit に `pdh/checks/closed-with-acceptance.sh` があるかだけで見分け、`pdh/scripts/pdh_judge_api.py`・`pdh/scripts/pdh_judge_codex.py`・`scripts/pdh_judge_codex.py` の有無を調べる3つの行と、judge のファイルに触れるコメントの文が無い
- main との分かれ目（`git merge-base main HEAD`）の `checks/closed-with-acceptance.sh` と、変えた後の `checks/closed-with-acceptance.sh` を、チケットの枝の HEAD にある閉じたチケットすべてに対して回すと、終了コードと、全体試験の記録（`suite-pass`）を求めるチケットの一覧が同じになる
