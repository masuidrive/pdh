## 利用場面の試験計画

- [x] 影響範囲: 配布物（github-bot/・tools/・tests/・scripts/）、文書（README.md・INSTALL.md・AGENTS.md・scripts/README.md・docs/known-limits.md・skills/pdh/SKILL.md）、製品の更新（install.py は、自分で消したファイルの後に空になった pdh/ の下のディレクトリを消すところだけ変える。2026-12-12 implement-1 の stop による）
  basis: 変えたのは github-bot/・tools/・tests/・scripts/・install.py・文書だけ（git diff --stat 16041fa3..HEAD）

- [x] 消すもの: worktree で `bash scripts/test-all.sh` を回し、`test-all: all checks passed` が出て、`tests/scripts/spawn_worker_wait_test.sh` が回った跡が出力にあること。消したファイルが無いことを ls で確かめる
  basis: evidence.md の1行目（候補版の全体試験が通った）
- [x] grep: AC の `git grep` を同じ除外で回し、出る行が `INSTALL.md` の「既知の移行手順」の節だけであること。README.md の表と known-limits を目で読む
  basis: evidence.md の2行目（チケットの試験）
- [x] 特例: チケットの tests/ に置く試験で、使い捨てのチケットの最後の approval の行を pr-merge にして `pdh.py status` を呼び、`waiting=agent` と SHA でない旨が出て、`pr-merge と記録されている` の note が出ないこと。完了承認の番の `pdh.py next` の出力に `pr-merge` と GitHub の bot が出ないこと。`pdh.py relabel` が「PR の Merge で受ける」を書き換えないこと。境界: 直す前の版では同じ操作で note が出て止まらないこと（試験が違いを捉えるか）
  basis: evidence.md の3行目（チケットの試験。初回合意の版では落ちることも確かめた）
- [x] 移行の案内と人のいない環境・agent の意味: INSTALL.md・scripts/README.md・SKILL.md・README.md を読み、AC の各項目が書かれているかを1つずつ照らす。Stop hook と compact hook の試験（tests/test_stop_hook.py ほか）が判定を変えずに通ること
  basis: evidence.md の4〜6行目
- [x] 製品の更新: 使い捨ての製品の repo に今の main（初回合意の版）の PDH を install.py で入れ、`.github/coding-bot/` と `.ticket-config.yaml` の `github_bot` の節と進行中のチケットを足して commit したあと、候補版の install.py で更新する。`pdh/github-bot/` と消した tools・試験の写しが消え、`.github/`・`github_bot` の節・`product-brief.md`・チケットの sha256 が更新の前後で同じで、2回目の `install.py --check` の予定が空であること
  basis: evidence.md の7行目（チケットの試験）

## 頼まれたこと

- [x] PDH から GitHub coding-bot 固有の部分を削る（github-bot/・bot の tools と試験・pr-merge の承認の特例・bot の記述）。文書の «agent» が PDH の中の PM と worker・読み手を指すと明記する（2026-12-12 依頼。llmhub の editor UI のチケットより先に進める）
  basis: evidence.md の全行。候補版で AC をすべて確かめた
- [x] 人のいない環境で PM を動かす一般の説明を残すかを決める（依頼の 4。Brief の外部制約により残すと決め、progress.md の decision の行に書いた。合意で確かめる）
  basis: progress.md の decision の行で残すと決め、Q1=1 の合意で確かめた。候補版の INSTALL.md と scripts/README.md に残っている
- [x] 消す前に、`.github/coding-bot/` を使う製品が残っていないかを確かめる（依頼の移行の注意。起票のときに調べ、ticket.md に書いた）
  basis: ticket.md の「起票のときに調べたこと」。製品で .github/coding-bot/ の PDH の bot を使うものは無く、megane-kun の順番は llmhub の側に書いた
