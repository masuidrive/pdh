## 完了条件

- `docs/known-limits.md` の「確かめていないこと」に `skills/pdh/SKILL.md` の token 数の行が無く、「受け入れた制約」に次の4つを書いた1行がある: 初回合意の版と候補版の `skills/pdh/SKILL.md` を実際の tokenizer で数えた token 数、数えた手段（`claude -p --output-format json` の usage の差）とモデルの名前、Claude Code が要約のあとにスキルを付け直すときの切り方（本文の文字数（UTF-16 の単位）を 4 で割った値が 5,000 を超えるスキルだけを、先頭から 20,000 文字（切った印を含む）に切る）と確かめた Claude Code の版、その版で候補版の `skills/pdh/SKILL.md` が切られずに付け直されること。
- Claude Code 2.1.334 で、使い捨ての project に候補版の `skills/pdh/SKILL.md` をスキルとして置き、1つの会話の中でそのスキルを呼んでから `/compact` を打つと、要約のあとに付け直されたそのスキルの本文（会話の transcript の `invoked_skills` の中身）は、SKILL.md の本文の最後の文までを含み、切った印（`[... skill content truncated for compaction`）を含まない。
- 候補版の `skills/pdh/SKILL.md` に「時間の予算があれば開始時刻と人に戻す時点も控える。」の文が無い。
- 候補版の `skills/pdh/SKILL.md` の中断の文は、中断するときに `progress.md` に書くものを最後に動いた場面だけにし、基点は `progress.md` の `first-agreement` の行で、残る条件と再開時の一手は `pdh.py status` で、出した依頼は `pdh.py request show` で読むと書いている。候補版の `USAGE.md` の「チケットの中身」の `progress.md` の項は、記録するものに「中断時の次の一手」を挙げず、中断時に最後に動いた場面を挙げる。
- 初回合意のあと実装の途中にあり、`progress.md` に中断の記録（基点・残る条件・再開時の一手・依頼の番号）が無いチケットで、`python3 pdh/scripts/pdh.py status` は1行目に今のステップと誰の番かを、`missing:` の行に欠けている記録を、`next:` の行に次に打つコマンドか次にすることを出す。そのチケットで人に宛てた依頼を1件開くと、`python3 pdh/scripts/pdh.py request show` はその依頼の番号と件名を出す。
- 初回合意の版から候補版までの差分に、`github-bot/` の下のファイルが無い。
