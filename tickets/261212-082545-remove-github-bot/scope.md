# 完了条件: PDH の配布物から GitHub coding-bot 固有の部分が無くなり、外の bot も PDH の中の PM も同じ進め方と同じ検査で動く

## 消すもの

- 配布元に `github-bot/` のディレクトリが無く、`tools/check-github-bot.sh`・`tools/smoke-github-bot.sh`・`tools/test-bot-attachments.sh`・`tests/scripts/` の `coding_bot_` と `pdh_hooks_` で始まるファイルも無い。`bash scripts/test-all.sh` は消したファイルを呼ばずに最後まで通って `test-all: all checks passed` を出し、bot と関係の無い試験（`tests/scripts/spawn_worker_wait_test.sh` を含む）は今までどおり回る
- 配布元の `tickets/`・この repo の `pdh/` の写し・`.pdh-install.lock` を除くファイルで、`git grep -n -i -E 'github-bot|coding-bot|coding_bot|github_bot|pdh-hooks|pr-merge|ROBOT[.]md'` が出すのは `INSTALL.md` の「既知の移行手順」の節の行だけになる。`tests/` の試験は、入れ子の設定や製品の既存の workflow の例に bot と関係の無い名前を使い、`pr-merge` を特別に扱う場面を持たない（この AC と次の AC は、チケットの `tests/` に置く試験で確かめる）。`README.md` の表に `github-bot/` の行が無く、`docs/known-limits.md` に GitHub の bot の run についての行が無い

## 検査の特例

- `progress.md` の最後の `approval` の行の2つ目の欄が `pr-merge` のチケットで、`pdh.py status` は、ほかの SHA でない値と同じく `approval` の行の2つ目の欄が完全な commit SHA でないとして `waiting=agent` で止まり、行の形を直すよう返す（`note: 完了承認は pr-merge と記録されている` は出ない）。`pdh.py next` が完了承認の番に返す案内に、GitHub の bot と `pr-merge` の PR の本文の話が出ない。`scripts/README.md` の承認の行の表に `pr-merge` の例外が無い。`pdh.py relabel` は、旧い印の承認の行の2つ目の欄にある「PR の Merge で受ける」を書き換えない。`./ticket.sh close` が承認の行を読まないことは今のまま変えない

## 移行の案内

- `INSTALL.md` の「既知の移行手順」に、この版から PDH は GitHub の bot を配らないこと、前の版から製品に写した `.github/` の bot は製品の持ち物として残り更新では変わらないこと、`approval` の行の2つ目の欄は `pr-merge` を受け付けず人が承認した版の完全な commit SHA を書くこと（`pr-merge` を書いた進行中のチケットは status が `waiting=agent` で止まり、SHA に直せば進むこと）が書かれる

## 人のいない環境と «agent» の意味

- `scripts/README.md` と `INSTALL.md` に、人のいない環境で PM を動かす説明（非対話の起動の仕方、`PDH_STOP_HOOK=off` と Stop hook の振る舞い、要約のあとに出る文、worker の終了を待ってから run を終えること、job の timeout の取り方）が、特定の bot を名指ししない形で残る。Stop hook と compact hook の試験は判定を変えずに通る（コメントの言い換えだけはする）。`docs/known-limits.md` の「確かめていないこと」に、人のいない環境で非対話に起こした PM で `status`・`next`・`request` を使う流れを通していない、という行が bot を名指ししない形で残る
- `skills/pdh/SKILL.md` と `README.md` に、PDH の文書の «agent» は PDH の中の PM と、PM が起こす worker・読み手を指すこと、外の bot と、外の bot が依頼者の代わりに返す返事は人の側の入力で PDH の agent ではないことが書かれ、その帰結として、PM は外の bot が依頼者の返事として渡したものを人の返事として `pdh.py request close` と合意・承認の行に書いてよく、PM・worker・読み手が自分で出した答えは人の返事として書かないことが書かれる

## 製品の更新

- 今の main の PDH を入れ、`pdh/github-bot/` があり、製品の `.github/coding-bot/` と `.ticket-config.yaml` の `github_bot` の節を持つ使い捨ての製品の repo で、この版へ `install.py` で更新すると、`pdh/github-bot/` と、消した tools・試験の写しが製品の `pdh/` から消える。製品の `.github/`・`.ticket-config.yaml` の `github_bot` の節・`product-brief.md`・進行中のチケットはバイト単位で変わらず、2回目の更新の予定は空になる
