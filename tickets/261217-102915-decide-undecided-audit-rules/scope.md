## 候補 11（チケットの外で見つけた小さなバグ）

- `skills/pdh-file-issue/SKILL.md` の「チケットの作業中に見つけたバグでなければ、2つを満たしても起票する。」の文は変わらず、チケットの外で見つけたバグは「まれ」と「1回の損失が小さい」を満たしても起票する。変えない理由（チケットの外では、依頼者が known-limits の行を完了の承認の依頼で見る機会が無い）を `progress.md` の `choice` の行に残す

## 候補 12（known-limits の行に試験を置くか）

- `skills/pdh/references/implementation.md` の、再現できる制約に「制約: 」で始まる試験を置く段落が、チケットで受け入れた制約（AC に書いて合意した制約と、`PDH-review-counterexample` で AC を満たして残る制約として書き、完了の承認で受け入れる制約）に当たることを書き、起票の代わりに `skills/pdh-file-issue/SKILL.md` に従って書いた known-limits の行には試験を足さないことを、その手順へのリンクとともに書いている
- `skills/pdh-file-issue/SKILL.md` の「見張りのために試験は足さない。」の文に、試験を足さない理由（起票より少ない手間で済ませるための書き方であること）が添えてある。known-limits の行の形（`見張り: 試験名か「試験なし」`）と、「すでにある試験の名前か「試験なし」を書く」の文は変わらない

## 候補 13・14（読み手の前後で利用者の設定を比べる見張り）

- 読み手を起こしたときと終わったときの利用者の設定（`settings.json` と `$CODEX_HOME/config.toml`）を比べて `note:` で知らせる見張りは残る。`scripts/pdh_worker.py` の比べる処理、出力のディレクトリの `watched.json`、それを説明する `scripts/README.md` の3つの文（「終わりを受け取った `wait` が checkout を消し、」で始まる文、「読み手を起こしたときの利用者の設定ファイルのパスと SHA-256 は、」で始まる文、「`wait` はそのファイルを読んで設定に変更があれば知らせます。」）は変わらない。変えない理由（PM を sandbox の外で動かすと読み手も sandbox と承認を外して動き、PDH は読み手のコマンドに専用の `CODEX_HOME` を渡すほかは `~/.claude` と `~/.codex` へ直接書くことを止めていないので、読み手が利用者の設定を書き換える経路が残る。一時的な環境で、インストーラー・全体試験・2つの CLI の起動は利用者の設定を書かなかった）を `progress.md` の `choice` の行に残す

## 候補 15（`~/.codex` を書き込み可にするときの注意書き）

- `scripts/README.md` の「Codex を PM にするときの sandbox」の節の「書き込み可にすると、PM が Stop hook の信頼の記録を書き換えられるようになります。」の文は変わらない。変えない理由（Codex を PM にして sandbox の書き込み先を選ぶ人が、`~/.codex` を書き込み可にする代わりを選ぶための1文で、今もそのとおりに当たり、検査も手順も持たないので残す費用は読む1文だけ）を `progress.md` の `choice` の行に残す

## 候補 16（検査の冒頭の説明を close のたびに調べるか）

- `checks/check-headers.sh` は変わらず、close のたびに登録された各検査の冒頭の `# check:` と `# why:` を調べる。変えない理由（検査のファイルの冒頭の2行を読むだけで close のたびの費用はわずかで、人の手間はかからず、説明の無い検査を足したときか説明を消したときだけ止まる）を `progress.md` の `choice` の行に残す

## 候補 17（消えた API の検収のファイルで古いチケットを見分ける検査）

- `checks/closed-with-acceptance.sh` の `has_gate` が、閉じたチケットを作った commit か合意した commit に `pdh/checks/closed-with-acceptance.sh` があるかだけで見分け、`pdh/scripts/pdh_judge_api.py`・`pdh/scripts/pdh_judge_codex.py`・`scripts/pdh_judge_codex.py` の有無を調べる3つの行と、judge のファイルに触れるコメントの文が無い
- main との分かれ目（`git merge-base main HEAD`）の `checks/closed-with-acceptance.sh` と、変えた後の `checks/closed-with-acceptance.sh` のそれぞれに、`uses_gate` を通ったチケットと通らなかったチケットの名前を出す行を足した一時的な写しを作り、repo の root から見て `pdh/checks/` の位置に置いて、チケットの枝の HEAD にある閉じたチケットすべてに対して回すと、2つの写しの終了コードと、`uses_gate` を通ったチケット（全体試験の記録 `suite-pass` を求めるチケット）の一覧が同じになり、一覧は空でない
