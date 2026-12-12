# 完了条件: PDH の配布物から GitHub coding-bot 固有の部分が無くなり、外の bot も PDH の中の PM も同じ進め方と同じ検査で動く

## 消すもの

- 配布元に `github-bot/` のディレクトリが無く、`tools/check-github-bot.sh`・`tools/smoke-github-bot.sh`・`tools/test-bot-attachments.sh`・`tests/scripts/` の `coding_bot_` と `pdh_hooks_` で始まるファイルも無い。`bash scripts/test-all.sh` は消したファイルを呼ばずに最後まで通って `test-all: all checks passed` を出し、bot と関係の無い試験（`tests/scripts/spawn_worker_wait_test.sh` を含む）は今までどおり回る
- 配布元の `tickets/`・この repo の `pdh/` の写し・`.pdh-install.lock` を除くファイルで、`git grep -n -i -E 'github-bot|coding-bot|coding_bot|github_bot|pdh-hooks|pr-merge|ROBOT[.]md'` が1件も出さない。`README.md` の表に `github-bot/` の行が無く、`docs/known-limits.md` に GitHub の bot の run についての行が無い

## 検査の特例

- `progress.md` の最後の `approval` の行の2つ目の欄が `pr-merge` のチケットで、`pdh.py status` と `./ticket.sh close` の検査は、ほかの SHA でない値と同じく `approval` の行の2つ目の欄が完全な commit SHA でないとして止まり、行の形を直すよう agent に返す（`note: 完了承認は pr-merge と記録されている` は出ない）。`pdh.py next` が完了承認の番に返す案内に、GitHub の bot と `pr-merge` の PR の本文の話が出ない。`scripts/README.md` の承認の行の表に `pr-merge` の例外が無い。`pdh.py relabel` は、旧い印の承認の行の2つ目の欄にある「PR の Merge で受ける」を書き換えない

## 人のいない環境と «agent» の意味

- `scripts/README.md` と `INSTALL.md` に、人のいない環境で PM を動かす説明（非対話の起動の仕方、`PDH_STOP_HOOK=off` と Stop hook の振る舞い、要約のあとに出る文、worker の終了を待ってから run を終えること、job の timeout の取り方）が、特定の bot を名指ししない形で残る。Stop hook と compact hook の振る舞いは変わらない（今の試験が変えずに通る）
- `skills/pdh/SKILL.md` と `README.md` に、PDH の文書の «agent» は PDH の中の PM と、PM が起こす worker・読み手を指し、外の bot と、外の bot が依頼者の代わりに返す返事は人の側の入力で PDH の agent ではない、と書かれる

## 製品の更新

- 今の main の PDH を入れ、`pdh/github-bot/` があり、製品の `.github/coding-bot/` と `.ticket-config.yaml` の `github_bot` の節を持つ使い捨ての製品の repo で、この版へ `install.py` で更新すると、`pdh/github-bot/` と、消した tools・試験の写しが製品の `pdh/` から消える。製品の `.github/`・`.ticket-config.yaml` の `github_bot` の節・`product-brief.md`・進行中のチケットはバイト単位で変わらず、2回目の更新の予定は空になる
